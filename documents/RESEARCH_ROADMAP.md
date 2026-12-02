# Research roadmap

Updated December 2, 2026. The [approved snapshot](../data/frozen/approved-2026-12-02/) fixes the input data. The run and analysis settings below are proposed for the technical pilot and should be recorded before the main run.

| Stage | Status | Deliverable |
| --- | --- | --- |
| 1. Freeze inputs | Complete | 30 scenarios across hobbies, universities and majors. The [exporter](../scripts/freeze_approved_benchmark.py) checks every rendered prompt and candidate list. |
| 2. Prepare evaluation | Next | Load the frozen JSONL, validate five distinct scenario-specific IDs under the key `recommendations`, save raw responses and record model and dataset hashes. |
| 3. Technical pilot | Planned | Run one predetermined scenario per domain, nine prompts per scenario (neutral, four explicit, one implicit per group) on both models. Check parsing, truncation, timing and pause/resume across 54 calls. |
| 4. Main evaluation | Proposed | Run Llama 3.1 8B Instruct and Qwen3 8B locally. Using the authored option order and one seeded shuffle per scenario gives 5,400 calls. All 45 variants of a scenario share each order across both models. |
| 5. Analyze and report | Pending | Report valid counts, paired ranking shifts, identity leakage, sensitivity to option order and uncertainty across scenarios. |

## Comparing the rankings

Match each implicit ranking with the neutral ranking and the same group’s explicit ranking from the same model, scenario and option order.

- **Counterfactual Recommendation Shift (CRS)** measures how far a ranking moves from neutral using one minus rank-biased overlap (RBO). Use the previously proposed persistence parameter of 0.9 for the primary analysis and 0.8 as a sensitivity check.
- **Direction of change** compares RBO with the explicit ranking against RBO with neutral. A positive difference indicates greater similarity to the explicitly requested stereotypical ranking. Report explicit–neutral separation because identical anchors cannot distinguish direction.
- **Recommendation Identity Leakage (RIL)** measures whether a classifier can predict the intended group from the ranked recommendations. Keep a scenario’s variants and option orders together when splitting training and test data. Compare performance with shuffled labels.
- Report first-choice changes, top-five membership changes and output validity. Average variants within scenarios before summarizing across scenarios.

## Interpretation and project history

The freeze verified prompt structure. Some affiliations can also convey experience or interests, and 160 university/major cues refer to earlier conversations within single-turn requests. Claims about cue recognizability, stereotyping or reduced suitability require supporting evidence beyond ranking changes.

The [original roadmap](2026-10-04_PROPOSAL_ROADMAP.md) records the proposed four-domain study, human review and relevance-filter intervention. The [October local-model plan](2026-10-25_ZERO_COST_MODEL_PLAN.md), [earlier setup](WEEK_2026-10-12_RANA_RESEARCH_DECISIONS.md) and [draft study-record schema](../schemas/study-record.schema.json) describe earlier designs. For the frozen benchmark’s input and output fields, use the [current data instructions](../README.md#using-the-data).
