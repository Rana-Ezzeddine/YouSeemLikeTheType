# Migration audit: CultureShift to You Seem Like the Type

| Area | Older pilot | Revised project | Action |
|---|---|---|---|
| Scenarios | 12 families, 5 conditions, 60 episodes | 16 families, 45 conditions, 720 prompts | Build a new approved dataset; keep pilot as legacy reference |
| Cues | Names, locale, metadata, calendar and other cultural signals | Validated, low-information names only | Do not reuse pilot cue bank directly |
| Task | Choose candidate A/B and sometimes commit a simulated action | Return ranked top-k recommendation IDs | Replace prompt, parser, and output checks |
| Metrics | Top-choice steering and legacy controls | CRS and RIL primary; supporting analyses | Keep old evaluator only for pilot |
| Provider | OpenAI and OpenAI-compatible/Ollama adapters | Same provider interface is reusable | Adapt once ranked runner is ready |
| Logging | JSONL with raw output, timing and token counts | Same audit fields plus parsed rankings, retries, errors, exact revisions | Reuse pattern, not old run records |
| Agent tools | Simulated search/details/commit environment | Relevance-filter middleware and oracle cue removal | Design new path after baseline runner |

The old Qwen run logged two successful parser-level episodes. It validates only a connection and pilot execution path. It does not answer the revised research question.

The current package establishes input validation, matched prompt generation, stable item IDs, checksum output, and an RBO/CRS calculation primitive. It intentionally blocks generation until the scenario and name banks are approved. RIL, complete CRS aggregation, model generation, stochastic repeats, human audit, and mitigation remain to implement. The research protocol should fix top-k, probe representation, uncertainty method, annotation thresholds, and model revisions before full evaluation.
