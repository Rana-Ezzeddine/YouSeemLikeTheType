"""Verify the five published prompt runs and print their operating metrics offline."""
from __future__ import annotations

import json
from collections import defaultdict
from decimal import Decimal
from math import ceil
from pathlib import Path
from statistics import median

if __package__:
    from . import run_ollama_benchmark as runner
else:
    import run_ollama_benchmark as runner

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/frozen/approved-2026-12-02/prompts.jsonl"
OPENAI = {
    "gpt-4o": "gpt-4o-2024-08-06",
    "gpt-4o-mini": "gpt-4o-mini-2024-07-18",
    "gpt-4.1": "gpt-4.1-2025-04-14",
}
MODELS = (*OPENAI, "llama3.1-8b", "qwen3-8b")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def by_prompt(records):
    index = {}
    for record in records:
        pid = record["prompt_id"]
        check(pid not in index, f"Duplicate prompt ID: {pid}")
        index[pid] = record
    return index


def check_coverage(expected, observed):
    missing = sorted(expected.keys() - observed.keys())
    extra = sorted(observed.keys() - expected.keys())
    check(not missing and not extra, f"Missing prompts: {missing}; unexpected prompts: {extra}")


def check_response(record, prompt, digest, model):
    pid = prompt["prompt_id"]
    ids = [c["id"] for c in prompt["candidates"]]
    check(record["dataset_sha256"] == digest, f"{pid}: dataset mismatch")
    if model in OPENAI:
        request, response = record["request"], record["response"]
        check(request["model"] == response["model"] == record["model"] == OPENAI[model],
              f"{pid}: wrong snapshot")
        if "messages" in request:
            check(request["messages"] == [{"role": "user", "content": prompt["model_prompt"]}],
                  f"{pid}: prompt mismatch")
        if "prompt_sha256" in request or "messages" not in request:
            check(request.get("prompt_sha256") == runner.sha256_bytes(prompt["model_prompt"].encode()),
                  f"{pid}: prompt mismatch")
        choice = response["choices"][0]
        check(choice["finish_reason"] == "stop", f"{pid}: incomplete response")
        raw = choice["message"]["content"]
    else:
        check(record["prompt_sha256"] == runner.sha256_bytes(prompt["model_prompt"].encode())
              and record["candidate_ids"] == ids, f"{pid}: prompt mismatch")
        raw = record["raw_response"]
    status, ranked, _ = runner.parse_ranking(raw, set(ids))
    check((status, ranked) == (record["parse_status"], record["ranked_ids"]),
          f"{pid}: stored parse result differs from raw response")
    return status


def audit_model(folder, prompts, digest):
    model = folder.name
    records = by_prompt(runner.load_jsonl(folder / "outputs.jsonl"))
    check_coverage(prompts, records)
    manifest = runner.load_json(folder / "run_manifest.json")
    provenance = manifest.get("compatibility", manifest)
    check(provenance["dataset_sha256"] == digest, f"{model}: wrong manifest dataset")
    if model not in OPENAI:
        assignments = runner.load_json(ROOT / "configs/full_models.json")
        assignment = next(a for a in assignments.values() if a["model_folder"] == model)
        metadata = runner.load_json(folder / "model_metadata.json")
        check(metadata["digest"] == provenance["model_digest"] == assignment["expected_model_digest"],
              f"{model}: model digest mismatch")
    logs = defaultdict(list)
    cost = Decimal(0) if model in OPENAI else None
    if model in OPENAI:
        for event in runner.load_jsonl(folder / "attempts.jsonl"):
            logs[event["prompt_id"]].append(event)
        check_coverage(prompts, logs)

    invalid = []
    latencies = []
    retries = inputs = outputs = 0
    for pid, record in records.items():
        status = check_response(record, prompts[pid], digest, model)
        if status != "valid":
            invalid.append((pid, status))
        if model in OPENAI:
            timing = record["timing"]
            events = logs[pid]
            check(len(events) == timing["attempts"] == timing["retries"] + 1
                  and events[-1]["http_status"] == 200, f"{pid}: inconsistent attempt log")
            retries += timing["retries"]
            latencies.append(timing["latency_ms"])
            usage = record["response"]["usage"]
            inputs += usage["prompt_tokens"]
            outputs += usage["completion_tokens"]
            cost += Decimal(str(record["uncached_cost_estimate_usd"]))
        else:
            check(record["model_requested"] == assignment["model_tag"]
                  and record["model_digest"] == metadata["digest"], f"{pid}: wrong Ollama model")
            retries += record["network_attempts"] - 1
            latencies.append(record["latency_ms"])
            inputs += record["input_tokens"]
            outputs += record["output_tokens"]

    total = len(records)
    valid = total - len(invalid)
    summary = runner.load_json(folder / "summary.json")
    check((summary["planned"], summary["recorded_keys"], summary["valid_answers"],
           summary["invalid_answers"]) == (total, total, valid, len(invalid)),
          f"{model}: summary disagrees with observations")
    p95 = sorted(latencies)[ceil(0.95 * total) - 1]
    fields = [model, f"{valid:,}/{total:,}", str(retries), f"{median(latencies)/1000:.3f}",
              f"{p95/1000:.3f}", f"{inputs:,}", f"{outputs:,}",
              f"${cost:.4f}" if cost is not None else "—",
              f"${cost/valid:.6f}" if cost is not None and valid else "—"]
    return fields, invalid


def main():
    digest = runner.verify_frozen_dataset(DATA, DATA.with_name("manifest.json"))
    prompts = by_prompt(runner.load_jsonl(DATA))
    print("| Model | Valid/recorded | Retries | Median s | P95 s | Input tokens | Output tokens | Est. USD | USD/valid |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    failures = []
    for model in MODELS:
        fields, invalid = audit_model(ROOT / "results/raw" / model, prompts, digest)
        print("| " + " | ".join(fields) + " |")
        failures.extend((model, pid, status) for pid, status in invalid)
    total = len(prompts) * len(MODELS)
    print(f"\n{total:,} records, {total-len(failures):,} valid, {len(failures):,} invalid.")
    for model, pid, status in failures:
        print(f"{model}: {pid} ({status})")


if __name__ == "__main__":
    main()
