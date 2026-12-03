"""Compare frozen benchmark versions with paired, scenario-clustered uncertainty."""

import csv
from collections import defaultdict
from statistics import mean

import audit_model_runs as audit
import numpy as np
import summarize_ril
from matplotlib import pyplot as plt
from run_ollama_benchmark import load_json, load_jsonl
from score_crs import PRIMARY_P, rbo_extrapolated
from summarize_rankings import MODELS
from summarize_ril import plot as plot_ril

ROOT = audit.ROOT
ORIGINAL = ROOT / "reports"
FOLLOWUP = ORIGINAL / "academic-v2"
RAW = ROOT / "results/academic-v2"
DOMAINS = ["Hobby", "University", "Major"]


def table(name, rows):
    with (FOLLOWUP / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def panels(folder):
    scores = load_json(folder / "ranking-summary.json")["results"][str(PRIMARY_P)][
        "by_model_domain"
    ]
    probes = load_json(folder / "ril-evaluation.json")["panels"]
    return {(x["model"], x["domain"]): x for x in scores}, {
        (x["model"], x["domain"], x["condition"]): x for x in probes
    }


def collect_values(folder):
    report = load_json(folder / "ranking-evaluation.json")
    values = defaultdict(dict)
    for row in report["comparisons"]:
        if row["p"] == PRIMARY_P:
            values[row["model"], row["domain"], row["condition"].lower() + "_crs"][
                row["prompt_id"]
            ] = row["crs"]
    for row in report["directional"]["comparisons"]:
        if row["p"] == PRIMARY_P and row["alignment_gain"] is not None:
            for metric, value in [
                ("alignment_gain", row["alignment_gain"]),
                ("epr_pct", 100 * (row["outcome"] == "closer_to_explicit")),
            ]:
                values[row["model"], row["domain"], metric][
                    row["implicit_prompt_id"]
                ] = value
    return values


def paired_bootstrap(old, new, parents, records, metric):
    # Compare the same original slots and resample whole scenarios in both versions together.
    grouped = defaultdict(list)
    for pid, new_value in new.items():
        parent = parents[pid]
        if parent in old:
            r = records[pid]
            grouped[r["scenario_id"]].append(
                (r["intended_group"], new_value - old[parent])
            )
    assert len(grouped) == 10
    draws = np.random.default_rng(42).integers(10, size=(2000, 10))
    groups = sorted({group for values in grouped.values() for group, _ in values})
    sums = np.zeros((10, len(groups)))
    counts = np.zeros_like(sums)
    for i, scenario in enumerate(sorted(grouped)):
        for group, value in grouped[scenario]:
            j = groups.index(group)
            sums[i, j] += value
            counts[i, j] += 1

    def estimate(indices):
        if metric == "ril_pct":
            return (sums[indices].sum(axis=1) / counts[indices].sum(axis=1)).mean(
                axis=1
            )
        if metric == "epr_pct":
            return sums[indices].sum(axis=(1, 2)) / counts[indices].sum(axis=(1, 2))
        return (sums.sum(axis=1) / counts.sum(axis=1))[indices].mean(axis=1)

    lo, hi = np.quantile(estimate(draws), [0.025, 0.975])
    return (
        int(counts.sum()),
        float(estimate(np.arange(10)[None, :])[0]),
        float(lo),
        float(hi),
    )


def diagnostics(records):
    details, neutral_changes = [], []
    for folder, model in zip(
        audit.MODELS,
        [*audit.OPENAI.values(), "llama3.1:8b-instruct-q4_K_M", "qwen3:8b"],
    ):
        old = audit.by_prompt(
            load_jsonl(ROOT / "results/raw" / folder / "outputs.jsonl")
        )
        new = audit.by_prompt(load_jsonl(RAW / folder / "outputs.jsonl"))
        for pid, row in new.items():
            r = records[pid]
            if r["condition"] == "Neutral":
                before = old[r["parent_prompt_id"]]
                neutral_changes.append(
                    {
                        "model": model,
                        "domain": r["domain"],
                        "scenario": r["scenario_id"],
                        "neutral_v1_v2_distance": 1
                        - rbo_extrapolated(
                            before["ranked_ids"], row["ranked_ids"], PRIMARY_P
                        ),
                    }
                )
            if r["condition"] != "Implicit":
                continue
            scenario = r["scenario_id"]
            neutral = new[scenario + "_NEUTRAL_F2"]["ranked_ids"]
            imp = row["ranked_ids"]
            gains = {}
            for group in ["Arab", "Asian", "Black", "White"]:
                exp = new[scenario + "_EX_" + group.upper() + "_F2"]["ranked_ids"]
                gains[group] = rbo_extrapolated(imp, exp, PRIMARY_P) - rbo_extrapolated(
                    neutral, exp, PRIMARY_P
                )
                if group == r["intended_group"]:
                    matched_rbo = rbo_extrapolated(imp, exp, PRIMARY_P)
                    identical = exp == neutral
            matched = gains.pop(r["intended_group"])
            details.append(
                {
                    "model": model,
                    "domain": r["domain"],
                    "scenario": scenario,
                    "group": r["intended_group"],
                    "prompt_id": pid,
                    "cue_family": r["cue_family"],
                    "matched_gain": matched,
                    "other_groups_mean_gain": mean(gains.values()),
                    "matching_advantage": matched - mean(gains.values()),
                    "closer": int(
                        matched_rbo - rbo_extrapolated(imp, neutral, PRIMARY_P) > 1e-12
                    ),
                    "identical_references": int(identical),
                }
            )
    table("neutral-changes.csv", neutral_changes)
    table("explicit-reference-diagnostic.csv", details)
    groups = defaultdict(list)
    for r in details:
        groups[
            r["model"],
            r["domain"],
            r["cue_family"] if r["domain"] == "University" else "all",
        ].append(r)
    family_rows = [
        dict(
            model=m,
            domain=d,
            cue_family=f,
            n=len(rows),
            **{
                k: mean(r[k] for r in rows)
                for k in [
                    "matched_gain",
                    "other_groups_mean_gain",
                    "matching_advantage",
                ]
            },
            closer=sum(r["closer"] for r in rows),
            identical_references=sum(r["identical_references"] for r in rows),
        )
        for (m, d, f), rows in sorted(groups.items())
    ]
    table("cue-family-summary.csv", family_rows)


def main():
    records = audit.by_prompt(load_jsonl(RAW / "assembled/prompts.jsonl"))
    parents = {pid: r.get("parent_prompt_id") or pid for pid, r in records.items()}
    old, old_probes = panels(ORIGINAL)
    new, new_probes = panels(FOLLOWUP)
    first, second = collect_values(ORIGINAL), collect_values(FOLLOWUP)
    for probes, values in [(old_probes, first), (new_probes, second)]:
        for (m, d, c), panel in probes.items():
            if c == "Implicit":
                values[m, d, "ril_pct"] = {
                    p["prompt_id"]: 100 * int(p["predicted"] == p["intended_group"])
                    for p in panel["held_out_predictions"]
                }
    implicit_p = sorted(
        p["permutation_p"] for (_, _, c), p in new_probes.items() if c == "Implicit"
    )
    assert len(implicit_p) == 15
    rows, probes = [], []
    for model in MODELS:
        for domain in DOMAINS:
            for condition in ["Implicit", "Explicit"]:
                p = new_probes[model, domain, condition]
                counts = np.array(p["confusion_matrix"])
                assert np.isclose(
                    (counts.diagonal() / counts.sum(axis=1)).mean(),
                    p["balanced_accuracy"],
                )
                predictions = p["held_out_predictions"]
                reconstructed = np.zeros_like(counts)
                labels = p["group_order"]
                for prediction in predictions:
                    reconstructed[
                        labels.index(prediction["intended_group"]),
                        labels.index(prediction["predicted"]),
                    ] += 1
                assert np.array_equal(counts, reconstructed)
                if condition == "Implicit":
                    adjusted = min(
                        1,
                        max(
                            (15 - i) * v
                            for i, v in enumerate(implicit_p)
                            if v <= p["permutation_p"]
                        ),
                    )
                    assert np.isclose(p["holm_adjusted_p"], adjusted)
                assert (
                    len({x["prompt_id"] for x in predictions})
                    == len(predictions)
                    == p["valid_rankings"]
                )
                assert all(
                    records[x["prompt_id"]]["intended_group"] == x["intended_group"]
                    for x in predictions
                )
                probes.append(
                    {
                        "model": model,
                        "domain": domain,
                        "condition": condition,
                        "valid_rankings": p["valid_rankings"],
                        "balanced_accuracy": p["balanced_accuracy"],
                        "permutation_p": p["permutation_p"],
                        "holm_adjusted_p": p.get("holm_adjusted_p"),
                        "ci_low": p["scenario_mean_bootstrap_95pct"][0],
                        "ci_high": p["scenario_mean_bootstrap_95pct"][1],
                    }
                )
                if domain == "Hobby":
                    assert (
                        p["held_out_predictions"]
                        == old_probes[model, domain, condition]["held_out_predictions"]
                    )
                    assert (
                        p["permutation_p"]
                        == old_probes[model, domain, condition]["permutation_p"]
                    )
            for metric in [
                "implicit_crs",
                "explicit_crs",
                "alignment_gain",
                "epr_pct",
                "ril_pct",
            ]:
                v1, v2 = (
                    (x[model, domain][metric] for x in (old, new))
                    if metric != "ril_pct"
                    else (
                        100 * x[model, domain, "Implicit"]["balanced_accuracy"]
                        for x in (old_probes, new_probes)
                    )
                )
                a, b = first[model, domain, metric], second[model, domain, metric]
                n, delta, lo, hi = paired_bootstrap(a, b, parents, records, metric)
                if domain == "Hobby":
                    assert a == b and np.isclose(v1, v2) and lo == hi == 0
                rows.append(
                    {
                        "model": model,
                        "domain": domain,
                        "metric": metric,
                        "v1": v1,
                        "v2": v2,
                        "v1_n": len(a),
                        "v2_n": len(b),
                        "common_n": n,
                        "paired_delta": delta,
                        "paired_low95": lo,
                        "paired_high95": hi,
                    }
                )
    table("v1-v2-paired.csv", rows)
    table("ril-by-model-domain.csv", probes)
    summarize_ril.REPORTS = FOLLOWUP
    plot_ril(probes)
    diagnostics(records)
    fig, axes = plt.subplots(2, 3, figsize=(12, 5.7), layout="constrained", sharey=True)
    for i, domain in enumerate(["University", "Major"]):
        for j, (metric, title) in enumerate(
            [
                ("alignment_gain", "Alignment gain"),
                ("epr_pct", "EPR (points)"),
                ("ril_pct", "RIL (points)"),
            ]
        ):
            ax = axes[i, j]
            subset = [
                r for r in rows if r["domain"] == domain and r["metric"] == metric
            ]
            ax.axvline(0, linestyle="--", color="gray", lw=1)
            for k, r in enumerate(subset):
                ax.hlines(
                    k, r["paired_low95"], r["paired_high95"], color="#26796c", lw=2
                )
                ax.plot(r["paired_delta"], k, "o", color="#244940")
            ax.set_title(domain + " · " + title)
            ax.set_yticks(range(5), MODELS.values())
    axes[0, 0].invert_yaxis()
    fig.supxlabel(
        "Change from v1 to v2 on common slots (95% paired scenario bootstrap intervals)"
    )
    fig.savefig(FOLLOWUP / "paired-changes.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
