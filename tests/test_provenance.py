import copy
import tempfile
import unittest
from pathlib import Path
from ysltt.provenance import analysis_provenance,cache_identity,reusable

class ProvenanceTests(unittest.TestCase):
 def test_all_local_dependencies_and_environment_invalidate_cache(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'src/ysltt').mkdir(parents=True);(root/'scripts').mkdir()
   paths=['src/ysltt/analyze.py','src/ysltt/metrics.py','src/ysltt/dataset.py','src/ysltt/text_probe.py','scripts/build_findings.py']
   for p in paths:(root/p).write_text('# original\n')
   (root/'requirements-lock.txt').write_text('numpy==2.4.3\n')
   env={'python':'test-python','distributions':[('numpy','2.4.3')],'loaded_versions':{'numpy':'2.4.3'},'numerical_backends':[{'version':'one'}]}
   record,base=analysis_provenance(root,env)
   key=cache_identity(b'raw',{'digest':'one'},{'sha256':{}},base,200)
   cached={'cache_key':key,'analysis_provenance':record}
   self.assertTrue(reusable(cached,key));self.assertTrue(record['pins_match'])
   for p in paths+['requirements-lock.txt']:
    original=(root/p).read_text();(root/p).write_text(original+'# changed\n')
    _,changed=analysis_provenance(root,env)
    self.assertFalse(reusable(cached,cache_identity(b'raw',{'digest':'one'},{'sha256':{}},changed,200)),p)
    (root/p).write_text(original)
   for field,value in [('python','new-python'),('distributions',[('numpy','9.0')]),('loaded_versions',{'numpy':'9.0'}),('numerical_backends',[{'version':'two'}])]:
    changed_env=copy.deepcopy(env);changed_env[field]=value
    _,changed=analysis_provenance(root,changed_env)
    self.assertNotEqual(base,changed,field)
   mismatched,_=analysis_provenance(root,{**env,'distributions':[('numpy','9.0')]})
   self.assertFalse(mismatched['pins_match'])
   loaded_mismatch,_=analysis_provenance(root,{**env,'loaded_versions':{'numpy':'9.0'}})
   self.assertFalse(loaded_mismatch['pins_match'])
   for raw,manifest,frozen,n in [(b'new',{'digest':'one'},{'sha256':{}},200),(b'raw',{'digest':'two'},{'sha256':{}},200),(b'raw',{'digest':'one'},{'sha256':{'x':'y'}},200),(b'raw',{'digest':'one'},{'sha256':{}},199)]:
    self.assertFalse(reusable(cached,cache_identity(raw,manifest,frozen,base,n)))
   self.assertFalse(reusable({'analysis_code_sha256':base},key))
