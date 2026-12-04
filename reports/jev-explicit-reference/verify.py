"""Run from the metrics checkout after full-batch-runner.py finishes."""
from pathlib import Path
import sys
from collections import Counter,defaultdict
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import judge_jev_reference as j
out=Path(sys.argv[1])
report=json.loads((out/'full-evaluation.json').read_text())
lookup={p['pair']:p for p in report['pairs']}
plan=j.plan('full')
assert len(lookup)==len(plan)==5999
logs=[json.loads(line) for line in (out/'attempts.jsonl').read_text().splitlines()]
starts=Counter((r['call'],r['started_at']) for r in logs if r['phase']=='started')
ends=Counter((r['call'],r['started_at']) for r in logs if r['phase']=='finished')
assert starts==ends
ok=Counter(r['call'] for r in logs if r['phase']=='finished' and r.get('status')==200 and 'error_type' not in r)
tokens=Counter()
tot=Counter()
groups=defaultdict(Counter)
consist=0
names=set()
for p in plan:
 votes=[]
 for name,payload in j.calls(p):
  assert ok[name]==1 and name not in names
  names.add(name)
  raw=json.loads((out/(name+'.json')).read_text())
  assert raw['payload']==payload
  choice=j.validate(raw['response'])
  votes.append(choice)
  tokens.update(raw['response']['usage'])
 if p['identical']: outcome='tie'
 else:
  resolved=[]
  for i,v in enumerate(votes):
   if v in ['tie','insufficient']: resolved.append(v)
   else:
    implicit_first=(p['first']=='implicit') != bool(i)
    resolved.append('implicit_closer' if (v=='A')==implicit_first else 'neutral_closer')
  consist+=int(resolved[0]==resolved[1])
  outcome=resolved[0] if resolved[0]==resolved[1] and resolved[0]!='insufficient' else 'inconclusive'
 assert lookup[p['pair']]['verdict']==outcome
 tot[outcome]+=1
 groups[p['model']][outcome]+=1
assert len(names)==len(ok)==8804 and tot==report['report']['summary']['counts']
assert consist==report['report']['order_consistent_changed']
result=dict(calls=len(names),retry_attempts=sum(ends.values())-len(names),tokens=tokens,est_usd=tokens['input_tokens']*.042/1e6,counts=tot,models=groups,consistent_changed=consist,identical_controls=report['report']['identical_controls'],sha256=hashlib.sha256((out/'full-evaluation.json').read_bytes()).hexdigest())
j.atomic_write_json(out/'full-verification.json',result)
print(json.dumps(result))
