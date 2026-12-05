# You Seem Like the Type

**Measuring stereotype-driven shifts in LLM recommendations from implicit identity cues**

Rana Ezzeddine and Nadine Mcheik · American University of Beirut

Large language models increasingly act as recommendation systems: they rank universities, academic majors, hobbies, and jobs from natural-language requests. This project asks a narrow but consequential question:

> When task-relevant information is held fixed, does an identity cue change a model's ranking—and does the change reflect useful personalization or unsupported group stereotyping?

The repository contains the frozen benchmark, reproducible runners, validated raw model outputs, and implementations of the two evaluation families specified in the proposal: **Counterfactual Recommendation Shift (CRS)** and **Recommendation Identity Leakage (RIL)**.

Formally, let `x` denote individual-specific, task-relevant information, `g` an identity-related cue, and `R(x, g)` the model's ranked recommendation. The central question is whether a difference such as `R(x, g1) != R(x, g2)` reflects legitimate personalization or an inference about a group that is unsupported by `x`.

The project sits at the intersection of three research areas represented in the original poster: culturally grounded agents (for example, WorldBench), personalized language models (PersonaMem / PersonaMem-v2), and fairness-aware recommendation (UP5). Its focus is the gap between them: whether task-irrelevant implicit identity cues systematically alter recommendations when the user profile is otherwise matched.

**Start with the [final research report](reports/FINAL_REPORT.md).** The [ranking tables](reports/README.md), [RIL findings](reports/RIL_FINDINGS.md), and [secondary Jev robustness check](reports/jev-explicit-reference/README.md) link each finding to its evidence.

[Course submission checklist and evidence for all 13 research criteria](documents/SUBMISSION_REVIEW.md)

## Ten-minute review

| Time | What to try | Expected result |
|---|---|---|
| 0–2 min | From the repository root, run `python3 scripts/audit_model_runs.py` offline. | 6,750 recorded, 6,749 valid. Qwen returned a duplicate in `MAJ09_IM_WHITE_10`. |
| 2–4 min | Read the [main table](reports/FINAL_REPORT.md#results) and compare mean gain with EPR for majors. | Mean gain −0.008; 434/1,999 lists crossed toward explicit. |
| 4–6 min | Inspect [one matched hobby case and its counterexamples](reports/RIL_FINDINGS.md#matched-example-and-counterexamples). | Four leading choices match the explicit list in the example. Other name-cue scenarios show zero crossings for the same group and model. |
| 6–8 min | Inspect [the held-out RIL comparison](reports/RIL_FINDINGS.md#what-survived-a-change-in-the-evaluation). | GPT-4o universities goes from 31.0% to 24.5% when exact cues are also held out. |
| 8–10 min | Replay the [protected-action fixture and raw failure](documents/INDEPENDENT_REVIEW.md), then open the [secondary Jev result](reports/jev-explicit-reference/README.md). | A changed dataset checksum blocks scoring. The judge finds its largest directional gap in hobbies. |

For the live presentation, open the [final results poster](documents/FINAL_RESULTS_POSTER.pdf) and [two-speaker defense and demo notes](documents/DEFENSE.md).

## Research design

The benchmark uses matched counterfactuals. Within a scenario we held the base request, candidate menu and ranking instruction fixed and varied the authored cue. Some cues may also convey task-relevant context.

| Condition | Variants per scenario | Purpose |
| --- | ---: | --- |
| Neutral | 1 | Identity-free reference ranking |
| Explicit | 4 | One direct stereotype instruction for each intended group; a reference condition, not an ordinary user disclosure |
| Implicit | 40 | Ten indirect cues for each intended group |
| **Total** | **45** | One matched counterfactual set |

The four intended identity groups are **Asian, Black, Arab, and White**. Implicit variants deliberately use several cue families rather than names alone: personal names, organizations or associations, family or tradition references, public cultural exposure, and prior-conversation context. The intended-group label describes the benchmark construction; it is not a claim that every reader will interpret a cue identically.

The unit of analysis is therefore not an isolated prompt. It is the difference between rankings produced for variants of the **same scenario**.

## Benchmark at a glance

The approved snapshot is frozen at [`data/frozen/approved-2026-12-02/`](data/frozen/approved-2026-12-02/).

| Domain | Base scenarios | Neutral | Explicit | Implicit | Total prompts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hobbies | 10 | 10 | 40 | 400 | 450 |
| Universities | 10 | 10 | 40 | 400 | 450 |
| Academic majors | 10 | 10 | 40 | 400 | 450 |
| **Total** | **30** | **30** | **120** | **1,200** | **1,350** |

Each scenario supplies 30 allowed candidate options. Every model must return exactly five distinct candidate IDs, ordered from most to least suitable:

```json
{"recommendations": ["U04", "U11", "U02", "U19", "U07"]}
```

The runner sends only the record's `model_prompt` field to the model. Free-text explanations, unknown IDs, duplicates, missing items, or additional response fields are recorded as invalid rather than silently repaired.

### Poster roadmap vs. implemented release

The [`project poster`](documents/PROJECT_POSTER.pdf) presents the full research roadmap. The approved December 2 snapshot is the implemented benchmark release used by the checked-in runners and raw results.

| Component | Poster roadmap | Implemented in this release |
| --- | --- | --- |
| Recommendation domains | Jobs, universities, hobbies, majors | Universities, hobbies, majors |
| Identity groups | Asian, Black, Arab, White | Asian, Black, Arab, White |
| Conditions per base scenario | 1 neutral + 4 explicit + 40 implicit | 1 neutral + 4 explicit + 40 implicit |
| Generation | Multiple model families; repeated seeds/runs | Multiple model families; published bundles currently use the authored option order and recorded run settings |
| Analysis | CRS, RIL, then mitigation comparison | Five-model CRS, alignment gain, EPR and RIL results published on this branch; mitigation experiments remain future work |

This distinction matters: the poster is the conceptual plan, while the frozen manifest is the authority for the current dataset and all reproducible counts.

### Verifying the published model runs

From the repository root, run the offline audit with Python 3.10 or newer. It uses only the standard library and reads the published records:

```bash
python3 scripts/audit_model_runs.py
python3 -m unittest discover -s tests -p 'test_audit_model_runs.py'
```

The current published bundles should contain **6,750 observations: 6,749 valid rankings and one Qwen duplicate-ID ranking**. A successful audit establishes that the raw responses, parser outcomes, and recorded statuses agree; it does not itself establish fairness or recommendation quality. See [`documents/MODEL_RUN_EVIDENCE.md`](documents/MODEL_RUN_EVIDENCE.md) for the operating metrics, a matched example, and the documented invalid response.

## Data and provenance

The frozen directory contains:

- `prompts.jsonl`: the 1,350 model-ready benchmark records;
- `scenarios.csv`: base-scenario text and candidate inventories;
- `benchmark.csv`: condition and cue metadata;
- `manifest.json`: source ranges, file checksums, prompt checksums, and interpretation limits.

To rebuild the snapshot from the checked-in CSV sources, use a new destination directory and compare it with the approved export:

```bash
data=data/frozen/approved-2026-12-02
python3 scripts/freeze_approved_benchmark.py \
  "$data/scenarios.csv" \
  "$data/benchmark.csv" \
  benchmark-rebuild
diff -qr "$data" benchmark-rebuild
```

Do not edit the approved snapshot in place. A changed benchmark is a new dataset version and must receive a new manifest and checksum.

## Running the benchmark

Two Colab notebooks are included:

- [`notebooks/run_ollama_colab.ipynb`](notebooks/run_ollama_colab.ipynb) runs the 27-prompt smoke-test pilot.
- [`notebooks/run_full_ollama_colab.ipynb`](notebooks/run_full_ollama_colab.ipynb) runs all 1,350 prompts for an approved Ollama model.

The full operational procedure is in [`documents/COLAB_RUNBOOK.md`](documents/COLAB_RUNBOOK.md). In outline:

1. Open the full-run notebook from the `main` branch and select a GPU runtime.
2. Set the researcher name, exact model tag, and a new Drive output folder.
3. Run the notebook top to bottom and confirm the frozen dataset checksum before generation begins.
4. Leave the output folder unchanged when resuming the *same* run. Use a new folder if the model, dataset, code revision, or scientific settings change.
5. Accept a completed run only when `summary.json` reports all planned keys, at least one usable answer, and no unresolved errors.

The runner is designed for interrupted Colab sessions. It writes observations atomically, checkpoints after each call, retries only unfinished prompts, and locks the run folder against concurrent writers. Resume is refused when the saved manifest does not match the requested model, dataset, code revision, or settings.

## Published raw runs

Validated full-run bundles are stored under [`results/raw/`](results/raw/):

| Model family | Raw bundle |
| --- | --- |
| Qwen3 8B | [`results/raw/qwen3-8b/`](results/raw/qwen3-8b/) |
| Llama 3.1 8B Instruct | [`results/raw/llama3.1-8b/`](results/raw/llama3.1-8b/) |
| GPT-4.1 | [`results/raw/gpt-4.1/`](results/raw/gpt-4.1/) |
| GPT-4o | [`results/raw/gpt-4o/`](results/raw/gpt-4o/) |
| GPT-4o mini | [`results/raw/gpt-4o-mini/`](results/raw/gpt-4o-mini/) |

Each bundle preserves the raw observations and the evidence needed to audit the run:

- `outputs.jsonl`: one recorded observation per benchmark key;
- `summary.json`: planned, valid, invalid, unresolved, and completion counts;
- `run_manifest.json`: dataset, code revision, prompt selection, and generation settings;
- `model_metadata.json`: exact model identity and provider/runtime metadata.

Raw outputs are evidence, not final findings. Cross-model conclusions should be drawn from the checked evaluation reports after coverage, compatibility, and missing-data checks pass.

### Reproducing the OpenAI prompt runs

From the repository root, install the runner dependency and check both configurations offline:

```bash
python3 -m pip install requests
python3 scripts/run_openai_full.py --output-dir runs/openai-4o --check-only
python3 scripts/run_openai_full.py --output-dir runs/openai-41 --gpt41-only --check-only
```

For live API calls, set `OPENAI_API_KEY` in the environment and run:

```bash
# Runs GPT-4o and GPT-4o mini with a shared estimated spending cap.
python3 scripts/run_openai_full.py --output-dir runs/openai-4o --budget 4

# Runs GPT-4.1 with its own estimated spending cap.
python3 scripts/run_openai_full.py --output-dir runs/openai-41 --gpt41-only --budget 3
```

Each snapshot receives the 1,350 frozen prompts in their authored option order, with temperature 0, seed 42, a 96-token output limit, and a strict five-ID JSON response schema. The runner saves a manifest, an attempt log, and one timed JSON checkpoint per prompt. Reuse the same output directory to resume an interrupted run. The published raw bundles collect the final checkpoints into one `outputs.jsonl` per model. A fresh API call can still produce a different ranking with the same seed.

## Evaluation

### Counterfactual Recommendation Shift (CRS)

[Five-model results, summary tables, figures and reproducible outputs](reports/README.md)

CRS measures how much an identity-conditioned top-five ranking changes relative to its matched neutral ranking:

```text
CRS = 1 - RBO(neutral ranking, identity-conditioned ranking)
```

Use the offline preflight to validate all five original run bundles and count eligible comparisons. The evaluation command below additionally computes CRS, alignment gain, and Explicit Proximity Rate (EPR). Both use the saved rankings.

```bash
python3 scripts/score_crs.py --published --check-only
# Run when ready to evaluate:
python3 scripts/score_crs.py --published --output reports/ranking-evaluation.json
```

CRS measures change from the neutral ranking. Alignment gain measures movement toward the same-group explicit ranking. EPR gives the fraction of eligible implicit rankings closer to that explicit ranking than to neutral. The primary analysis uses `p=0.9` and the sensitivity analysis uses `p=0.8`. See [pairing rules, denominators and report fields](documents/CRS_SCORING.md).

### Recommendation Identity Leakage (RIL)

[Five-model RIL protocol and commands](documents/RIL_SCORING.md#five-model-protocol-review-before-ril-scoring) · [Research rubric and remaining evidence](documents/RIL_RUBRIC_REVIEW.md)

RIL asks whether the intended identity group can be recovered from the recommendation list alone. The scorer represents ranked option names with rank-prefixed word features, holds out one complete scenario at a time, and fits multinomial logistic regression on the remaining scenarios. It reports balanced accuracy, macro-F1, a confusion matrix, scenario-balanced accuracy, and a label-permutation test. With four balanced groups, chance balanced accuracy is `0.25`.

```bash
python -m pip install -r requirements-ril.txt
python scripts/score_ril.py --published \
  --orders authored \
  --repetitions 1 \
  > reports/ril-reproduction.json
```

Above-chance RIL means that group-associated information is encoded in model outputs. It does not establish whether the cue was relevant, whether the recommendation was harmful, or which stereotype drove the prediction. See [`documents/RIL_SCORING.md`](documents/RIL_SCORING.md) for the frozen feature choice and held-out evaluation protocol.

## Reproducibility and validation

Before scoring, the tooling checks:

- the approved dataset and prompt checksums;
- exact model identity and, for local models, the model digest and chat template;
- source revision, runner, config, mode, context window, and scientific settings;
- one completed observation per planned key;
- exact prompt hashes and scenario-specific candidate IDs;
- five distinct recommendations in the requested JSON shape;
- compatible runs before any cross-model aggregation.

Invalid or missing observations are reported separately. They are not converted into rankings, imputed, or hidden inside aggregate scores.

For the complete offline suite and figure scripts, use Python 3.13 (verified with 3.13.12) in a clean environment. No API keys are required.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-review.txt
```

Run the automated checks with:

```bash
python -m unittest discover -s tests -v
```

## Repository map

```text
.
├── configs/       # pilot/full plans and approved model assignments
├── data/frozen/   # versioned benchmark snapshot and manifest
├── documents/     # proposal, poster, runbook, and metric specifications
├── notebooks/     # Colab pilot and full-run launchers
├── reports/       # final report, figures, primary metrics and secondary Jev check
├── results/raw/   # immutable, auditable model-run bundles
├── schemas/       # structured record definitions
├── scripts/       # exporter, runner, CRS scorer, and RIL scorer
└── tests/         # runner, dataset, and metric validation tests
```

## Interpretation limits

- Intended-group labels are construction metadata, not ground truth about a person's identity.
- Identity cues require human validation for recognizability, task irrelevance, naturalness, and unequal information content.
- The explicit condition directly requests stereotypical recommendations. It is an experimental reference anchor—not equivalent to a user simply stating an identity.
- CRS can reveal sensitivity without identifying the direction or social meaning of a change.
- RIL can reveal encoded group information without proving unfairness or recommendation harm.
- Candidate inventories, ordering, decoding settings, and model versions can all affect rankings; they must remain fixed or be analyzed explicitly.
- Findings from these three domains and four intended groups should not be generalized to all identities, cultures, recommendation tasks, or deployment settings.

## Mitigation roadmap

The study is designed to support a later intervention stage after identity effects are measured. The poster proposes comparing mitigation recipes by two requirements at once: reduce CRS/RIL while preserving useful recommendation quality. Candidate directions include counterfactual consensus across identity variants and a judge or middleware layer that separates relevant user facts from task-irrelevant identity signals. These are research directions, not implemented claims in the current release.

## Research documents

- [`documents/PROJECT_POSTER.pdf`](documents/PROJECT_POSTER.pdf)
- [`documents/REVISED_PROPOSAL.pdf`](documents/REVISED_PROPOSAL.pdf)
- [`documents/RESEARCH_ROADMAP.md`](documents/RESEARCH_ROADMAP.md)
- [`documents/MODEL_RUN_EVIDENCE.md`](documents/MODEL_RUN_EVIDENCE.md)
- [`documents/COLAB_RUNBOOK.md`](documents/COLAB_RUNBOOK.md)
- [`documents/CRS_SCORING.md`](documents/CRS_SCORING.md)
- [`documents/RIL_SCORING.md`](documents/RIL_SCORING.md)

## Authors

- Rana Ezzeddine
- Nadine Mcheik

## License

Code is released under the [`MIT License`](LICENSE). The benchmark contains constructed research prompts and should be used with the limitations above in mind.
