from __future__ import annotations

import argparse
from pathlib import Path

from .runner import run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the WhynotTV MoE interview agent.")
    parser.add_argument("--profile", required=True, help="Path to a guest profile JSON.")
    parser.add_argument("--duration", type=int, default=None, help="Interview duration in minutes.")
    parser.add_argument("--output-dir", default="runs", help="Directory for run artifacts.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_dir = run_pipeline(
        profile_path=Path(args.profile),
        output_dir=Path(args.output_dir),
        duration=args.duration,
    )
    print(f"Run complete: {run_dir}")
    print(f"Report: {run_dir / 'report.md'}")


if __name__ == "__main__":
    main()
