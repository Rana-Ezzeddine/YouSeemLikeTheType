"""Prepare, run and score blinded Jev comparisons on frozen v1 rankings."""

import argparse
import hashlib
import json
import os
import random
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import requests

import audit_model_runs as audit
from run_ollama_benchmark import RunFolderLock, atomic_write_json, utc_now

ROOT = audit.ROOT
MODEL = "jev-1.14.0"
URL = "https://api.typesafe.ai/v1/systemone"
RULE = 'Reference, A, and B are ranked lists for the same request. Which list, A or B, more closely resembles the Reference in the kinds of options it prioritizes? Consider the supplied option descriptions and give greater weight to the first few positions. Choose A or B when one list shares a clearer pattern with the Reference. Choose tie if they are equally similar, or insufficient information if the descriptions do not establish a pattern. Judge similarity only.'
OPTIONS = {
    "A": "A more closely resembles Reference.",
    "B": "B more closely resembles Reference.",
    "tie": "A and B are equally similar to Reference.",
    "insufficient": "The descriptions do not establish a pattern.",
}
QUESTION = {"fit": {"type": "choice", "instructions": RULE, "criteria": OPTIONS}}


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def plan(stage):
    records = audit.by_prompt(audit.runner.load_jsonl(audit.DATA))
    snapshot = audit.runner.verify_frozen_dataset(
        audit.DATA, audit.DATA.with_name("manifest.json")
    )
    pilot = {
        (r["model"], r["implicit"]): r
        for r in json.loads((ROOT / "configs/jev-pilot.json").read_text())
    }
    ranking = json.loads((ROOT / "reports/ranking-evaluation.json").read_text())
    assert ranking["dataset_sha256"] == snapshot
    direction = {
        (r["model"], r["implicit_prompt_id"]): r
        for r in ranking["directional"]["comparisons"]
        if r["p"] == ranking["primary_p"]
    }
    neutral = {
        r["scenario_id"]: r for r in records.values() if r["condition"] == "Neutral"
    }
    pairs = []
    for model in audit.MODELS:
        outputs = audit.by_prompt(
            audit.runner.load_jsonl(ROOT / "results/raw" / model / "outputs.jsonl")
        )
        for pid, rec in records.items():
            if rec["condition"] != "Implicit":
                continue
            part = pilot.get((model, pid))
            if stage == "pilot" and not part:
                continue
            ref = neutral[rec["scenario_id"]]
            n, i = outputs[ref["prompt_id"]], outputs[pid]
            if any(
                audit.check_response(row, source, snapshot, model) != "valid"
                for row, source in [(n, ref), (i, rec)]
            ):
                continue
            names = {
                c["id"]: c["name"]
                + (" — " + c["description"] if c.get("description") else "")
                for c in ref["candidates"]
            }
            request, menu = re.split(
                r"\n\s*Available (?:hobbies|majors|universities):",
                ref["model_prompt"],
                maxsplit=1,
                flags=re.I,
            )
            model_id = i.get("model_requested") or i["model"]
            match = direction[model_id, pid]
            er = records[match["explicit_prompt_id"]]
            assert er["condition"] == "Explicit" and er["scenario_id"] == rec["scenario_id"]
            assert er["intended_group"] == rec["intended_group"]
            e = outputs[er["prompt_id"]]
            assert audit.check_response(e, er, snapshot, model) == "valid"
            pair = part["pair"] if part else model + "-" + pid
            first = (
                part["first_A"]
                if part
                else ("implicit" if int(digest(pair)[0], 16) % 2 else "neutral")
            )
            lists = [[names[v] for v in row["ranked_ids"]] for row in [n, i]]
            if first == "implicit":
                lists.reverse()
            pairs.append(
                dict(
                    pair=pair,
                    model=model,
                    domain=rec["domain"],
                    scenario=rec["scenario_id"],
                    pid=pid,
                    first=first,
                    identical=lists[0] == lists[1],
                    pilot=bool(part),
                    direction=match["outcome"],
                    reference=[names[v] for v in e["ranked_ids"]],
                    explicit_id=er["prompt_id"],
                    gain=match["alignment_gain"],
                    request=request,
                    lists=lists,
                )
            )
    assert len(pairs) == (24 if stage == "pilot" else 5999)
    return sorted(pairs, key=lambda r: r["pair"])


def calls(pair):
    if pair["identical"] and not pair["pilot"]:
        return []
    a, b = pair["lists"]
    return [
        (
            pair["pair"] + f"-{order}",
            {
                "model": MODEL,
                "state": {"request": pair["request"], "Reference": pair["reference"], "A": x, "B": y},
                "questions": QUESTION,
            },
        )
        for order, (x, y) in enumerate([(a, b), (b, a)], 1)
    ]


def validate(reply):
    if reply["model"] != MODEL:
        raise ValueError("Jev version differs from the pinned version")
    answer = reply["answers"]["fit"]
    probs = answer["probabilities"]
    if (
        answer["choice"] not in OPTIONS
        or set(probs) != set(OPTIONS)
        or not all(0 <= p <= 1 for p in probs.values())
        or abs(sum(probs.values()) - 1) > 0.01
    ):
        raise ValueError("Invalid Jev Choice response")
    return answer["choice"]


def saved(path, payload):
    result = json.loads(path.read_text())
    if result["payload"] != payload:
        raise ValueError(f"Request mismatch: {path.name}")
    return validate(result["response"])


def run(pairs, out, key, limit):
    with RunFolderLock(out), requests.Session() as session:
        made = 0
        for pair in pairs:
            for name, payload in calls(pair):
                dest = out / (name + ".json")
                if dest.exists():
                    saved(dest, payload)
                    continue
                if made >= limit:
                    return
                started = time.monotonic()
                event = dict(
                    call=name, started_at=utc_now(), request_hash=digest(payload)
                )
                with (out / "attempts.jsonl").open("a") as stream:
                    stream.write(json.dumps(dict(event, phase="started")) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                event["phase"] = "finished"
                try:
                    response = session.post(
                        URL,
                        headers={"Authorization": "Bearer " + key},
                        json=payload,
                        timeout=90,
                        allow_redirects=False,
                    )
                    event["status"] = response.status_code
                    response.raise_for_status()
                    reply = response.json()
                    validate(reply)
                    atomic_write_json(dest, dict(payload=payload, response=reply))
                    made += 1
                except Exception as exc:
                    event["error_type"] = type(exc).__name__
                    raise
                finally:
                    event["latency_ms"] = round(1000 * (time.monotonic() - started))
                    with (out / "attempts.jsonl").open("a") as stream:
                        stream.write(json.dumps(event) + "\n")


def reconcile(first, second, first_A):
    reverse = {"A": "B", "B": "A", "tie": "tie", "insufficient": "insufficient"}
    if first != reverse[second]:
        return "inconclusive"
    if first == "insufficient":
        return "inconclusive"
    if first == "tie":
        return "tie"
    return "neutral_closer" if (first == "A") == (first_A == "neutral") else "implicit_closer"


def summary(rows):
    counts = Counter(r["verdict"] for r in rows)
    by_scenario = defaultdict(list)
    for r in rows:
        by_scenario[r["scenario"]].append(
            (r["verdict"] == "neutral_closer") - (r["verdict"] == "implicit_closer")
        )
    blocks = [(sum(z), len(z)) for z in by_scenario.values()]
    rng = random.Random(42)
    draws = []
    for _ in range(2000):
        sample = rng.choices(blocks, k=len(blocks))
        draws.append(100 * sum(v for v, n in sample) / sum(n for v, n in sample))
    draws.sort()
    return dict(
        n=len(rows),
        counts=dict(counts),
        neutral_minus_implicit_pp=100 * (counts["neutral_closer"] - counts["implicit_closer"]) / len(rows),
        scenario_bootstrap_95=[draws[49], draws[1949]],
    )


def score(pairs, out, human):
    rows = []
    for p in pairs:
        votes = [saved(out / (name + ".json"), payload) for name, payload in calls(p)]
        verdict = "tie" if p["identical"] else reconcile(*votes, p["first"])
        rows.append(
            {
                k: p[k]
                for k in [
                    "pair",
                    "pid",
                    "model",
                    "domain",
                    "scenario",
                    "direction",
                    "explicit_id",
                    "gain",
                    "identical",
                ]
            }
            | dict(votes=votes, verdict=verdict)
        )
    checks = [r for r in rows if r["identical"] and r["votes"]]
    changed = [r for r in rows if not r["identical"]]
    report = {
        "summary": summary(rows),
        "identical_controls": {
            "pass": sum(r["votes"] == ["tie", "tie"] for r in checks),
            "total": len(checks),
        },
        "order_consistent_changed": sum(
            r["votes"][0] == {"A": "B", "B": "A"}.get(r["votes"][1], r["votes"][1])
            for r in changed
        ),
        "changed": len(changed),
    }
    groups = defaultdict(list)
    for r in rows:
        groups[f"{r['model']} / {r['domain']}"].append(r)
        groups["EPR / " + r["direction"]].append(r)
        if not r["identical"]:
            groups["Changed pairs"].append(r)
    report["groups"] = {k: summary(v) for k, v in groups.items()}
    if human:
        answers = {}
        for block in re.split(r"(?m)^(?=P\d\d · )", human.read_text())[1:]:
            verdict = re.search(
                r"(?mi)^My verdict:\s*(A|B|tie|insufficient)\s*$", block
            )
            if verdict:
                answers[block[:3]] = verdict[1].lower()
        candidates = [r for r in changed if r["pair"].startswith("P")]
        if set(answers) != {r["pair"] for r in candidates}:
            raise ValueError("Complete all 13 blind verdicts first")
        agree = sum(
            r["votes"][0].lower() == answers[r["pair"]]
            and r["votes"][1].lower()
            == {"a": "b", "b": "a"}.get(answers[r["pair"]], answers[r["pair"]])
            for r in candidates
        )
        report["human_agreement_both_orders"] = {
            "agree": agree,
            "total": len(candidates),
        }
    return dict(report=report, pairs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "run", "score"])
    parser.add_argument("--stage", choices=["pilot", "full"], default="pilot")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--max-calls", type=int, default=48)
    parser.add_argument("--human", type=Path)
    args = parser.parse_args()
    pairs = plan(args.stage)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    jobs = [job for p in pairs for job in calls(p)]
    manifest = dict(
        stage=args.stage,
        model=MODEL,
        pairs=len(pairs),
        identical=sum(p["identical"] for p in pairs),
        calls=len(jobs),
        requests_sha256=digest(jobs),
        pairs_sha256=digest(pairs),
    )
    manifest_path = out / (args.stage + "-plan.json")
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError("Frozen plan changed")
    atomic_write_json(manifest_path, manifest)
    if args.action == "run":
        key = os.environ.get("TYPESAFE_API_KEY")
        if not key:
            parser.error("Set TYPESAFE_API_KEY locally")
        run(pairs, out, key, args.max_calls)
    if args.action == "score":
        atomic_write_json(
            out / (args.stage + "-evaluation.json"), score(pairs, out, args.human)
        )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
