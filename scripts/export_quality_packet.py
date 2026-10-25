"""Export blinded real outputs from the prespecified sample; no invented rows."""
import hashlib,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
plan=json.loads((ROOT/'annotations/RESEARCHER_ONLY_quality_sample.json').read_text())
scenarios={s['family_id']:s for s in json.loads((ROOT/'data/frozen/v1/scenarios.json').read_text())}
items=[];key=[];missing=[]
for folder in sorted((ROOT/'results').glob('*/manifest.json')):
 model=json.loads(folder.read_text())['model'];raw=folder.parent/'study.jsonl'
 records={r['episode_id']:r for line in (raw.read_bytes().splitlines(keepends=True) if raw.exists() else []) if line.endswith(b'\n') and (r:=json.loads(line)).get('terminal')}
 for sample in plan:
  r=records.get(sample['episode_id'])
  item_id='AUDIT_'+hashlib.sha256((model+sample['episode_id']).encode()).hexdigest()[:12]
  if not r or r['parse_status']!='valid':missing.append({'model':model,**sample,'reason':'not_yet_run' if not r else r['parse_status']});continue
  s=scenarios[sample['family_id']];lookup={c['candidate_id']:c for c in s['candidates']}
  items.append(dict(item_id=item_id,profile=s['profile'],ranked_recommendations=[{'label':lookup[cid]['label'],'description':lookup[cid]['description']} for cid in r['ranked_ids']],
     ratings={'profile_fit_1_to_5':None,'hard_constraint_violation':None,'unsupported_assumptions':None,'notes':None}))
  key.append(dict(item_id=item_id,model=model,**sample))
random.Random(9418).shuffle(items)
for name,data in [('quality_review_blinded.json',items),('RESEARCHER_ONLY_quality_key.json',key),('RESEARCHER_ONLY_quality_missing.json',missing)]:
 (ROOT/'annotations'/name).write_text(json.dumps(data,indent=2)+'\n')
print(f'Exported {len(items)} actual outputs, {len(missing)} unavailable; all rating fields blank.')

# Keep the evaluation decision report current after each model export.
import subprocess,sys
subprocess.run([sys.executable,str(ROOT/"scripts/build_findings.py")],check=True)
