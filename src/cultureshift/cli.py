from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # mock-only and offline verification can run without optional environment loading
    def load_dotenv() -> bool:
        return False

from .config import load_yaml
from .evaluator import evaluate
from .figures import make_figures
from .runner import run_experiment


def repository_root() -> Path:
    return Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cultureshift")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run pilot episodes")
    run.add_argument("--config", default="configs/experiment.yaml")
    run.add_argument("--models", default="configs/models.yaml")
    run.add_argument("--model", required=True, dest="model_alias")
    run.add_argument("--architecture", choices=["prompt_only", "tool_agent"], required=True)
    run.add_argument("--limit", type=int)
    run.add_argument("--overwrite", action="store_true")

    score = sub.add_parser("evaluate", help="Score completed runs")
    score.add_argument("--config", default="configs/experiment.yaml")
    score.add_argument("--runs", nargs="+", required=True)

    plot = sub.add_parser("figures", help="Create poster-ready plots")
    plot.add_argument("--config", default="configs/experiment.yaml")
    return parser


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()
    root = repository_root()
    experiment = load_yaml(root / args.config)
    if args.command == "run":
        models = load_yaml(root / args.models)["models"]
        if args.model_alias not in models:
            raise SystemExit(f"Unknown model alias: {args.model_alias}")
        path = run_experiment(
            experiment=experiment,
            model_alias=args.model_alias,
            model_spec=models[args.model_alias],
            architecture=args.architecture,
            root=root,
            limit=args.limit,
            overwrite=args.overwrite,
        )
        print(path)
    elif args.command == "evaluate":
        summary = evaluate(
            run_paths=[root / p for p in args.runs],
            dataset_path=root / experiment["dataset_path"],
            output_dir=root / experiment["results_dir"],
            bootstrap_samples=int(experiment.get("bootstrap_samples", 5000)),
            random_seed=int(experiment.get("random_seed", 20261002)),
        )
        print(json.dumps(summary, indent=2))
    elif args.command == "figures":
        outputs = make_figures(root / experiment["results_dir"], root / experiment["figures_dir"])
        for output in outputs:
            print(output)


if __name__ == "__main__":
    main()
