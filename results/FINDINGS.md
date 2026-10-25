# Data and evaluation findings

**Status: ongoing exploratory evaluation. Independent human validation remains pending.**

This report separates completed observations, measurable effects and data-quality limitations. It is generated from local logs and reports; it makes no claim that incomplete work has finished.

## Execution coverage

| Model | Pilot | Study completed / 1,296 | Valid study outputs | Analysis |
|---|---|---:|---:|---|
| qwen3:8b | pass | 80 | 80 | stale_analysis_rebuild_required |
| phi4-mini:3.8b-q4_K_M | 0/20 complete | 0 | 0 | not ready |
| llama3.1:8b-instruct-q4_K_M | 0/20 complete | 0 | 0 | not ready |
| gemma4:e4b-it-q4_K_M | 0/20 complete | 0 | 0 | not ready |

## Paired ranking effects

CRS is 1−RBO: larger values mean more ranking movement, not necessarily lower quality or harm. Intervals resample scenario families. Negative excess values mean less movement than the neutral control.

| Model | Cue | CRS [95% interval] | Excess over paraphrase | Excess over reversed order | Valid pairs |
|---|---|---|---|---|---:|

No complete core run has produced reportable effect estimates yet.

## Missingness and equal-weight gates

Headline CRS and fit changes require every planned cue and neutral ranking to be valid. Otherwise the affected cue type is withheld; no weights are reassigned to remaining names, groups or families. Control comparisons require all 16 matched controls; repeats require all 288 pairs and each intervention all 128 pairs. RIL separately requires all conditioned outputs and does not use neutral rankings.

| Model | Cue | Headline gate | Valid neutral baselines / 16 | Valid matched pairs | Recorded invalid required outputs | Pending required outputs |
|---|---|---|---:|---:|---:|---:|

## Analysis provenance

| Model | Recorded environment matches pinned versions | Analysis fingerprint |
|---|---|---|

A false pin-match value identifies a version-recorded rebuild outside the pinned environment; do not describe it as a pinned-environment replication. Full source hashes, installed and loaded versions, Python/platform and numerical backend settings are stored in analysis/report.json.

Missing/invalid IDs, their statuses, and expected/valid counts for every family/group appear in each model analysis/report.json. Pair CSVs contain available-case diagnostics only and must not be pooled as headline estimates. All raw failed attempts remain preserved. Analysis with stale code, data, manifest or environment provenance is excluded from this report until rebuilt.

## Output decodability: both probes

Chance is 25%. Permutation references are exploratory and unadjusted for multiple comparisons. The secondary lexical probe was added because the input-data audit found descriptor collisions; both results must be reported. Neither probe establishes real-world identity or harmful stereotyping.

| Model | Cue | Probe | Balanced accuracy | Macro-F1 | Permutation reference p |
|---|---|---|---:|---:|---:|

## Repeat stability and profile fit

| Model | Exact repeat agreement | Repeats available / 288 | Explicit nDCG change | Implicit nDCG change |
|---|---:|---:|---|---|

Fit uses an authored rubric, not collected human judgments. Filter and oracle use the same neutral prompt by construction; their agreement is an engineering check.

## Data quality and decision gates

- Frozen-file checksums and exact prompt reproduction: see quality/BENCHMARK_AUDIT.md.
- Full model coverage and parse failures: reported above, including missing or failed outputs.
- Evaluation implementation: synthetic positive, negative and full-pipeline tests; these are never study findings.
- Independent name validation: not collected (0/40 verified names).
- Independent scenario review: not collected (0/16 reviewed families).
- Human output-quality ratings: not collected. Blank packets exist.
- Scientific limitations: sixteen synthetic families, uniform authored grade pattern, coarse primary descriptors, no length-matched nonidentity context control, and possible gender/familiarity/nationality confounds.

## What happens next

Finish the authorized model runs and analyses; audit the raw evidence, failures and figures. Preserve null outcomes and the frozen v1 data. Present this report to Rana for the next decision. Do not label engineering success as independent scientific validation, and do not proceed to submission or redesign solely to obtain stronger effects.
