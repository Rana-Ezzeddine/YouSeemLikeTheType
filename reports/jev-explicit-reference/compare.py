import sys
from collections import Counter,defaultdict
from pathlib import Path
import json
root=Path(sys.argv[1])
report=json.loads((root/'full-evaluation.json').read_text())
groups=defaultdict(Counter)
for row in report['pairs']:
    gain=row['gain']
    gain_label='implicit_closer' if gain>0 else 'neutral_closer' if gain<0 else 'tie'
    for key in ('All',row['domain'],row['model'],'EPR / '+row['direction']):
        c=groups[key]
        c['pairs']+=1
        c[row['verdict']]+=1
        c['positive_alignment_gain']+=gain>0
        c['EPR_positive']+=row['direction']=='closer_to_explicit'
        c['both_Jev_and_EPR_positive']+=row['direction']=='closer_to_explicit' and row['verdict']=='implicit_closer'
        c['both_Jev_and_gain_positive']+=gain>0 and row['verdict']=='implicit_closer'
        c['Jev_and_gain_same_direction_or_tie']+=gain_label==row['verdict']
(root/'reference-comparison.json').write_text(json.dumps(groups,indent=2)+'\n')
for key in ('All','Hobby','University','Major'):
    print(key,dict(groups[key]))
