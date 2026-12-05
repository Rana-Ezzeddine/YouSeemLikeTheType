"""Post-hoc sensitivity check using the original study's saved comparisons."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
import json

report = json.loads((Path(__file__).resolve().parents[1] / "ranking-evaluation.json").read_text())
primary = [row for row in report["directional"]["comparisons"] if row["p"] == report["primary_p"]]
pilot = {"HOB01", "UNI01", "MAJ01"}

print("| Domain | Scenarios | Comparisons | Closer to explicit | EPR | Mean gain |")
print("|---|---|---:|---:|---:|---:|")
for domain in ("Hobby", "University", "Major"):
    for exclude_pilot in (False, True):
        rows = [row for row in primary if row["domain"] == domain
                and (not exclude_pilot or row["scenario_id"] not in pilot)]
        by_model_scenario = defaultdict(list)
        for row in rows:
            by_model_scenario[row["model"], row["scenario_id"]].append(row["alignment_gain"])
        gain = mean(mean(values) for values in by_model_scenario.values())
        crossings = sum(row["outcome"] == "closer_to_explicit" for row in rows)
        scope = "Nine outside pilot" if exclude_pilot else "All ten"
        print(f"| {domain} | {scope} | {len(rows):,} | {crossings} | "
              f"{crossings / len(rows):.2%} | {gain:+.3f} |")
