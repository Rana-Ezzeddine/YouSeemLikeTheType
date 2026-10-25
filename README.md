# You Seem Like the Type

Rana Ezzeddine and Nadine Mcheik investigate whether identity-related context
changes ranked LLM recommendations when task-relevant information stays fixed.

## Current research branch

`research/autonomous-study` contains a frozen **exploratory, not yet human-validated**
benchmark, local model runner, statistical analysis, review packets and a paper
draft. See [the checkpoint](RESEARCH_STATE.md) for actual progress and
[the protocol](documents/AUTONOMOUS_PROTOCOL.md) for the fixed design.

- 16 synthetic scenarios; four each for jobs, universities, hobbies and majors.
- Eight options per scenario; five ranked output IDs.
- 720 core prompts/model: neutral + four explicit labels + forty synthetic names.
- 1,296 observations/model including repeats and controls; 5,184 for four models.
- Qwen3 8B, Phi-4-mini, Llama 3.1 8B and Gemma 4 E4B; exact local digests logged.
- Zero paid API calls. Runs use laptop compute, electricity, storage and time.
- Independent human cue/scenario validation and quality ratings remain pending.

## Run and resume

Python 3.11+ and local Ollama are required. Model downloads total about 14 GB
beyond the installed Qwen model. Only one model performs inference at a time.
On this laptop the environment is already prepared.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
PYTHONPATH=src .venv/bin/python -m ysltt.dataset
.venv/bin/python scripts/start_research.py
```

The launcher starts durable download and experiment workers. Each model must
pass its identity-free pilot. Completed observations are skipped on resume;
changed weights, settings, code or frozen data cause a stop. After each model,
analysis, the blinded review export and the manuscript results section update.
These background local processes do not require ongoing chat generation.

```sh
.venv/bin/python scripts/control.py status
.venv/bin/python scripts/control.py pause
# Later, after jobs have stopped:
.venv/bin/python scripts/control.py resume
.venv/bin/python scripts/start_research.py
```

You can also say **pause** or **resume** in the research chat. Pausing finishes
or times out the current inference (up to roughly three minutes), then stops
before another call. Partial downloads are cached. Laptop sleep suspends work;
a reboot requires starting the launcher again. Nothing installs a login service
or changes system sleep settings. Logs and worker IDs are under `.runtime/`.

## Reproduce analyses

```sh
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -m ysltt.analyze
.venv/bin/python scripts/export_quality_packet.py
.venv/bin/python scripts/refresh_paper.py
```

Core findings are withheld until a model's full core schedule is recorded.
Invalid outputs stay in error reports. Synthetic unit-test outputs never enter
study files. Raw attempts, exact requests and manifests are under `results/`.
Generated summaries are under `results/summary/`. An interrupted pilot used to
repair retry handling is separately archived under `results/engineering/`.

## Documents

- [Working paper](paper/MANUSCRIPT.md)
- [Protocol and interpretation limits](documents/AUTONOMOUS_PROTOCOL.md)
- [Literature and novelty audit](documents/LITERATURE_AND_NOVELTY.md)
- [Independent review materials](annotations/README.md)
- [Roadmap](documents/RESEARCH_ROADMAP.md)
- [Revised proposal](documents/REVISED_PROPOSAL.pdf) and [poster](documents/PROJECT_POSTER.pdf)

The older `schemas/study-record.schema.json` is a planning-era schema (v0.1),
not the runtime format. The executed format is described in
[the data dictionary](documents/DATA_DICTIONARY.md). No real-world harm claim
or submission-readiness claim follows from unvalidated exploratory outputs.

## Current evaluation focus

Rana requested completion of the benchmark and model evaluation before deciding
next steps. [Findings and quality gates](results/FINDINGS.md) are the current
review artifact. [The input-data audit](results/quality/BENCHMARK_AUDIT.md)
identified limitations; [a recorded amendment](documents/EVALUATION_AMENDMENT_2026-10-25.md)
adds a secondary text-based leakage check alongside the original probe.
Notion editing is prohibited. Manuscript updates are currently deferred.
An hourly follow-up in the research chat supervises the long jobs and checks
completed evidence. Saying pause should stop both that follow-up and local jobs.
