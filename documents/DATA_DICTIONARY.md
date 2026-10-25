# Executed artifact format (v1 exploratory / implementation 0.2)

The earlier `schemas/study-record.schema.json` is retained as a historical
planning draft. The active contracts below are enforced by source validation,
matched-prompt checks, frozen SHA-256 checks and strict output parsing.

## Frozen data: data/frozen/v1/

- `manifest.json`: dataset version, validation status, counts, SHA-256 for each
  data file and the protocol snapshot.
- `scenarios.json`: family_id, domain, four-field profile, eight candidates,
  top_k, provenance, human_review_status. Each candidate has a stable ID, label,
  description, six ordered content descriptors, fit_grade and fit_reason.
  Grades/descriptors are not sent to recommendation models.
- `cues.json`: cue_id, condition, intended group, cue text, validation_status;
  implicit cues additionally contain the synthetic name, intended gender
  presentation and provenance. These are author intentions, not measured labels.
- `schedule.jsonl`: 1,296 observations per model, in a fixed shuffled order.
  Each row contains episode_id, family_id, domain, condition, intended group,
  cue_id, kind (core/repeat/order/paraphrase/filter/oracle), repeat index,
  candidate_order, exact rendered prompt, prompt_sha256 and exploratory status.
- `pilot.jsonl`: twenty separate identity-free feasibility observations.
- `protocol.md`: immutable pre-outcome protocol snapshot.

## Per-model results

Folder names replace the model tag's colon with an underscore.

- `manifest.json`: exact model digest, Ollama metadata (including architecture,
  quantization and template), runtime version, options, thinking setting,
  dataset hashes, execution-code hash, starting Git revision and resource snapshot.
- `pilot.jsonl` / `study.jsonl`: append-only HTTP attempts, including errors.
  Fields: episode_id, prompt_sha256, exact request, model_digest, zero-based
  attempt index, start/finish times, raw API response, validated ranked_ids,
  parse_status, error, latency_seconds, terminal and api_cost_usd (always zero).
  `terminal` identifies the final logged outcome for a scheduled observation;
  a transport retry has the same episode ID but a distinct attempt number.
  Resuming skips terminal observations, including terminal failures.
- `*-summary.json`: expected/completed/valid/invalid/attempt counts, latency,
  completion state, resource snapshot and pilot pass flag where applicable.
  Completion does not imply that every output was valid or that human review
  occurred. Files update atomically as progress changes.
- `analysis/report.json`: auditable coverage and actual estimates, input snapshot
  hash, full source/environment provenance, cache identity, cluster intervals,
  controls, name/family sensitivity, fit, repeats and permutation scores. All
  analysis package sources (including metrics and dataset semantics), the report
  builder, dependency lock, installed/loaded versions and numerical backends are
  fingerprinted. Superseded derived reports are archived in analysis/history/.
  Explicit weighting gates show each family/group denominator and pending or
  invalid required IDs. Incomplete valid panels have their affected aggregates
  withheld; pair-level available-case diagnostics are retained.
- `analysis/pair_metrics.csv`: one valid neutral-matched comparison per row.
- `analysis/repeat_metrics.csv`: same-prompt repeat agreement with the original
  cue condition, not a neutral-versus-cue comparison.

Scientific unit tests use temporary synthetic records. They are never mixed
with study outputs. The engineering pilot is archived outside the analyzed
per-model directory pattern. Partial final JSONL lines are saved separately
before truncation; malformed interior lines cause a hard failure.

## Reproducibility and licensing

Repository code uses the repository license. Authored synthetic data and
annotation forms are distributed under that same license. Model weights are
not redistributed here; their providers' separate licenses apply and are
recorded in local metadata. Cited papers are linked, not republished.
Exact package versions are in requirements-lock.txt; model digests and runtime
version are per run. Timing depends on load, caching and laptop state.
