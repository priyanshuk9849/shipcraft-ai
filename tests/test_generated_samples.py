"""Launch the two genuinely model-planned exported sample websites independently."""
from pathlib import Path
import json,zipfile,tempfile,subprocess,httpx,os,sys,time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SAMPLES={
 'CPU_Library_Website_fullstack.zip':('books',{'title':'Synthetic book','author':'Sample author'},'loans',lambda pk:{'reader':'Sample reader','book':pk,'due_date':'2027-01-20'}),
 'CPU_Repair_Workshop_fullstack.zip':('customers',{'name':'Sample customer','email':'test@example.test'},'repairs',lambda pk:{'title':'Repair test','customer':pk,'repair_cost':120,'status':'Pending'})
}
for file,(first,data,second,dependent) in SAMPLES.items():
 with tempfile.TemporaryDirectory() as tmp:
  with zipfile.ZipFile(ROOT/'sample-exports'/file) as z:z.extractall(tmp)
  p=subprocess.Popen([sys.executable,'start.py','--port','8083'],cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   c=httpx.Client(trust_env=False,timeout=20);base='http://127.0.0.1:8083';hdr={'Origin':base}
   for _ in range(100):
    try:
     if c.get(base).status_code==200:break
    except httpx.HTTPError:time.sleep(.2)
   spec=c.get(base+'/api/config').json();assert c.get(base+'/api/dashboard').status_code==401
   assert c.post(base+'/api/register',headers=hdr,json={'email':'sample@example.test','password':'Synthetic-Sample-1234'}).status_code==200
   a=c.post(base+'/api/resources/'+first,headers=hdr,json=data);assert a.status_code==200,a.text
   b=c.post(base+'/api/resources/'+second,headers=hdr,json=dependent(a.json()['id']));assert b.status_code==200,b.text
   assert c.get(base+'/api/dashboard').json()['counts']=={first:1,second:1}
   print('PASS independent',spec['name'],'linked data',flush=True)
   if first=='books':
    with sync_playwright() as pw:
     browser=pw.chromium.launch(executable_path=os.getenv('SC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox'])
     page=browser.new_page(viewport={'width':1440,'height':900});page.goto(base);page.get_by_text('Library Management',exact=True).first.wait_for();page.screenshot(path=str(ROOT/'CPU_Generated_Library_Website.png'),full_page=True);browser.close()
  finally:p.terminate();p.wait(timeout=10)
