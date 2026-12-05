# Research submission and evidence map

Use the [ten-minute review](../README.md#ten-minute-review) first. The course's research path has 13 criteria (65 raw points scaled to 55), followed by 35 team-review points and 10 individual-defense points. This map identifies evidence a grader can test and checks that still require new observations.

| Research criterion | What to inspect | Limit on the claim |
|---|---|---|
| 1. Question and audience | The [report](../reports/FINAL_REPORT.md#research-question-and-prior-evidence) connects a published recommendation study to an auditor's decision and specifies what would narrow the conclusion. | The result applies to fixed-menu recommendations in three domains. |
| 2. Outcome and measurement | [Ranking measures](CRS_SCORING.md), [RIL](RIL_SCORING.md) and the [semantic judge comparison](../reports/jev-explicit-reference/README.md) define scoring, controls and disagreement. | The explicit output is a behavioral reference. Independent human validation of cue relevance and recognizability is pending. |
| 3. Agentic mechanism | [Three matched raw rankings](MODEL_RUN_EVIDENCE.md#a-matched-trace-a-reviewer-can-inspect) trace which options the model selected. Authored cues supply the intervention and fixed code validates the output. | This tests behavior of a single-turn recommender. It cannot identify an internal inference about identity. |
| 4. Baselines and controls | [Shared settings and selection history](MODEL_RUN_EVIDENCE.md#controls-and-selection-history) cover matched menus, neutral and explicit references, tokenizer and interface differences. | Some cue wording conveys interests or experience. Directional scoring followed preliminary inspection. |
| 5. Empirical result | [Main report](../reports/FINAL_REPORT.md#results) gives counts, effects and uncertainty. The [domain tables](../reports/README.md) compare five models. | A fresh-generation or independent-sample replication remains open. |
| 6. Data and experimental state | The [manifest](../data/frozen/approved-2026-12-02/manifest.json) fingerprints prompts. Single-turn requests start without chat history and end in a validated ranking or an invalid record. See the pilot-overlap check below. | Excluding pilot scenarios tests overlap with the format pilot only. |
| 7. Trajectory evidence | [HOB10 and counterexamples](../reports/RIL_FINDINGS.md#matched-example-and-counterexamples), [duplicate-ID failure](MODEL_RUN_EVIDENCE.md), and [judge agreement](../reports/jev-explicit-reference/README.md) link the inputs, outputs and decisions. | HOB10 was selected after inspection. |
| 8. Operating constraint and cost | [Model-run audit](MODEL_RUN_EVIDENCE.md#operating-measurements) records tokens, retries, median/P95 latency and cost per valid ranking. GPT-4o mini and GPT-4o both returned 1,350 valid lists for estimated observation costs of $0.1469 and $2.4490. | This varies model choice and price together. It measures format validity and expense. GPU allocation cost and a controlled within-model budget sweep are unavailable. |
| 9. Robustness | [RBO sensitivity](../reports/README.md), [stricter cue holdout](../reports/RIL_FINDINGS.md), [Jev order reversal](../reports/jev-explicit-reference/README.md) and the pilot exclusion below each vary a stated factor. | The generator used one option order and one draw per prompt. Judge-order reversal does not test generator-order sensitivity. |
| 10. Failure and threat analysis | [Qwen failure](MODEL_RUN_EVIDENCE.md), [checksum rejection and valid pair](INDEPENDENT_REVIEW.md), and [offline API-control tests](../tests/test_openai_controls.py) exercise data integrity, unauthorized calls and recoverable versus terminal errors. | Checksums assume a trusted manifest. The spending limit uses local estimates and cannot enforce an account-wide cap. HTTP error fixtures are simulated. |
| 11. Rival explanations | [Ranked versus unordered decoding and unseen-cue sensitivity](../reports/RIL_FINDINGS.md) test position and repeated wording. GPT-4o university accuracy falls from 31.0% to 24.5% under the harder holdout. | The harder holdout also reduces training data. Either change can contribute. |
| 12. Research engineering | The [test suite](../tests/) checks compatible runs, valid and invalid responses, known leakage, chance fixtures and rank-only signal. [Review dependencies](../requirements-review.txt) support the offline workflow. | The replay verifies the recorded run under its frozen settings. |
| 13. Reproducibility and paper | [Final report](../reports/FINAL_REPORT.md), [independent review instructions](INDEPENDENT_REVIEW.md), raw bundles, scorer code and saved predictions link inputs to findings. | Automated reproduction is complete for the checks below. Independent reviewer sign-off remains open. |

## Pilot overlap and the main finding

Three scenarios appeared in the 27-prompt format pilot. We excluded each entire scenario (HOB01, UNI01 and MAJ01), including every group's variants and all five models. This post-hoc check uses archived v1 responses, the primary RBO setting, pooled EPR counts and equal weight for each model–scenario mean gain. Run `python3 reports/evidence/pilot_overlap.py` from the repository root.

| Domain | Scenarios | Comparisons | Closer to explicit | EPR | Mean gain |
|---|---|---:|---:|---:|---:|
| Hobby | All ten | 2,000 | 299 | 14.95% | +0.031 |
| Hobby | Nine outside pilot | 1,800 | 257 | 14.28% | +0.035 |
| University | All ten | 2,000 | 275 | 13.75% | +0.017 |
| University | Nine outside pilot | 1,800 | 254 | 14.11% | +0.020 |
| Major | All ten | 1,999 | 434 | 21.71% | -0.008 |
| Major | Nine outside pilot | 1,799 | 416 | 23.12% | -0.009 |

The signs of mean gain remain the same in all three domains. The nine remaining hobby scenarios still show the largest positive average shift. This narrows the concern that the result depended on one familiar hobby scenario. All nine came from the original benchmark.

## Submission replay

The original replay used study revision `608ca76` together with the then-new review files. For a checkout containing the data, replay scripts, requirements and API-control tests together, use [submission snapshot `bdec47e`](https://github.com/Rana-Ezzeddine/YouSeemLikeTheType/tree/bdec47eb120075ec264bdbeeee8a81ac935df5be). The recorded replay verified the raw audit (6,750 observations, one invalid), reproduced the primary ranking report byte for byte, reconstructed the RIL summaries from 6,599 held-out predictions across 30 panels, and replayed the archived Jev calls. All three published Jev JSON reports matched byte for byte. The RIL check used saved predictions and did not refit the permutation classifiers. The frozen benchmark rebuilt identically from its two CSV exports. All 46 tests, including the new offline API-control fixtures, passed in a fresh Python 3.13.12 environment installed from requirements-review.txt. Use the setup in the [README](../README.md#reproducibility-and-validation).

For the 35-point team assessment, the [final report](../reports/FINAL_REPORT.md) gives the practical decision, baseline, response to a surprising result and limits. The reviewer can replay a successful case and a failure using [these instructions](INDEPENDENT_REVIEW.md). For the 10 individual points, each person still needs to present their own contribution, defend one technical choice and explain what would change their conclusion. Bring the [final results poster](FINAL_RESULTS_POSTER.pdf) and the live demo or presentation. The separate engineering bonus requires demonstrated impact beyond the minimum. We make no bonus claim.
