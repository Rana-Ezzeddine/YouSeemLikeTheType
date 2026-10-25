"""Create/remove the cooperative pause flag; display exact recorded progress."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('action',choices=['pause','resume','status']);args=p.parse_args()
flag=ROOT/'.runtime/PAUSE';flag.parent.mkdir(exist_ok=True)
if args.action=='pause':flag.touch();print('Pause requested. Current inference can finish; no next call will start.')
if args.action=='resume':flag.unlink(missing_ok=True);print('Pause flag cleared. Start the orchestrator to continue missing work.')
print('Paused:',flag.exists())
for f in sorted((ROOT/'results').glob('*/*-summary.json')):
 d=json.loads(f.read_text());print(f.parent.name,f.stem,d['completed'],'/',d['expected'],'valid:',d['valid'],'status:',d['status'])
