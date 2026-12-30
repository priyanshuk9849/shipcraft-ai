"""Actual API & browser tests across the builder, isolated preview and standalone generated ZIP."""
import copy,io,json,os,sqlite3,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];BASE='http://127.0.0.1:8768';ORIGIN={'Origin':BASE}
count=0
def check(value,desc):
 global count
 assert value,desc
 count+=1;print('PASS',desc,flush=True)
def start(cwd,args,db=None):
 env=dict(os.environ)
 if db:env['SHIPCRAFT_DB']=str(db)
 p=subprocess.Popen([sys.executable,*args],cwd=cwd,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);return p
def ready(p,url):
 c=httpx.Client(trust_env=False,timeout=20)
 for _ in range(150):
  if p.poll() is not None:raise RuntimeError('Server exited')
  try:
   if c.get(url).status_code==200:return c
  except httpx.HTTPError:time.sleep(.2)
 raise RuntimeError('Server not ready')
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp);p=start(ROOT,['start.py','--port','8768'],root/'builder.sqlite3')
 try:
  c=ready(p,BASE)
  check(httpx.get(BASE+'/api/web-projects',trust_env=False).status_code==401,'unauthenticated builder blocked')
  check(c.post(BASE+'/api/web-projects',json={'template':'crm'}).status_code==403,'cross-origin/missing Origin blocked')
  proj=c.post(BASE+'/api/web-projects',headers=ORIGIN,json={'template':'crm'}).json();pid=proj['id'];preview=BASE+f'/fullstack-preview/{pid}/1/'
  check(c.get(preview).status_code==200,'actual full-stack preview route')
  q=c.get(preview+'api/config');check(q.status_code==200 and len(q.json()['entities'])==3,'real dynamic schema')
  check(c.get(preview+'api/dashboard').status_code==401,'preview records require login')
  def reg(client,mail):
   r=client.post(preview+'api/register',headers=ORIGIN,json={'email':mail,'password':'Synthetic-QA-12345'});check(r.status_code==200,'register '+mail);check('HttpOnly' in r.headers['set-cookie'] and 'SameSite=strict' in r.headers['set-cookie'],'secure session flags');return r.json()
  a=reg(c,'a@example.test');r=c.post(preview+'api/resources/clients',headers=ORIGIN,json={'name':'Example Company','email':'lead@example.test','phone':None});check(r.status_code==200,r.text);one=r.json()
  check(c.post(preview+'api/resources/deals',headers=ORIGIN,json={'title':'Test deal','client':one['id'],'value':75,'stage':'New'}).status_code==200,'valid relationship persisted')
  check(c.get(preview+'api/dashboard').json()['counts']=={'clients':1,'deals':1,'tasks':0},'counts from DB')
  with sqlite3.connect(root/'builder_previews'/pid/'v1.sqlite3') as dbc:
   hashes=[x[0] for x in dbc.execute('select password_hash from users')]
   check(len(hashes)==1 and len(hashes[0].split(':')[0])==32 and 'Synthetic-QA-12345' not in hashes[0],'password salted and hashed, not plaintext')
  check(c.post(preview+'api/resources/clients',headers={'Origin':'https://untrusted.example'},json={'name':'Foreign origin'}).status_code==403,'generated app blocks foreign origin')
  check(c.get(preview+'api/resources/clients',headers={'Host':'untrusted.example'}).status_code==403,'generated app host check')
  check(c.post(preview+'api/resources/clients',headers=ORIGIN,json={'name':'x'*34000}).status_code==413,'oversized request blocked')
  check(c.request('DELETE',preview+'api/resources/clients/'+one['id'],headers=ORIGIN,json={'version':1}).status_code==409,'referenced parent deletion rejected')
  check(c.put(preview+'api/resources/clients/'+one['id'],headers=ORIGIN,json={'version':0,'data':{'name':'Stale'}}).status_code==409,'optimistic edit rejects stale version')
  check(c.post(preview+'api/resources/deals',headers=ORIGIN,json={'title':'Bad','client':one['id'],'value':'75','stage':'New'}).status_code==422,'invalid type rejected')
  check(c.post(preview+'api/resources/deals',headers=ORIGIN,json={'title':'Bad','client':one['id'],'value':75,'stage':'INVALID'}).status_code==422,'invalid status rejected')
  b=httpx.Client(trust_env=False);b.get(BASE);reg(b,'b@example.test')
  check(b.get(preview+'api/resources/clients').json()==[],'account B sees no account A records')
  check(b.get(preview+'api/resources/clients/'+one['id']).status_code==404,'account B direct record blocked')
  check(b.put(preview+'api/resources/clients/'+one['id'],headers=ORIGIN,json={'version':1,'data':{'name':'Attack'}}).status_code==404,'account B update blocked')
  check(b.request('DELETE',preview+'api/resources/clients/'+one['id'],headers=ORIGIN,json={'version':1}).status_code==404,'account B delete blocked')
  check(b.post(preview+'api/resources/deals',headers=ORIGIN,json={'title':'Bad','client':one['id'],'value':4,'stage':'New'}).status_code==422,'cross-account reference blocked')
  check(c.post(preview+'api/logout',headers=ORIGIN,json={}).status_code==200,'logout')
  check(c.get(preview+'api/me').status_code==401,'logout revokes session')
  check(c.post(preview+'api/login',headers=ORIGIN,json={'email':'a@example.test','password':'WrongPassword'}).status_code==401,'invalid login blocked')
  check(c.post(preview+'api/login',headers=ORIGIN,json={'email':'a@example.test','password':'Synthetic-QA-12345'}).status_code==200,'login')
  edit=c.put(preview+'api/resources/clients/'+one['id'],headers=ORIGIN,json={'version':1,'data':{'name':'Updated company','email':None,'phone':'555'}});check(edit.status_code==200 and edit.json()['version']==2,'successful update increments version')
  tmprec=c.post(preview+'api/resources/clients',headers=ORIGIN,json={'name':'Delete me','email':None,'phone':None}).json();check(c.request('DELETE',preview+'api/resources/clients/'+tmprec['id'],headers=ORIGIN,json={'version':1}).status_code==200,'successful delete')
  check(c.get(preview+'api/resources/clients/'+tmprec['id']).status_code==404,'deleted record not returned')
  d=copy.deepcopy(proj['definition']);d['name']='ClientFlow Pro';saved=c.put(BASE+'/api/web-projects/'+pid,headers=ORIGIN,json={'version':1,'definition':d});check(saved.status_code==200 and saved.json()['version']==2,'save new revision')
  check(c.put(BASE+'/api/web-projects/'+pid,headers=ORIGIN,json={'version':1,'definition':d}).status_code==409,'stale builder save blocked')
  check(c.get(BASE+f'/fullstack-preview/{pid}/2/api/me').status_code==401,'revision data isolated')
  check(c.get(preview+'api/resources/clients').json()[0]['id']==one['id'],'old preview data preserved')
  bad=copy.deepcopy(d);bad['entities'][1]['fields'][1]['entity']='nonexistent'
  check(c.put(BASE+'/api/web-projects/'+pid,headers=ORIGIN,json={'version':2,'definition':bad}).status_code==422,'invalid relation schema rejected')
  r=c.get(BASE+'/api/web-projects/'+pid+'/export');check(r.status_code==200,'actual fullstack export')
  z=zipfile.ZipFile(io.BytesIO(r.content));check(z.testzip() is None and all(s in z.namelist() for s in ['app.py','schema.json','fullstack_runtime.py','fullstack_assets/app.js','Dockerfile','Start-Web-App.cmd']),'independent source files and launcher')
  check(not any('.sqlite' in n for n in z.namelist()),'preview DB and auth not exported')
  target=root/'export';z.extractall(target);sample=ROOT/'sample-exports'/'ClientFlow_Pro_fullstack.zip';sample.write_bytes(r.content)
  x=start(target,['start.py','--port','8082'])
  try:
   stand='http://127.0.0.1:8082';s=ready(x,stand);hh={'Origin':stand}
   check(s.get(stand+'/api/config').json()['name']=='ClientFlow Pro','generated app starts independently')
   check(s.get(stand+'/api/dashboard').status_code==401,'standalone auth enforced')
   check(s.post(stand+'/api/register',headers=hh,json={'email':'standalone@example.test','password':'Synthetic-QA-12345'}).status_code==200,'standalone account creation')
   check(s.get(stand+'/api/resources/clients').json()==[],'no preview data leaked')
   rec=s.post(stand+'/api/resources/clients',headers=hh,json={'name':'Persisted Account','email':None,'phone':None}).json();check(bool(rec['id']),'standalone data stored')
   x.terminate();x.wait(timeout=10);x=start(target,['start.py','--port','8082']);ready(x,stand);check(s.get(stand+'/api/resources/clients').json()[0]['id']==rec['id'],'database and auth survive restart')
   with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('SC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox']);pg=browser.new_page(viewport={'width':1440,'height':1000});errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.goto(BASE)
    pg.get_by_role('button',name='Build full-stack website').click()
    pg.locator('[data-web-template=booking]').click();pg.locator('#web-name').wait_for()
    pg.wait_for_function("document.querySelector('#web-name').value==='BookWise'")
    pg.locator('#web-add-page').click();pg.get_by_label('Page 2 label').fill('About');pg.get_by_label('Page 2 heading').fill('Our booking service');pg.get_by_label('Page 2 content').fill('Plan appointments online with the booking workspace.');pg.locator('#web-layout').select_option('centered');pg.locator('#web-theme').select_option('dark');pg.locator('#web-save').click();pg.get_by_text('Saved revision 2. Live website and source export ready.').wait_for()
    fr=pg.frame_locator('#web-frame');fr.get_by_role('link',name='About').click();fr.get_by_text('Our booking service',exact=True).wait_for();check(fr.locator('body').get_attribute('data-theme')=='dark','custom public page and dark theme applied')
    fr.get_by_role('link',name='Get started').click();fr.locator('.landing.centered').wait_for();check(True,'centered landing layout')
    pg.locator('#web-theme').select_option('light');pg.locator('#web-layout').select_option('split');pg.locator('#web-save').click();pg.get_by_text('Saved revision 3. Live website and source export ready.').wait_for()
    pg.screenshot(path=str(ROOT/'FullStack_Studio.png'),full_page=True)
    fr=pg.frame_locator('#web-frame');fr.locator('#email').fill('browser@example.test');fr.locator('#password').fill('Synthetic-QA-12345');fr.locator('#authSubmit').click();fr.locator('#app').wait_for(state='visible');fr.locator('[data-entity=services]').click();fr.locator('#newBtn').click();fr.locator('[name=name]').fill('Haircut');fr.locator('[name=price]').fill('300');fr.get_by_role('button',name='Save record').click();fr.get_by_text('Haircut',exact=True).wait_for()
    fr.locator('[data-entity=customers]').click();fr.locator('#newBtn').click();fr.locator('[name=name]').fill('Sample Customer');fr.locator('[name=email]').fill('person@example.test');fr.get_by_role('button',name='Save record').click();fr.get_by_text('Sample Customer',exact=True).wait_for()
    fr.locator('[data-entity=bookings]').click();fr.locator('#newBtn').click();fr.locator('[name=title]').fill('Demo appointment');fr.locator('[name=service]').select_option(label='Haircut');fr.locator('[name=customer]').select_option(label='Sample Customer');fr.locator('[name=date]').fill('2027-01-02');fr.locator('[name=status]').select_option('Confirmed');fr.get_by_role('button',name='Save record').click();fr.get_by_text('Demo appointment',exact=True).wait_for()
    check(True,'browser preview signup, 3 linked collections and actual booking')
    pg.screenshot(path=str(ROOT/'FullStack_Studio_Records.png'),full_page=True)
    with pg.expect_download() as dl:pg.locator('#web-export').click()
    check(zipfile.ZipFile(dl.value.path()).testzip() is None,'browser export download')
    pg.set_viewport_size({'width':390,'height':844});check(pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'mobile builder width')
    pg2=browser.new_page(viewport={'width':1440,'height':900});pg2.on('pageerror',lambda e:errors.append(str(e)));pg2.goto(stand);pg2.get_by_text('ClientFlow Pro',exact=True).first.wait_for();pg2.screenshot(path=str(ROOT/'Generated_Website.png'),full_page=True)
    pg2.locator('#email').fill('export-browser@example.test');pg2.locator('#password').fill('Synthetic-QA-12345');pg2.locator('#authSubmit').click();pg2.locator('#app').wait_for(state='visible');pg2.locator('[data-entity=clients]').click();pg2.locator('#newBtn').click();pg2.locator('[name=name]').fill('Independent customer');pg2.get_by_role('button',name='Save record').click();pg2.get_by_text('Independent customer',exact=True).wait_for();pg2.reload();pg2.locator('[data-entity=clients]').click();pg2.get_by_text('Independent customer',exact=True).wait_for();pg2.screenshot(path=str(ROOT/'Generated_Website_Dashboard.png'),full_page=True)
    check(True,'independent browser registration, CRUD and reload')
    check(not errors,'no browser JS errors: '+str(errors));browser.close()
  finally:x.terminate();x.wait(timeout=10)
 finally:p.terminate();p.wait(timeout=10)
print('TOTAL',count,'checks passed',flush=True)
