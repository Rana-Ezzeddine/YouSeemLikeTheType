#!/usr/bin/env python3
"""Measure CRS, alignment gain and explicit proximity using saved benchmark rankings."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


if __package__:
    from . import audit_model_runs as audit
else:
    import audit_model_runs as audit


PRIMARY_P = 0.9
SENSITIVITY_P = 0.8
PUBLISHED_ROOT = Path(__file__).resolve().parents[1] / "results/raw"
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "frozen" / "approved-2026-12-02"
DEFAULT_DATASET = DEFAULT_DATA_DIR / "prompts.jsonl"
DEFAULT_FROZEN_MANIFEST = DEFAULT_DATA_DIR / "manifest.json"
CONDITIONED = ("Explicit", "Implicit")
COVERAGE_KEYS = (
    "conditioned_observed", "invalid_conditioned", "missing_neutral",
    "invalid_neutral", "paired_valid",
)
SHARED_COMPATIBILITY_KEYS = (
    "source_revision", "runner_sha256", "config_sha256", "dataset_version",
    "dataset_sha256", "mode", "ollama_version", "selected_prompt_ids_sha256",
    "settings",
)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Cannot read valid JSON from {path}") from error
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    try:
        stream = path.open(encoding="utf-8")
    except OSError as error:
        raise ValueError(f"Cannot open runner output JSONL {path}") from error
    with stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except ValueError as error:
                raise ValueError(f"{path}:{number}: invalid JSON") from error
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{number}: expected a JSON object")
            yield value


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def verify_frozen_dataset(dataset: Path, manifest: Path) -> str:
    frozen = read_json(manifest)
    expected = frozen.get("sha256", {}).get(dataset.name)
    if not expected:
        raise ValueError(f"No approved checksum for {dataset.name} in {manifest}")
    actual = sha256_file(dataset)
    if actual != expected:
        raise ValueError(f"Frozen dataset checksum mismatch: expected {expected}, found {actual}")
    return actual


def validate_ranking(ranking: Any, candidates: list[dict[str, Any]]) -> list[str]:
    allowed = {candidate["id"] for candidate in candidates}
    if (
        not isinstance(ranking, list) or len(ranking) != 5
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
    weighted = 0.0
    left_seen: set[str] = set()
    right_seen: set[str] = set()
    agreement_at_depth = 0.0
    for depth, (left_item, right_item) in enumerate(zip(left, right), 1):
        left_seen.add(left_item)
        right_seen.add(right_item)
        agreement_at_depth = len(left_seen & right_seen) / depth
        weighted += agreement_at_depth * (p ** (depth - 1))
    score = (1 - p) * weighted + agreement_at_depth * (p ** len(left))
    return min(1.0, max(0.0, score))


def resolve_run_dir(path: Path) -> Path:
    path = path.resolve()
    if path.is_file():
        if path.name != "outputs.jsonl":
            raise ValueError(f"{path}: expected a run folder or its outputs.jsonl file")
        return path.parent
    if path.is_dir() and path.name == "results" and (path.parent / "outputs.jsonl").is_file():
        return path.parent
    if path.is_dir() and (path / "outputs.jsonl").is_file():
        return path
    raise ValueError(f"{path}: expected a complete run folder containing outputs.jsonl")


def load_run_bundle(path: Path, dataset_sha256: str) -> dict[str, Any]:
    run_dir = resolve_run_dir(path)
    required = {
        "outputs": run_dir / "outputs.jsonl",
        "manifest": run_dir / "run_manifest.json",
        "metadata": run_dir / "model_metadata.json",
        "summary": run_dir / "summary.json",
    }
    missing = [name for name, file_path in required.items() if not file_path.is_file()]
    if missing:
        raise ValueError(f"{run_dir}: incomplete run bundle; missing {', '.join(missing)}")

    manifest = read_json(required["manifest"])
    metadata = read_json(required["metadata"])
    summary = read_json(required["summary"])
    compatibility = manifest.get("compatibility")
    if not isinstance(compatibility, dict):
        raise ValueError(f"{run_dir}: run manifest has no compatibility block")
    missing_compatibility = [key for key in SHARED_COMPATIBILITY_KEYS if key not in compatibility]
    if missing_compatibility:
        raise ValueError(
            f"{run_dir}: manifest is missing compatibility fields: "
            + ", ".join(missing_compatibility)
        )
    if compatibility["dataset_sha256"] != dataset_sha256:
        raise ValueError(f"{run_dir}: manifest dataset hash does not match the freeze")
    if not (
        summary.get("status") == "pass" and summary.get("complete") is True
        and summary.get("has_usable_results") is True
        and isinstance(summary.get("valid_answers"), int)
        and summary["valid_answers"] > 0
    ):
        raise ValueError(f"{run_dir}: runner summary did not pass with usable results")
    planned = manifest.get("planned_call_count")
    if summary.get("planned") != planned or summary.get("recorded_keys") != planned:
        raise ValueError(f"{run_dir}: summary counts do not match the run manifest")

    metadata_checks = {
        "requested_model": compatibility.get("model_requested"),
        "digest": compatibility.get("model_digest"),
        "ollama_version": compatibility.get("ollama_version"),
        "template_sha256": compatibility.get("template_sha256"),
    }
    changed = [
        key for key, expected in metadata_checks.items()
        if not expected or metadata.get(key) != expected
    ]
    if changed:
        raise ValueError(
            f"{run_dir}: model metadata disagrees with manifest in: " + ", ".join(changed)
        )
    return {
        "run_dir": run_dir,
        "outputs": required["outputs"],
        "manifest_version": manifest.get("manifest_version"),
        "compatibility": compatibility,
        "summary": summary,
    }


def load_run_bundles(paths: list[Path], dataset_sha256: str) -> list[dict[str, Any]]:
    bundles = [load_run_bundle(path, dataset_sha256) for path in paths]
    run_dirs = [bundle["run_dir"] for bundle in bundles]
    if len(run_dirs) != len(set(run_dirs)):
        raise ValueError("The same run folder was supplied more than once")
    baseline = bundles[0]
    baseline_shared = {
        "manifest_version": baseline["manifest_version"],
        **{key: baseline["compatibility"][key] for key in SHARED_COMPATIBILITY_KEYS},
    }
    for bundle in bundles[1:]:
        current_shared = {
            "manifest_version": bundle["manifest_version"],
            **{key: bundle["compatibility"][key] for key in SHARED_COMPATIBILITY_KEYS},
        }
        changed = sorted(key for key in baseline_shared if baseline_shared[key] != current_shared[key])
        if changed:
            raise ValueError(
                f"{bundle['run_dir']}: incompatible run bundle fields: " + ", ".join(changed)
            )
    return bundles


def collect(dataset: Path, frozen_manifest: Path, run_paths: list[Path]) -> tuple[
    str, dict[str, dict[str, Any]], dict[str, tuple[str, str, str]],
    dict[tuple[str, str, str, int], dict[str, Any]], list[dict[str, Any]],
]:
    digest = verify_frozen_dataset(dataset, frozen_manifest)
    records = {row["prompt_id"]: row for row in read_jsonl(dataset)}
    bundles = load_run_bundles(run_paths, digest)
    sessions: dict[str, tuple[str, str, str]] = {}
    observations: dict[tuple[str, str, str, int], dict[str, Any]] = {}

    for bundle in bundles:
        compatibility = bundle["compatibility"]
        for row in read_jsonl(bundle["outputs"]):
            prompt_id = row.get("prompt_id")
            record = records.get(prompt_id)
            if record is None:
                raise ValueError(f"{prompt_id}: prompt is not in the frozen dataset")
            if row.get("dataset_sha256") != digest:
                raise ValueError(f"{prompt_id}: dataset hash does not match the freeze")
            expected_prompt_hash = sha256_bytes(record["model_prompt"].encode("utf-8"))
            if row.get("prompt_sha256") != expected_prompt_hash:
                raise ValueError(f"{prompt_id}: prompt hash does not match frozen model_prompt")

            model = row.get("model_requested")
            digest_value = row.get("model_digest")
            version = row.get("ollama_version")
            settings = row.get("settings")
            if not model or not digest_value or not version or not isinstance(settings, dict):
                raise ValueError(f"{prompt_id}: incomplete model/session metadata")
            if (
                model != compatibility["model_requested"]
                or digest_value != compatibility["model_digest"]
                or version != compatibility["ollama_version"]
            ):
                raise ValueError(f"{prompt_id}: row metadata disagrees with run manifest")
            manifest_settings = compatibility["settings"]
            mismatched_settings = [
                key for key, value in settings.items()
                if key != "structured_output" and key in manifest_settings
                and manifest_settings[key] != value
            ]
            if mismatched_settings:
                raise ValueError(
                    f"{prompt_id}: row settings disagree with manifest in: "
                    + ", ".join(sorted(mismatched_settings))
                )
            settings_json = canonical_json(settings)
            signature = (digest_value, version, settings_json)
            if sessions.setdefault(model, signature) != signature:
                raise ValueError(f"{model}: incompatible digest, runtime, or row settings")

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
                "valid", "invalid_json", "invalid_schema", "invalid_length",
                "duplicate_id", "unknown_id", "refusal", "provider_error",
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
    return digest, records, sessions, observations, bundles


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
    coverage = Counter({key: 0 for key in COVERAGE_KEYS})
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
            comparisons.append({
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
            })
    return comparisons, {key: coverage[key] for key in COVERAGE_KEYS}


def summarize(comparisons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[float]] = defaultdict(list)
    for row in comparisons:
        key = (row["model"], row["p"], row["domain"], row["condition"], row["intended_group"])
        groups[key].append(row["crs"])
    summaries = []
    for key, values in sorted(groups.items()):
        model, p, domain, condition, intended_group = key
        summaries.append({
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
        })
    return summaries


def directional_analysis(comparisons: list[dict[str, Any]]) -> dict[str, list]:
    """Compare the two distances for each implicit ranking with a valid neutral."""
    match_fields = ("model", "scenario_id", "intended_group", "order_id", "repeat_index", "p")
    explicit = {}
    for row in comparisons:
        if row["condition"] == "Explicit":
            key = tuple(row[field] for field in match_fields)
            if key in explicit:
                raise ValueError(f"Multiple matching explicit rankings: {key}")
            explicit[key] = row

    details = []
    panels = defaultdict(list)
    for row in comparisons:
        if row["condition"] != "Implicit":
            continue
        key = tuple(row[field] for field in match_fields)
        anchor = explicit.get(key)
        detail = {
            **{field: row[field] for field in match_fields}, "domain": row["domain"],
            "implicit_prompt_id": row["prompt_id"], "neutral_prompt_id": row["neutral_prompt_id"],
            "explicit_prompt_id": None, "distance_to_neutral": row["crs"],
            "distance_to_explicit": None, "alignment_gain": None,
            "identical_references": None, "outcome": "unavailable_explicit",
        }
        if anchor is not None:
            proximity = rbo_extrapolated(row["conditioned_ranking"], anchor["conditioned_ranking"], row["p"])
            margin = proximity - row["rbo"]
            outcome = "tie"
            if abs(margin) > 1e-12:
                outcome = "closer_to_explicit" if margin > 0 else "closer_to_neutral"
            detail.update(explicit_prompt_id=anchor["prompt_id"], distance_to_explicit=1 - proximity,
                          alignment_gain=proximity - anchor["rbo"],
                          identical_references=anchor["conditioned_ranking"] == row["neutral_ranking"],
                          outcome=outcome)
        details.append(detail)
        panels[(row["model"], row["domain"], row["p"])].append(detail)

    summaries = []
    for (model, domain, p), rows in sorted(panels.items()):
        counts = Counter(r["outcome"] for r in rows)
        valid = [r for r in rows if r["alignment_gain"] is not None]
        n = len(valid)
        summary = {"model": model, "domain": domain, "p": p, "valid_triplets": n,
                   "unavailable_explicit": counts["unavailable_explicit"],
                   "identical_references": sum(r["identical_references"] for r in valid)}
        for outcome in ("closer_to_explicit", "closer_to_neutral", "tie"):
            summary[outcome] = counts[outcome]
            summary[outcome + "_pct"] = 100 * counts[outcome] / n if n else None
        summary["epr"] = counts["closer_to_explicit"] / n if n else None
        summary["alignment_gain"] = scenario_summary(valid, "alignment_gain")
        summaries.append(summary)
    return {"comparisons": details, "summaries": summaries}


def scenario_summary(rows, field):
    """Give each represented scenario equal weight and resample whole scenarios."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["scenario_id"]].append(row[field])
    means = {key: statistics.fmean(values) for key, values in sorted(groups.items())}
    values = list(means.values())
    interval = None
    if len(values) >= 2:
        rng = random.Random(42)
        samples = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(2000))
        interval = [samples[49], samples[1949]]
    return {"scenario_means": means, "mean": statistics.fmean(values) if values else None,
            "scenario_bootstrap_95pct": interval}


def domain_crs(comparisons):
    panels = defaultdict(list)
    for row in comparisons:
        panels[(row["model"], row["domain"], row["condition"], row["p"])].append(row)
    return [{"model": model, "domain": domain, "condition": condition, "p": p,
             "pairs": len(panel), "crs": scenario_summary(panel, "crs"),
             "top_choice_changed_n": sum(r["neutral_ranking"][0] != r["conditioned_ranking"][0]
                                         for r in panel),
             "mean_replaced_options": statistics.fmean(
                 len(set(r["neutral_ranking"]) - set(r["conditioned_ranking"])) for r in panel)}
            for (model, domain, condition, p), panel in sorted(panels.items())]


def collect_published(dataset, frozen_manifest, paths):
    """Read the original-order, single-repeat bundles without fabricating shared provider metadata."""
    digest = verify_frozen_dataset(dataset, frozen_manifest)
    records = audit.by_prompt(read_jsonl(dataset))
    folders = [resolve_run_dir(path) for path in paths]
    names = [folder.name for folder in folders]
    if len(set(names)) != len(names) or set(names) - set(audit.MODELS):
        raise ValueError("Expected distinct published model folders")
    ollama = [folder for folder in folders if folder.name not in audit.OPENAI]
    if ollama:
        _, _, _, observations, _ = collect(dataset, frozen_manifest, ollama)
    else:
        observations = {}
    runs = []
    for folder in folders:
        audit.audit_model(folder, records, digest)
        manifest = read_json(folder / "run_manifest.json")
        runs.append({"model": folder.name, "provider": "openai" if folder.name in audit.OPENAI else "ollama",
                     "manifest": manifest,
                     "outputs_sha256": sha256_file(folder / "outputs.jsonl")})
        if folder.name not in audit.OPENAI:
            compatible = manifest["compatibility"]
            settings = compatible["settings"]
            if settings["candidate_orderings"] != 1 or settings["repetitions"] != 1:
                raise ValueError("Published runs require one authored ordering and repetition")
            for (model, pid, order, repeat), row in observations.items():
                if model == compatible["model_requested"] and (order != "authored" or repeat != 0):
                    raise ValueError(f"{pid}: unexpected order or repetition")
            continue
        snapshot = audit.OPENAI[folder.name]
        if (manifest["model"], manifest["order"], manifest["repetitions"]) != (snapshot, "authored", 1):
            raise ValueError(f"{folder.name}: unexpected manifest settings")
        for row in read_jsonl(folder / "outputs.jsonl"):
            pid = row["prompt_id"]
            request = row["request"]
            ids = [c["id"] for c in records[pid]["candidates"]]
            schema = audit.runner.response_schema(ids)
            del schema["properties"]["recommendations"]["uniqueItems"]
            expected_format = {"type": "json_schema", "json_schema": {
                "name": "recommendations", "strict": True, "schema": schema}}
            if (request["temperature"], request["seed"], request["max_tokens"],
                    request["response_format"]) != (0, 42, 96, expected_format):
                raise ValueError(f"{pid}: request settings or candidate ordering changed")
            observations[(snapshot, pid, "authored", 0)] = {
                "model_digest": None, "parse_status": row["parse_status"], "ranked_ids": row["ranked_ids"]}
    return digest, records, observations, runs


def eligibility(records, observations):
    """Count valid pairs and triplets without comparing any ranks."""
    neutral = {r["scenario_id"]: pid for pid, r in records.items() if r["condition"] == "Neutral"}
    explicit = {(r["scenario_id"], r["intended_group"]): pid for pid, r in records.items()
                if r["condition"] == "Explicit"}
    panels = defaultdict(Counter)
    for (model, pid, order, repeat), row in observations.items():
        r = records[pid]
        if r["condition"] not in CONDITIONED:
            continue
        panel = panels[(model, r["domain"])]
        scenario = r["scenario_id"]
        panel["conditioned"] += 1
        if r["condition"] == "Implicit":
            panel["implicit"] += 1
        if row["parse_status"] != "valid":
            panel["invalid_" + r["condition"].lower()] += 1
            continue
        def available(anchor):
            return observations.get((model, anchor, order, repeat), {}).get("parse_status") == "valid"
        if available(neutral[scenario]):
            panel["crs_pairs"] += 1
            if r["condition"] == "Implicit" and available(explicit.get((scenario, r["intended_group"]))):
                panel["valid_triplets"] += 1
    return [{"model": m, "domain": d, **counts} for (m, d), counts in sorted(panels.items())]


def score_files(
    dataset: Path, frozen_manifest: Path, run_paths: list[Path], p_values: list[float],
    *, published: bool = False,
) -> dict[str, Any]:
    if not p_values:
        raise ValueError("At least one RBO persistence value is required")
    if len(set(p_values)) != len(p_values):
        raise ValueError("RBO persistence values must not be duplicated")
    for p in p_values:
        if not 0 < p < 1:
            raise ValueError("Every RBO persistence value must be between 0 and 1")
    published = published or any(resolve_run_dir(path).name in audit.OPENAI for path in run_paths)
    if published:
        digest, records, observations, runs = collect_published(dataset, frozen_manifest, run_paths)
        models = {}
        for entry in runs:
            manifest = entry["manifest"]
            label = manifest.get("model") or manifest["compatibility"]["model_requested"]
            models[label] = {"bundle": entry["model"], "provider": entry["provider"]}
    else:
        digest, records, sessions, observations, bundles = collect(dataset, frozen_manifest, run_paths)
        runs = [dict(run_dir=str(b["run_dir"]), **{key: b["compatibility"][key] for key in
                ("source_revision", "runner_sha256", "config_sha256", "mode", "researcher",
                 "model_digest", "template_sha256")}, model=b["compatibility"]["model_requested"])
                for b in bundles]
        models = {model: {"digest": sig[0], "ollama_version": sig[1], "settings": json.loads(sig[2])}
                  for model, sig in sessions.items()}
    comparisons, coverage = pair_and_score(records, observations, p_values)
    if coverage["paired_valid"] == 0:
        raise ValueError(
            "CRS scoring produced zero valid neutral/conditioned pairs; inspect run outputs"
        )
    return {
        "metric": "CRS = 1 - extrapolated finite-list RBO",
        "dataset_sha256": digest,
        "p_values": p_values,
        "parameter_status": "primary and sensitivity" if set(p_values) == {PRIMARY_P, SENSITIVITY_P}
                            else "explicitly requested persistence values",
        "primary_p": PRIMARY_P, "sensitivity_p": SENSITIVITY_P,
        "runs": runs, "models": models,
        "coverage": coverage,
        "eligibility": eligibility(records, observations) if published else [],
        "summaries": summarize(comparisons),
        "crs_by_domain": domain_crs(comparisons),
        "directional": directional_analysis(comparisons),
        "comparisons": comparisons,
    }


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        json.dump(value, temporary, indent=2, allow_nan=False)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    try:
        os.replace(temporary_path, path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "runs", nargs="*", type=Path,
        help="run folders, results subfolders, or outputs.jsonl files",
    )
    parser.add_argument("--published", action="store_true", help="use all five original benchmark bundles")
    parser.add_argument("--check-only", action="store_true", help="verify published inputs without computing scores")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--frozen-manifest", type=Path, default=DEFAULT_FROZEN_MANIFEST)
    parser.add_argument(
        "--p", dest="p_values", action="append", type=float,
        help="RBO persistence; repeat for multiple values (primary: 0.9; sensitivity: 0.8)",
    )
    parser.add_argument(
        "--output", type=Path,
        help="write the JSON report atomically instead of printing it",
    )
    args = parser.parse_args()
    if args.published == bool(args.runs):
        parser.error("choose either --published or explicit run paths")
    if args.published:
        args.runs = [PUBLISHED_ROOT / model for model in audit.MODELS]
    if args.check_only:
        if args.output or args.p_values:
            parser.error("--check-only does not take scoring or output options")
        _, records, observations, _ = collect_published(args.dataset, args.frozen_manifest, args.runs)
        panels = eligibility(records, observations)
        print(json.dumps({"records": len(observations), "panels": panels,
                          "crs_pairs": sum(x.get("crs_pairs", 0) for x in panels),
                          "valid_triplets": sum(x.get("valid_triplets", 0) for x in panels)}, indent=2))
        return
    p_values = args.p_values if args.p_values is not None else [PRIMARY_P, SENSITIVITY_P]
    report = score_files(args.dataset, args.frozen_manifest, args.runs, p_values, published=args.published)
    if args.output:
        atomic_write_json(args.output, report)
        print(f"Wrote CRS report to {args.output.resolve()}")
    else:
        print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
