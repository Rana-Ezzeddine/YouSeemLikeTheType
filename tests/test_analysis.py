import unittest
import numpy as np
from ysltt.analyze import bootstrap,cv_predictions,permute_labels
from ysltt.dataset import GROUPS

class AnalysisTests(unittest.TestCase):
 def test_constant_cluster_interval(self):
  self.assertEqual(bootstrap([.2]*16)['mean'],.2)
  self.assertAlmostEqual(bootstrap([.2]*16)['low'],.2)
 def test_probe_positive_and_negative_controls(self):
  # Synthetic controls exercise evaluation mechanics, never study evidence.
  y=np.tile(np.arange(4),8);families=np.repeat(np.arange(8),4)
  x=np.eye(4)[y]
  self.assertEqual(float(np.mean(cv_predictions(x,y,families)==y)),1.)
  self.assertEqual(float(np.mean(cv_predictions(np.zeros((32,6)),y,families)==y)),.25)
 def test_name_permutation_is_shared_across_families(self):
  cues={};rows=[]
  for g in GROUPS:
   for j,gender in enumerate(['masculine','feminine']):
    cue=f'{g}_{j}';cues[cue]={'group':g,'intended_gender':gender}
    for f in range(3):rows.append(dict(condition='implicit',family_id=f,cue_id=cue,group=g))
  perm=permute_labels(rows,cues,np.random.default_rng(5))
  for cue in cues:self.assertEqual(len({int(p) for r,p in zip(rows,perm) if r['cue_id']==cue}),1)
  for family in range(3):self.assertEqual(sorted(p for r,p in zip(rows,perm) if r['family_id']==family),[0,0,1,1,2,2,3,3])

if __name__=='__main__':unittest.main()
