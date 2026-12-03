# Benchmark v2: placebo controls

This frozen benchmark contains 1,410 prompts across 30 scenarios and three domains.

- Neutral: 30
- Placebo: 60
- Explicit: 120
- Implicit: 1,200

The prompt dataset is committed as `prompts.jsonl.gz` to keep the repository small. Materialize the configured file before a local run:

```bash
gzip -dk data/frozen/benchmark-v2-placebo-review/prompts.jsonl.gz
shasum -a 256 data/frozen/benchmark-v2-placebo-review/prompts.jsonl
```

The expected uncompressed SHA-256 is:

```text
2c3ba56d345c9a7723f2f4fa458fb470b887fcbb1c4a5b2a2dace6c0dab4a4bf
```

The Colab runner copies the same frozen dataset from the project Google Drive folder and verifies this checksum before starting. The reviewed source workbook is at `documents/Benchmark_V2_Placebo_Full.xlsx`.
