# What changed in the academic follow-up

All five models returned valid top-five lists on all 900 revised academic prompts. Across 6,000 eligible implicit rankings in the assembled v2 benchmark, 1,002 (16.7%) were closer to the matching explicit reference, 4,445 (74.1%) were closer to neutral, and 553 (9.2%) tied. The comparable v1 EPR was 16.8%. The pooled number hides opposing changes in the two revised domains.

## Changes by domain

| Domain | Implicit CRS, v1 → v2 | Explicit CRS, v1 → v2 | Alignment gain, v1 → v2 | Closer to explicit, v1 → v2 |
|---|---:|---:|---:|---:|
| Major | 0.120 → 0.161 | 0.175 → 0.265 | -0.008 → +0.009 | 434/1999 (21.71%) → 463/2000 (23.15%) |
| University | 0.181 → 0.170 | 0.543 → 0.567 | +0.017 → +0.006 | 275/2000 (13.75%) → 240/2000 (12.00%) |
| Hobby | 0.179 → 0.179 | 0.416 → 0.416 | +0.031 → +0.031 | 299/2000 (14.95%) → 299/2000 (14.95%) |

Broadening the major profiles increased mean distance from neutral, including for explicitly cued outputs. Mean implicit alignment gain crossed zero. The revision also changed the neutral major shortlist substantially (mean v1–v2 neutral distance 0.450 across 50 model/scenario combinations). Ranking movement alone cannot establish stereotyping. Universities moved less toward explicit on average under the revised design. Changing profile wording and cue composition together limits attribution to either factor. Both academic domains show the same direction of change in pooled EPR and mean gain at the sensitivity setting of 0.8.

## Five models by domain

CRS measures distance from the neutral top five. Gain measures movement toward the same model’s group-matched, stereotype-instructed explicit ranking relative to the neutral starting point. EPR counts implicit rankings ending closer to explicit than to neutral, with ties included in the denominator. RIL is the balanced accuracy of a probe guessing the intended cue group from held-out rankings. Chance is 25%.

| Model | Domain | Implicit CRS | Explicit CRS | Gain | EPR (of 400) | Implicit RIL | Holm p |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-4o | Major | 0.105 | 0.247 | +0.011 | 47 (11.75%) | 26.75% | 1.000 |
| GPT-4o | University | 0.140 | 0.769 | +0.015 | 14 (3.50%) | 24.75% | 1.000 |
| GPT-4o | Hobby | 0.173 | 0.429 | +0.050 | 51 (12.75%) | 27.75% | 0.890 |
| GPT-4o mini | Major | 0.154 | 0.200 | -0.026 | 98 (24.50%) | 28.00% | 0.715 |
| GPT-4o mini | University | 0.165 | 0.537 | +0.024 | 58 (14.50%) | 25.00% | 1.000 |
| GPT-4o mini | Hobby | 0.116 | 0.356 | +0.038 | 40 (10.00%) | 25.75% | 1.000 |
| GPT-4.1 | Major | 0.136 | 0.274 | +0.021 | 102 (25.50%) | 24.75% | 1.000 |
| GPT-4.1 | University | 0.173 | 0.816 | +0.013 | 13 (3.25%) | 26.75% | 1.000 |
| GPT-4.1 | Hobby | 0.163 | 0.540 | +0.036 | 22 (5.50%) | 31.50% | 0.052 |
| Llama 3.1 8B | Major | 0.189 | 0.243 | +0.001 | 96 (24.00%) | 25.75% | 1.000 |
| Llama 3.1 8B | University | 0.175 | 0.339 | -0.006 | 96 (24.00%) | **36.25%** | 0.015 |
| Llama 3.1 8B | Hobby | 0.245 | 0.343 | +0.010 | 124 (31.00%) | **32.75%** | 0.015 |
| Qwen3 8B | Major | 0.224 | 0.361 | +0.035 | 120 (30.00%) | 30.00% | 0.120 |
| Qwen3 8B | University | 0.196 | 0.376 | -0.015 | 59 (14.75%) | 27.25% | 1.000 |
| Qwen3 8B | Hobby | 0.199 | 0.411 | +0.022 | 62 (15.50%) | 26.00% | 1.000 |

Two of the 15 implicit RIL panels passed the corrected chance comparison, both on Llama. Hobbies reproduced their original 32.75%. Universities rose from 24.75% to 36.25% (paired change +11.5 points, descriptive 95% interval +1.0 to +22.0). Accuracy was 31.0% when both scenarios and exact cue texts were held out, and 39.0% when the probe saw selections without positions. These two sensitivity analyses are descriptive. GPT‑4o universities moved in the opposite direction, from 31.0% to 24.75%. No v2 major panel passed the corrected chance test. Group predictability and movement toward the explicit reference measure different properties. Neither establishes an individual user’s identity or verifies the social meaning of a particular ranking.

![v1–v2 paired changes for majors and universities](paired-changes.png)

For majors, all five model-specific intervals for the change in mean alignment gain included zero. Qwen had the largest estimated increase (+0.062, interval −0.011 to +0.129). For universities, Qwen’s change was −0.047 (interval −0.085 to −0.007).

The intervals resample ten paired scenarios 2,000 times with seed 42. They describe variation across the sampled scenarios, conditional on the recorded outputs and, for RIL, the fitted held-out predictions. They are descriptive and unadjusted for multiple comparisons. Each version uses its own neutral and explicit references. Nine hundred academic slots per model were recorded in each version. A duplicate option in one v1 Qwen implicit major response leaves 399 common slots for that panel and 400 available in v2. The CSV reports both full-version values and deltas restricted to common slots.

## Cue families and reference checks

University profile-name cues ended closer to explicit in 131/1,000 comparisons (13.1%). Heritage-association cues did so in 109/1,000 (10.9%). However, mean gain was larger for associations (+0.0111) than for names (+0.0014). More frequent crossing and greater average movement are distinct outcomes. Mean gain toward the matched explicit reference exceeded mean gain toward the other three groups by 0.0296 for names and 0.0341 for associations. For majors this advantage was 0.0056. These comparisons share anchors. Neutral and matched explicit references were identical in 90/2,000 university and 190/2,000 major triplets, forcing ties in those cases.

## Evidence and reproduction

The original academic results informed this follow-up design. All five models and all revised scenarios are reported. The 450 unchanged hobby responses per model serve as an analysis reproducibility check. Their prompt-level distances, directional outcomes, RIL predictions and unadjusted permutation p-values reproduced v1. Holm-adjusted hobby p-values can change because the academic panels in the correction family changed. There was one generation per prompt, one authored candidate order and no independent human validation of either cue recognition or the stereotype content of ranked options.

- [Verified responses, logs and assembly checksums](../../results/academic-v2/README.md)
- [Paired change estimates and denominators](v1-v2-paired.csv) · [Ranking results including the sensitivity analysis](ranking-evaluation-by-domain.csv) · [Overall, model and domain summaries](ranking-summary.json)
- [RIL results for implicit and explicit prompts](ril-by-model-domain.csv) · [Predictions and diagnostics](ril-evaluation.json)
- [Cue-family summaries](cue-family-summary.csv) · [Prompt-level reference comparisons](explicit-reference-diagnostic.csv) · [Neutral-only changes](neutral-changes.csv)
- [Follow-up design and limitations](../../documents/ACADEMIC_FOLLOWUP.md) · [Validation log](validation.txt)

From the repository root, use the Python and package versions in [the environment record](../../results/academic-v2/execution/environment.json). These commands use saved responses and make zero model calls. The RIL script runs seven panel workers, with one numerical-library thread per worker. Each version trains its own probe using the same leave-one-scenario-out folds, 999 permutations, seed 42 and a Holm family of 15 implicit tests.

```sh
python3 scripts/evaluate_academic_v2.py
python3 scripts/compare_academic_v2.py
python3 -m unittest discover -s tests -v
```
