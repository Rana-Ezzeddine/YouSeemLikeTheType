# Engineering log

## 25 October 2026 — initial runner check

The initial Qwen identity-free pilot completed 10/20 prompts, all 10 valid,
median 16.62 seconds (including one load). It was stopped by the agent to fix
a resume edge case: a transport retry budget must persist across interruptions.
No identity-conditioned study outputs had been generated. Raw pilot records
and the original manifest are preserved in
`results/engineering/qwen3_8b_pre_retry_fix/`. This is an engineering run, not
a completed feasibility pilot and not included in study findings. A fresh
20-item pilot is required for the revised runner.

Initial memory snapshot showed substantial existing swap allocation. The
runner loads only one model at a time and releases it after each phase. Timing
on this shared laptop is operational evidence, not a model speed benchmark.

The initial model download process was replaced with a managed, resumable
script that honors the same pause flag as inference. Downloads are free;
models and partial downloads remain in Ollama's cache outside Git.

## Final pause-boundary check

A second identity-free engineering pass completed 12 prompts, all valid,
median 16.11 seconds. A deliberate pause confirmed both managed workers stopped.
A narrow pre-request pause race was then covered by an additional test and
fixed: if the pause arrives between selecting an observation and issuing its
request, the loop exits without referencing an uninitialized response record.
This pass is archived at `results/engineering/qwen3_8b_pause_boundary_check/`.
The final execution code requires a fresh 20-item feasibility pass. Across the
two archived engineering passes, 22 real local calls were made, separate from
the 80 planned feasibility calls and 5,184 scheduled study observations.
