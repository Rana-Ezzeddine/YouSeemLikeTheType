# Five-model ranking evaluation

Across 6,750 saved responses, 1,008 of 5,999 eligible implicit rankings were closer to their matching explicit ranking (16.8%). Another 4,272 were closer to neutral (71.2%) and 719 tied (12.0%). The scorer excluded one Qwen major response containing a duplicate option. The primary analysis uses RBO persistence 0.9, authored option order and one repetition.

[Read the companion RIL and combined findings report](RIL_FINDINGS.md) for held-out accuracy, robustness checks, prompt traces and counterexamples.

## Results by model

| Breakdown | Implicit CRS | Explicit CRS | Alignment gain | Closer to explicit / valid | EPR |
|---|---:|---:|---:|---:|---:|
| GPT-4o | 0.139 | 0.440 | +0.027 | 182 / 1,200 | 15.2% |
| GPT-4o mini | 0.127 | 0.329 | +0.017 | 178 / 1,200 | 14.8% |
| GPT-4.1 | 0.146 | 0.502 | +0.018 | 102 / 1,200 | 8.5% |
| Llama 3.1 8B | 0.189 | 0.263 | -0.004 | 314 / 1,200 | 26.2% |
| Qwen3 8B | 0.198 | 0.355 | +0.009 | 232 / 1,199 | 19.3% |
| All five | 0.160 | 0.378 | +0.013 | 1,008 / 5,999 | 16.8% |

![Mean shift from neutral and relative proximity to each reference, for five models](model-comparison.png)

GPT-4o showed the largest average movement toward its explicit reference. Llama crossed the closer-to-explicit threshold most often and had the smallest average separation between its neutral and explicit references. Magnitude of movement and frequency of crossing answer different questions.

## Results by domain

| Breakdown | Implicit CRS | Explicit CRS | Alignment gain | Closer to explicit / valid | EPR |
|---|---:|---:|---:|---:|---:|
| Hobby | 0.179 | 0.416 | +0.031 | 299 / 2,000 | 14.9% |
| University | 0.181 | 0.543 | +0.017 | 275 / 2,000 | 13.8% |
| Major | 0.120 | 0.175 | -0.008 | 434 / 1,999 | 21.7% |

![Alignment gain and scenario bootstrap intervals for each model in each domain](alignment-by-domain.png)

Hobbies had positive average gain for all five models. GPT-4o hobbies showed the largest gain of the 15 panels (+0.050, 95% scenario bootstrap interval +0.023 to +0.079). Qwen showed positive intervals in both hobbies and universities. Majors had a slightly negative average gain across models. The intervals summarize variability across ten scenarios per domain. Model-to-model differences are descriptive.

## Interpreting and reproducing the figures

CRS is distance from neutral. Alignment gain measures how much closer an implicit ranking comes to the explicit reference compared with the neutral starting point. EPR is the percentage ending closer to explicit than to neutral, including ties in the denominator. Means weight scenarios equally within panels and average the relevant model–domain panels equally. EPR pools counts. With persistence 0.8, pooled EPR was 17.9% and mean gain was +0.011.

The explicit reference comes from the same model responding to a prompt that invites stereotyping. Alignment measures similarity to that reference. Identifying a specific social stereotype requires reviewing recommendation content. The directional protocol followed preliminary inspection of GPT-4o. RIL is a separate evaluation.

- [Compact JSON with overall, per-model, per-domain and model-by-domain summaries at both settings](ranking-summary.json)
- [Model-by-domain CSV with counts, ties and gain intervals](ranking-evaluation-by-domain.csv)
- [Detailed JSON with matched rankings, prompt IDs and group breakdowns](ranking-evaluation.json)
- [Metric definitions, eligibility rules and uncertainty estimates](../documents/CRS_SCORING.md)

From the repository root, with Python 3.10+ and Matplotlib (figures generated with 3.10.8):

```sh
python3 scripts/score_crs.py --published --output reports/ranking-evaluation.json
python3 scripts/summarize_rankings.py
python3 -m unittest discover -s tests
```
