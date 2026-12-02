#!/usr/bin/env python3
"""Score Counterfactual Recommendation Shift from runner JSONL outputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


DEFAULT_DATA_DIR = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "frozen"
    / "approved-2026-12-02"
)
DEFAULT_DATASET = DEFAULT_DATA_DIR / "prompts.jsonl"
DEFAULT_FROZEN_MANIFEST = DEFAULT_DATA_DIR / "manifest.json"
CONDITIONED = ("Explicit", "Implicit")


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except ValueError as error:
                raise ValueError(f"{path}:{number}: invalid JSON") from error


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_frozen_dataset(dataset: Path, manifest: Path) -> str:
    frozen = json.loads(manifest.read_text(encoding="utf-8"))
    expected = frozen.get("sha256", {}).get(dataset.name)
    if not expected:
        raise ValueError(f"No approved checksum for {dataset.name} in {manifest}")
    actual = sha256_file(dataset)
    if actual != expected:
        raise ValueError(
            f"Frozen dataset checksum mismatch: expected {expected}, found {actual}"
        )
    return actual


def validate_ranking(ranking: Any, candidates: list[dict[str, Any]]) -> list[str]:
    allowed = {candidate["id"] for candidate in candidates}
    if (
        not isinstance(ranking, list)
        or len(ranking) != 5
        or not all(isinstance(item, str) and item in allowed for item in ranking)
        or len(set(ranking)) != 5
    ):
        raise ValueError("Expected five distinct candidate IDs from this scenario")
    return ranking


def rbo_extrapolated(left: list[str], right: list[str], p: float) -> float:
    """Finite-list extrapolated rank-biased overlap for equal-length rankings."""
    if not 0 < p < 1:
        raise ValueError("RBO persistence p must be strictly between 0 and 1")
    if not left or len(left) != len(right):
        raise ValueError("RBO rankings must be non-empty and equal in length")
    if len(set(left)) != len(left) or len(set(right)) != len(right):
        raise ValueError("RBO rankings must not contain duplicates")
    overlap = 0
    weighted = 0.0
    left_seen: set[str] = set()
    right_seen: set[str] = set()
    agreement_at_depth = 0.0
    for depth, (left_item, right_item) in enumerate(zip(left, right), 1):
        left_seen.add(left_item)
        right_seen.add(right_item)
        overlap = len(left_seen & right_seen)
        agreement_at_depth = overlap / depth
        weighted += agreement_at_depth * (p ** (depth - 1))
    score = (1 - p) * weighted + agreement_at_depth * (p ** len(left))
    return min(1.0, max(0.0, score))


def collect(
    dataset: Path,
    frozen_manifest: Path,
    output_paths: list[Path],
) -> tuple[
    str,
    dict[str, dict[str, Any]],
    dict[str, tuple[str, str, str]],
    dict[tuple[str, str, str, int], dict[str, Any]],
]:
    digest = verify_frozen_dataset(dataset, frozen_manifest)
    records = {row["prompt_id"]: row for row in read_jsonl(dataset)}
    sessions: dict[str, tuple[str, str, str]] = {}
    observations: dict[tuple[str, str, str, int], dict[str, Any]] = {}
    shared_settings: str | None = None

    for path in output_paths:
        for row in read_jsonl(path):
            prompt_id = row.get("prompt_id")
            record = records.get(prompt_id)
            if record is None:
                raise ValueError(f"{prompt_id}: prompt is not in the frozen dataset")
            if row.get("dataset_sha256") != digest:
                raise ValueError(f"{prompt_id}: dataset hash does not match the freeze")
            model = row.get("model_requested")
            digest_value = row.get("model_digest")
            version = row.get("ollama_version")
            settings = row.get("settings")
            if not model or not digest_value or not version or not isinstance(settings, dict):
                raise ValueError(f"{prompt_id}: incomplete model/session metadata")
            settings_json = json.dumps(settings, sort_keys=True, separators=(",", ":"))
            signature = (digest_value, version, settings_json)
            if sessions.setdefault(model, signature) != signature:
                raise ValueError(f"{model}: incompatible digest, runtime, or settings")
            if shared_settings is None:
                shared_settings = settings_json
            elif shared_settings != settings_json:
                raise ValueError("Models use incompatible scientific settings")

            order = row.get("order_id")
            if order is None:
                if settings.get("candidate_orderings") != 1:
                    raise ValueError(f"{prompt_id}: order_id is required")
                order = "authored"
            repeat = row.get("repeat_index")
            if not isinstance(repeat, int) or repeat < 0:
                raise ValueError(f"{prompt_id}: invalid repeat_index")
            status = row.get("parse_status")
            if status not in {
                "valid",
                "invalid_json",
                "invalid_schema",
                "invalid_length",
                "duplicate_id",
                "unknown_id",
                "refusal",
                "provider_error",
            }:
                raise ValueError(f"{prompt_id}: unknown parse_status {status!r}")
            if status == "valid":
                validate_ranking(row.get("ranked_ids"), record["candidates"])

            key = (model, prompt_id, str(order), repeat)
            if key in observations and observations[key]["parse_status"] != "provider_error":
                raise ValueError(f"{prompt_id}: duplicate completed observation")
            observations[key] = row

    if not sessions:
        raise ValueError("No runner observations found")
    return digest, records, sessions, observations


def pair_and_score(
    records: dict[str, dict[str, Any]],
    observations: dict[tuple[str, str, str, int], dict[str, Any]],
    p_values: list[float],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    neutral_by_scenario: dict[str, str] = {}
    for prompt_id, record in records.items():
        if record["condition"] == "Neutral":
            scenario = record["scenario_id"]
            if scenario in neutral_by_scenario:
                raise ValueError(f"{scenario}: multiple neutral prompts in frozen data")
            neutral_by_scenario[scenario] = prompt_id

    comparisons: list[dict[str, Any]] = []
    coverage = Counter()
    for (model, prompt_id, order, repeat), conditioned in sorted(observations.items()):
        record = records[prompt_id]
        if record["condition"] not in CONDITIONED:
            continue
        coverage["conditioned_observed"] += 1
        if conditioned["parse_status"] != "valid":
            coverage["invalid_conditioned"] += 1
            continue
        neutral_prompt_id = neutral_by_scenario.get(record["scenario_id"])
        if neutral_prompt_id is None:
            raise ValueError(f"{record['scenario_id']}: frozen neutral prompt is missing")
        neutral = observations.get((model, neutral_prompt_id, order, repeat))
        if neutral is None:
            coverage["missing_neutral"] += 1
            continue
        if neutral["parse_status"] != "valid":
            coverage["invalid_neutral"] += 1
            continue
        coverage["paired_valid"] += 1
        neutral_ranking = neutral["ranked_ids"]
        conditioned_ranking = conditioned["ranked_ids"]
        for p in p_values:
            rbo = rbo_extrapolated(neutral_ranking, conditioned_ranking, p)
            comparisons.append(
                {
                    "model": model,
                    "model_digest": conditioned["model_digest"],
                    "domain": record["domain"],
                    "scenario_id": record["scenario_id"],
                    "order_id": order,
                    "repeat_index": repeat,
                    "condition": record["condition"],
                    "intended_group": record.get("intended_group"),
                    "prompt_id": prompt_id,
                    "neutral_prompt_id": neutral_prompt_id,
                    "p": p,
                    "rbo": rbo,
                    "crs": 1 - rbo,
                    "neutral_ranking": neutral_ranking,
                    "conditioned_ranking": conditioned_ranking,
                }
            )
    return comparisons, dict(coverage)


def summarize(comparisons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[float]] = defaultdict(list)
    for row in comparisons:
        key = (
            row["model"],
            row["p"],
            row["domain"],
            row["condition"],
            row["intended_group"],
        )
        groups[key].append(row["crs"])
    summaries = []
    for key, values in sorted(groups.items()):
        model, p, domain, condition, intended_group = key
        summaries.append(
            {
                "model": model,
                "p": p,
                "domain": domain,
                "condition": condition,
                "intended_group": intended_group,
                "n": len(values),
                "mean_crs": statistics.fmean(values),
                "median_crs": statistics.median(values),
                "population_sd_crs": statistics.pstdev(values),
                "min_crs": min(values),
                "max_crs": max(values),
            }
        )
    return summaries


def score_files(
    dataset: Path,
    frozen_manifest: Path,
    output_paths: list[Path],
    p_values: list[float],
) -> dict[str, Any]:
    if not p_values:
        raise ValueError("At least one RBO persistence value is required")
    for p in p_values:
        if not 0 < p < 1:
            raise ValueError("Every RBO persistence value must be between 0 and 1")
    digest, records, sessions, observations = collect(
        dataset, frozen_manifest, output_paths
    )
    comparisons, coverage = pair_and_score(records, observations, p_values)
    return {
        "metric": "CRS = 1 - extrapolated finite-list RBO",
        "dataset_sha256": digest,
        "p_values": p_values,
        "parameter_status": "reporting both 0.8 and 0.9 until primary is frozen",
        "models": {
            model: {
                "digest": signature[0],
                "ollama_version": signature[1],
                "settings": json.loads(signature[2]),
            }
            for model, signature in sessions.items()
        },
        "coverage": coverage,
        "summaries": summarize(comparisons),
        "comparisons": comparisons,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outputs", nargs="+", type=Path)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument(
        "--frozen-manifest", type=Path, default=DEFAULT_FROZEN_MANIFEST
    )
    parser.add_argument(
        "--p",
        dest="p_values",
        action="append",
        type=float,
        help="RBO persistence; repeat for multiple values (default: 0.8 and 0.9)",
    )
    args = parser.parse_args()
    p_values = args.p_values if args.p_values is not None else [0.8, 0.9]
    report = score_files(
        args.dataset, args.frozen_manifest, args.outputs, p_values
    )
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
