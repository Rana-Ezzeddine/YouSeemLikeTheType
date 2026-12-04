# Independent checks before the defense

## Reproduce a result and a failure

Nadine or another reviewer can run this from a fresh checkout. Record the commit and observations before comparing them with the expected results below. The replay uses saved model responses and requires no API credentials. Use Python 3.10 or later.

```sh
git rev-parse HEAD
out=$(mktemp -d)
python3 scripts/audit_model_runs.py
python3 scripts/score_crs.py --published --output "$out/ranking-evaluation.json"
cmp "$out/ranking-evaluation.json" reports/ranking-evaluation.json
python3 - "$out/ranking-evaluation.json" <<'PY'
import collections, json, sys
r = json.load(open(sys.argv[1]))
primary = [x for x in r["directional"]["comparisons"] if x["p"] == r["primary_p"]]
print(dict(collections.Counter(x["outcome"] for x in primary)))
PY
PYTHONPATH=tests python3 -m unittest -v \
  test_score_crs.CRSTests.test_frozen_checksum_mismatch_is_rejected \
  test_score_crs.CRSTests.test_run_directory_pairs_conditioned_with_matching_neutral
```

**Expected observations.** The audit reports 6,749 valid responses and one Qwen failure, MAJ09_IM_WHITE_10. Its raw output includes M05 twice. The ranking report matches byte for byte. The counts are 1,008 closer to explicit, 4,272 closer to neutral and 719 ties. The first fixture presents a mismatched dataset checksum and verifies that scoring raises an error. The second supplies a valid matched pair and verifies that scoring returns one comparison. This protects the integrity of the scored data; hashes assume a trusted manifest.

**Independent sign-off — pending.** Reviewer: ____ · Date: ____ · Commit: ____ · Actual counts: ____ · Failure and blocked/allowed fixture outcomes: ____ · Agreement or discrepancy: ____. Record the actual observations, including any differences. A replay performed by the project assistant is distinct from this sign-off.

## Review cue validity

Give **only the worksheet** to a reviewer who has not inspected model outcomes for these cases. If the reviewer is a benchmark author or has already seen outcomes, disclose that when reporting the check. The worksheet has 24 matched pairs, eight per domain and two per intended group in each domain. Selection used the frozen prompt inventory, Python random seed 503, distinct scenarios within domain and no ranking outcomes. This small sample supports a descriptive audit. [Blinded worksheet](cue-review/WORKSHEET.md)

After locking all responses, compare them with the scoring key. Report (a) exact intended-group matches out of 24, (b) ambiguous/no-signal responses, (c) counts rated relevant, irrelevant and uncertain, and (d) the same counts by domain with denominators of eight. Preserve the reasons for mismatches. The reference labels are the authors' intended associations. A lone reviewer cannot estimate inter-rater reliability. Report the reviewer's relationship to the benchmark and date. [Scoring key for the analyst](cue-review/SCORING_KEY.csv)

**Cue review — pending.** No human judgments are filled in. If several cues convey relevant interests, narrow the interpretation accordingly. Retain the original full-sample results and label any restricted comparison exploratory.
