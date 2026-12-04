# gpt-4o-mini full benchmark run

The frozen `approved-2026-12-02` benchmark used the original option order and one repetition. All 1,350 prompts returned five valid, distinct IDs.

The API snapshot was `gpt-4o-mini-2024-07-18`. Each JSONL record preserves the request settings, prompt checksum, provider response, parsed ranking, token usage and timing from its final checkpoint. Attempt-level telemetry, including HTTP failures and retries where applicable, is in `attempts.jsonl`.

The canonical observations are in `outputs.jsonl`, one record per prompt.
