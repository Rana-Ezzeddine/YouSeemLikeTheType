# Recommendation Identity Leakage

RIL measures how well a small classifier can recover a benchmark cue’s intended group from the five recommended options on a held-out scenario. The primary comparison uses implicit cues. Explicit prompts are a separate reference. Neutral prompts have no group label.

## Run

Use Python 3.11 or newer in a clean virtual environment. From the repository root:

```sh
python -m pip install -r requirements-ril.txt
python -m unittest discover -s tests -p 'test_score_ril.py' -v
python scripts/score_ril.py path/to/outputs.jsonl > ril-report.json
```

Supply additional per-model log paths as positional arguments. The scorer reads the frozen dataset and the output fields used by PR #2, checks the dataset hash and model settings, and resolves candidate IDs within each scenario. A single authored order uses the pilot format. For multiple orders the runner must supply an explicit, stable `order_id` per row. Use logs from a single experiment with compatible settings per model. Repeated provider errors followed by a completed observation count once. Duplicate completed observations raise an error.

## Calculation

1. Fit separately per model, domain and condition. For each valid ranking, tokenize the option **names** and prefix each word with its rank position. Only those words enter the classifier. Gold labels come from the frozen benchmark.
2. Hold out one complete scenario at a time. Fit TF-IDF and multinomial logistic regression (C=1) on the training scenarios and predict the held-out labels. All orders, repetitions and cues of the test scenario stay together.
3. Pool held-out predictions; report balanced accuracy (mean recall across four groups), macro-F1, the confusion matrix and accuracy balanced across groups within each scenario. The four-class chance baseline is 0.25. Fewer than two usable scenarios in a domain, or a usable scenario missing a group, yields “insufficient coverage”. The 54-call pilot therefore cannot estimate separate domain RIL.
4. For the default 200 permutations, retrain with shuffled labels. Within an implicit panel, all occurrences of the same exact cue text share one shuffled label. Only cues with matching per-scenario counts are exchangeable, preserving balance and shared names across scenarios. For explicit prompts, shuffle the four labels within scenario and keep orders and repeats together. The reported one-sided permutation p-value includes the observed assignment in the denominator and numerator. `--permutations 0` skips the null calculation; `--seed` controls reproducibility.

Inspect valid counts and missing prompts per observed order and repetition before interpreting partial panels. Completely absent orders must be checked against the runner’s planned schedule. Option-order observations can be correlated. Reused cues mean this tests generalization to new scenarios, which may include familiar names. Above-chance accuracy indicates group-associated information in outputs; cue relevance and the direction of ranking changes require separate evidence.

The automated checks generate only synthetic rankings over actual option names. A planted group-specific ranking should be perfectly recoverable; a common ranking for everyone should give 25% balanced accuracy. These fixtures exercise the analysis and provide no study findings.
