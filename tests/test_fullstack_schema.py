import unittest,copy,json,io,zipfile
from fullstack_schema import validate_full,template,normalize_model_output,TEMPLATES
from fullstack_compiler import compile_web
class FullSchema(unittest.TestCase):
 def test_all_starters(self):
  for name in TEMPLATES:self.assertTrue(validate_full(template(name))['entities'])
 def test_bad_reference(self):
  d=template('crm');d['entities'][1]['fields'][1]['entity']='not_found'
  with self.assertRaises(ValueError):validate_full(d)
 def test_invalid_keys(self):
  d=template('crm');d['entities'][0]['fields'][0]['key']='__proto__'
  with self.assertRaises(ValueError):validate_full(d)
 def test_duplicate(self):
  d=template('crm');d['entities'][1]['key']=d['entities'][0]['key']
  with self.assertRaises(ValueError):validate_full(d)
 def test_color_status_normalization(self):
  d=template('crm');d['color']='#333';d.pop('theme');f=d['entities'][1]['fields'][-1];f['type']='text'
  out=validate_full(normalize_model_output(d,'Dark theme'));self.assertEqual(out['theme'],'dark');self.assertEqual(out['entities'][1]['fields'][-1]['type'],'status');self.assertEqual(out['color'],'#7898d9')
 def test_page_slug(self):
  d=template('crm');d['pages'].append(copy.deepcopy(d['pages'][0]))
  with self.assertRaises(ValueError):validate_full(d)
 def test_export(self):
  d=template('school');z=zipfile.ZipFile(io.BytesIO(compile_web('sample',d,1)));self.assertIsNone(z.testzip());self.assertEqual(json.loads(z.read('schema.json')),d);self.assertFalse(any('sqlite' in x for x in z.namelist()))
if __name__=='__main__':unittest.main()
