# Research checkpoint

Updated: 25 October 2026. Branch: `research/autonomous-study`.
Status: **real local experiments running; project not complete**.
Budget: $0 paid APIs/services. Deadline: 30 November 2026.

## What exists

- Frozen exploratory v1: 16 scenarios, 40 synthetic names, four explicit cues,
  720 core prompts and 1,296 scheduled observations per model.
- Sequential local runner with strict parsing, exact request/response logs,
  immutable model/dataset/code manifests, one transport retry, pause and resume.
- CRS, family bootstrap intervals, prompt controls, repeat agreement, fit rubric,
  family-held-out RIL with name-level permutations and sensitivity tables.
- Independent-review packets (blank), focused literature audit, full manuscript
  draft; generated results update only from actual completed core runs.
- 22 automated tests, including full analysis on temporary synthetic fixtures,
  probe positive/negative controls, integrity, parser and interruption recovery.

## Live jobs and progress

The durable launcher started a downloader and a research orchestrator. Consult
`.runtime/orchestration.json`, `.runtime/research.log`, `.runtime/downloads.log`
and `results/*/*-summary.json` for exact current status. PIDs are in `.runtime/`.
Do not infer completion from this static checkpoint.

Two engineering passes (10 and 12 prompts, all valid; medians 16.62 and 16.11
seconds) tested retry handling and an actual cooperative pause. Both are
preserved under `results/engineering/` and excluded from study analysis.
The final Qwen pilot passed 20/20 with a median of 13.99 seconds. Its 1,296
study observations are running. Twenty-two tests now pass, including a secondary
lexical-probe check added after the input-data quality audit. The remaining
models are downloading sequentially. Their feasibility and study runs follow automatically.
No completed core model run or study effect estimate exists at this checkpoint.

## Pause

If Rana says pause, run `.venv/bin/python scripts/control.py pause`, then verify
the inference and downloader stop after the current request/chunk (an inference
can take up to the 180-second timeout). Inspect worker PIDs/logs; do not kill
unrelated laptop processes. Stop any ongoing analysis worker if needed, recording
that analysis can safely be rebuilt. Summarize exact counts, commit completed
artifacts and keep the pause flag set. Do not restart until asked to resume.

## Resume

1. Read this file, the protocol and Git status. Preserve untracked `README 2.md`.
2. Check existing worker processes first; never create a duplicate job.
3. Run `.venv/bin/python scripts/control.py resume`, then
   `.venv/bin/python scripts/start_research.py` from the repository root.
4. Completed observations are skipped. A changed execution-code hash, data,
   settings, runtime or model digest causes a deliberate stop. Do not bypass it;
   preserve the previous run and document any necessary new-version amendment.
5. After completed models, inspect `results/summary/RESULTS.md`, figures, full
   error/analysis reports and `results/FINDINGS.md`; verify generated conclusions.
   Current scope is data and evaluation. `.runtime/EVALUATION_ONLY` defers
   automated manuscript edits; leave it set until Rana changes scope.
6. Commit/push completed outputs as appropriate. **Do not edit Notion:** Rana
   explicitly requested that all Notion editing stop. This applies to future
   resumes as well. Report progress in chat and local/GitHub artifacts only.
   The background pipeline updates local files, not GitHub automatically.

Laptop sleep suspends local work. Reboot requires relaunch. No paid fallback, system sleep changes or login service has been installed.
An hourly thread follow-up now supervises this authorized evaluation work; see below.
Local background inference does not require ongoing Codex chat generation.

## Human work / scientific gaps still open

No independent cue/scenario validation or human quality ratings. The v1 name
associations and rubric are authored assumptions, not verified demographic facts.
The structured filter equals oracle removal here; its result is an engineering
check, not a general debiasing claim. The sixteen scenarios are small and synthetic.
See documents/LITERATURE_AND_NOVELTY.md for the substantive publication gaps.
The paper needs completed experiments, independent review and final author
approval before submission. More compute alone does not close these gaps.

## Continuing evaluation authorization and follow-up

Rana explicitly requested continued benchmark construction, model testing,
evaluation and findings, followed by a decision together about next steps.
Do not move into submission, publishing or a new direction before that decision.
Never edit Notion. Zero paid API spending remains in force.

Hourly thread heartbeat: `continue-benchmark-and-model-evaluation` (ACTIVE when
created). It inspects existing jobs, repairs justified failures, checks completed
analyses and continues this work; no duplicate model runners. Stay quiet on
unchanged progress. On a user pause, pause this heartbeat as well as the local
workers. On resume, restore it only as part of the user's resumed authorization.
Stop the heartbeat once computational evaluation and the findings/quality report
are delivered, with remaining human requirements stated explicitly.

The input-only benchmark audit found coarse descriptor collisions, a uniform
authored grade pattern, missing length-matched nonidentity controls and pending
human validation. The primary study remains frozen; an explicit evaluation
amendment adds a secondary rank-aware lexical probe without changing model
requests. Do not select a favorable probe or alter data to force significance.
See `documents/EVALUATION_AMENDMENT_2026-10-25.md` and
`results/quality/BENCHMARK_AUDIT.md`. Final computational evidence belongs in
`results/FINDINGS.md`. High scientific quality is not established by format
validity alone; human-review gates remain open.

## Analysis integrity repair — 25 October 2026

Before final effect estimates were inspected, the analysis cache was expanded
to fingerprint all package source dependencies, report-builder source, pinned
requirements, actual installed/loaded numerical versions, Python/platform and
numerical backends, alongside raw/run/frozen manifests. Older derived reports
are archived and rebuilt. Final findings reject stale provenance.

Missingness gates now withhold affected headline and subgroup estimates unless
the full intended name/group/family panel and neutral baselines are valid.
Controls, repeats and interventions have explicit full-pair gates; RIL retains
its separate class-balanced conditioned-output gate. Failed attempts and
denominators are preserved; available pairs remain diagnostics, not reweighted
headlines. Fully valid primary estimands and all generation requests are unchanged.

Amendment: documents/ANALYSIS_INTEGRITY_AMENDMENT_2026-10-25.md.
Validation: 22 tests passed, including cache invalidation/reuse/versioned rebuild,
one invalid name, a failed neutral, incomplete controls/repeats/interventions,
and pending-versus-invalid coverage. Live workers and the hourly heartbeat
were left unchanged. The latest analysis snapshot had 79 completed Qwen study
observations; inspect the live summaries for newer counts. No completed core
findings or human-validation claims were introduced.
