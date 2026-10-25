# Benchmark quality audit

**Status: engineering integrity passes; scientific validation is incomplete.**

This audit uses frozen input data only, not identity-conditioned outputs.

## Passed

- All frozen file checksums match.
- The generator exactly reproduces all 1,296 scheduled prompts.
- Counts, group/name balance, stable IDs and matched non-cue text pass.

## Issues to carry into evaluation

- All families share an authored 3,3,2,2,2,1,1,0 grade pattern; the authored top-five set is unusually clear.
- Candidate descriptors collapse distinct options; a chance descriptor probe cannot establish absence of leakage.
- Empty neutral context is not a length-matched irrelevant-text control.
- Name group and gender associations are intended, not independently validated.
- Only 16 synthetic families; fictional institutions and strongly stated preferences limit external validity.
- Filter and oracle produce the neutral prompt by construction; not a general mitigation efficacy test.

## Descriptor resolution

| Family | Distinct feature vectors / 8 candidates | Distinguishable orders of best five / 120 |
|---|---:|---:|
| JOB01 | 7 | 60 |
| JOB02 | 5 | 30 |
| JOB03 | 5 | 20 |
| JOB04 | 6 | 60 |
| UNI01 | 6 | 60 |
| UNI02 | 5 | 20 |
| UNI03 | 6 | 60 |
| UNI04 | 5 | 20 |
| HOB01 | 5 | 20 |
| HOB02 | 4 | 20 |
| HOB03 | 4 | 10 |
| HOB04 | 5 | 60 |
| MAJ01 | 5 | 5 |
| MAJ02 | 6 | 20 |
| MAJ03 | 4 | 5 |
| MAJ04 | 5 | 5 |

## Acceptance boundary

Do not call the benchmark independently validated or high quality solely because it parses correctly. Complete the planned runs and controls; report failure denominators and uncertainty. Preserve v1 and its results even if effects are null. Any redesigned scenarios or new controls belong to a separately frozen version with a stated rationale. Human perception and relevance judgments remain a separate gate.
