import unittest, json, zipfile, io
from engine import validate, bundle, TEMPLATES
class EngineTests(unittest.TestCase):
 def test_templates(self):
  for t in TEMPLATES.values():self.assertEqual(validate(t),t)
 def test_bad_fields(self):
  for invalid in [dict(TEMPLATES['tasks'],color='red'),dict(TEMPLATES['tasks'],fields=[{'key':'id','label':'ID','type':'text'}]),dict(TEMPLATES['tasks'],fields=[{'key':'a','label':'A','type':'number'}])]:
   with self.assertRaises(ValueError):validate(invalid)
 def test_duplicate(self):
  x=dict(TEMPLATES['tasks'],fields=[TEMPLATES['tasks']['fields'][0]]*2)
  with self.assertRaises(ValueError):validate(x)
 def test_exports(self):
  for target,required in [('pwa','manifest.webmanifest'),('extension','manifest.json'),('desktop','main.cjs')]:
   z=zipfile.ZipFile(io.BytesIO(bundle('a'*32,TEMPLATES['tasks'],target)))
   self.assertIn(required,z.namelist());self.assertIn('runtime.js',z.namelist());self.assertTrue(z.read('icon128.png').startswith(b'\x89PNG'))
   if target=='extension':
    m=json.loads(z.read(required));self.assertEqual(m['manifest_version'],3);self.assertNotIn('host_permissions',m)
 def test_injection(self):
  d=dict(TEMPLATES['tasks'],name='<script>alert(1)</script>')
  z=zipfile.ZipFile(io.BytesIO(bundle('a'*32,d,'extension')))
  self.assertNotIn(b'<script>alert',z.read('index.html'))
 def test_target(self):
  with self.assertRaises(ValueError):bundle('a'*32,TEMPLATES['tasks'],'exe')
if __name__=='__main__':unittest.main()
