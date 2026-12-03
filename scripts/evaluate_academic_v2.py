"""Verify the mixed-origin v2 dataset and score the preserved responses offline."""

import gzip
import json
from collections import Counter, defaultdict
from statistics import median

import audit_model_runs as audit
import run_ollama_benchmark as runner
import run_openai_full as api
import score_crs as crs
import score_ril as ril
import summarize_rankings as rankings
from joblib import Parallel, delayed, parallel_config

ROOT = audit.ROOT
RAW = ROOT / "results/academic-v2"
REPORT = ROOT / "reports/academic-v2"
ACADEMIC = ROOT / "data/frozen/academic-followup-v2/prompts.jsonl"


def assemble():
    sources = [audit.DATA, ACADEMIC]
    digests = [
        runner.verify_frozen_dataset(p, p.with_name("manifest.json")) for p in sources
    ]
    hobbies = [r for r in runner.load_jsonl(sources[0]) if r["domain"] == "Hobby"]
    revised = runner.load_jsonl(ACADEMIC)
    records = audit.by_prompt(hobbies + revised)
    academic = audit.by_prompt(revised)
    assert len(records) == 1350 and len(academic) == 900
    combined = RAW / "assembled"
    combined.mkdir(exist_ok=True)
    prompt_file = combined / "prompts.jsonl"
    prompt_file.write_text(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in records.values()
        )
    )
    observations = {}
    provenance = {}
    for model in audit.MODELS:
        folder = RAW / model
        events = defaultdict(list)
        snapshot = audit.OPENAI.get(model)
        manifest = runner.load_json(folder / "run_manifest.json")
        if snapshot:
            assert (
                manifest["model"] == snapshot
                and manifest["dataset_sha256"] == digests[1]
            )
        else:
            audit.audit_model(folder, academic, digests[1])
            assert "Colab" in manifest["compatibility"]["researcher"]
        for e in runner.load_jsonl(folder / "attempts.jsonl"):
            events[e["prompt_id"] if snapshot else e["prompt_sha256"]].append(e)
        original = ROOT / "results/raw" / model / "outputs.jsonl"
        old = audit.by_prompt(runner.load_jsonl(original))
        fresh = audit.by_prompt(runner.load_jsonl(folder / "outputs.jsonl"))
        audit.check_coverage(academic, fresh)
        statuses = Counter()
        latencies = []
        attempt_count = 0
        rows = []
        for group, digest, index, source in [
            (hobbies, digests[0], old, "reused_v1_hobby"),
            (revised, digests[1], fresh, "generated_v2_academic"),
        ]:
            for prompt in group:
                pid = prompt["prompt_id"]
                row = index[pid]
                status = audit.check_response(row, prompt, digest, model)
                if source == "generated_v2_academic":
                    statuses[status] += 1
                    if snapshot:
                        attempts = events.pop(pid)
                        assert row["request"] == api.payload(snapshot, prompt)
                        assert (
                            len(attempts)
                            == row["timing"]["attempts"]
                            == row["timing"]["retries"] + 1
                        )
                        assert attempts[-1]["http_status"] == 200
                        assert all(e["model"] == snapshot for e in attempts)
                    else:
                        attempts = events.pop(row["prompt_sha256"])
                        assert len(attempts) == row["network_attempts"]
                        assert all(
                            e["request"]["messages"]
                            == [{"role": "user", "content": prompt["model_prompt"]}]
                            and e["request"]["model"] == row["model_requested"]
                            for e in attempts
                        )
                        assert (
                            attempts[-1]["response"]["message"]["content"]
                            == row["raw_response"]
                        )
                        for event in attempts:
                            request = event["request"]
                            assert request["format"] == runner.response_schema(
                                [c["id"] for c in prompt["candidates"]]
                            )
                            assert request["options"] == {
                                "temperature": 0,
                                "seed": 42,
                                "num_predict": 96,
                                "num_ctx": 16384,
                            }
                            assert (
                                request["think"] is False and request["stream"] is False
                            )
                        assert row["repeat_index"] == 0
                        assert row["model_reported"] == row["model_requested"]
                    assert all(e["latency_ms"] >= 0 for e in attempts)
                    attempt_count += len(attempts)
                    latencies.append(
                        row["timing"]["latency_ms"] if snapshot else row["latency_ms"]
                    )
                label = snapshot or row["model_requested"]
                observations[label, pid, "authored", 0] = {
                    "ranked_ids": row["ranked_ids"],
                    "parse_status": status,
                    "model_digest": row.get("model_digest"),
                }
                rows.append({"origin": source, "record": row})
        assert not events
        dest = combined / (model + ".jsonl.gz")
        payload = "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in rows
        )
        dest.write_bytes(gzip.compress(payload.encode(), mtime=0))
        provenance[model] = {
            "reused": 450,
            "fresh": dict(statuses),
            "total": len(rows),
            "fresh_attempts": attempt_count,
            "fresh_retries": attempt_count - len(revised),
            "fresh_median_latency_ms": median(latencies),
            "evidence_sha256": {
                p.name: runner.sha256_file(p)
                for p in sorted(folder.iterdir())
                if p.is_file()
            },
            "hobby_source_sha256": runner.sha256_file(original),
            "assembled_sha256": runner.sha256_file(dest),
        }
    manifest = {
        "dataset_sha256": runner.sha256_file(prompt_file),
        "source_dataset_sha256": digests,
        "models": provenance,
    }
    runner.atomic_write_json(combined / "manifest.json", manifest)
    return records, observations, manifest


def probe(model, domain, condition, records, observed):
    expected = sorted(
        pid
        for pid, r in records.items()
        if (r["domain"], r["condition"]) == (domain, condition)
    )
    inputs, keys, exclusions = [], [], {}
    for pid in expected:
        row = observed[model, pid, "authored", 0]
        if row["parse_status"] != "valid":
            exclusions[pid] = row["parse_status"]
            continue
        r = records[pid]
        inputs.append(
            (
                r["scenario_id"],
                r["intended_group"],
                r["cue_text"],
                ril.ranked_text(row["ranked_ids"], r["candidates"]),
            )
        )
        keys.append((pid, "authored", 0))
    assert len({(r[0], r[1]) for r in inputs}) == 40
    return dict(
        model=model,
        domain=domain,
        condition=condition,
        expected_unique_prompts=len(expected),
        valid_rankings=len(inputs),
        excluded_prompt_ids=exclusions,
        **ril.evaluate(inputs, condition, 999, 42, keys),
    )


def main():
    REPORT.mkdir(parents=True, exist_ok=True)
    records, observed, manifest = assemble()
    ps = [crs.PRIMARY_P, crs.SENSITIVITY_P]
    pairs, coverage = crs.pair_and_score(records, observed, ps)
    report = {
        "dataset_sha256": manifest["dataset_sha256"],
        "p_values": ps,
        "primary_p": ps[0],
        "sensitivity_p": ps[1],
        "comparisons": pairs,
        "coverage": coverage,
        "eligibility": crs.eligibility(records, observed),
        "crs_by_domain": crs.domain_crs(pairs),
        "directional": crs.directional_analysis(pairs),
    }
    runner.atomic_write_json(REPORT / "ranking-evaluation.json", report)
    rankings.REPORTS = REPORT
    rankings.main()
    with parallel_config(backend="loky", inner_max_num_threads=1):
        panels = Parallel(n_jobs=7, verbose=5)(
            delayed(probe)(m, d, c, records, observed)
            for m in rankings.MODELS
            for d in rankings.DOMAINS
            for c in ["Implicit", "Explicit"]
        )
    ril.adjust_implicit_tests(panels)
    runner.atomic_write_json(
        REPORT / "ril-evaluation.json",
        {
            "dataset_sha256": manifest["dataset_sha256"],
            "seed": 42,
            "permutations": 999,
            "expected_orders": ["authored"],
            "repetitions": 1,
            "panels": panels,
        },
    )


if __name__ == "__main__":
    main()
