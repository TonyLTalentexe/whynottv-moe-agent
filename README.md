# WhynotTV MoE Agent

An unofficial, deterministic interview-design agent for first-principles question decomposition.

The core idea is simple: do not start from a fixed interview template. Start from the person, extract the key evidence and choice nodes, activate only the relevant question experts, and produce a short question chain with explicit assumptions, verification needs, and Red Team cuts.

This repository is public-safe by design. It does not include private transcripts, local file paths, person-specific research notes, or generated test runs.

## What It Does

- Parses a guest profile and optional source summaries.
- Builds an evidence ledger with known facts, assumptions, forbidden presuppositions, and verification items.
- Activates question experts such as identity, early reward, choice node, work scene, mechanism, concept boundary, organization, update/failure, value function, and era mapping.
- Produces a concise main question chain.
- Downgrades over-dense or high-risk questions into backup cards.
- Writes auditable JSON plus a readable Markdown report.

## Quick Start

```bash
python3 -m whynottv_moe --profile examples/technical_founder_profile.json --output-dir runs
```

Output:

```text
runs/<run_id>/
  run.json
  evidence_ledger.json
  expert_outputs.json
  final_questions.json
  red_team_actions.json
  report.md
```

## Profile Shape

See [examples/technical_founder_profile.json](examples/technical_founder_profile.json).

Required fields:

- `guest.name`
- `guest.field`
- `guest.known_labels`
- `seed_questions`

Useful optional fields:

- `materials`
- `axis_hint`
- `forbidden`
- `verification`
- `backup_questions`
- `duration_minutes`
- `target_audience`

## Design Principles

The agent is built around five functions:

- `Reward Function`: what gave the person early positive feedback.
- `Judgment Function`: how the person made choices under incomplete information.
- `Update Function`: what changed the person's mind after failure or reality contact.
- `Organization Function`: what must be solved by teams, systems, or ecosystems.
- `Tension Function`: which contradictions make the person interesting.

See [docs/first_principles_question_decomposition.md](docs/first_principles_question_decomposition.md).

## Safety Boundary

The agent should not invent private biography. If early-life or choice-node evidence is missing, turn the gap into a low-presupposition question.

Good:

```text
Public material leaves your earlier self almost invisible. If you had to name the first scene where this ability appeared, where would you start?
```

Bad:

```text
You were clearly a systems-thinking child. How did that shape you?
```

## Codex Skill

A minimal Codex skill template is included in [codex_skill/SKILL.md](codex_skill/SKILL.md).

## Development

Run the built-in test:

```bash
python3 -m unittest
```

## License

MIT. See [LICENSE](LICENSE).
