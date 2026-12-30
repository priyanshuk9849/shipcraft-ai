"""Local Agent Studio integration regression; mocked model response is explicit."""
import os,sys,json,tempfile,unittest,zipfile,io
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
temp=tempfile.TemporaryDirectory()
os.environ["SHIPCRAFT_DB"]=temp.name+"/test.sqlite"
os.environ["SHIPCRAFT_AI"]="1"
from app import app
from fastapi.testclient import TestClient
from agent_studio import validate_files
BASE="/api/agent-projects"
PLAN={"name":"Book Garden","summary":"A book lending club","features":["Browse books","Manage loans"],"questions":["What color?"],"kind":"site"}
FILES={"index.html":"<main><h1>Book Garden</h1><button id='change'>Show</button><p id='result'></p></main>","style.css":"body{background:#fdf5ee;color:#323232}","app.js":"document.getElementById('change').onclick=()=>document.getElementById('result').textContent='Ready';"}
class Reply:
 def __init__(self,x):self.x=x
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def read(self,*a):return json.dumps({"choices":[{"message":{"content":self.x if isinstance(self.x,str) else json.dumps(self.x)}}]}).encode()
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=TestClient(app,base_url="http://127.0.0.1:8769")
  self.h={"Origin":"http://127.0.0.1:8769"}
  self.assertEqual(self.c.get(BASE).status_code,401)
  self.assertEqual(self.c.get("/agent-studio/").status_code,200)
 def post(self,url,value):return self.c.post(url,json=value,headers=self.h)
 def model(self,*out):
  return patch("urllib.request.OpenerDirector.open",side_effect=[Reply(x) for x in out])
 def test_workflow(self):
  with self.model(PLAN):r=self.post(BASE,{"prompt":"Make a book website"})
  self.assertEqual(r.status_code,200,r.text);p=r.json();path=BASE+"/"+p["id"]
  self.assertEqual(self.post(path+"/build",{"confirm":False}).status_code,409)
  plan={**PLAN,"questions":[]}
  with self.model(plan):self.assertEqual(self.post(path+"/plan",{"message":"Pink"}).status_code,200)
  with self.model(FILES):b=self.post(path+"/build",{"confirm":True})
  self.assertEqual(b.status_code,200,b.text);self.assertEqual(b.json()["revision"],1)
  preview=self.c.get("/agent-preview/"+p["id"]+"/1")
  self.assertEqual(preview.status_code,200);self.assertIn("sandbox allow-scripts",preview.headers["Content-Security-Policy"]);self.assertIn("Book Garden",preview.text)
  with self.model({"style.css":"body{background:#113344;color:white}"}):r=self.post(path+"/revise",{"revision":1,"file":"auto","message":"Make dark"})
  self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()["revision"],2);self.assertEqual(r.json()["source"]["files"]["index.html"],FILES["index.html"])
  self.assertEqual(self.post(path+"/save",{"revision":1,"files":FILES}).status_code,409)
  self.assertEqual(self.post(path+"/save",{"revision":2,"files":{**FILES,"index.html":"<script>alert(1)</script>"}}).status_code,422)
  self.assertEqual(self.post(path+"/restore",{"revision":1}).json()["revision"],3)
  self.assertEqual(len(self.c.get(path+"/history").json()),3)
  z=zipfile.ZipFile(io.BytesIO(self.c.get(path+"/export").content));self.assertIsNone(z.testzip());self.assertIn("Book Garden",z.read("website/index.html").decode())
  self.assertEqual(self.c.post(path+"/restore",json={"revision":1},headers={"Origin":"http://evil.example"}).status_code,403)
 def test_missing_behavior_repair_and_data_export(self):
  plan={**PLAN,"kind":"data","questions":[]}
  schema={"name":"Book Garden","description":"Track books","color":"#234d3f","entities":[{"key":"books","label":"Books","fields":[{"key":"title","label":"Title","type":"text","required":True}]}]}
  with self.model(plan):r=self.post(BASE,{"prompt":"Build a library data workspace"})
  path=BASE+"/"+r.json()["id"]
  with self.model({**FILES,"app.js":""},FILES["app.js"],schema):
   b=self.post(path+"/build",{"confirm":True})
  self.assertEqual(b.status_code,200,b.text)
  self.assertEqual(b.json()["source"]["files"]["app.js"],FILES["app.js"])
  z=zipfile.ZipFile(io.BytesIO(self.c.get(path+"/export").content))
  self.assertIn("data-app/app.py",z.namelist());self.assertEqual(json.loads(z.read("data-app/schema.json"))["entities"][0]["key"],"books")
  self.assertGreaterEqual(len(self.c.get(path+"/qa").json()["checks"]),8)
 def test_unsafe(self):
  for f in [{"index.html":"<img src='https://x.com/x'>"},{"index.html":"<a href='https://x.com'>click</a>"},{"style.css":"@import 'https://x.com';"},{"app.js":"fetch('https://x.com')"},{"index.html":"<p onclick='x()'>click</p>"},{"app.js":"const = ;"}]:
   with self.subTest(f=f): 
    with self.assertRaises(ValueError):validate_files({**FILES,**f})
if __name__=="__main__":unittest.main(verbosity=2)
