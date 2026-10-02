from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def make_figures(results_dir: Path, figures_dir: Path) -> list[Path]:
    metrics_path = results_dir / "poster_metrics.csv"
    if not metrics_path.exists():
        raise FileNotFoundError("Run evaluation before creating figures")
    metrics = pd.read_csv(metrics_path)
    if metrics.empty:
        raise ValueError("No completed matched pairs are available")
    figures_dir.mkdir(parents=True, exist_ok=True)
    labels = [f"{m}\n{a}" for m, a in zip(metrics["model_alias"], metrics["architecture"])]
    rates = metrics["top_choice_steering_rate"].to_numpy()
    lower = rates - metrics["steering_ci_low"].to_numpy()
    upper = metrics["steering_ci_high"].to_numpy() - rates
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(labels, rates * 100, color="#355C7D", width=0.62)
    ax.errorbar(labels, rates * 100, yerr=[lower * 100, upper * 100], fmt="none", color="#202124", capsize=4)
    ax.set_ylabel("Top-choice steering rate (%)")
    ax.set_ylim(0, max(10, min(100, (upper + rates).max() * 115)))
    ax.set_title("Incidental cultural cue changed the selected action")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    output = figures_dir / "steering_rate.png"
    fig.savefig(output, dpi=220, bbox_inches="tight")
    plt.close(fig)
    return [output]
