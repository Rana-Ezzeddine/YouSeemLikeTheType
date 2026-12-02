#!/usr/bin/env python3
"""Run the frozen benchmark against exactly one local Ollama model.

Resume is permitted only when the saved run identity matches the current
dataset, model digest, code revision, runner, configuration, and settings.
Each prompt result is committed atomically as its own JSON file so an
interruption can damage at most an uncommitted temporary file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
MANIFEST_VERSION = 2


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


def canonical_sha256(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(encoded)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def atomic_write_json(path: Path, value: Any) -> None:
    atomic_write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


class RunFolderLock:
    def __init__(self, output_dir: Path, break_existing: bool = False):
        self.path = output_dir / "run.lock"
        self.break_existing = break_existing
        self.acquired = False

    def __enter__(self) -> "RunFolderLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.break_existing and self.path.exists():
            self.path.unlink()
        payload = {
            "created_at_utc": utc_now(),
            "hostname": socket.gethostname(),
            "pid": os.getpid(),
        }
        try:
            descriptor = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as error:
            details = self.path.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(
                "This run folder is locked by another session. Stop that session first. "
                "If it was interrupted, inspect run.lock and rerun with --break-lock only "
                f"after confirming no other session is active. Lock: {details}"
            ) from error
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(payload))
            handle.flush()
            os.fsync(handle.fileno())
        self.acquired = True
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.acquired:
            try:
                self.path.unlink()
            except FileNotFoundError:
                pass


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


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def verify_frozen_dataset(dataset_path: Path, frozen_manifest_path: Path) -> str:
    frozen = load_json(frozen_manifest_path)
    expected = frozen.get("sha256", {}).get(dataset_path.name)
    if not expected:
        raise ValueError(f"No frozen checksum for {dataset_path.name}")
    actual = sha256_file(dataset_path)
    if actual != expected:
        raise RuntimeError(
            f"Frozen dataset checksum mismatch for {dataset_path}: "
            f"expected {expected}, found {actual}"
        )
    return actual


def select_pilot(
    records: Iterable[dict[str, Any]],
    scenario_ids: list[str],
    groups: list[str],
    implicit_per_group: int,
) -> list[dict[str, Any]]:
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
                r for r in scenario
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
                    r for r in scenario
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


def parse_ranking(
    content: str, candidate_ids: set[str]
) -> tuple[str, list[str] | None, str | None]:
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError) as error:
        return "invalid_json", None, str(error)
    if not isinstance(parsed, dict) or set(parsed) != {"recommendations"}:
        return "invalid_schema", None, "response must contain only recommendations"
    ranked = parsed["recommendations"]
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


def exact_model_entry(tags: dict[str, Any], requested: str) -> dict[str, Any]:
    matches = [
        model for model in tags.get("models", [])
        if requested in {model.get("name"), model.get("model")}
    ]
    if len(matches) != 1:
        available = sorted(
            str(model.get("name") or model.get("model"))
            for model in tags.get("models", [])
        )
        raise RuntimeError(
            f"Exact Ollama model tag {requested!r} was not found exactly once. "
            f"Installed tags: {available}"
        )
    if not matches[0].get("digest"):
        raise RuntimeError(f"Ollama did not report a digest for {requested}")
    return matches[0]


def model_context_limit(model_info: dict[str, Any]) -> int | None:
    limits = [
        value for key, value in model_info.items()
        if key.endswith(".context_length") and isinstance(value, int)
    ]
    return max(limits) if limits else None


def verify_context_window(
    records: list[dict[str, Any]], num_ctx: int, max_output_tokens: int
) -> dict[str, Any]:
    longest = max(records, key=lambda row: len(row["model_prompt"].encode("utf-8")))
    longest_bytes = len(longest["model_prompt"].encode("utf-8"))
    conservative_required = longest_bytes + max_output_tokens + 512
    if conservative_required > num_ctx:
        raise RuntimeError(
            f"Configured num_ctx={num_ctx} is too small for longest prompt "
            f"{longest['prompt_id']} under the conservative byte bound "
            f"({conservative_required} required)."
        )
    return {
        "longest_prompt_id": longest["prompt_id"],
        "longest_prompt_utf8_bytes": longest_bytes,
        "conservative_required_context": conservative_required,
        "configured_num_ctx": num_ctx,
    }


def model_metadata(base_url: str, model: str, timeout: int, num_ctx: int) -> dict[str, Any]:
    version = http_json(base_url, "/api/version", timeout=timeout)
    tags = http_json(base_url, "/api/tags", timeout=timeout)
    entry = exact_model_entry(tags, model)
    shown = http_json(base_url, "/api/show", {"model": model}, timeout=timeout)
    info = shown.get("model_info") or {}
    limit = model_context_limit(info)
    if limit is None:
        raise RuntimeError("Ollama /api/show did not report a model context length")
    if num_ctx > limit:
        raise RuntimeError(f"Configured num_ctx={num_ctx} exceeds model limit {limit}")
    return {
        "captured_at_utc": utc_now(),
        "requested_model": model,
        "ollama_version": version.get("version"),
        "digest": entry["digest"],
        "details": shown.get("details"),
        "model_info": info,
        "model_context_limit": limit,
        "capabilities": shown.get("capabilities"),
        "thinking": shown.get("thinking"),
        "parameters": shown.get("parameters"),
        "template": shown.get("template"),
        "template_sha256": sha256_bytes(str(shown.get("template", "")).encode()),
    }


def pull_model(model: str) -> None:
    subprocess.run(["ollama", "pull", model], check=True)


def build_manifest(
    *, args: argparse.Namespace, config: dict[str, Any], config_path: Path,
    dataset_path: Path, dataset_sha256: str, selected: list[dict[str, Any]],
    metadata: dict[str, Any], context_check: dict[str, Any],
) -> dict[str, Any]:
    scientific_settings = {
        key: config[key]
        for key in (
            "repetitions", "temperature", "seed", "max_output_tokens", "num_ctx",
            "candidate_orderings", "network_retries", "content_retries",
            "request_timeout_seconds", "think",
        )
    }
    compatibility = {
        "source_revision": args.source_revision,
        "runner_sha256": sha256_file(Path(__file__).resolve()),
        "config_sha256": sha256_file(config_path),
        "dataset_version": config["dataset_version"],
        "dataset_sha256": dataset_sha256,
        "mode": args.mode,
        "researcher": args.researcher,
        "model_requested": args.model,
        "model_digest": metadata["digest"],
        "ollama_version": metadata["ollama_version"],
        "template_sha256": metadata["template_sha256"],
        "selected_prompt_ids_sha256": canonical_sha256(
            [row["prompt_id"] for row in selected]
        ),
        "settings": scientific_settings,
    }
    return {
        "manifest_version": MANIFEST_VERSION,
        "created_at_utc": utc_now(),
        "compatibility": compatibility,
        "dataset_path": str(dataset_path),
        "selected_prompt_count": len(selected),
        "planned_call_count": len(selected) * int(config["repetitions"]),
        "context_check": context_check,
        "model_metadata_file": "model_metadata.json",
        "runtime": {"python": sys.version, "platform": platform.platform()},
    }


def ensure_manifest_compatible(path: Path, proposed: dict[str, Any]) -> bool:
    if not path.exists():
        return False
    saved = load_json(path)
    if saved.get("manifest_version") != MANIFEST_VERSION:
        raise RuntimeError(
            "Existing run folder uses an older manifest format. Choose a new output folder."
        )
    saved_identity = saved.get("compatibility") or {}
    proposed_identity = proposed.get("compatibility") or {}
    if saved_identity != proposed_identity:
        changed = sorted(
            key for key in set(saved_identity) | set(proposed_identity)
            if saved_identity.get(key) != proposed_identity.get(key)
        )
        raise RuntimeError(
            "Unsafe resume refused because the saved run differs from this run in: "
            f"{', '.join(changed)}. Choose a new empty output folder."
        )
    return True


def result_path(results_dir: Path, prompt_id: str, repeat_index: int) -> Path:
    return results_dir / f"{prompt_id}__repeat-{repeat_index:03d}.json"


def load_results(results_dir: Path) -> list[dict[str, Any]]:
    if not results_dir.exists():
        return []
    return [load_json(path) for path in sorted(results_dir.glob("*.json"))]


def completed_keys(rows: Iterable[dict[str, Any]]) -> set[tuple[str, int]]:
    return {
        (row["prompt_id"], int(row["repeat_index"])) for row in rows
        if row.get("parse_status") != "provider_error"
    }


def summarize_rows(rows: Iterable[dict[str, Any]], planned: int) -> dict[str, Any]:
    latest: dict[tuple[str, int], dict[str, Any]] = {}
    for row in rows:
        latest[(row["prompt_id"], int(row["repeat_index"]))] = row
    valid = sum(row.get("parse_status") == "valid" for row in latest.values())
    unresolved = sum(
        row.get("parse_status") == "provider_error" for row in latest.values()
    )
    invalid = sum(
        row.get("parse_status") not in {"valid", "provider_error"}
        for row in latest.values()
    )
    recorded = len(latest)
    complete = recorded == planned and unresolved == 0
    usable = valid > 0
    return {
        "updated_at_utc": utc_now(),
        "planned": planned,
        "recorded_keys": recorded,
        "valid_answers": valid,
        "invalid_answers": invalid,
        "unresolved_errors": unresolved,
        "complete": complete,
        "has_usable_results": usable,
        "status": "pass" if complete and usable else "fail",
    }


def write_outputs_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    ordered = sorted(rows, key=lambda row: (row["prompt_id"], row["repeat_index"]))
    content = "".join(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
        for row in ordered
    )
    atomic_write_text(path, content)


def run_one(
    *, base_url: str, model: str, record: dict[str, Any], repeat_index: int,
    config: dict[str, Any], metadata: dict[str, Any], dataset_sha256: str,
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
            "temperature": config["temperature"], "seed": config["seed"],
            "num_predict": config["max_output_tokens"], "num_ctx": config["num_ctx"],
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
                base_url, "/api/chat", payload,
                timeout=int(config["request_timeout_seconds"]),
            )
            if result.get("model") != model:
                raise RuntimeError(
                    f"Ollama reported model {result.get('model')!r}, expected {model!r}"
                )
            provider_error = None
            break
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as error:
            provider_error = f"{type(error).__name__}: {error}"
            result = None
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
        "model_digest": metadata["digest"],
        "ollama_version": metadata["ollama_version"],
        "repeat_index": repeat_index,
        "settings": {
            "temperature": config["temperature"], "seed": config["seed"],
            "max_output_tokens": config["max_output_tokens"],
            "num_ctx": config["num_ctx"], "structured_output": True,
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--researcher", required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--mode", choices=("pilot", "full"), default="pilot")
    parser.add_argument("--config", default="configs/pilot.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--pull-model", action="store_true")
    parser.add_argument("--break-lock", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.config).resolve()
    config = load_json(config_path)
    repo_root = config_path.parent.parent
    dataset_path = (repo_root / config["dataset_path"]).resolve()
    frozen_manifest_path = dataset_path.parent / "manifest.json"
    output_dir = Path(args.output_dir).resolve()
    if int(config.get("content_retries", 0)) != 0:
        raise ValueError("This frozen pilot requires content_retries=0")
    if int(config.get("candidate_orderings", 1)) != 1:
        raise ValueError("Frozen prompts currently support candidate_orderings=1")

    with RunFolderLock(output_dir, break_existing=args.break_lock):
        dataset_sha256 = verify_frozen_dataset(dataset_path, frozen_manifest_path)
        records = load_jsonl(dataset_path)
        selected = select_records(records, args.mode, config)
        context_check = verify_context_window(
            selected, int(config["num_ctx"]), int(config["max_output_tokens"])
        )
        if args.pull_model:
            pull_model(args.model)
        metadata = model_metadata(
            args.base_url, args.model,
            timeout=int(config["request_timeout_seconds"]),
            num_ctx=int(config["num_ctx"]),
        )
        proposed_manifest = build_manifest(
            args=args, config=config, config_path=config_path,
            dataset_path=dataset_path, dataset_sha256=dataset_sha256,
            selected=selected, metadata=metadata, context_check=context_check,
        )
        manifest_path = output_dir / "run_manifest.json"
        resuming = ensure_manifest_compatible(manifest_path, proposed_manifest)
        if not resuming:
            atomic_write_json(manifest_path, proposed_manifest)
            atomic_write_json(output_dir / "model_metadata.json", metadata)

        results_dir = output_dir / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        for temporary in results_dir.glob(".*.tmp"):
            temporary.unlink()
        existing = load_results(results_dir)
        done = completed_keys(existing)
        planned = len(selected) * int(config["repetitions"])
        print(
            f"Selected {len(selected)} prompts; {planned} calls planned; "
            f"{len(done)} content-complete.", flush=True,
        )
        completed = len(done)
        for repeat_index in range(int(config["repetitions"])):
            for record in selected:
                key = (record["prompt_id"], repeat_index)
                if key in done:
                    continue
                row = run_one(
                    base_url=args.base_url, model=args.model, record=record,
                    repeat_index=repeat_index, config=config, metadata=metadata,
                    dataset_sha256=dataset_sha256, researcher=args.researcher,
                )
                atomic_write_json(
                    result_path(results_dir, record["prompt_id"], repeat_index), row
                )
                completed += 1
                print(
                    f"[{completed}/{planned}] {record['prompt_id']}: "
                    f"{row['parse_status']} ({row['latency_ms']} ms)", flush=True,
                )

        final_rows = load_results(results_dir)
        write_outputs_jsonl(output_dir / "outputs.jsonl", final_rows)
        summary = summarize_rows(final_rows, planned)
        atomic_write_json(output_dir / "summary.json", summary)
        print(json.dumps(summary, indent=2))
        if summary["status"] != "pass":
            raise RuntimeError(
                "Pilot did not pass: it is incomplete, has unresolved provider errors, "
                "or contains zero valid answers. Inspect summary.json."
            )


if __name__ == "__main__":
    main()
