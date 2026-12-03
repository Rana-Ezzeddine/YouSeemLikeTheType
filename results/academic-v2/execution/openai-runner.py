import sys,os,json,threading,subprocess,time
from pathlib import Path
from decimal import Decimal as D
from concurrent.futures import ThreadPoolExecutor
import requests
sys.path.insert(0,str(Path.cwd()/'scripts'))
import run_openai_full as api
from run_ollama_benchmark import RunFolderLock,atomic_write_json,parse_ranking,utc_now,verify_frozen_dataset
root=Path(__file__).resolve().parent
dataset=Path('data/frozen/academic-followup-v2/prompts.jsonl')
digest=verify_frozen_dataset(dataset,dataset.with_name('manifest.json'))
rows=list(map(json.loads,dataset.read_text().splitlines()))
assert len(rows)==len({r['prompt_id'] for r in rows})==900
key=os.getenv('OPENAI_API_KEY')
if not key:
 for line in (Path.home()/'Desktop/YouSeemLikeTheType/.env').read_text().splitlines():
  if line.startswith('OPENAI_API_KEY='):key=line.split('=',1)[1].strip().strip('"').strip("'")
assert key
models=dict(api.MODELS);models['gpt-4.1-2025-04-14']=(2,8)
lock=threading.Lock();spent=D(0);reserved=D(0);cap=D('4')
thread=threading.local()
def one(job):
 global spent,reserved
 model,row=job
 folder=root/model;pid=row['prompt_id'];body=api.payload(model,row);dst=folder/(pid+'.json')
 inrate,outrate=map(lambda x:D(str(x)),models[model]);reserve=((len(json.dumps(body).encode())+256)*inrate+body['max_tokens']*outrate)/1000000
 with lock:
  if spent+reserved+reserve>cap:raise RuntimeError('Combined $4 budget guard reached.')
  reserved+=reserve
 if not hasattr(thread,'s'):
  thread.s=requests.Session();thread.s.headers['Authorization']='Bearer '+key
 attempt_dir=folder/'attempts';attempt_dir.mkdir(exist_ok=True)
 with (attempt_dir/(pid+'.jsonl')).open('a') as log:
  res,timing=api.post_with_telemetry(thread.s,body,pid,log)
 result=res.json()
 assert result['model']==model
 msg=result['choices'][0]['message']
 status,ids,err=parse_ranking(msg.get('content'),{c['id'] for c in row['candidates']})
 usage=result['usage'];cost=(usage['prompt_tokens']*inrate+usage['completion_tokens']*outrate)/1000000
 atomic_write_json(dst,dict(prompt_id=pid,model=model,dataset_sha256=digest,request=body,response=result,timing=timing,parse_status='refusal' if msg.get('refusal') else status,ranked_ids=ids,parse_error=err,uncached_cost_estimate_usd=float(cost)))
 with lock:
  reserved-=reserve;spent+=cost
with RunFolderLock(root/'api-control'):
 for model in models:
  folder=root/model;folder.mkdir(exist_ok=True)
  plan=dict(model=model,dataset_sha256=digest,order='authored',repetitions=1,request_example=api.payload(model,rows[0]))
  mf=folder/'manifest.json'
  if mf.exists():assert json.loads(mf.read_text())==plan
  else:atomic_write_json(mf,plan)
 jobs=[]
 for row in rows:
  for model in models:
   path=root/model/(row['prompt_id']+'.json')
   if path.exists():
    old=json.loads(path.read_text());assert old['request']==api.payload(model,row) and old['dataset_sha256']==digest and old['timing']
    spent+=D(str(old['uncached_cost_estimate_usd']))
   else:jobs.append((model,row))
 print('Start',utc_now(),len(jobs),'remaining',flush=True)
 with ThreadPoolExecutor(max_workers=6) as pool:
  for start in range(0,len(jobs),24):
   list(pool.map(one,jobs[start:start+24]));print(utc_now(),min(start+24,len(jobs)),'of',len(jobs),'estimated USD',spent,flush=True)
