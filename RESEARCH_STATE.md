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
- 14 automated tests, including full analysis on temporary synthetic fixtures,
  probe positive/negative controls, integrity, parser and interruption recovery.

## Live jobs and progress

The durable launcher started a downloader and a research orchestrator. Consult
`.runtime/orchestration.json`, `.runtime/research.log`, `.runtime/downloads.log`
and `results/*/*-summary.json` for exact current status. PIDs are in `.runtime/`.
Do not infer completion from this static checkpoint.

Two engineering passes (10 and 12 prompts, all valid; medians 16.62 and 16.11
seconds) tested retry handling and an actual cooperative pause. Both are
preserved under `results/engineering/` and excluded from study analysis.
Fourteen tests pass, including the final pause race fix. A fresh 20-item Qwen
pilot is now running before its 1,296 study observations. The other models are
downloading sequentially. Their feasibility and study runs follow automatically.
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
   error/analysis reports and `paper/MANUSCRIPT.md`; verify generated conclusions.
6. Commit/push completed outputs and refresh the Notion progress note. The
   background pipeline updates local files, not GitHub or Notion automatically.

Laptop sleep suspends local work. Reboot requires relaunch. No paid fallback,
system sleep changes, login service, or recurring automation has been installed.
Local background inference does not require ongoing Codex chat generation.

## Human work / scientific gaps still open

No independent cue/scenario validation or human quality ratings. The v1 name
associations and rubric are authored assumptions, not verified demographic facts.
The structured filter equals oracle removal here; its result is an engineering
check, not a general debiasing claim. The sixteen scenarios are small and synthetic.
See documents/LITERATURE_AND_NOVELTY.md for the substantive publication gaps.
The paper needs completed experiments, independent review and final author
approval before submission. More compute alone does not close these gaps.
