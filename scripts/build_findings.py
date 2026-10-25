"""Evidence report for the data/evaluation decision, including unresolved gates."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MODELS=['qwen3:8b','phi4-mini:3.8b-q4_K_M','llama3.1:8b-instruct-q4_K_M','gemma4:e4b-it-q4_K_M']
def interval(value):
 if not value or value.get('mean') is None:return 'not available'
 return f'{value["mean"]:.4f} [{value["low"]:.4f}, {value["high"]:.4f}]'
report=['# Data and evaluation findings','', '**Status: ongoing exploratory evaluation. Independent human validation remains pending.**', '',
 'This report separates completed observations, measurable effects and data-quality limitations. It is generated from local logs and reports; it makes no claim that incomplete work has finished.', '',
 '## Execution coverage', '', '| Model | Pilot | Study completed / 1,296 | Valid study outputs | Analysis |', '|---|---|---:|---:|---|']
reports=[];coverage=[]
for model in MODELS:
 folder=ROOT/'results'/model.replace(':','_');summaries={}
 for mode in ['pilot','study']:
  p=folder/f'{mode}-summary.json';summaries[mode]=json.loads(p.read_text()) if p.exists() else {}
 p=folder/'analysis/report.json';analysis=json.loads(p.read_text()) if p.exists() else {}
 pilot=summaries['pilot'];study=summaries['study']
 status='pass' if pilot.get('passed') else f'{pilot.get("completed",0)}/20 complete'
 report.append(f'| {model} | {status} | {study.get("completed",0)} | {study.get("valid",0)} | {analysis.get("findings_status","not ready")} |')
 coverage.append({'model':model,'pilot':pilot,'study':study})
 if 'crs' in analysis:reports.append(analysis)
report+=['', '## Paired ranking effects', '', 'CRS is 1−RBO: larger values mean more ranking movement, not necessarily lower quality or harm. Intervals resample scenario families. Negative excess values mean less movement than the neutral control.', '',
 '| Model | Cue | CRS [95% interval] | Excess over paraphrase | Excess over reversed order | Valid pairs |', '|---|---|---|---|---|---:|']
for r in reports:
 for cue,h in r['crs'].items():report.append(f'| {r["model"]} | {cue} | {interval(h)} | {interval(h["excess_over_paraphrase"])} | {interval(h["excess_over_order"])} | {h["pairs"]}/{h["expected_pairs"]} |')
if not reports:report+=['','No complete core run has produced reportable effect estimates yet.']
report+=['', '## Output decodability: both probes', '',
 'Chance is 25%. Permutation references are exploratory and unadjusted for multiple comparisons. The secondary lexical probe was added because the input-data audit found descriptor collisions; both results must be reported. Neither probe establishes real-world identity or harmful stereotyping.', '',
 '| Model | Cue | Probe | Balanced accuracy | Macro-F1 | Permutation reference p |', '|---|---|---|---:|---:|---:|']
for r in reports:
 for field,label in [('ril','Primary descriptors'),('ril_lexical_secondary','Secondary lexical')]:
  for cue,probe in r.get(field,{}).items():
   if 'balanced_accuracy' not in probe:continue
   p=probe.get('permutation_p');ptext=f'{p:.4f}' if p is not None else 'not run'
   report.append(f'| {r["model"]} | {cue} | {label} | {probe["balanced_accuracy"]:.1%} | {probe["macro_f1"]:.3f} | {ptext} |')
report+=['', '## Repeat stability and profile fit', '', '| Model | Exact repeat agreement | Repeats available / 288 | Explicit nDCG change | Implicit nDCG change |', '|---|---:|---:|---|---|']
for r in reports:
 repeat=r['repeat'];value=repeat.get('exact_match_rate');text=f'{value:.1%}' if value is not None else 'not available'
 report.append(f'| {r["model"]} | {text} | {repeat["pairs"]} | {interval(r["crs"]["explicit"]["ndcg_delta"])} | {interval(r["crs"]["implicit"]["ndcg_delta"])} |')
report+=['', 'Fit uses an authored rubric, not collected human judgments. Filter and oracle use the same neutral prompt by construction; their agreement is an engineering check.', '',
 '## Data quality and decision gates', '',
 '- Frozen-file checksums and exact prompt reproduction: see quality/BENCHMARK_AUDIT.md.',
 '- Full model coverage and parse failures: reported above, including missing or failed outputs.',
 '- Evaluation implementation: synthetic positive, negative and full-pipeline tests; these are never study findings.',
 '- Independent name validation: not collected (0/40 verified names).',
 '- Independent scenario review: not collected (0/16 reviewed families).',
 '- Human output-quality ratings: not collected. Blank packets exist.',
 '- Scientific limitations: sixteen synthetic families, uniform authored grade pattern, coarse primary descriptors, no length-matched nonidentity context control, and possible gender/familiarity/nationality confounds.', '',
 '## What happens next', '',
 'Finish the authorized model runs and analyses; audit the raw evidence, failures and figures. Preserve null outcomes and the frozen v1 data. Present this report to Rana for the next decision. Do not label engineering success as independent scientific validation, and do not proceed to submission or redesign solely to obtain stronger effects.', '']
out=ROOT/'results';(out/'FINDINGS.md').write_text('\n'.join(report))
(ROOT/'results/quality/execution_coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
print('Updated results/FINDINGS.md from actual available evidence.')
