"""Run the chat planner's exact browser-generated archive in an independent process."""
from pathlib import Path
import json,zipfile,tempfile,subprocess,sys,time,httpx
ROOT=Path(__file__).resolve().parents[1]
n=0
def check(cond,label):
 global n
 assert cond,label
 n+=1;print("PASS",label,flush=True)
with tempfile.TemporaryDirectory() as td:
 target=Path(td);archive=target/'conversation.zip'
 subprocess.run(['node',str(ROOT/'tests/test_conversation.cjs'),str(archive)],check=True)
 with zipfile.ZipFile(archive) as z:
  check(z.testzip() is None,'archive CRC');z.extractall(target)
 p=subprocess.Popen([sys.executable,'start.py','--port','8798'],cwd=target,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  base='http://127.0.0.1:8798';h={'Origin':base};a=httpx.Client(trust_env=False,timeout=10);b=httpx.Client(trust_env=False,timeout=10)
  def ready():
   for _ in range(100):
    try:
     if a.get(base+'/api/config').status_code==200:return
    except httpx.HTTPError:time.sleep(.1)
   raise RuntimeError('boot failed')
  ready()
  config=a.get(base+'/api/config');check(config.json()['name']=='CareConnect' and config.json()['preset']=='noir','standalone exact conversation schema')
  check('camera=()' in config.headers['permissions-policy'] and config.headers['x-frame-options']=='DENY' and 'frame-ancestors' in config.headers['content-security-policy'],'HTTP hardened headers')
  check(a.post(base+'/api/register',headers={'Origin':'https://evil.example'},json={'email':'a@example.test','password':'Synthetic-12345'}).status_code==403,'cross-origin blocked')
  check(a.post(base+'/api/register',headers=h,content='{}').status_code==415,'non-JSON body blocked')
  check(a.post(base+'/api/register',headers=h,json={'email':'a@example.test','password':'Synthetic-12345'}).status_code==200,'account one signup')
  check(b.post(base+'/api/register',headers=h,json={'email':'b@example.test','password':'Synthetic-12345'}).status_code==200,'account two signup')
  r=a.post(base+'/api/resources/patients',headers=h,json={'name':'Synthetic patient','phone':None,'email':'example@example.test'});check(r.status_code==200,'real patient record');pid=r.json()['id']
  r=a.post(base+'/api/resources/appointments',headers=h,json={'title':'Consultation','patient':pid,'date':'2027-01-15','status':'requested'});check(r.status_code==200,'linked appointment record')
  check(b.get(base+'/api/resources/patients').json()==[],'other account list isolated')
  check(b.get(base+'/api/resources/patients/'+pid).status_code==404,'other account direct ID blocked')
  check(b.post(base+'/api/resources/appointments',headers=h,json={'title':'Cross-account','patient':pid,'date':'2027-01-15','status':'requested'}).status_code==422,'cross-account relationship denied')
  check(a.get(base+'/api/dashboard').json()['counts']['appointments']==1,'dashboard reads actual database')
  check(a.post(base+'/api/resources/patients',headers=h,json={'name':'x'*33000,'phone':None,'email':None}).status_code==413,'oversized request blocked')
  result=a.post(base+'/api/resources/patients',headers=h,json={'name':"Robert'); DROP TABLE users;--",'phone':None,'email':"fixture@example.test"})
  check(result.status_code==200,'SQL injection string stored as inert data')
  check(a.get(base+'/api/me').status_code==200,'users table intact')
  c=httpx.Client(trust_env=False);check(c.get(base+'/api/resources/patients').status_code==401,'unauthenticated data blocked')
  p.terminate();p.wait();p=subprocess.Popen([sys.executable,'start.py','--port','8798'],cwd=target,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);ready()
  check(len(a.get(base+'/api/resources/patients').json())==2,'record data survives restart')
  print('TOTAL',n,'backend/security checks passed')
 finally:p.terminate();p.wait()
