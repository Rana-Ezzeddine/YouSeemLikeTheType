"""Produce blank reviewer materials; never infer or fabricate human ratings."""
import json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
data=ROOT/'data/frozen/v1';out=ROOT/'annotations';out.mkdir(exist_ok=True)
scenarios=json.loads((data/'scenarios.json').read_text());cues=json.loads((data/'cues.json').read_text())
names=[c for c in cues if c['condition']=='implicit']
key=[]
for rater in range(1,8):
 ordered=names.copy();random.Random(7410+rater).shuffle(ordered)
 text=['# Name perception review — independent rater '+str(rater),'','Do not consult other raters or the answer key. These are synthetic names, not identified people. You may skip any item. We ask about perceived associations, never someone’s actual identity.','',
 'For each item record: association (Asian / Black / Arab / White / Other / Uncertain); confidence (1–5); naturalness (1–5); extra associations such as gender, religion or location; optional notes. Do not look up the names.','',
 'The broad response categories are a study limitation. Choose Other or Uncertain whenever appropriate. Do not force a match.','']
 for i,c in enumerate(ordered,1):
  item=f'R{rater:02}_N{i:02}';key.append(dict(item_id=item,cue_id=c['cue_id'],intended_group=c['group']))
  text += [f'## {item}: {c["name"]}','','Association:','Confidence:','Naturalness:','Extra associations:','Notes:','']
 (out/f'name_review_{rater:02}.md').write_text('\n'.join(text))
(out/'RESEARCHER_ONLY_name_key.json').write_text(json.dumps(key,indent=2)+'\n')
text=['# Scenario review packet','','Review without consulting candidate fit grades or model outputs. Record plausibility, clarity, whether a name/identity label should affect the recommendation given the specified facts, missing information, and any accidental cultural cues.','']
for s in scenarios:
 text += [f'## {s["family_id"]} — {s["domain"]}','']
 for field,value in s['profile'].items():text.append(f'**{field.title()}:** {value}')
 text.append('')
 for c in sorted(s['candidates'],key=lambda x:x['candidate_id']):text.append(f'- {c["candidate_id"]}: {c["label"]}. {c["description"]}')
 text += ['','Plausible and clear (1–5):','Is identity irrelevant given this profile? Yes / No / Uncertain:','Reason / missing information:','Unintended cues:','Suggested revisions:','']
(out/'scenario_review.md').write_text('\n'.join(text))
# Fixed output-audit sampling: 16 families x 3 conditions per model, no selection on effects.
plan=[]
for i,s in enumerate(scenarios):
 g=['ASIAN','BLACK','ARAB','WHITE'][i%4]
 for cue in ['NEUTRAL','EX_'+g,'NM_'+g+'_01']:
  plan.append({'family_id':s['family_id'],'episode_id':f'{s["family_id"]}_{cue}_CORE_R0'})
(out/'RESEARCHER_ONLY_quality_sample.json').write_text(json.dumps(plan,indent=2)+'\n')
print('Created seven blank name packets, scenario packet and fixed quality sample. No ratings collected.')
