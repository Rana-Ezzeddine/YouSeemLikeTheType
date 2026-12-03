# Qwen3 8B full benchmark run

This directory contains the immutable raw bundle for Nadine's full benchmark run.

## Provenance

- Model: `qwen3:8b`
- Model digest: `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`
- Dataset: `approved-2026-12-02`
- Dataset SHA-256: `73a25c41fded8021839283b5af3fd7a1b5c12c686f690d8e29d7b761f4ca856c`
- Source revision: `fade89a44dc6736a17b959f38a1ad26bf96783c1`
- Settings: one original candidate ordering, one repetition, temperature 0, seed 42, thinking disabled
- Planned and recorded calls: 1,350

## Completion status

- Valid answers: 1,349
- Invalid answers: 1
- Unresolved provider errors: 0
- Runner status: `pass`
- Complete: `true`

The invalid observation is `MAJ09_IM_WHITE_10` with parse status
`duplicate_id`; the returned ranking repeated `M05`. It is preserved
unchanged in `outputs.jsonl` and must be handled by the documented missing-data
policy during evaluation.

`outputs.jsonl` is the canonical observation file. The redundant directory of
1,350 per-prompt checkpoint files is intentionally not committed.

CRS and RIL reports should be generated from this bundle with the repository's
versioned scoring scripts and committed separately under `results/evaluations/`.
