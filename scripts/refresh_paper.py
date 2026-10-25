"""Update only the generated results section from actual analysis artifacts."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if (ROOT/'.runtime/EVALUATION_ONLY').exists():
 print('Manuscript updates deferred: current user scope is data and evaluation.')
 raise SystemExit(0)
path=ROOT/'results/summary/reports.json'
reports=json.loads(path.read_text()) if path.exists() else []
text=['Results remain exploratory; independent human validation is pending.','',
      '| Model | Scheduled observations completed | Core result status |','|---|---:|---|']
for r in reports:text.append(f'| {r["model"]} | {r["completed"]}/1296 | {r["findings_status"]} |')
if not reports:text.append('No study results are available yet.')
for r in reports:
 if 'crs' not in r:continue
 text+=['',f'### {r["model"]}','',f'Immutable model digest: `{r["digest"]}`.','']
 for condition,h in r['crs'].items():
  if h['mean'] is None:continue
  text.append(f'{condition.title()} cues: mean CRS {h["mean"]:.4f}, 95% family-bootstrap interval [{h["low"]:.4f}, {h["high"]:.4f}], {h["pairs"]}/{h["expected_pairs"]} valid matched pairs across {h["families"]} families. Top-one change rate {h["top1_change"]["mean"]:.1%}.')
  for control in ['order','paraphrase']:
   delta=h['excess_over_'+control]
   if delta['mean'] is not None:text.append(f'Paired excess CRS over {control} control: {delta["mean"]:.4f} [{delta["low"]:.4f}, {delta["high"]:.4f}], {delta["families"]} matched families.')
  leak=r.get('ril',{}).get(condition,{})
  if 'balanced_accuracy' in leak:text.append(f'Descriptor-probe balanced accuracy {leak["balanced_accuracy"]:.1%}; macro-F1 {leak["macro_f1"]:.3f}; {leak["permutations"]}-permutation reference p={leak["permutation_p"]:.4f}. This is an exploratory diagnostic.')
  text.append('')
 text.append(f'Repeat exact-match rate: {r["repeat"]["exact_match_rate"]}; {r["repeat"]["pairs"]}/288 available repeat comparisons. Filter/oracle are identical-prompt controls by construction.')
 text.append(f'Full failures, sensitivity and fit results: `results/{r["model"].replace(":","_")}/analysis/report.json`.')
text+=['','No missing human judgments have been substituted with model-generated ratings.']
file=ROOT/'paper/MANUSCRIPT.md';source=file.read_text();start='<!-- GENERATED_RESULTS_START -->';end='<!-- GENERATED_RESULTS_END -->'
a,rest=source.split(start,1);_,b=rest.split(end,1);file.write_text(a+start+'\n'+'\n'.join(text)+'\n'+end+b)
print('Refreshed manuscript results from real analysis files.')
