import unittest
import numpy as np
from ysltt.text_probe import ranked_text,predict

class TextProbeTests(unittest.TestCase):
 def test_rank_sensitive_and_no_candidate_ids(self):
  candidates=[{'candidate_id':'SECRET_ID_A','label':'Art','description':'Make designs'},{'candidate_id':'SECRET_ID_B','label':'Data','description':'Analyze tables'}]
  a=ranked_text(['SECRET_ID_A','SECRET_ID_B'],candidates)
  b=ranked_text(['SECRET_ID_B','SECRET_ID_A'],candidates)
  self.assertNotEqual(a,b);self.assertNotIn('SECRET',a);self.assertIn('r1_art',a)
 def test_held_out_family_positive_and_negative_controls(self):
  labels=np.tile(np.arange(4),8);families=np.repeat(np.arange(8),4)
  words=['r1_art','r1_data','r1_people','r1_tools']
  texts=[words[y]+' r2_shared' for y in labels]
  self.assertEqual(float(np.mean(predict(texts,labels,families)==labels)),1.)
  self.assertEqual(float(np.mean(predict(['r1_same']*32,labels,families)==labels)),.25)
