"""Actual local Qwen planning plus independently running generated backend."""
import os,sys,subprocess,time,tempfile,httpx,zipfile,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];base='http://127.0.0.1:8767'
with tempfile.TemporaryDirectory() as d:
 p=subprocess.Popen([sys.executable,'start.py','--port','8767','--model',os.environ['SC_MODEL'],'--llama-server',os.environ['SC_LLAMA_SERVER']],cwd=ROOT,env=dict(os.environ,SHIPCRAFT_DB=d+'/test.db'),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  c=httpx.Client(trust_env=False,timeout=180)
  for _ in range(180):
   if p.poll() is not None:raise RuntimeError('start failed')
   try:
    if c.get(base).status_code==200:break
   except httpx.HTTPError:pass
   time.sleep(.4)
  assert c.get(base+'/api/status').json()['model_enabled']
  t=time.monotonic()
  r=c.post(base+'/api/web-generate',headers={'Origin':base},json={'prompt':'Create a library management website with two collections: Books with title and author; Loans with borrower name and a reference to Books, and due date. Include an About content page.'})
  print('Actual local CPU response',r.status_code,'elapsed seconds',round(time.monotonic()-t,2),r.text,flush=True)
  assert r.status_code==200
  out=r.json();assert out['mode']=='local_model'
  q=out['project'];spec=q['definition'];assert 'library' in spec['name'].lower() or 'book' in spec['name'].lower(),spec
  entities=spec['entities'];assert len(entities)>=2 and any(f['type']=='reference' for e in entities for f in e['fields']),spec
  book=next(e for e in entities if any('book' in x for x in (e['label'].lower(),e['key'].lower())))
  prev=base+'/fullstack-preview/'+q['id']+'/1/'
  assert c.get(prev+'api/config').json()['name']==spec['name']
  assert c.get(prev+'api/dashboard').status_code==401
  h={'Origin':base}
  assert c.post(prev+'api/register',headers=h,json={'email':'localcpu@example.test','password':'Synthetic-CPU-123456'}).status_code==200
  # Construct valid record according to actual generated fields; test first entity.
  def sample(field):
   return {'text':'CPU generated sample','email':'sample@example.test','number':12,'date':'2027-01-04','status':(field.get('options') or ['New'])[0]}.get(field['type'])
  assert not any(f['type']=='reference' for f in book['fields'])
  rec=c.post(prev+'api/resources/'+book['key'],headers=h,json={f['key']:sample(f) for f in book['fields']})
  assert rec.status_code==200,rec.text
  assert c.get(prev+'api/dashboard').json()['counts'][book['key']]==1
  export=c.get(base+'/api/web-projects/'+q['id']+'/export');assert export.status_code==200
  z=zipfile.ZipFile(io.BytesIO(export.content));assert z.testzip() is None
  (ROOT/'sample-exports'/'CPU_Library_Website_fullstack.zip').write_bytes(export.content)
  print('PASS CPU prompt-to-two related collections + real authenticated DB record + standalone source ZIP',flush=True)
  t=time.monotonic();extra=c.post(base+'/api/web-generate',headers=h,json={'prompt':'Create a small repair workshop website with Customers (name,email) and Repairs (title, customer reference, repair cost, status). Dark theme.'});print('Second prompt',extra.status_code,'elapsed seconds',round(time.monotonic()-t,2),extra.text,flush=True);assert extra.status_code==200;spec2=extra.json()['project']['definition'];assert len(spec2['entities'])>=2 and any(f['type']=='reference' for e in spec2['entities'] for f in e['fields']);print('PASS second CPU website schema',flush=True)
 finally:p.terminate();p.wait(timeout=20)
