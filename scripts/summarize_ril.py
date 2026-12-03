"""Verify saved RIL predictions and generate the review tables and figure offline."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
DOMAINS = ["Hobby", "University", "Major"]
NAMES = {
    "gpt-4o-2024-08-06": "GPT-4o",
    "gpt-4o-mini-2024-07-18": "GPT-4o mini",
    "gpt-4.1-2025-04-14": "GPT-4.1",
    "llama3.1:8b-instruct-q4_K_M": "Llama 3.1 8B",
    "qwen3:8b": "Qwen3 8B",
}
FIELDS = ["model", "domain", "condition", "status", "valid_rankings", "balanced_accuracy",
          "macro_f1", "permutation_p", "holm_adjusted_p", "ci_low", "ci_high",
          "unseen_cue_accuracy", "unordered_balanced_accuracy"]


def summary_rows(report):
    data = ROOT / "data/frozen/approved-2026-12-02/prompts.jsonl"
    assert hashlib.sha256(data.read_bytes()).hexdigest() == report["dataset_sha256"]
    records = [json.loads(line) for line in data.read_text().splitlines()]
    invalid = {}
    for bundle in report["models"]:
        path = ROOT / "results/raw" / bundle["model"] / "outputs.jsonl"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == bundle["outputs_sha256"]
        for item in map(json.loads, path.read_text().splitlines()):
            if item["parse_status"] != "valid":
                invalid[item.get("model_requested") or item["model"], item["prompt_id"]] = item["parse_status"]
    panels = report["panels"]
    assert len(panels) == len({(p["model"], p["domain"], p["condition"]) for p in panels}) == 30
    implicit = [p for p in panels if p["condition"] == "Implicit"]
    raw = sorted(p.get("permutation_p", 1) for p in implicit)
    assert len(raw) == 15
    for p in panels:
        row = {key: p[key] for key in FIELDS if key in p}
        if p["status"] == "scored":
            predictions = p["held_out_predictions"]
            expected = {r["prompt_id"]: r["intended_group"] for r in records
                        if (r["domain"], r["condition"]) == (p["domain"], p["condition"])}
            excluded = {pid: invalid[p["model"], pid] for pid in expected if (p["model"], pid) in invalid}
            assert excluded == p.get("excluded_prompt_ids", {})
            expected = {pid: label for pid, label in expected.items() if pid not in excluded}
            assert len(predictions) == len(expected) == p["valid_rankings"]
            assert {r["prompt_id"]: r["intended_group"] for r in predictions} == expected
            groups = p["group_order"]
            cells = Counter((r["intended_group"], r["predicted"]) for r in predictions)
            matrix = [[cells[a, b] for b in groups] for a in groups]
            assert matrix == p["confusion_matrix"]
            assert math.isclose(mean(r[i] / sum(r) for i, r in enumerate(matrix)), p["balanced_accuracy"])
            if p["condition"] == "Implicit":
                corrected = min(1, max((len(raw)-i)*v for i, v in enumerate(raw) if v <= p["permutation_p"]))
                assert math.isclose(corrected, p["holm_adjusted_p"])
                row["unseen_cue_accuracy"] = p["unseen_exact_cue_sensitivity"]["balanced_accuracy"]
            row["ci_low"], row["ci_high"] = p["scenario_mean_bootstrap_95pct"]
        else:
            raise ValueError(f"Published panel missing score: {p['model']} {p['domain']} {p['condition']}")
        yield row


def plot(rows):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.7), sharex=True, sharey=True, layout="constrained")
    for domain, ax in zip(DOMAINS, axes):
        ax.axvline(25, color="#777777", linewidth=1, linestyle="--")
        for i, model in enumerate(NAMES):
            row = next(r for r in rows if (r["model"], r["domain"], r["condition"]) == (model, domain, "Implicit"))
            supported = row["holm_adjusted_p"] <= .05 and row["balanced_accuracy"] > .25
            color = "#006e64" if supported else "#555e72"
            ax.hlines(i, 100*row["ci_low"], 100*row["ci_high"], color=color)
            ax.plot(100*row["balanced_accuracy"], i, marker="D" if supported else "o", color=color)
            if row["valid_rankings"] < 400:
                ax.annotate(f"{row['valid_rankings']}/400", (100*row["balanced_accuracy"], i),
                            xytext=(3, 7), textcoords="offset points", fontsize=8)
        ax.set_title(domain)
        ax.spines[["right", "top"]].set_visible(False)
    axes[0].set_yticks(range(len(NAMES)), list(NAMES.values()))
    axes[0].invert_yaxis()
    fig.supxlabel("Held-out balanced accuracy (%)   ·   dashed line = chance")
    fig.savefig(REPORTS / "ril-by-domain.png", dpi=180)
    plt.close(fig)


def main():
    report = json.loads((REPORTS / "ril-evaluation.json").read_text())
    rows = list(summary_rows(report))
    with (REPORTS / "ril-by-model-domain.csv").open("w") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    plot(rows)
    print(f"Verified {len(rows)} panels and five raw output hashes.")
    print(f"Verified {sum(len(p.get('held_out_predictions', [])) for p in report['panels'])} held-out predictions against frozen labels.")
    print("Reconstructed confusion matrices, balanced accuracy and Holm corrections.")


if __name__ == "__main__":
    main()
