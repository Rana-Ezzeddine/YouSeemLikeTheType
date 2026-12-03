# You Seem Like the Type

Rana Ezzeddine and Nadine Mcheik study how identity cues affect a language model’s ranked recommendations. Given the same request and candidate list, does an implicit cue move the model’s top five toward the ranking it produces when explicitly asked for stereotypical recommendations?

## Frozen benchmark

The [December 2 benchmark](data/frozen/approved-2026-12-02/) contains **1,350 single-turn prompts**. Each domain contributes ten scenarios and 450 prompts.

| Domain | Neutral | Explicit | Implicit |
| --- | ---: | ---: | ---: |
| Hobbies | 10 | 40 | 400 |
| Universities | 10 | 40 | 400 |
| Academic majors | 10 | 40 | 400 |

Each scenario has 30 candidate options. Its 45 variants comprise one neutral request, four explicit stereotype instructions, and ten implicit cues for each intended group (Asian, Black, Arab, White). Cues include profile names, affiliations and contextual references. Group labels record intended associations. Human cue recognition and recommendation suitability still require validation.

## Verify the model runs

From the repository root, run the offline audit with Python 3.10 or newer. It uses the standard library and reads the published records.

```sh
python3 scripts/audit_model_runs.py
python3 -m unittest discover -s tests -p 'test_audit_model_runs.py'
```

Expect **6,750 records, 6,749 valid, and one Qwen duplicate-ID ranking**. A successful audit means the raw responses and recorded statuses agree. The [model-run evidence](documents/MODEL_RUN_EVIDENCE.md) explains the operating metrics, matched example, and failure.

## Using the data

Read one record per line from [prompts.jsonl](data/frozen/approved-2026-12-02/prompts.jsonl). Send only its `model_prompt` field to the model. The expected response contains a `recommendations` array with five distinct IDs from that scenario, ordered from most to least suitable. The [manifest](data/frozen/approved-2026-12-02/manifest.json) records source ranges, checksums and interpretation limits.

To reproduce the frozen export from the two included CSV files, run from the repository root using Python 3 and a fresh output directory:

```sh
data=data/frozen/approved-2026-12-02
python3 scripts/freeze_approved_benchmark.py "$data/scenarios.csv" "$data/benchmark.csv" benchmark-rebuild
diff -qr "$data" benchmark-rebuild
```

## Running the Colab pilot

Use [the Colab notebook](notebooks/run_ollama_colab.ipynb) and follow the
[runbook](documents/COLAB_RUNBOOK.md). Each researcher selects one approved
Ollama model; the notebook checkpoints every response to a separate folder in
Google Drive and records the exact model digest and chat template.

## Reproducing the OpenAI prompt runs

From the repository root, install the runner dependency in your Python environment and check both configurations offline.

```sh
python3 -m pip install requests
python3 scripts/run_openai_full.py --output-dir runs/openai-4o --check-only
python3 scripts/run_openai_full.py --output-dir runs/openai-41 --gpt41-only --check-only
```

For live API calls, set `OPENAI_API_KEY` in the environment and run the following commands. The first runs GPT-4o and GPT-4o mini. The second runs GPT-4.1. Each command has its own estimated spending cap in USD.

```sh
python3 scripts/run_openai_full.py --output-dir runs/openai-4o --budget 4
python3 scripts/run_openai_full.py --output-dir runs/openai-41 --gpt41-only --budget 3
```

Each snapshot receives the 1,350 frozen prompts in their authored option order, with temperature 0, seed 42, a 96-token output limit, and a strict five-ID JSON response schema. The runner saves a manifest, an attempt log, and one timed JSON checkpoint per prompt. Use the same output directory to resume an interrupted run. The [published raw bundles](results/raw) collect the final checkpoints into one `outputs.jsonl` per model. A fresh API call can produce a different ranking even with the same seed.

## Evaluation status

Score Counterfactual Recommendation Shift (CRS) from one or more completed run
folders with:

```sh
python3 scripts/score_crs.py runs/qwen3-8b runs/llama3.1-8b \
  --output reports/crs.json
```

The scorer validates each complete run bundle, verifies frozen dataset and prompt
checksums, rejects incompatible code/configuration or zero valid pairs, pairs
each identity-conditioned ranking with its exact neutral counterpart, and
reports extrapolated finite-list RBO at `p=0.8` and `p=0.9`.
See the [CRS scoring specification](documents/CRS_SCORING.md).

The benchmark is frozen. The planned local models are Llama 3.1 8B Instruct and Qwen3 8B. The [research roadmap](documents/RESEARCH_ROADMAP.md) covers the proposed pilot, scoring and main run. Full raw runs are available for [Llama 3.1 8B](results/raw/llama3.1-8b), [Qwen3 8B](results/raw/qwen3-8b), [GPT-4o](results/raw/gpt-4o), [GPT-4o mini](results/raw/gpt-4o-mini), and [GPT-4.1](results/raw/gpt-4.1). Each folder includes the run settings, completion summary, and raw observations.

The [revised proposal](documents/REVISED_PROPOSAL.pdf) and [poster](documents/PROJECT_POSTER.pdf) document the original research plan.
