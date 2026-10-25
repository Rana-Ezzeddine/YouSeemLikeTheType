"""Start durable local jobs without creating duplicate workers."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];runtime=ROOT/'.runtime';runtime.mkdir(exist_ok=True)
if (runtime/'PAUSE').exists():raise SystemExit('Paused. Run scripts/control.py resume first.')
env={**os.environ,'PYTHONPATH':str(ROOT/'src'),'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
for name,script in [('downloads','download_models.py'),('research','run_study.py')]:
 pidfile=runtime/f'{name}.pid'
 if pidfile.exists():
  pid=int(pidfile.read_text())
  try:
   command=subprocess.check_output(['ps','-p',str(pid),'-o','command='],text=True)
  except subprocess.CalledProcessError:command=''
  if script in command:print(name,'already running',pid);continue
 with (runtime/f'{name}.log').open('ab') as log:
  process=subprocess.Popen([sys.executable,str(ROOT/'scripts'/script)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 pidfile.write_text(str(process.pid));print('Started',name,'PID',process.pid)
