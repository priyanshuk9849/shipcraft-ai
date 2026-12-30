from pathlib import Path
import os,tempfile,subprocess,time,sys,json,io,zipfile,threading
import httpx
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];base='http://127.0.0.1:8769'
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);p=subprocess.Popen([sys.executable,'start.py'],cwd=ROOT,env=dict(os.environ,SHIPCRAFT_DB=str(tmp/'test.db')),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  client=httpx.Client(trust_env=False)
  for i in range(50):
   try:
    if client.get(base).status_code==200:break
   except httpx.HTTPError:time.sleep(.2)
  assert httpx.get(base+'/api/projects',trust_env=False).status_code==401
  assert client.post(base+'/api/projects',json={'template':'tasks'}).status_code==403
  h={'Origin':base};assert client.post(base+'/api/projects',headers=h,json={'template':'unknown'}).status_code==422
  a=client.post(base+'/api/projects',headers=h,json={'template':'expenses'}).json();pid=a['id']
  d=a['definition'];d['name']='Travel Expenses';saved=client.put(base+'/api/projects/'+pid,headers=h,json={'version':1,'definition':d});assert saved.status_code==200
  assert client.put(base+'/api/projects/'+pid,headers=h,json={'version':1,'definition':d}).status_code==409
  assert len(client.get(base+'/api/projects/'+pid+'/history').json())==2
  assert client.post(base+'/api/projects/'+pid+'/restore',headers=h,json={'revision':1}).json()['version']==3
  for target in ['pwa','extension','desktop']:
   r=client.get(base+'/api/projects/'+pid+'/export/'+target);assert r.status_code==200;folder=tmp/target;folder.mkdir();zipfile.ZipFile(io.BytesIO(r.content)).extractall(folder)
  assert client.get(base+'/api/projects/'+pid+'/export/unknown').status_code==422
  assert client.get(base+'/preview/'+pid+'/../../app.py').status_code!=200
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.environ.get('SC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox'])
   page=browser.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(base);page.screenshot(path=str(ROOT/'Landing.png'))
   page.get_by_role('button',name='Start building').click();page.get_by_role('button',name='✓ Taskboard').click();page.locator('#project-name').fill('Team Tasks');page.locator('#add-field').click();page.get_by_label('Field 4 label').fill('Priority');page.get_by_role('button',name='Save & refresh preview').click();page.get_by_text("Saved revision 2. Export targets are ready.").wait_for()
   frame=page.frame_locator('#frame');frame.get_by_label('Task',exact=True).fill('Ship V1');frame.get_by_label('Priority',exact=True).fill('Urgent');frame.get_by_role('button',name='Add record').click();frame.get_by_text('Ship V1',exact=True).wait_for();frame.get_by_role('button',name='Edit').click();frame.get_by_label('Status',exact=True).select_option('Done');frame.get_by_role('button',name='Save changes').click();frame.get_by_text('Status: Done').wait_for();page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(ROOT/'Workspace.png'),full_page=True)
   for target in ['pwa','extension','desktop']:
    with page.expect_download() as dl:page.locator('[data-export="'+target+'"]').click()
    zipfile.ZipFile(dl.value.path()).testzip()
   page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');page.screenshot(path=str(ROOT/'Mobile.png'),full_page=True)
   assert not errors,errors
   # Serve real exported PWA and verify cached reload while offline.
   class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kw):super().__init__(*args,directory=str(tmp/'pwa'),**kw)
    def log_message(self,*args):pass
   server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
   ctx=browser.new_context();pg=ctx.new_page();pg.goto('http://127.0.0.1:%d/index.html'%server.server_port)
   pg.get_by_label('Expense',exact=True).fill('Train');pg.get_by_label('Amount',exact=True).fill('299');pg.get_by_role('button',name='Add record').click();pg.get_by_text('Train',exact=True).wait_for()
   pg.evaluate("navigator.serviceWorker.ready");pg.evaluate("() => new Promise(resolve => {if(navigator.serviceWorker.controller)resolve();else navigator.serviceWorker.addEventListener('controllerchange',()=>resolve(),{once:true})})")
   ctx.set_offline(True);pg.reload();pg.get_by_text('Train',exact=True).wait_for();assert pg.locator('#count').text_content()=='1'
   ctx.close();server.shutdown();browser.close()
   print('PASS: HTTP security controls, project CRUD, revision history, all 3 ZIPs, studio preview, mobile layout, actual PWA offline reload',flush=True)
   if os.environ.get('SC_TEST_EXTENSION')=='1':
    path=str(tmp/'extension');ctx=pw.chromium.launch_persistent_context(str(tmp/'chrome-profile'),executable_path=os.environ['SC_CHROMIUM'],headless=True,args=['--no-sandbox','--disable-extensions-except='+path,'--load-extension='+path],ignore_default_args=['--disable-extensions'])
    pg=ctx.new_page();pg.goto('chrome://extensions/')
    ids=pg.evaluate("Array.from(document.querySelector('extensions-manager').shadowRoot.querySelector('extensions-item-list').shadowRoot.querySelectorAll('extensions-item')).map(x=>x.id)")
    assert len(ids)==1,ids
    pg.goto('chrome-extension://'+ids[0]+'/index.html');pg.get_by_label('Expense',exact=True).fill('Extension record');pg.get_by_label('Amount',exact=True).fill('100');pg.get_by_role('button',name='Add record').click();pg.get_by_text('Extension record',exact=True).wait_for();pg.reload();pg.get_by_text('Extension record',exact=True).wait_for();ctx.close();print('PASS: Actual unpacked extension',flush=True)
   else:
    print('SKIP: full browser extension installation (headless shell lacks extensions UI)',flush=True)
 finally:p.terminate();p.wait(timeout=10)
