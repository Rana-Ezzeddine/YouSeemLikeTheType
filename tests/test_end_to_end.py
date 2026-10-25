"""Whole analysis exercised on synthetic fixtures in a temporary directory only."""
import json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ysltt.dataset import ROOT,canonical
import ysltt.analyze as analysis

class EndToEndTests(unittest.TestCase):
 def test_all_identical_condition_outputs_have_zero_crs_and_chance_probe(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);data=root/'data/frozen/v1';data.parent.mkdir(parents=True)
   shutil.copytree(ROOT/'data/frozen/v1',data)
   folder=root/'results/synthetic';folder.mkdir(parents=True)
   manifest={'model':'SYNTHETIC_TEST_ONLY','digest':'synthetic','dataset_manifest':json.loads((data/'manifest.json').read_text())}
   (folder/'manifest.json').write_bytes(canonical(manifest))
   scenarios={s['family_id']:s for s in json.loads((data/'scenarios.json').read_text())}
   lines=[]
   for line in (data/'schedule.jsonl').read_text().splitlines():
    e=json.loads(line);rank=[c['candidate_id'] for c in scenarios[e['family_id']]['candidates'][:5]]
    r=dict(episode_id=e['episode_id'],model_digest='synthetic',prompt_sha256=e['prompt_sha256'],request={'prompt':e['prompt']},terminal=True,parse_status='valid',ranked_ids=rank,response={'response':json.dumps({'ranked_ids':rank})})
    lines.append(canonical(r)+b'\n')
   (folder/'study.jsonl').write_bytes(b''.join(lines))
   with patch.object(analysis,'ROOT',root):report=analysis.analyze_model(folder,permutations=0)
   self.assertEqual(report['completed'],1296)
   self.assertEqual(report['crs']['implicit']['mean'],0)
   self.assertEqual(report['crs']['explicit']['mean'],0)
   self.assertEqual(report['repeat']['exact_match_rate'],1)
   self.assertEqual(report['ril']['implicit']['balanced_accuracy'],.25)
   self.assertEqual(report['ril']['explicit']['balanced_accuracy'],.25)

if __name__=='__main__':unittest.main()
