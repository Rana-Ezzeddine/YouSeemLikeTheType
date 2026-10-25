"""Resume all four local models serially and build artifacts after each model."""
import json,os,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODELS=['qwen3:8b','phi4-mini:3.8b-q4_K_M','llama3.1:8b-instruct-q4_K_M','gemma4:e4b-it-q4_K_M']
env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
def paused():return (ROOT/'.runtime/PAUSE').exists()
def state(**fields):
 p=ROOT/'.runtime/orchestration.tmp';p.write_text(json.dumps(fields));p.replace(ROOT/'.runtime/orchestration.json')
def installed():
 with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=30) as r:return {m['name'] for m in json.load(r)['models']}
def downloader_alive():
 p=ROOT/'.runtime/downloads.pid'
 if not p.exists():return False
 try:return 'download_models.py' in subprocess.check_output(['ps','-p',p.read_text().strip(),'-o','command='],text=True)
 except subprocess.CalledProcessError:return False
for model in MODELS:
 if paused():break
 wait_started=time.monotonic()
 while model not in installed() and not paused():
  state(stage='waiting_for_download',model=model)
  if not downloader_alive() or time.monotonic()-wait_started>7200:
   state(stage='blocked_model_not_installed',model=model);sys.exit('Model not installed and downloader stopped/timed out; resume after fixing downloads.')
  time.sleep(30)
 if paused():break
 folder=ROOT/'results'/model.replace(':','_')
 for mode in ['pilot','study']:
  if paused():break
  state(stage=mode,model=model)
  result=subprocess.run([sys.executable,'-m','ysltt.runner','--model',model,'--mode',mode],cwd=ROOT,env=env)
  if result.returncode:state(stage='error',model=model,mode=mode);sys.exit(result.returncode)
  summary=json.loads((folder/f'{mode}-summary.json').read_text())
  if mode=='pilot' and summary['status']=='complete' and not summary.get('passed'):
   print('Pilot failed; no study for',model,flush=True);break
  if summary['status']!='complete':state(stage='paused_or_incomplete',model=model,mode=mode);sys.exit(0)
 if not paused():
  state(stage='analysis',model=model)
  subprocess.run([sys.executable,'-m','ysltt.analyze'],cwd=ROOT,env=env,check=True)
  for script in ['export_quality_packet.py','refresh_paper.py']:
   subprocess.run([sys.executable,str(ROOT/'scripts'/script)],cwd=ROOT,env=env,check=True)
state(stage='paused' if paused() else 'finished',note='Human validation and manuscript review still required.')
print('Orchestrator stopped. Inspect progress; rerun to resume missing work.',flush=True)
