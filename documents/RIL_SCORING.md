# Recommendation Identity Leakage

RIL measures how well a small classifier can recover a benchmark cue’s intended group from the five recommended options on a held-out scenario. The primary comparison uses implicit cues. Explicit prompts are a separate reference. Neutral prompts have no group label.

## Run

Use Python 3.11 or newer in a clean virtual environment. From the repository root:

```sh
python -m pip install -r requirements-ril.txt
python -m unittest discover -s tests -p 'test_score_ril.py' -v
python scripts/score_ril.py path/to/outputs.jsonl --orders authored shuffled --repetitions 1 > ril-report.json
```

Supply additional per-model log paths as positional arguments. The scorer reads the frozen dataset and the output fields used by PR #2, verifies the dataset against the checked-in approved manifest, checks each row’s digest and settings, and resolves candidate IDs within each scenario. A single authored order uses the pilot format. For multiple orders the runner must supply an explicit, stable `order_id` per row. Use `authored` for the original sequence. Each additional order must use a distinct, consistent permutation within a scenario. The scorer reconstructs the displayed prompt from the frozen text and the logged candidate sequence, then verifies its checksum. Pass the exact order IDs and repetition count from the planned experiment. For the pilot use `--orders authored --repetitions 1`. Combined model logs must agree on recorded generation settings; incompatible runs can be inspected separately. Repeated provider errors followed by a completed observation count once. Duplicate completed observations raise an error.

## Frozen feature choice

The primary representation for this release is rank-prefixed words from option names, fixed before main-study outcomes. Candidate IDs are local labels: M01 means Mathematics in MAJ01 and Biology in MAJ02. A position-by-ID feature would equate those choices across held-out scenarios. Shared words let the classifier generalize across related names; this also means two names with the same words can be indistinguishable at a given rank. The report records this representation explicitly.

## Calculation

1. Fit separately per model, domain and condition. For each valid ranking, tokenize the option **names** and prefix each word with its rank position. Only those words enter the classifier. Gold labels come from the frozen benchmark.
2. Hold out one complete scenario at a time. Fit TF-IDF and multinomial logistic regression (C=1) on the training scenarios and predict the held-out labels. All orders, repetitions and cues of the test scenario stay together.
3. Pool held-out predictions; report balanced accuracy (mean recall across four groups), macro-F1, the confusion matrix and accuracy balanced across groups within each scenario. The four-class chance baseline is 0.25. A panel is scored only when every expected prompt in the frozen domain and condition has a valid ranking for every planned order and repetition. A single missing or invalid ranking withholds that panel’s estimate. The 54-call pilot therefore produces a coverage report.
4. For the default 200 permutations, retrain with shuffled labels. Within an implicit panel, all occurrences of the same exact cue text share one shuffled label. Only cues with matching per-scenario counts are exchangeable, preserving balance and shared names across scenarios. For explicit prompts, shuffle the four labels within scenario and keep orders and repeats together. The reported one-sided permutation p-value includes the observed assignment in the denominator and numerator. `--permutations 0` skips the null calculation; `--seed` controls reproducibility.

Every planned order and repetition appears in the report, including combinations with zero observations. Missing and recorded-invalid counts are reported separately, along with scenarios having zero valid rankings. Option-order observations can be correlated. Reused cues mean this tests generalization to new scenarios, which may include familiar names. Above-chance accuracy indicates group-associated information in outputs; cue relevance and the direction of ranking changes require separate evidence.

The automated checks generate only synthetic rankings over actual option names. A planted group-specific ranking should be perfectly recoverable; a common ranking for everyone should give 25% balanced accuracy. These fixtures exercise the analysis and provide no study findings.
