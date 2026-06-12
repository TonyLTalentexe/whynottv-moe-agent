from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from whynottv_moe import run_pipeline


class RunnerTest(unittest.TestCase):
    def test_example_profile_generates_artifacts(self) -> None:
        root = Path(__file__).resolve().parents[1]
        profile = root / "examples" / "technical_founder_profile.json"
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = run_pipeline(profile, Path(tmp), duration=90)
            self.assertTrue((run_dir / "report.md").exists())
            questions = json.loads((run_dir / "final_questions.json").read_text(encoding="utf-8"))
            actions = json.loads((run_dir / "red_team_actions.json").read_text(encoding="utf-8"))["actions"]
            self.assertLessEqual(len(questions), 12)
            self.assertTrue(all(question["evidence_ids"] for question in questions))
            self.assertTrue(actions)


if __name__ == "__main__":
    unittest.main()
