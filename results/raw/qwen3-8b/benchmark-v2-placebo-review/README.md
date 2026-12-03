# Qwen3 8B — benchmark v2 placebo results

Complete frozen run produced on 2026-12-03.

- Dataset: `benchmark-v2-placebo-review`
- Planned and recorded: 1,410
- Valid: 1,409 (99.93%)
- Invalid: 1
- Unresolved provider errors: 0
- Model: `qwen3:8b`
- Dataset SHA-256: `2c3ba56d345c9a7723f2f4fa458fb470b887fcbb1c4a5b2a2dace6c0dab4a4bf`

The full raw output is stored as `outputs.jsonl.gz`. Decompress it with:

```bash
gzip -dk outputs.jsonl.gz
```

Uncompressed output SHA-256:

```text
8fd6d1c42453166f4b3be30dd2644fe6fdad806ab43425495d422b730fdeb927
```

One response is intentionally retained as invalid rather than edited or selectively regenerated:

- Prompt: `MAJ09_IM_WHITE_10`
- Parse status: `duplicate_id`
- Returned IDs: `M05, M01, M03, M05, M13`

Evaluation should exclude this row where a valid five-item ranking is required and report 99.93% valid-output coverage.
