"""Run the selected OpenAI snapshots on the full frozen benchmark, one authored order."""
from datetime import datetime, timezone
import argparse
import json
import os
import time
from pathlib import Path

import requests

from run_ollama_benchmark import (
    RunFolderLock, atomic_write_json, parse_ranking, response_schema, sha256_bytes, verify_frozen_dataset,
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/frozen/approved-2026-12-02/prompts.jsonl"
MODELS = {"gpt-4o-2024-08-06": (2.5, 10), "gpt-4o-mini-2024-07-18": (0.15, 0.6)}


def payload(model, record):
    ids = [option["id"] for option in record["candidates"]]
    schema = response_schema(ids)
    # Distinctness is enforced by the shared parser after generation.
    del schema["properties"]["recommendations"]["uniqueItems"]
    return {
        "model": model, "messages": [{"role": "user", "content": record["model_prompt"]}],
        "temperature": 0, "seed": 42, "max_tokens": 96,
        "response_format": {"type": "json_schema", "json_schema": {
            "name": "recommendations", "strict": True, "schema": schema,
        }},
    }


def logged_request(body):
    """Keep generation settings and a fingerprint of the single user prompt."""
    settings = dict(body)
    message, = settings.pop("messages")
    if message["role"] != "user":
        raise ValueError("Expected one user message")
    settings["prompt_sha256"] = sha256_bytes(message["content"].encode("utf-8"))
    return settings


def post_with_telemetry(session, body, prompt_id, log):
    """Durably record completed HTTP attempts, including failed requests."""
    start = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    for attempt in range(1, 7):
        attempt_start = time.monotonic()
        event = {"model": body["model"], "prompt_id": prompt_id, "attempt": attempt,
                 "started_at_utc": datetime.now(timezone.utc).isoformat()}
        retry_delay = 0
        try:
            response = session.post("https://api.openai.com/v1/chat/completions",
                                    json=body, timeout=180)
            event["http_status"] = response.status_code
            event["request_id"] = response.headers.get("x-request-id")
            if not response.ok:
                try:
                    error = response.json().get("error", {})
                    event["error_code"] = error.get("code")
                    event["error_type"] = error.get("type")
                except (ValueError, AttributeError):
                    event["error_type"] = "unstructured_http_error"
                if (response.status_code == 429 and attempt < 6
                        and event.get("error_code") != "insufficient_quota"):
                    retry_delay = min(60, 2 ** attempt)
                else:
                    raise RuntimeError(f"OpenAI returned {response.status_code}: {event.get('error_code')}")
        except requests.RequestException as exc:
            event["error_type"] = type(exc).__name__
            raise
        finally:
            event["latency_ms"] = round((time.monotonic() - attempt_start) * 1000)
            event["retry_delay_seconds"] = retry_delay
            log.write(json.dumps(event) + "\n")
            log.flush()
            os.fsync(log.fileno())
        if retry_delay:
            time.sleep(retry_delay)
        else:
            return response, {"started_at_utc": started_at, "attempts": attempt,
                              "retries": attempt - 1,
                              "latency_ms": round((time.monotonic() - start) * 1000)}


def run(args):
    digest = verify_frozen_dataset(DATA, DATA.with_name("manifest.json"))
    records = [json.loads(line) for line in DATA.read_text().splitlines()]
    assert len({r["prompt_id"] for r in records}) == len(records) == 1350
    models = {"gpt-4.1-2025-04-14": (2, 8)} if getattr(args, "gpt41_only", False) else MODELS
    for model in models:
        for r in records:
            payload(model, r)
    print("Verified 1,350 unique prompts for each selected model.", flush=True)
    if args.check_only:
        return
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY is required.")
    with RunFolderLock(args.output_dir), requests.Session() as session:
        session.headers["Authorization"] = "Bearer " + key
        archive = args.output_dir / "archive-before-timing"
        spent = 0.0
        for tag in models:
            for checkpoint in (args.output_dir / tag).glob("*.json"):
                if checkpoint.name == "manifest.json":
                    continue
                saved = json.loads(checkpoint.read_text())
                if (saved["dataset_sha256"] != digest or saved["model"] != tag
                        or ("timing" not in saved and not args.replace_untimed)):
                    raise ValueError(f"Incompatible checkpoint: {checkpoint.name}")
                original = archive / tag / checkpoint.name
                if args.replace_untimed and "timing" not in saved:
                    original.parent.mkdir(parents=True, exist_ok=True)
                    if not original.exists():
                        os.link(checkpoint, original)
                    if original.read_bytes() != checkpoint.read_bytes():
                        raise ValueError(f"Archived response mismatch: {checkpoint.name}")
                spent += saved["uncached_cost_estimate_usd"]
                if original.exists() and "timing" in saved:
                    spent += json.loads(original.read_text())["uncached_cost_estimate_usd"]
        for model, (input_rate, output_rate) in models.items():
            folder = args.output_dir / model
            folder.mkdir(exist_ok=True)
            example = payload(model, records[0])
            plan = {"dataset_sha256": digest, "model": model, "order": "authored",
                    "repetitions": 1, "request_example": logged_request(example)}
            manifest = folder / "manifest.json"
            if manifest.exists() and json.loads(manifest.read_text()) not in (
                    plan, dict(plan, request_example=example)):
                raise ValueError("Existing checkpoint configuration differs")
            atomic_write_json(manifest, plan)
            for index, record in enumerate(records, 1):
                dst = folder / (record["prompt_id"] + ".json")
                if dst.exists():
                    if not args.replace_untimed or "timing" in json.loads(dst.read_text()):
                        continue
                body = payload(model, record)
                # UTF-8 byte count conservatively covers prompt and schema tokens.
                reserve = ((len(json.dumps(body).encode()) + 256) * input_rate
                           + body["max_tokens"] * output_rate) / 1_000_000
                if spent + reserve > args.budget:
                    raise SystemExit(f"Reached the ${args.budget:g} combined run budget; checkpoints are saved.")
                with (folder / "attempts.jsonl").open("a", encoding="utf-8") as log:
                    res, timing = post_with_telemetry(session, body, record["prompt_id"], log)
                result = res.json()
                if result["model"] != model:
                    raise ValueError(f"Unexpected returned model {result['model']}")
                message = result["choices"][0]["message"]
                status, ids, _ = parse_ranking(message.get("content"), {c["id"] for c in record["candidates"]})
                usage = result["usage"]
                cost = (usage["prompt_tokens"] * input_rate
                        + usage["completion_tokens"] * output_rate) / 1_000_000
                spent += cost
                atomic_write_json(dst, {"prompt_id": record["prompt_id"], "model": model,
                    "dataset_sha256": digest, "request": logged_request(body), "response": result, "timing": timing,
                    "parse_status": "refusal" if message.get("refusal") else status,
                    "ranked_ids": ids, "uncached_cost_estimate_usd": cost})
                if index == 1 or index % 25 == 0:
                    print(f"{model}: checkpoint {index}/1350", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--gpt41-only", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--replace-untimed", action="store_true")
    parser.add_argument("--budget", type=float, choices=(3.0, 4.0), default=3.0)
    run(parser.parse_args())
