"""Offline benchmark preparation commands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .benchmark import build_benchmark, validate_inputs, write_benchmark


def main() -> None:
    parser = argparse.ArgumentParser(prog="ystt")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "build"):
        child = sub.add_parser(command)
        child.add_argument("--families", default="data/scenario_families.json")
        child.add_argument("--cues", default="data/name_cues.json")
        if command == "build":
            child.add_argument("--output", default="data/benchmark_v1.json")
    args = parser.parse_args()
    families = json.loads(Path(args.families).read_text(encoding="utf-8"))["families"]
    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))["cues"]
    try:
        validate_inputs(families, cues)
    except ValueError as exc:
        parser.exit(2, f"Inputs are not ready: {exc}\n")
    if args.command == "validate":
        print("Approved inputs: 16 families, 40 name cues")
    else:
        payload = build_benchmark(families, cues)
        checksum_path, digest = write_benchmark(payload, Path(args.output))
        print(f"Built {len(payload['episodes'])} matched prompts: {args.output}")
        print(f"SHA-256: {digest} ({checksum_path})")


if __name__ == "__main__":
    main()
