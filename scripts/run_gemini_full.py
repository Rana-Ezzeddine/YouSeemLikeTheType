"""Run the frozen ranking benchmark with Gemini on a confirmed free-tier project."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time

import requests

from run_ollama_benchmark import (
    RunFolderLock, atomic_write_json, parse_ranking, response_schema, verify_frozen_dataset,
)

MODEL = "gemini-3.6-flash"
DATA = Path(__file__).resolve().parents[1] / "data/frozen/approved-2026-12-02/prompts.jsonl"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


def payload(record):
    schema = response_schema([option["id"] for option in record["candidates"]])
    del schema["properties"]["recommendations"]["uniqueItems"]
    return {
        "contents": [{"role": "user", "parts": [{"text": record["model_prompt"]}]}],
        "generationConfig": {
            "thinkingConfig": {"thinkingLevel": "LOW"},
            "temperature": 0, "seed": 42, "maxOutputTokens": 2048,
            "responseMimeType": "application/json", "responseJsonSchema": schema,
        },
    }


def ranking(result, record):
    candidate = next(iter(result.get("candidates", [])), {})
    parts = candidate.get("content", {}).get("parts", [])
    content = "".join(part.get("text", "") for part in parts if not part.get("thought"))
    status, ids, _ = parse_ranking(content, {opt["id"] for opt in record["candidates"]})
    if candidate.get("finishReason") != "STOP":
        return candidate.get("finishReason", "missing_candidate"), None
    return status, ids


def run(args):
    digest = verify_frozen_dataset(DATA, DATA.with_name("manifest.json"))
    rows = [json.loads(line) for line in DATA.read_text().splitlines()]
    if len(rows) != 1350 or len({r["prompt_id"] for r in rows}) != 1350:
        raise ValueError("Unexpected benchmark size or duplicate prompt ID")
    for row in rows:
        payload(row)
    if args.check_only:
        print("Verified 1,350 requests offline.")
        return
    if not args.confirm_free_project or not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("Confirm the key belongs to a free-tier project with billing disabled.")
    folder = args.output_dir
    with RunFolderLock(folder), requests.Session() as session:
        session.headers["x-goog-api-key"] = os.environ["GEMINI_API_KEY"]
        manifest = folder / "manifest.json"
        plan = {"model": MODEL, "dataset_sha256": digest, "order": "authored",
                "repetitions": 1, "example_request": payload(rows[0])}
        if manifest.exists() and json.loads(manifest.read_text()) != plan:
            raise ValueError("Run settings changed")
        atomic_write_json(manifest, plan)
        for row in rows:
            pid = row["prompt_id"]
            destination = folder / (pid + ".json")
            body = payload(row)
            if destination.exists():
                old = json.loads(destination.read_text())
                if (old["request"] != body or old["dataset_sha256"] != digest or
                        old["model"] != MODEL or old["prompt_id"] != pid):
                    raise ValueError(f"Checkpoint mismatch for {pid}")
                continue
            event = {"prompt_id": pid, "started_at_utc": datetime.now(timezone.utc).isoformat()}
            start = time.monotonic()
            try:
                res = session.post(URL, json=body, timeout=180)
                event["http_status"] = res.status_code
                if not res.ok:
                    event["error"] = res.text[:2000].replace(session.headers["x-goog-api-key"], "[redacted]")
                    raise RuntimeError(f"Stopped at {pid} (HTTP {res.status_code}). See attempts.jsonl.")
                result = res.json()
            except requests.RequestException as error:
                event["error"] = type(error).__name__
                raise
            finally:
                event["latency_ms"] = round((time.monotonic()-start)*1000)
                with (folder / "attempts.jsonl").open("a") as log:
                    log.write(json.dumps(event)+"\n")
                    log.flush()
                    os.fsync(log.fileno())
            status, ids = ranking(result, row)
            atomic_write_json(destination, {"prompt_id": pid, "model": MODEL, "request": body,
                "dataset_sha256": digest, "response": result, "timing": event,
                "ranked_ids": ids, "parse_status": status})
            if status != "valid":
                raise RuntimeError(f"Saved {pid} with status {status}. Inspect before resuming.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--confirm-free-project", action="store_true")
    run(parser.parse_args())
