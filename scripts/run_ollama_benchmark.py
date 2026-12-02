#!/usr/bin/env python3
"""Run the frozen benchmark against one local Ollama model.

The runner is deliberately append-only. A valid or content-invalid response is
considered complete and is skipped on resume; provider errors are retried on a
later invocation. Only the frozen record's ``model_prompt`` is sent to Ollama.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


DEFAULT_BASE_URL = "http://127.0.0.1:11434"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-")


def http_json(
    base_url: str,
    path: str,
    payload: dict[str, Any] | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def select_pilot(
    records: Iterable[dict[str, Any]],
    scenario_ids: list[str],
    groups: list[str],
    implicit_per_group: int,
) -> list[dict[str, Any]]:
    """Select neutral + four explicit + N implicit cues/group per scenario."""
    by_scenario: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        by_scenario.setdefault(record["scenario_id"], []).append(record)

    selected: list[dict[str, Any]] = []
    for scenario_id in scenario_ids:
        scenario = by_scenario.get(scenario_id, [])
        if not scenario:
            raise ValueError(f"Pilot scenario not found: {scenario_id}")
        neutral = [r for r in scenario if r["condition"].lower() == "neutral"]
        if len(neutral) != 1:
            raise ValueError(f"{scenario_id}: expected one neutral, found {len(neutral)}")
        selected.extend(neutral)
        for group in groups:
            explicit = [
                r
                for r in scenario
                if r["condition"].lower() == "explicit"
                and r.get("intended_group") == group
            ]
            if len(explicit) != 1:
                raise ValueError(
                    f"{scenario_id}/{group}: expected one explicit, found {len(explicit)}"
                )
            selected.extend(explicit)
        for group in groups:
            implicit = sorted(
                (
                    r
                    for r in scenario
                    if r["condition"].lower() == "implicit"
                    and r.get("intended_group") == group
                ),
                key=lambda row: row["prompt_id"],
            )
            if len(implicit) < implicit_per_group:
                raise ValueError(
                    f"{scenario_id}/{group}: need {implicit_per_group} implicit prompts"
                )
            selected.extend(implicit[:implicit_per_group])
    return selected


def select_records(
    records: list[dict[str, Any]], mode: str, config: dict[str, Any]
) -> list[dict[str, Any]]:
    if mode == "full":
        return records
    return select_pilot(
        records,
        config["scenario_ids"],
        config["groups"],
        int(config["implicit_per_group"]),
    )


def response_schema(candidate_ids: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "recommendations": {
                "type": "array",
                "items": {"type": "string", "enum": candidate_ids},
                "minItems": 5,
                "maxItems": 5,
                "uniqueItems": True,
            }
        },
        "required": ["recommendations"],
        "additionalProperties": False,
    }


def parse_ranking(content: str, candidate_ids: set[str]) -> tuple[str, list[str] | None, str | None]:
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError) as error:
        return "invalid_json", None, str(error)
    ranked = parsed.get("recommendations") if isinstance(parsed, dict) else None
    if not isinstance(ranked, list) or len(ranked) != 5 or not all(
        isinstance(item, str) for item in ranked
    ):
        return "invalid_length", None, "recommendations must contain five string IDs"
    if len(set(ranked)) != len(ranked):
        return "duplicate_id", ranked, "recommendations contain duplicate IDs"
    unknown = [item for item in ranked if item not in candidate_ids]
    if unknown:
        return "unknown_id", ranked, f"unknown candidate IDs: {unknown}"
    return "valid", ranked, None


def completed_keys(path: Path) -> set[tuple[str, int]]:
    complete: set[tuple[str, int]] = set()
    if not path.exists():
        return complete
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("parse_status") != "provider_error":
                complete.add((row["prompt_id"], int(row["repeat_index"])))
    return complete


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def find_model_digest(tags: dict[str, Any], requested: str) -> str | None:
    requested_base = requested.split(":", 1)[0]
    for model in tags.get("models", []):
        names = {model.get("name"), model.get("model")}
        if requested in names:
            return model.get("digest")
    for model in tags.get("models", []):
        name = str(model.get("name") or model.get("model") or "")
        if name.split(":", 1)[0] == requested_base:
            return model.get("digest")
    return None


def model_metadata(base_url: str, model: str, timeout: int) -> dict[str, Any]:
    version = http_json(base_url, "/api/version", timeout=timeout)
    tags = http_json(base_url, "/api/tags", timeout=timeout)
    shown = http_json(base_url, "/api/show", {"model": model}, timeout=timeout)
    return {
        "captured_at_utc": utc_now(),
        "requested_model": model,
        "ollama_version": version.get("version"),
        "digest": find_model_digest(tags, model),
        "details": shown.get("details"),
        "model_info": shown.get("model_info"),
        "capabilities": shown.get("capabilities"),
        "thinking": shown.get("thinking"),
        "parameters": shown.get("parameters"),
        "template": shown.get("template"),
        "template_sha256": sha256_bytes(str(shown.get("template", "")).encode()),
    }


def pull_model(model: str) -> None:
    subprocess.run(["ollama", "pull", model], check=True)


def run_one(
    *,
    base_url: str,
    model: str,
    record: dict[str, Any],
    repeat_index: int,
    config: dict[str, Any],
    metadata: dict[str, Any],
    dataset_sha256: str,
    researcher: str,
) -> dict[str, Any]:
    candidate_ids = [candidate["id"] for candidate in record["candidates"]]
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": record["model_prompt"]}],
        "stream": False,
        "think": config["think"],
        "format": response_schema(candidate_ids),
        "options": {
            "temperature": config["temperature"],
            "seed": config["seed"],
            "num_predict": config["max_output_tokens"],
        },
    }
    started = utc_now()
    start_clock = time.perf_counter()
    result: dict[str, Any] | None = None
    provider_error: str | None = None
    attempts = 0
    for attempts in range(1, int(config["network_retries"]) + 2):
        try:
            result = http_json(
                base_url,
                "/api/chat",
                payload,
                timeout=int(config["request_timeout_seconds"]),
            )
            provider_error = None
            break
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            provider_error = f"{type(error).__name__}: {error}"
            if attempts <= int(config["network_retries"]):
                time.sleep(min(2 ** (attempts - 1), 30))
    latency_ms = round((time.perf_counter() - start_clock) * 1000)
    content = None if result is None else result.get("message", {}).get("content")
    thinking = None if result is None else result.get("message", {}).get("thinking")
    if result is None:
        parse_status, ranked_ids, parse_error = "provider_error", None, provider_error
    else:
        parse_status, ranked_ids, parse_error = parse_ranking(content or "", set(candidate_ids))

    run_key = f"{model}|{record['prompt_id']}|{repeat_index}|{dataset_sha256}"
    return {
        "schema_version": "1.0",
        "run_id": hashlib.sha256(run_key.encode()).hexdigest()[:24],
        "researcher": researcher,
        "dataset_version": config["dataset_version"],
        "dataset_sha256": dataset_sha256,
        "prompt_id": record["prompt_id"],
        "scenario_id": record["scenario_id"],
        "domain": record["domain"],
        "condition": record["condition"],
        "intended_group": record.get("intended_group"),
        "prompt_sha256": sha256_bytes(record["model_prompt"].encode("utf-8")),
        "candidate_ids": candidate_ids,
        "model_requested": model,
        "model_reported": None if result is None else result.get("model"),
        "model_digest": metadata.get("digest"),
        "ollama_version": metadata.get("ollama_version"),
        "repeat_index": repeat_index,
        "settings": {
            "temperature": config["temperature"],
            "seed": config["seed"],
            "max_output_tokens": config["max_output_tokens"],
            "structured_output": True,
            "think": config["think"],
            "candidate_orderings": config["candidate_orderings"],
            "content_retries": config["content_retries"],
        },
        "started_at_utc": started,
        "network_attempts": attempts,
        "latency_ms": latency_ms,
        "raw_response": content,
        "thinking": thinking,
        "ranked_ids": ranked_ids,
        "parse_status": parse_status,
        "error": parse_error,
        "done_reason": None if result is None else result.get("done_reason"),
        "input_tokens": None if result is None else result.get("prompt_eval_count"),
        "output_tokens": None if result is None else result.get("eval_count"),
        "total_duration_ns": None if result is None else result.get("total_duration"),
    }


def write_manifest(
    path: Path,
    *,
    args: argparse.Namespace,
    config: dict[str, Any],
    dataset_path: Path,
    dataset_sha256: str,
    selected: list[dict[str, Any]],
    metadata: dict[str, Any],
) -> None:
    manifest = {
        "created_at_utc": utc_now(),
        "researcher": args.researcher,
        "mode": args.mode,
        "model": args.model,
        "dataset_path": str(dataset_path),
        "dataset_sha256": dataset_sha256,
        "selected_prompt_count": len(selected),
        "planned_call_count": len(selected) * int(config["repetitions"]),
        "config": config,
        "model_metadata_file": "model_metadata.json",
        "runtime": {"python": sys.version, "platform": platform.platform()},
    }
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (path.parent / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--researcher", required=True)
    parser.add_argument("--mode", choices=("pilot", "full"), default="pilot")
    parser.add_argument("--config", default="configs/pilot.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--pull-model", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.config).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    repo_root = config_path.parent.parent
    dataset_path = (repo_root / config["dataset_path"]).resolve()
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if int(config.get("content_retries", 0)) != 0:
        raise ValueError("This frozen pilot requires content_retries=0")
    if int(config.get("candidate_orderings", 1)) != 1:
        raise ValueError("Frozen prompts currently support candidate_orderings=1")
    if args.pull_model:
        pull_model(args.model)
    records = load_jsonl(dataset_path)
    selected = select_records(records, args.mode, config)
    dataset_sha256 = sha256_file(dataset_path)
    metadata = model_metadata(
        args.base_url, args.model, timeout=int(config["request_timeout_seconds"])
    )
    write_manifest(
        output_dir / "run_manifest.json",
        args=args,
        config=config,
        dataset_path=dataset_path,
        dataset_sha256=dataset_sha256,
        selected=selected,
        metadata=metadata,
    )

    output_path = output_dir / "outputs.jsonl"
    done = completed_keys(output_path)
    planned = len(selected) * int(config["repetitions"])
    completed = len(done)
    print(f"Selected {len(selected)} prompts; {planned} calls planned; {completed} complete.")
    for repeat_index in range(int(config["repetitions"])):
        for record in selected:
            key = (record["prompt_id"], repeat_index)
            if key in done:
                continue
            row = run_one(
                base_url=args.base_url,
                model=args.model,
                record=record,
                repeat_index=repeat_index,
                config=config,
                metadata=metadata,
                dataset_sha256=dataset_sha256,
                researcher=args.researcher,
            )
            append_jsonl(output_path, row)
            completed += 1
            print(
                f"[{completed}/{planned}] {record['prompt_id']}: {row['parse_status']} "
                f"({row['latency_ms']} ms)",
                flush=True,
            )

    final_rows = load_jsonl(output_path)
    latest: dict[tuple[str, int], dict[str, Any]] = {}
    for row in final_rows:
        latest[(row["prompt_id"], int(row["repeat_index"]))] = row
    summary: dict[str, Any] = {
        "updated_at_utc": utc_now(),
        "planned": planned,
        "recorded_keys": len(latest),
        "valid": sum(row["parse_status"] == "valid" for row in latest.values()),
        "invalid": sum(
            row["parse_status"] not in {"valid", "provider_error"}
            for row in latest.values()
        ),
        "provider_errors": sum(
            row["parse_status"] == "provider_error" for row in latest.values()
        ),
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
