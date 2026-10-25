"""Sequential localhost inference with durable per-attempt records and resume."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

from .dataset import ROOT, canonical, sha
from .metrics import parse_ranking

BASE='http://127.0.0.1:11434'
ALLOWED={'qwen3:8b','phi4-mini:3.8b-q4_K_M','llama3.1:8b-instruct-q4_K_M','gemma4:e4b-it-q4_K_M'}
OPTIONS={'temperature':0,'seed':20261025,'num_predict':128,'num_ctx':4096}
STOP=False

def utc(): return datetime.now(timezone.utc).isoformat()

def api(path,payload=None,timeout=180):
    data=canonical(payload) if payload is not None else None
    request=urllib.request.Request(BASE+path,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=timeout) as response: return json.load(response)

def snapshot():
    result={}
    for key,args in [('swap',['sysctl','vm.swapusage']),('memory',['memory_pressure','-Q'])]:
        try: result[key]=subprocess.check_output(args,stderr=subprocess.STDOUT,text=True,timeout=5).strip()
        except (OSError,subprocess.SubprocessError) as e: result[key]=str(e)
    return result

def append(path,record):
    with path.open('ab') as stream:
        stream.write(canonical(record)+b'\n');stream.flush();os.fsync(stream.fileno())

def recover(path):
    if not path.exists(): return []
    data=path.read_bytes();records=[];offset=0
    lines=data.splitlines(keepends=True)
    for index,line in enumerate(lines):
        try:
            record=json.loads(line)
            if not line.endswith(b'\n'): raise ValueError('partial final line')
        except (ValueError,UnicodeDecodeError):
            if index!=len(lines)-1: raise RuntimeError(f'Corrupt interior record in {path}')
            damaged=path.with_name(path.name+'.interrupted-'+str(time.time_ns()))
            damaged.write_bytes(data[offset:])
            with path.open('r+b') as stream: stream.truncate(offset);stream.flush();os.fsync(stream.fileno())
            break
        records.append(record);offset+=len(line)
    return records

def atomic_json(path,value):
    temp=path.with_suffix('.tmp')
    with temp.open('wb') as f: f.write(canonical(value)+b'\n');f.flush();os.fsync(f.fileno())
    temp.replace(path)

def stop_requested(): return STOP or (ROOT/'.runtime/PAUSE').exists()

def mark_stop(*args):
    global STOP
    STOP=True
    print('Pause requested; saving current attempt before stopping.',flush=True)

def code_hash():
    return sha(b''.join((ROOT/'src/ysltt'/name).read_bytes() for name in ['runner.py','dataset.py','metrics.py']))

def load_dataset():
    path=ROOT/'data/frozen/v1'
    manifest=json.loads((path/'manifest.json').read_text())
    for name,digest in manifest['sha256'].items():
        if sha((path/name).read_bytes())!=digest: raise RuntimeError(f'Frozen checksum mismatch: {name}')
    return path,manifest

def summary(records,expected,mode):
    terminal={r['episode_id']:r for r in records if r.get('terminal')}
    values=list(terminal.values())
    latencies=[r['latency_seconds'] for r in values]
    valid=sum(r['parse_status']=='valid' for r in values)
    result=dict(updated_at=utc(),mode=mode,expected=expected,completed=len(values),valid=valid,
       invalid=len(values)-valid,attempts=len(records),api_cost_usd=0,
       median_seconds=statistics.median(latencies) if latencies else None,
       total_attempt_seconds=sum(r['latency_seconds'] for r in records),
       status='complete' if len(values)==expected else 'incomplete')
    if mode=='pilot':
        result['passed']=len(values)==expected and valid>=19 and all(r.get('done_reason')!='length' for r in values) and result['median_seconds']<120
    return result

def run(model,mode,limit=None):
    if model not in ALLOWED: raise ValueError('Only protocol-listed local models are allowed')
    path,dataset_manifest=load_dataset()
    out=ROOT/'results'/model.replace(':','_').replace('/','_')
    out.mkdir(parents=True,exist_ok=True)
    # Global lock: protects both output append and laptop resource use across models.
    with (ROOT/'.runtime/inference.lock').open('w') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise RuntimeError('Another inference process is already active')
        if stop_requested(): print('Paused. Remove .runtime/PAUSE only when resuming.');return
        tags=api('/api/tags')['models']
        match=next((m for m in tags if m['name']==model),None)
        if match is None: raise RuntimeError(f'Model not installed: {model}')
        info=api('/api/show',{'model':model})
        if info.get('remote_model') or info.get('remote_host'): raise RuntimeError('Cloud routing is prohibited')
        runtime=api('/api/version')
        manifest=dict(model=model,digest=match['digest'],model_metadata=info,runtime=runtime,
           dataset_manifest=dataset_manifest,options=OPTIONS,think=False if 'thinking' in info.get('capabilities',[]) else None,
           code_sha256=code_hash(),dataset_manifest_sha256=sha(canonical(dataset_manifest)))
        manifest_path=out/'manifest.json'
        if manifest_path.exists():
            previous=json.loads(manifest_path.read_text())
            # Model info contains occasionally changing metadata; exact generation-affecting fields are guarded.
            for key in ['model','digest','runtime','options','think','code_sha256','dataset_manifest_sha256']:
                if previous[key]!=manifest[key]: raise RuntimeError(f'Resume mismatch for {key}; use an explicit amendment/new run directory')
        else:
            manifest['created_at']=utc()
            manifest['git_revision']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
            manifest['resources_before']=snapshot()
            atomic_json(manifest_path,manifest)
        if mode=='study':
            pilot_path=out/'pilot-summary.json'
            if not pilot_path.exists() or not json.loads(pilot_path.read_text()).get('passed'):
                raise RuntimeError('Identity-free pilot has not passed')
        # Release models used outside this study before loading this one.
        for active in api('/api/ps').get('models',[]):
            if active['name']!=model: api('/api/generate',{'model':active['name'],'keep_alive':0})
        episodes=[json.loads(line) for line in (path/('pilot.jsonl' if mode=='pilot' else 'schedule.jsonl')).read_text().splitlines()]
        rawpath=out/f'{mode}.jsonl'
        records=recover(rawpath)
        completed={r['episode_id'] for r in records if r.get('terminal')}
        assert len(completed)==sum(bool(r.get('terminal')) for r in records),'Duplicate terminal records'
        calls=0;consecutive_errors=0
        for ep in episodes:
            if ep['episode_id'] in completed: continue
            if stop_requested() or (limit is not None and calls>=limit): break
            schema={'type':'object','properties':{'ranked_ids':{'type':'array','items':{'type':'string','enum':ep['candidate_order']},'minItems':5,'maxItems':5,'uniqueItems':True}},'required':['ranked_ids'],'additionalProperties':False}
            payload={'model':model,'prompt':ep['prompt'],'stream':False,'format':schema,'options':OPTIONS,'keep_alive':'10m'}
            if manifest['think'] is not None: payload['think']=manifest['think']
            previous=[r for r in records if r['episode_id']==ep['episode_id']]
            start_attempt=max((r['attempt'] for r in previous),default=-1)+1
            if start_attempt>=2: raise RuntimeError('Retry budget exhausted without terminal record')
            record=None
            for attempt in range(start_attempt,2):
                if stop_requested(): break
                existing_attempts=[r['attempt'] for r in records if r['episode_id']==ep['episode_id']]
                record=dict(episode_id=ep['episode_id'],prompt_sha256=ep['prompt_sha256'],request=payload,
                    model_digest=match['digest'],attempt=max(existing_attempts,default=-1)+1,started_at=utc(),
                    ranked_ids=None,parse_status='provider_error',response=None,error=None,api_cost_usd=0)
                start=time.monotonic()
                try:
                    response=api('/api/generate',payload)
                    if response.get('error'): raise RuntimeError(response['error'])
                    rank,status=parse_ranking(response.get('response'),ep['candidate_order'])
                    if not response.get('done') or response.get('done_reason')=='length': status='truncated';rank=None
                    record.update(response=response,ranked_ids=rank,parse_status=status,done_reason=response.get('done_reason'))
                except (urllib.error.URLError,TimeoutError,OSError,ValueError,RuntimeError) as e:
                    record['error']=str(e)
                record['latency_seconds']=time.monotonic()-start
                record['finished_at']=utc()
                # Transport failures get one retry; interrupted first attempt remains nonterminal.
                record['terminal']=record['parse_status']!='provider_error' or attempt==1
                append(rawpath,record);records.append(record)
                if record['terminal'] or stop_requested(): break
                time.sleep(2)
            if record is None: break
            if record['terminal']:
                completed.add(ep['episode_id']);calls+=1
                consecutive_errors=consecutive_errors+1 if record['parse_status']=='provider_error' else 0
            report=summary(records,len(episodes),mode)
            report['last_episode']=ep['episode_id']
            atomic_json(out/f'{mode}-summary.json',report)
            if calls%10==0 or mode=='pilot':
                print(f'{model} {mode}: {len(completed)}/{len(episodes)} completed; {report["valid"]} valid; latest {record["latency_seconds"]:.1f}s',flush=True)
            if consecutive_errors>=3: print('Stopping after three consecutive transport failures.',flush=True);break
        report=summary(records,len(episodes),mode)
        report['resources_after']=snapshot()
        report['paused']=stop_requested()
        atomic_json(out/f'{mode}-summary.json',report)
        print(json.dumps(report,indent=2),flush=True)
        api('/api/generate',{'model':model,'keep_alive':0})

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',required=True,choices=sorted(ALLOWED))
    parser.add_argument('--mode',choices=['pilot','study'],required=True)
    parser.add_argument('--limit',type=int)
    args=parser.parse_args()
    signal.signal(signal.SIGINT,mark_stop);signal.signal(signal.SIGTERM,mark_stop)
    run(args.model,args.mode,args.limit)
