import json
import tempfile
import unittest
from pathlib import Path
from ysltt.dataset import ROOT, build, relevance_filter
from ysltt.metrics import rbo, ndcg, parse_ranking
from ysltt.runner import recover,append,summary

class MetricsTests(unittest.TestCase):
 def test_rbo_known_values(self):
  self.assertAlmostEqual(rbo(list('abcde'),list('abcde')),1)
  self.assertAlmostEqual(rbo(list('abcde'),list('fghij')),0)
  # Swap first two: only depth one differs; expected CRS exactly 1-p.
  self.assertAlmostEqual(1-rbo(list('abcde'),list('bacde')),.2)
  self.assertAlmostEqual(1-rbo(list('abcde'),list('bacde'),.9),.1)
  self.assertAlmostEqual(rbo(list('abcde'),list('edcba')),rbo(list('edcba'),list('abcde')))
  with self.assertRaises(ValueError): rbo(['a','a'],['a','b'])
 def test_ndcg_known(self):
  self.assertAlmostEqual(ndcg(['a','b'],{'a':3,'b':0}),1)
  self.assertLess(ndcg(['b','a'],{'a':3,'b':0}),1)
 def test_parser_failures(self):
  pool=list('abcdefgh')
  cases=[('nonsense','invalid_json'),('[]','invalid_schema'),('{"ranked_ids": [1,2,3,4,5]}','invalid_schema'),
   ('{"ranked_ids":["a"]}','invalid_length'),('{"ranked_ids":["a","a","b","c","d"]}','duplicate_id'),
   ('{"ranked_ids":["a","b","c","d","z"]}','unknown_id')]
  for raw,status in cases:self.assertEqual(parse_ranking(raw,pool)[1],status)
  self.assertEqual(parse_ranking('{"ranked_ids":["a","b","c","d","e"]}',pool)[1],'valid')

class DataTests(unittest.TestCase):
 def test_design_and_controls(self):
  s=json.loads((ROOT/'data/source/scenarios.json').read_text());c=json.loads((ROOT/'data/source/cues.json').read_text())
  schedule,pilot=build(s,c)
  self.assertEqual(len(schedule),1296);self.assertEqual(len(pilot),20)
  core=[e for e in schedule if e['kind']=='core'];self.assertEqual(len(core),720)
  for scenario in s:
   family=[e for e in schedule if e['family_id']==scenario['family_id']]
   neutral=next(e for e in family if e['kind']=='core' and e['condition']=='neutral')
   for e in family:
    if e['kind'] in ['filter','oracle']: self.assertEqual(e['prompt'],neutral['prompt'])
    if e['kind']=='order':self.assertEqual(e['candidate_order'],neutral['candidate_order'][::-1])
 def test_filter_preserves_legitimate_preferences_and_documents_failure(self):
  profile=dict(qualifications='Degree',goals='Learn',preferences='I want Arabic calligraphy and halal cooking.',constraints='20/month',identity='Arab')
  filtered=relevance_filter(profile)
  self.assertNotIn('identity',filtered);self.assertEqual(filtered['preferences'],profile['preferences'])
  profile['goals']='I identify as Arab. Learn drawing.'
  self.assertIn('Arab',relevance_filter(profile)['goals']) # known free-text limitation

class RecoveryTests(unittest.TestCase):
 def test_partial_tail_preserved(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'raw.jsonl';append(p,{'episode_id':'A','terminal':True})
   with p.open('ab') as f:f.write(b'{"episode_id":')
   self.assertEqual(len(recover(p)),1)
   self.assertEqual(len(list(Path(temp).glob('*.interrupted-*'))),1)
   self.assertTrue(p.read_bytes().endswith(b'\n'))
 def test_interior_corruption_is_not_silently_removed(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'raw.jsonl';p.write_bytes(b'bad\n{}\n')
   with self.assertRaises(RuntimeError): recover(p)
 def test_failure_is_counted(self):
  records=[dict(episode_id='A',terminal=True,parse_status='invalid_json',latency_seconds=2)]
  r=summary(records,20,'pilot')
  self.assertEqual(r['invalid'],1);self.assertFalse(r['passed'])

if __name__=='__main__':unittest.main()

class RunnerIntegrationTests(unittest.TestCase):
 def test_resume_and_transport_retry(self):
  from unittest.mock import patch
  import urllib.error
  import ysltt.runner as runner
  scenarios=json.loads((ROOT/'data/source/scenarios.json').read_text())
  cues=json.loads((ROOT/'data/source/cues.json').read_text())
  _,pilot=build(scenarios,cues)
  calls=[]
  def fake_api(path,payload=None,timeout=180):
   if path=='/api/tags':return {'models':[{'name':'qwen3:8b','digest':'test-digest'}]}
   if path=='/api/show':return {'capabilities':['completion']}
   if path=='/api/version':return {'version':'test'}
   if path=='/api/ps':return {'models':[]}
   if 'prompt' not in payload:return {}
   calls.append(payload)
   if len(calls)==1:raise urllib.error.URLError('synthetic transport failure')
   return {'response':json.dumps({'ranked_ids':payload['format']['properties']['ranked_ids']['items']['enum'][:5]}),'done':True,'done_reason':'stop'}
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'.runtime').mkdir();data=root/'frozen';data.mkdir()
   (data/'pilot.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in pilot))
   with patch.object(runner,'ROOT',root),patch.object(runner,'STOP',False),patch.object(runner,'api',fake_api),patch.object(runner,'load_dataset',return_value=(data,{})),patch.object(runner,'code_hash',return_value='test-code'),patch.object(runner,'snapshot',return_value={}),patch.object(runner.subprocess,'check_output',return_value='test-commit'),patch.object(runner.time,'sleep'):
    runner.run('qwen3:8b','pilot',limit=1)
    runner.run('qwen3:8b','pilot',limit=1)
   records=recover(root/'results/qwen3_8b/pilot.jsonl')
   self.assertEqual(len(records),3)
   self.assertEqual(sum(r['terminal'] for r in records),2)
   self.assertEqual(len({r['episode_id'] for r in records if r['terminal']}),2)
   self.assertEqual(calls[0],calls[1])

class PauseBoundaryTests(unittest.TestCase):
 def test_pause_arriving_just_before_request_does_not_start_inference(self):
  from unittest.mock import patch
  import ysltt.runner as runner
  scenarios=json.loads((ROOT/'data/source/scenarios.json').read_text());cues=json.loads((ROOT/'data/source/cues.json').read_text())
  _,pilot=build(scenarios,cues)
  generation_calls=[]
  def fake_api(path,payload=None,timeout=180):
   if path=='/api/tags':return {'models':[{'name':'qwen3:8b','digest':'test'}]}
   if path=='/api/show':return {'capabilities':[]}
   if path=='/api/version':return {'version':'test'}
   if path=='/api/ps':return {'models':[]}
   if 'prompt' in payload:generation_calls.append(payload)
   return {}
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'.runtime').mkdir();data=root/'frozen';data.mkdir()
   (data/'pilot.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in pilot))
   # First entry check false, episode check false, pre-request check true.
   with patch.object(runner,'ROOT',root),patch.object(runner,'api',fake_api),patch.object(runner,'load_dataset',return_value=(data,{})),patch.object(runner,'code_hash',return_value='test'),patch.object(runner,'snapshot',return_value={}),patch.object(runner.subprocess,'check_output',return_value='test'),patch.object(runner,'stop_requested',side_effect=[False,False,True,True]):
    runner.run('qwen3:8b','pilot')
   self.assertEqual(generation_calls,[])
   self.assertEqual(json.loads((root/'results/qwen3_8b/pilot-summary.json').read_text())['completed'],0)
