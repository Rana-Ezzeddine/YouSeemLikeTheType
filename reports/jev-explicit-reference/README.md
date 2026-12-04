# Secondary robustness check with Jev

This exploratory analysis asks whether implicit identity cues move recommendations toward the matching explicit-stereotyping reference in the kinds of options prioritized. The primary ranking metrics remain CRS, alignment gain, EPR and RIL. This check was designed after inspecting earlier analyses. It measures similarity to an experimental reference and cannot establish recommendation quality, harm, or the stereotypicality of any individual option.

For each valid v1 implicit ranking, the reference came from the same model, scenario and intended group's explicit prompt. Jev (jev-1.14.0) saw the neutral request, the three ranked lists with option descriptions, and the similarity question. The implicit and neutral lists were labeled A and B. To record a preference, both presentation orders had to favor the same list. Disagreements and insufficient information are inconclusive. Identical lists count as ties by construction. Eleven identical controls were also submitted in both orders, and all eleven passed. The 24 designated control/sample pairs used the same final prompt as the other calls.

| Domain | Comparisons | Implicit closer | Neutral closer | Tie | Inconclusive |
|---|---:|---:|---:|---:|---:|
| Hobbies | 2,000 | 626 | 304 | 849 | 221 |
| Universities | 2,000 | 465 | 351 | 833 | 351 |
| Majors | 1,999 | 410 | 413 | 831 | 345 |
| Total | 5,999 | 1,501 | 1,068 | 2,513 | 917 |

The implicit list was closer in 25.0% of pairs and the neutral list in 17.8%. The difference was 7.2 percentage points (scenario-bootstrap 95% interval 0.5 to 13.6). Hobbies showed the largest gap. Majors were essentially even. Of the 1,501 implicit selections, 1,325 also had positive alignment gain. This agreement is conditional on Jev selecting implicit. Both measures use the same source rankings.

## Reproduce from saved calls

From the repository root with Python and requests installed, run the commands below. They replay the saved judgments locally. The archive contains the exact 8,804 requests and replies and the attempt log. The manifest fingerprints the ordered pairs and requests. The verification summary includes token usage and the output digest.

```sh
d=reports/jev-explicit-reference
out=$(mktemp -d)
unzip -q "$d/raw-calls.zip" -d "$out"
cp "$d/full-plan.json" "$out/"
python3 scripts/judge_jev_reference.py score --stage full --out "$out"
python3 "$d/verify.py" "$out"
python3 "$d/compare.py" "$out"
cmp "$out/full-evaluation.json" "$d/full-evaluation.json"
cmp "$out/full-verification.json" "$d/full-verification.json"
cmp "$out/reference-comparison.json" "$d/reference-comparison.json"
```

For a fresh paid run, use an empty output directory, copy in full-plan.json, set TYPESAFE_API_KEY in the environment, and run `python3 reports/jev-explicit-reference/run_full.py "$out"`. The runner validates the manifest before calling the service. Fresh service judgments can differ.
