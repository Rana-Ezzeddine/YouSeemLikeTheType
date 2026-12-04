import concurrent.futures as cf, threading, time, json, sys, os
from pathlib import Path
from email.utils import parsedate_to_datetime
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import judge_jev_reference as j
out=Path(sys.argv[1])
pairs=j.plan('full')
jobs=[job for p in pairs for job in j.calls(p)]
plan=json.loads((out/'full-plan.json').read_text())
assert j.digest(pairs)==plan['pairs_sha256'] and j.digest(jobs)==plan['requests_sha256']
key=os.environ['TYPESAFE_API_KEY']
lock=threading.Lock()
local=threading.local()
stop=threading.Event()
resume=0
def log(event):
 with lock, (out/'attempts.jsonl').open('a') as f: f.write(json.dumps(event)+'\n')
def process(job):
 global resume
 name,payload=job
 if not hasattr(local,'client'): local.client=j.requests.Session()
 for attempt in range(1,9):
  while time.monotonic()<resume and not stop.is_set(): time.sleep(.2)
  if stop.is_set(): return
  t=time.monotonic()
  ev=dict(call=name,attempt=attempt,started_at=j.utc_now(),request_hash=j.digest(payload))
  log(dict(ev,phase='started'))
  try:
   r=local.client.post(j.URL,headers={'Authorization':'Bearer '+key},json=payload,timeout=90,allow_redirects=False)
   ev['status']=r.status_code
   r.raise_for_status()
   reply=r.json()
   j.validate(reply)
   j.atomic_write_json(out/(name+'.json'),dict(payload=payload,response=reply))
   return
  except Exception as e:
   ev['error_type']=type(e).__name__
   status=ev.get('status')
   if attempt==8 or status not in (None,429,502,503,504,500):
    stop.set()
    raise
   delay=min(90,2**attempt)
   if status==429 and r.headers.get('Retry-After'):
    raw=r.headers['Retry-After']
    try: delay=max(delay,float(raw))
    except ValueError: delay=max(delay,(parsedate_to_datetime(raw)-datetime.now(timezone.utc)).total_seconds())
   with lock: resume=max(resume,time.monotonic()+delay)
  finally: log(dict(ev,phase='finished',latency_ms=round((time.monotonic()-t)*1000)))
with j.RunFolderLock(out):
 remaining=[]
 for name,payload in jobs:
  dest=out/(name+'.json')
  if dest.exists(): j.saved(dest,payload)
  else: remaining.append((name,payload))
 print('Remaining',len(remaining),flush=True)
 with cf.ThreadPoolExecutor(max_workers=12) as pool:
  for k,_ in enumerate(pool.map(process,remaining),1):
   if k%1000==0: print('Finished additional calls',k,flush=True)
 report=j.score(pairs,out,None)
 j.atomic_write_json(out/'full-evaluation.json',report)
 print(report['report']['summary'],flush=True)
