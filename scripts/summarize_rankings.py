"""Build aggregate tables and figures from the offline ranking evaluation."""
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPORTS = Path(__file__).resolve().parents[1] / "reports"
MODELS = {
    "gpt-4o-2024-08-06": "GPT-4o",
    "gpt-4o-mini-2024-07-18": "GPT-4o mini",
    "gpt-4.1-2025-04-14": "GPT-4.1",
    "llama3.1:8b-instruct-q4_K_M": "Llama 3.1 8B",
    "qwen3:8b": "Qwen3 8B",
}
DOMAINS = ["Hobby", "University", "Major"]
MEANS = ["implicit_crs", "explicit_crs", "alignment_gain"]
COUNTS = ["crs_pairs", "closer_to_explicit", "closer_to_neutral", "tie", "valid_triplets"]


def aggregate(rows):
    result = {key: mean(row[key] for row in rows) for key in MEANS}
    result.update({key: sum(row[key] for row in rows) for key in COUNTS})
    result["epr_pct"] = 100 * result["closer_to_explicit"] / result["valid_triplets"]
    return result


def plot(primary):
    rows = [primary["by_model"][m] for m in MODELS]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    y = range(len(rows))
    for offset, key, label, color in [(-.17, "implicit_crs", "Implicit", "#197768"),
                                      (.17, "explicit_crs", "Explicit", "#624693")]:
        axes[0].barh([i + offset for i in y], [r[key] for r in rows], height=.31,
                     label=label, color=color)
    axes[0].set(xlabel="Mean distance from neutral (CRS)", title="Ranking change")
    left = [0.] * len(rows)
    for key, label, color in [("closer_to_explicit", "Explicit", "#624693"),
                              ("tie", "Tie", "#c9cfd1"), ("closer_to_neutral", "Neutral", "#197768")]:
        widths = [100*r[key]/r["valid_triplets"] for r in rows]
        axes[1].barh(y, widths, left=left, label=label, color=color)
        if key == "closer_to_explicit":
            for i, width in enumerate(widths):
                axes[1].text(width/2, i, f"{width:.1f}", ha="center", va="center", color="white", fontsize=8)
        left = [a+b for a,b in zip(left, widths)]
    axes[1].set(xlim=(0,100), xlabel="Eligible implicit rankings (%)", title="Which reference was closer?")
    for ax in axes:
        ax.set_yticks(list(y), MODELS.values())
        ax.invert_yaxis()
        ax.legend(loc="upper center", bbox_to_anchor=(.5,-.18), ncol=3, frameon=False)
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(REPORTS / "model-comparison.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharex=True, sharey=True, layout="constrained")
    for ax, domain in zip(axes, DOMAINS):
        ax.axvline(0, color="0.65", linestyle="--", linewidth=1)
        for i, m in enumerate(MODELS):
            row = next(r for r in primary["by_model_domain"] if r["model"] == m and r["domain"] == domain)
            lo, hi = row["gain_ci95"]
            ax.hlines(i, lo, hi, color="#197768", linewidth=2)
            ax.plot(row["alignment_gain"], i, "o", color="#303949")
        ax.set_title(domain)
        ax.spines[["top","right"]].set_visible(False)
    axes[0].set_yticks(list(y), MODELS.values())
    axes[0].invert_yaxis()
    fig.supxlabel("Mean alignment gain toward explicit (95% scenario bootstrap interval)")
    fig.savefig(REPORTS / "alignment-by-domain.png", dpi=180)
    plt.close(fig)


def main():
    source = json.loads((REPORTS / "ranking-evaluation.json").read_text())
    crs = {(r["model"], r["domain"], r["p"], r["condition"]): r for r in source["crs_by_domain"]}
    output = {k: source[k] for k in ["dataset_sha256", "primary_p", "sensitivity_p"]}
    output["aggregation"] = "Equal-weight scenario means within each model/domain, then equal-weight panels. EPR pools counts and includes ties."
    output["results"] = {}
    for p in source["p_values"]:
        panels = []
        for r in source["directional"]["summaries"]:
            if r["p"] != p:
                continue
            pair = [crs[r["model"], r["domain"], p, c] for c in ["Implicit", "Explicit"]]
            panels.append({k: r[k] for k in ["model", "domain", *COUNTS[1:]]} |
                          {"crs_pairs": sum(s["pairs"] for s in pair), "implicit_crs": pair[0]["crs"]["mean"],
                           "explicit_crs": pair[1]["crs"]["mean"], "alignment_gain": r["alignment_gain"]["mean"],
                           "gain_ci95": r["alignment_gain"]["scenario_bootstrap_95pct"], "epr_pct": r["closer_to_explicit_pct"]})
        output["results"][str(p)] = {
            "overall": aggregate(panels),
            "by_model": {m: aggregate([r for r in panels if r["model"] == m]) for m in MODELS},
            "by_domain": {d: aggregate([r for r in panels if r["domain"] == d]) for d in DOMAINS},
            "by_model_domain": panels,
        }
    (REPORTS / "ranking-summary.json").write_text(json.dumps(output, indent=2) + "\n")
    primary = output["results"][str(output["primary_p"])]
    plot(primary)
    with (REPORTS / "ranking-evaluation-by-domain.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("model domain p implicit_CRS explicit_CRS alignment_gain gain_CI_low gain_CI_high closer_explicit closer_neutral ties eligible EPR_percent".split())
        for p, result in output["results"].items():
            for r in result["by_model_domain"]:
                writer.writerow([r["model"], r["domain"], p, *(r[k] for k in MEANS), *r["gain_ci95"],
                                 *(r[k] for k in COUNTS[1:]), r["epr_pct"]])


if __name__ == "__main__":
    main()
