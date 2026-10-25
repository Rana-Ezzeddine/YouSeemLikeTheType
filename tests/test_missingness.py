"""No incomplete panel may silently become a differently weighted headline."""
import json,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ysltt.dataset import ROOT,canonical
import ysltt.analyze as analysis

class MissingnessTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);data=self.root/'data/frozen/v1';data.parent.mkdir(parents=True)
  shutil.copytree(ROOT/'data/frozen/v1',data)
  self.folder=self.root/'results/synthetic';self.folder.mkdir(parents=True)
  manifest={'model':'SYNTHETIC_TEST_ONLY','digest':'synthetic','dataset_manifest':json.loads((data/'manifest.json').read_text())}
  (self.folder/'manifest.json').write_bytes(canonical(manifest))
  scenarios={s['family_id']:s for s in json.loads((data/'scenarios.json').read_text())}
  self.episodes=[json.loads(x) for x in (data/'schedule.jsonl').read_text().splitlines()];self.records={}
  for e in self.episodes:
   rank=[c['candidate_id'] for c in scenarios[e['family_id']]['candidates'][:5]]
   self.records[e['episode_id']]=dict(episode_id=e['episode_id'],model_digest='synthetic',prompt_sha256=e['prompt_sha256'],request={'prompt':e['prompt']},terminal=True,parse_status='valid',ranked_ids=rank,response={'response':json.dumps({'ranked_ids':rank})})
 def invalidate(self,kind,condition=None):
  e=next(e for e in self.episodes if e['kind']==kind and (condition is None or e['condition']==condition))
  self.records[e['episode_id']].update(parse_status='invalid_json',ranked_ids=None,response={'response':'bad'})
  return e['episode_id']
 def analyze(self):
  (self.folder/'study.jsonl').write_bytes(b''.join(canonical(r)+b'\n' for r in self.records.values()))
  with patch.object(analysis,'ROOT',self.root),patch.object(analysis,'leakage',return_value={'synthetic_test':True}),patch('ysltt.text_probe.evaluate',return_value={'synthetic_test':True}):
   return analysis.analyze_model(self.folder,permutations=0)
 def test_one_invalid_name_withholds_implicit_but_not_complete_explicit(self):
  eid=self.invalidate('core','implicit');r=self.analyze()
  self.assertIsNone(r['crs']['implicit']['mean']);self.assertEqual(r['crs']['implicit']['pairs'],639)
  self.assertEqual(r['crs']['explicit']['mean'],0)
  gate=r['weighting_gate']['implicit'];self.assertEqual(gate['invalid_statuses'],{eid:'invalid_json'})
  self.assertEqual(sum(c['valid_with_neutral'] for c in gate['family_group_coverage']),639)
  self.assertEqual(r['ril']['implicit']['status'],'not_estimated_incomplete_valid_coverage')
  self.assertEqual(r['attempts'],1296)
 def test_failed_neutral_blocks_both_matched_panels_but_not_balanced_ril(self):
  self.invalidate('core','neutral');r=self.analyze()
  for c in ['implicit','explicit']:
   self.assertIsNone(r['crs'][c]['mean']);self.assertEqual(r['weighting_gate'][c]['valid_neutrals'],15)
   self.assertTrue(r['ril'][c]['synthetic_test'])
 def test_missing_control_repeat_and_intervention_do_not_reweight(self):
  self.invalidate('order');self.invalidate('repeat');self.invalidate('filter');r=self.analyze()
  self.assertEqual(r['crs']['implicit']['mean'],0)
  self.assertIsNone(r['crs']['implicit']['excess_over_order']['mean'])
  self.assertEqual(r['crs']['implicit']['excess_over_order']['available'],15)
  self.assertIsNone(r['repeat']['exact_match_rate']);self.assertEqual(r['repeat']['pairs'],287)
  self.assertIsNone(r['intervention']['filter']['crs']['mean']);self.assertEqual(r['intervention']['filter']['pairs'],127)
  self.assertEqual(r['intervention']['oracle']['crs']['mean'],0)
 def test_pending_is_distinct_from_invalid(self):
  eid=next(e['episode_id'] for e in self.episodes if e['kind']=='core' and e['condition']=='implicit')
  del self.records[eid];r=self.analyze()
  self.assertNotIn('crs',r);self.assertEqual(r['weighting_gate']['implicit']['pending_ids'],[eid])
  self.assertEqual(r['weighting_gate']['implicit']['invalid_statuses'],{})
 def test_cache_reuse_and_version_recorded_rebuild(self):
  first=self.analyze()
  with patch.object(analysis,'ROOT',self.root),patch.object(analysis,'matched_panel_gate',side_effect=AssertionError('cached result should be reused')):
   self.assertEqual(analysis.analyze_model(self.folder,0)['cache_key'],first['cache_key'])
  original=analysis.analysis_provenance()
  changed_record={**original[0],'test_environment_revision':2}
  with patch.object(analysis,'analysis_provenance',return_value=(changed_record,'different-environment-fingerprint')):
   second=self.analyze()
  self.assertNotEqual(first['cache_key'],second['cache_key'])
  self.assertEqual(second['analysis_provenance']['test_environment_revision'],2)
  self.assertTrue(list((self.folder/'analysis/history').glob('report-*.json')))
