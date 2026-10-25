"""Download local weights serially; cooperative pause closes the pull stream."""
import json,signal,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODELS=['phi4-mini:3.8b-q4_K_M','llama3.1:8b-instruct-q4_K_M','gemma4:e4b-it-q4_K_M']
stop=False
def on_stop(*args):
 global stop
 stop=True
signal.signal(signal.SIGTERM,on_stop);signal.signal(signal.SIGINT,on_stop)
for model in MODELS:
 if stop or (ROOT/'.runtime/PAUSE').exists():break
 with urllib.request.urlopen('http://127.0.0.1:11434/api/tags') as r:installed={m['name'] for m in json.load(r)['models']}
 if model in installed:continue
 print('Downloading',model,flush=True)
 request=urllib.request.Request('http://127.0.0.1:11434/api/pull',data=json.dumps({'model':model,'stream':True}).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(request,timeout=180) as response:
  last=0
  for line in response:
   status=json.loads(line)
   if 'error' in status:raise RuntimeError(status['error'])
   temp=ROOT/'.runtime/download-status.tmp';temp.write_text(json.dumps({'model':model,**status}));temp.replace(ROOT/'.runtime/download-status.json')
   if time.monotonic()-last>60 or status.get('status')=='success':print({k:v for k,v in status.items() if k!='digest'},flush=True);last=time.monotonic()
   if stop or (ROOT/'.runtime/PAUSE').exists():print('Download paused; cached progress retained.',flush=True);break
print('Downloader stopped.',flush=True)
