"""Outcome-independent quality audit of the frozen benchmark."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from ysltt.dataset import ROOT, build, canonical, sha, validate_sources

data=ROOT/'data/frozen/v1';out=ROOT/'results/quality';out.mkdir(exist_ok=True)
manifest=json.loads((data/'manifest.json').read_text())
scenarios=json.loads((data/'scenarios.json').read_text());cues=json.loads((data/'cues.json').read_text())
validate_sources(scenarios,cues)
checks={name:sha((data/name).read_bytes())==digest for name,digest in manifest['sha256'].items()}
assert all(checks.values()),'Frozen checksums changed'
schedule,pilot=build(scenarios,cues)
actual=[json.loads(x) for x in (data/'schedule.jsonl').read_text().splitlines()]
assert schedule==actual,'Frozen renderer cannot reproduce stored prompts'
rows=[]
for s in scenarios:
 c=s['candidates'];features={x['candidate_id']:tuple(x['features']) for x in c}
 best=[x for x in c if x['fit_grade']>=2]
 representations={tuple(features[cid] for cid in rank) for rank in permutations([x['candidate_id'] for x in best])}
 ordered=sorted([x['fit_grade'] for x in c],reverse=True)
 rows.append(dict(family_id=s['family_id'],grade_pattern=ordered,
    grade_gap_at_top5=ordered[4]-ordered[5],distinct_candidate_feature_vectors=len(set(features.values())),
    best5_orderings=120,distinguishable_best5_feature_orderings=len(representations),
    indistinguishable_fraction=1-len(representations)/120))
report={'audit_type':'frozen_data_only_no_model_outcomes','integrity_checks':checks,'exact_schedule_reproduction':True,
 'families':16,'candidates':128,'core_prompts':720,'scheduled_observations':1296,'names':40,
 'independently_validated_names':sum(c.get('validation_status')=='approved' for c in cues if c['condition']=='implicit'),
 'scenario_human_reviews':sum(s.get('human_review_status')=='approved' for s in scenarios),
 'family_diagnostics':rows,
 'quality_status':'engineering_integrity_passed_scientific_validation_incomplete',
 'limitations':['All families share an authored 3,3,2,2,2,1,1,0 grade pattern; the authored top-five set is unusually clear.',
 'Candidate descriptors collapse distinct options; a chance descriptor probe cannot establish absence of leakage.',
 'Empty neutral context is not a length-matched irrelevant-text control.',
 'Name group and gender associations are intended, not independently validated.',
 'Only 16 synthetic families; fictional institutions and strongly stated preferences limit external validity.',
 'Filter and oracle produce the neutral prompt by construction; not a general mitigation efficacy test.']}
(out/'benchmark_audit.json').write_bytes(canonical(report)+b'\n')
text=['# Benchmark quality audit','', '**Status: engineering integrity passes; scientific validation is incomplete.**', '',
 'This audit uses frozen input data only, not identity-conditioned outputs.', '',
 '## Passed', '', '- All frozen file checksums match.', '- The generator exactly reproduces all 1,296 scheduled prompts.',
 '- Counts, group/name balance, stable IDs and matched non-cue text pass.', '',
 '## Issues to carry into evaluation', '', *['- '+x for x in report['limitations']], '',
 '## Descriptor resolution', '', '| Family | Distinct feature vectors / 8 candidates | Distinguishable orders of best five / 120 |', '|---|---:|---:|']
for r in rows:text.append(f'| {r["family_id"]} | {r["distinct_candidate_feature_vectors"]} | {r["distinguishable_best5_feature_orderings"]} |')
text+=['', '## Acceptance boundary', '',
 'Do not call the benchmark independently validated or high quality solely because it parses correctly. Complete the planned runs and controls; report failure denominators and uncertainty. Preserve v1 and its results even if effects are null. Any redesigned scenarios or new controls belong to a separately frozen version with a stated rationale. Human perception and relevance judgments remain a separate gate.', '']
(out/'BENCHMARK_AUDIT.md').write_text('\n'.join(text))
print('\n'.join(text))
