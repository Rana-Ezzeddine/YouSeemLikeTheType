# Analysis integrity amendment — 25 October 2026

Written while the first Qwen run is incomplete, before final identity-effect
estimates are inspected. This amendment repairs provenance and missingness
handling. It does not change generation, frozen inputs, schedules, cue labels,
raw attempts, primary complete-data estimands, or the exploratory status.

## Provenance and rebuilds

Cache reuse must depend on the raw snapshot, full run manifest, frozen input
manifest and verified file hashes, all analysis package source files, report
builder source, requirements lock, and the actual analysis environment. Record
Python/platform, installed distributions, loaded numerical library versions,
and numerical backend/thread configuration. Record whether actual installed
versions match the pinned direct dependencies. A different environment requires
a new fingerprint and rebuild; it must never inherit a cached result merely
because two analysis files are unchanged. Record these inputs in every report.
Old reports lacking this provenance are rebuilt; replaced reports are archived
as derived history. This does not rewrite raw data or generation manifests.

## Equal-weight and missingness gate

The planned headline CRS/fit estimates require the complete valid panel:
16 neutral rankings and all 64 explicit or 640 implicit rankings, evaluated
separately by cue type. If even one required ranking is invalid or unavailable,
withhold that cue type's headline and subgroup/sensitivity estimates. Do not
renormalize over available names, groups or families, and do not impute a ranking.
Keep valid pair-level measurements as explicitly available-case diagnostics.
Report each family/group's expected, valid and valid-with-neutral counts, missing
IDs and invalid statuses. Pending observations and recorded failures remain
distinct. An invalid explicit cue does not suppress a complete implicit panel;
a failed neutral ranking blocks both neutral-matched panels.

Neutral order/paraphrase baseline and excess estimates require all 16 valid
matched controls. Missing controls do not suppress otherwise complete core CRS,
but their baseline/excess estimates are withheld. Repeat agreement requires all
288 planned original/repeat pairs. Filter/oracle aggregates require all 128
planned valid neutral-matched observations each. Report available and expected
counts even when withholding an aggregate. Pair diagnostics retain failures in
separate coverage/attempt records; no retry or removal policy changes.

RIL already requires every conditioned output of its cue type to be valid.
Retain this gate: RIL does not need neutral outputs, so a neutral failure need
not suppress an otherwise complete class-balanced RIL panel. This distinction
must be visible in the final report. No missingness significance test or
post-outcome selection is introduced.

Fully valid data produce the same prespecified estimates. The change is that
an incomplete panel no longer silently becomes a differently weighted study.
Independent human cue/scenario validation and output-quality review remain
outstanding. Publication/manuscript work and Notion edits remain out of scope.
