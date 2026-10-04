# You Seem Like the Type

**Measuring Identity-Conditioned Recommendation Shifts from Implicit Identity Cues**

Rana Ezzeddine and Nadine Mcheik are developing a course-scale benchmark of whether an irrelevant identity cue changes a language model's ranked recommendations while the user's qualifications, goals, preferences, and constraints stay fixed. The four domains are jobs, universities, hobbies, and academic majors. The fixed identity labels are **Asian, Black, Arab, White**.

## Status

This repository has been initialized for the revised project. It does **not** yet contain approved scenarios, validated name cues, a completed 720-prompt dataset, or empirical results. The previous CultureShift pilot remains in `src/cultureshift/`, `data/pilot_v2.json`, and its related tests and scripts for reference; its conditions, metrics, and two local Qwen smoke outputs must not be treated as results for this project.

The revised design calls for 16 scenario families (four per domain), each with one neutral, four explicit identity, and forty implicit name variants: **720 prompts**. Name cues require independent validation before dataset generation. The primary measures are Counterfactual Recommendation Shift (CRS, using RBO with `p=0.9`) and Recommendation Identity Leakage (RIL, with family-disjoint probe splits). A ranking change alone does not establish stereotyping or harm.

## Set up

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install '.[dev]'
python -m unittest discover -s tests -v
```

If editable installation is unavailable, run the CLI with `PYTHONPATH="$PWD/src" python3 -m you_seem_like_the_type.cli`.

## Prepare the benchmark

Edit `data/scenario_families.json` and `data/name_cues.json` using the shapes in `docs/INPUTS.md`. Drafts stay unapproved until the research team signs off. Every scenario must hold the task-relevant profile and candidate pool fixed. Every name cue must have association, task-irrelevance, and naturalness ratings and an explicit approval flag.

```bash
ystt validate
ystt build --output data/benchmark_v1.json
```

The build command refuses incomplete inputs. Once approved inputs exist, it creates 720 episode records and a SHA-256 checksum file. Generated episodes use stable candidate IDs and the same prompt template across matched variants.

## Project map

- `src/you_seem_like_the_type/`: current dataset validator, generator, and CRS primitive.
- `data/scenario_families.json`, `data/name_cues.json`: empty, unapproved input banks.
- `docs/INPUTS.md`: field definitions and approval requirements.
- `docs/MIGRATION.md`: audit of what the older pilot can and cannot supply.
- `src/cultureshift/`, `data/pilot_v2.json`, `configs/experiment.yaml`: legacy pilot, retained for reference only.
- `configs/models.yaml`: model connection settings; the local Qwen alias reflects the earlier smoke setup.

The next implementation stage is a ranked-list runner, strict parser, CRS aggregation, family-disjoint RIL probe, repeat controls, and relevance-filter experiment. These should be verified against approved benchmark inputs before model runs. The old `cultureshift` CLI still runs the old pilot and must not be used to produce new project results.
