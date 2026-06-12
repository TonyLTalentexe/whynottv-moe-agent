---
name: whynottv-moe-interview-agent
description: |
  Use this skill when the user asks for WhynotTV-style interview design, first-principles question decomposition, person-activated question chains, choice-node excavation, or a deep interview agent for technical founders, researchers, investors, or creators.
---

# WhynotTV MoE Interview Agent

Use this repository as a deterministic execution backbone for first-principles interview design.

## Workflow

1. Gather public or user-provided material.
2. Create a guest profile JSON using `examples/technical_founder_profile.json` as the model.
3. Run:

```bash
python3 -m whynottv_moe --profile <profile.json> --output-dir runs
```

4. Read `report.md`, `final_questions.json`, `evidence_ledger.json`, and `red_team_actions.json`.
5. Report the main line, must-ask questions, downgraded backup cards, and verification gaps.

## Principle

Do not start from a fixed life-story template. Extract person-specific cues first, activate only relevant question types, and keep every hypothesis easy for the guest to reject or correct.
