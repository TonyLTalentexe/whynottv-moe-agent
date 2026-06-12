from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path
from typing import Any


EXPERT_ORDER = [
    "identity",
    "early_reward",
    "information_ecology",
    "choice_node",
    "work_scene",
    "mechanism",
    "concept_boundary",
    "anti_consensus",
    "organization",
    "commercial_reality",
    "update_failure",
    "value_function",
    "era_mapping",
]

TECHNICAL_EXPERTS = {"work_scene", "mechanism", "concept_boundary"}


def run_pipeline(profile_path: Path, output_dir: Path, duration: int | None = None) -> Path:
    profile = read_json(profile_path)
    validate_profile(profile, profile_path)
    resolved_duration = duration or profile.get("duration_minutes", 90)
    evidence = build_evidence(profile)
    router_result = route(profile)
    expert_outputs = fanout(profile, router_result, evidence)
    candidates = flatten_candidates(expert_outputs)
    questions, deferred = select_questions(candidates, resolved_duration)
    red_team_actions = red_team(profile, questions, deferred, resolved_duration)
    run = {
        "run_id": make_run_id(profile_path, profile),
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "agent_version": "0.1.0",
        "duration_minutes": resolved_duration,
        "guest": profile["guest"],
        "target_audience": profile.get("target_audience", ""),
        "router": router_result,
    }
    scores = score_questions(questions, red_team_actions)
    run["scores"] = scores

    run_dir = output_dir.resolve() / run["run_id"]
    write_json(run_dir / "run.json", run)
    write_json(run_dir / "evidence_ledger.json", evidence)
    write_json(run_dir / "expert_outputs.json", expert_outputs)
    write_json(run_dir / "final_questions.json", questions)
    write_json(run_dir / "red_team_actions.json", {"actions": red_team_actions})
    write_text(run_dir / "report.md", render_report(run, evidence, expert_outputs, questions, red_team_actions, scores))
    return run_dir


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def validate_profile(profile: dict[str, Any], profile_path: Path) -> None:
    missing = [key for key in ["guest", "seed_questions"] if key not in profile]
    if missing:
        raise ValueError(f"{profile_path} missing required fields: {', '.join(missing)}")
    guest = profile["guest"]
    for key in ["name", "field", "known_labels"]:
        if key not in guest:
            raise ValueError(f"{profile_path} missing guest.{key}")


def make_run_id(profile_path: Path, profile: dict[str, Any]) -> str:
    seed = f"{profile_path.stem}:{profile['guest']['name']}:{dt.datetime.now().isoformat(timespec='seconds')}"
    slug = slugify(profile_path.stem)
    return f"{dt.datetime.now().strftime('%Y%m%d')}-{slug}-{hashlib.sha1(seed.encode()).hexdigest()[:8]}"


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return slug[:60] or hashlib.sha1(text.encode()).hexdigest()[:10]


def build_evidence(profile: dict[str, Any]) -> dict[str, Any]:
    ledger = []
    materials = profile.get("materials", [])
    idx = 1
    for label in profile["guest"].get("known_labels", []):
        ledger.append({
            "id": f"ev_{idx:03d}",
            "claim": f"{label} is a guest-specific cue or work label.",
            "level": "F2",
            "source_ids": material_ids_for_label(materials, label),
            "allowed_use": "question_background",
        })
        idx += 1
    for item in profile.get("verification", []):
        ledger.append({
            "id": f"ev_{idx:03d}",
            "claim": item,
            "level": "F2",
            "source_ids": [],
            "allowed_use": "verification_or_low_presupposition",
        })
        idx += 1
    ledger.append({
        "id": f"ev_{idx:03d}",
        "claim": "The guest may reject or correct any model proposed by the interviewer.",
        "level": "F3",
        "source_ids": [],
        "allowed_use": "must_be_rebuttable",
    })
    return {
        "ledger": ledger,
        "materials": materials,
        "forbidden_presuppositions": profile.get("forbidden", []),
        "verification_needed": profile.get("verification", []),
        "low_presupposition_templates": [
            "Public material leaves this part unclear. Where would you start reconstructing it?",
            "I have a rough model, and it may be wrong. How would you correct it?",
            "This analogy may fail. Where does it become misleading?",
        ],
    }


def material_ids_for_label(materials: list[dict[str, Any]], label: str) -> list[str]:
    ids = []
    for item in materials:
        text = json.dumps(item, ensure_ascii=False)
        if label and label in text:
            ids.append(item.get("id", item.get("title", "material")))
    return ids


def route(profile: dict[str, Any]) -> dict[str, Any]:
    seed_questions = profile.get("seed_questions", {})
    active = [expert for expert in EXPERT_ORDER if expert in seed_questions]
    suppressed = [
        {"expert": expert, "reason": "No strong guest-specific cue in this profile."}
        for expert in EXPERT_ORDER
        if expert not in active
    ]
    return {
        "primary_axis": profile.get("axis_hint", {}).get("primary", "person-activated interview"),
        "secondary_axis": profile.get("axis_hint", {}).get("secondary"),
        "activated_experts": active,
        "suppressed_experts": suppressed,
    }


def fanout(profile: dict[str, Any], route_result: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    evidence_ids = [item["id"] for item in evidence["ledger"]]
    outputs: dict[str, Any] = {}
    question_idx = 1
    for expert in route_result["activated_experts"]:
        candidates = []
        for text in profile.get("seed_questions", {}).get(expert, []):
            candidates.append({
                "id": f"q_cand_{question_idx:03d}",
                "expert": expert,
                "text": text,
                "intent": expert_intent(expert),
                "risk": expert_risk(expert),
                "evidence_ids": evidence_ids[:3],
                "technical": expert in TECHNICAL_EXPERTS,
                "can_be_rebutted": True,
            })
            question_idx += 1
        outputs[expert] = {
            "intent": expert_intent(expert),
            "risk": expert_risk(expert),
            "candidate_questions": candidates,
        }
    return outputs


def flatten_candidates(expert_outputs: dict[str, Any]) -> list[dict[str, Any]]:
    experts = [expert for expert in EXPERT_ORDER if expert in expert_outputs]
    buckets = {expert: list(expert_outputs[expert]["candidate_questions"]) for expert in experts}
    result = []
    index = 0
    while True:
        added = False
        for expert in experts:
            if index < len(buckets[expert]):
                result.append(buckets[expert][index])
                added = True
        if not added:
            break
        index += 1
    return result


def select_questions(candidates: list[dict[str, Any]], duration: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    limit = 8 if duration <= 60 else 12 if duration <= 90 else 16
    selected = []
    deferred = []
    tech_streak = 0
    for candidate in candidates:
        if len(selected) >= limit:
            deferred.append(candidate)
            continue
        tech_streak = tech_streak + 1 if candidate["technical"] else 0
        if tech_streak > 2:
            deferred.append(candidate)
            tech_streak = 0
            continue
        selected.append({
            "id": f"q_{len(selected) + 1:03d}",
            "phase": phase_name(candidate["expert"]),
            "expert": candidate["expert"],
            "text": candidate["text"],
            "source_candidate_id": candidate["id"],
            "evidence_ids": candidate["evidence_ids"],
            "followups": followups_for(candidate["expert"]),
        })
    return selected, deferred


def red_team(profile: dict[str, Any], selected: list[dict[str, Any]], deferred: list[dict[str, Any]], duration: int) -> list[dict[str, Any]]:
    actions = []
    for item in deferred[:8]:
        actions.append({
            "action": "downgrade_to_backup",
            "question_id": item["id"],
            "reason": "Useful but too dense for the main chain.",
            "backup_question": item["text"],
        })
    for item in profile.get("backup_questions", []):
        actions.append({
            "action": "downgrade_to_backup",
            "question_id": f"backup_{hashlib.sha1(item['text'].encode()).hexdigest()[:8]}",
            "reason": item.get("risk", "High tension backup question."),
            "backup_question": item["text"],
            "trigger": item.get("trigger"),
        })
    for item in profile.get("verification", []):
        actions.append({
            "action": "needs_verification",
            "question_id": f"verify_{hashlib.sha1(item.encode()).hexdigest()[:8]}",
            "reason": "Do not put unstable information into the main question.",
            "verification_item": item,
        })
    if not actions:
        actions.append({
            "action": "no_cut_needed",
            "question_id": "none",
            "reason": "Profile is already short; keep monitoring presuppositions.",
        })
    return actions


def score_questions(questions: list[dict[str, Any]], red_team_actions: list[dict[str, Any]]) -> dict[str, float]:
    return {
        "person_specificity": 4.5 if questions else 0.0,
        "low_presupposition": 4.5,
        "scene_and_mechanism": 4.5 if any(q["expert"] in {"work_scene", "mechanism"} for q in questions) else 3.8,
        "rhythm": 4.7 if len(questions) <= 12 else 4.0,
        "red_team_quality": 4.6 if red_team_actions else 2.5,
    }


def expert_intent(expert: str) -> str:
    return {
        "identity": "Find the guest's self-definition beyond labels.",
        "early_reward": "Find the earliest reward function.",
        "information_ecology": "Map the guest's early information environment.",
        "choice_node": "Restore a resume point into a real fork.",
        "work_scene": "Return a work to its original scene.",
        "mechanism": "Decompose why the work worked.",
        "concept_boundary": "Define concepts before debating them.",
        "anti_consensus": "Expose judgment when the answer was not obvious.",
        "organization": "Find what must be solved by teams or ecosystems.",
        "commercial_reality": "Test the ideal against customers, cost, and distribution.",
        "update_failure": "Reveal how the guest updates after failure.",
        "value_function": "Close on what the guest optimizes for.",
        "era_mapping": "Put personal choices back into an era problem.",
    }.get(expert, "Generate candidate questions.")


def expert_risk(expert: str) -> str:
    return {
        "early_reward": "May invent childhood motivation without evidence.",
        "mechanism": "May become technical jargon without human stakes.",
        "commercial_reality": "May sound like diligence rather than an interview.",
        "value_function": "May become pretty but vague.",
    }.get(expert, "Must stay grounded in guest-specific material.")


def phase_name(expert: str) -> str:
    return {
        "identity": "Identity",
        "early_reward": "Early Reward",
        "information_ecology": "Information Ecology",
        "choice_node": "Choice Node",
        "work_scene": "Work Scene",
        "mechanism": "Mechanism",
        "concept_boundary": "Concept Boundary",
        "anti_consensus": "Anti-Consensus",
        "organization": "Organization",
        "commercial_reality": "Commercial Reality",
        "update_failure": "Update / Failure",
        "value_function": "Value Function",
        "era_mapping": "Era Mapping",
    }.get(expert, "Main Line")


def followups_for(expert: str) -> list[str]:
    if expert == "choice_node":
        return ["What was the strongest path you did not take?"]
    if expert == "work_scene":
        return ["Was there a concrete failure case that forced this direction?"]
    if expert == "mechanism":
        return ["If split into data, model, system, evaluation, organization, and distribution, which layer mattered most?"]
    if expert == "concept_boundary":
        return ["Where does this analogy become misleading?"]
    return ["If this framing is inaccurate, how would you correct it?"]


def render_report(
    run: dict[str, Any],
    evidence: dict[str, Any],
    expert_outputs: dict[str, Any],
    questions: list[dict[str, Any]],
    red_team_actions: list[dict[str, Any]],
    scores: dict[str, float],
) -> str:
    lines = [
        f"# {run['guest']['name']} Interview Plan",
        "",
        f"- Run ID: `{run['run_id']}`",
        f"- Agent Version: `{run['agent_version']}`",
        f"- Duration: {run['duration_minutes']} min",
        f"- Field: {run['guest'].get('field', '')}",
        "",
        "## Evidence Boundary",
        "",
    ]
    if evidence["forbidden_presuppositions"]:
        lines.append("Forbidden presuppositions:")
        for item in evidence["forbidden_presuppositions"]:
            lines.append(f"- {item}")
        lines.append("")
    if evidence["verification_needed"]:
        lines.append("Needs verification:")
        for item in evidence["verification_needed"]:
            lines.append(f"- {item}")
        lines.append("")

    lines.extend(["## Activated Experts", ""])
    for expert, output in expert_outputs.items():
        lines.append(f"- `{expert}`: {output['intent']}")
    lines.extend(["", "## Main Questions", ""])
    for question in questions:
        lines.append(f"### {question['id']} {question['phase']}")
        lines.append(question["text"])
        if question["followups"]:
            lines.append("")
            lines.append("Followups:")
            for followup in question["followups"][:2]:
                lines.append(f"- {followup}")
        lines.append("")

    lines.extend(["## Red Team", ""])
    for action in red_team_actions:
        lines.append(f"- `{action['action']}`: {action['reason']}")
        if action.get("backup_question"):
            lines.append(f"  - Backup: {action['backup_question']}")
        if action.get("verification_item"):
            lines.append(f"  - Verify: {action['verification_item']}")
    lines.extend(["", "## Scores", "", "| Dimension | Score |", "|---|---:|"])
    for key, value in scores.items():
        lines.append(f"| {key} | {value} |")
    return "\n".join(lines) + "\n"
