import copy,io,json,os,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from fullstack_schema import template,validate_full,PRESETS
from fullstack_compiler import compile_web
BASE='http://127.0.0.1:8767';ORIGIN={'Origin':BASE};n=0
def check(v,label):
 global n
 assert v,label
 n+=1;print('PASS',label,flush=True)
def launch(directory,args,db=None):
 env=dict(os.environ)
 if db:env['SHIPCRAFT_DB']=str(db)
 return subprocess.Popen([sys.executable,*args],cwd=directory,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def ready(p,url):
 for _ in range(100):
  if p.poll() is not None:raise RuntimeError('server exited')
  try:
   if httpx.get(url,trust_env=False).status_code==200:return
  except httpx.HTTPError:pass
  time.sleep(.2)
 raise RuntimeError('server not ready')
def stop(p):p.terminate();p.wait(timeout=10)
with tempfile.TemporaryDirectory() as buf:
 tmp=Path(buf);p=launch(ROOT,['start.py','--port','8767'],tmp/'builder.sqlite')
 try:
  ready(p,BASE)
  old=template('crm');old.pop('preset');check(validate_full(old)['preset']=='classic','old projects default to Classic')
  for invalid in ['unknown','<script>',{},None]:
   try:validate_full(dict(old,preset=invalid))
   except ValueError:check(True,'invalid preset rejected: '+str(invalid))
   else:raise AssertionError('invalid preset accepted')
  with sync_playwright() as pw:
   b=pw.chromium.launch(executable_path=os.environ.get('SC_CHROMIUM','/tmp/chromium'),headless=True,args=['--no-sandbox'])
   pg=b.new_page(viewport={'width':1440,'height':1000});errors=[]
   pg.on('pageerror',lambda e:errors.append(str(e)))
   pg.goto(BASE);pg.get_by_role('button',name='Build full-stack website').click();pg.locator('[data-web-template=crm]').click()
   pg.wait_for_function("document.querySelector('#web-name').value==='ClientFlow CRM'")
   fr=pg.frame_locator('#web-frame');fr.locator('#headline').wait_for();fr.get_by_text('ClientFlow CRM',exact=True).first.wait_for()
   check(pg.locator('.theme-tile').count()==8,'eight visual theme tiles')
   samples=set()
   for key in sorted(PRESETS):
    pg.locator('.theme-tile[data-preset='+key+']').click()
    fr.locator('body[data-preset='+key+']').wait_for()
    check(pg.locator('.theme-tile[aria-pressed=true]').get_attribute('data-preset')==key,key+' selected and instantly applied')
    samples.add(fr.locator('#landing').evaluate("e=>getComputedStyle(e).backgroundImage"))
   check(len(samples)==8,'eight distinct actual landing gradients')
   pg.locator('.theme-tile[data-preset=aurora]').click();pg.locator('#web-color').fill('#764b99')
   check(fr.locator('html').evaluate("e=>e.style.getPropertyValue('--accent')")=='#764b99','custom accent immediately applied')
   check(pg.locator('#web-export').is_disabled(),'unsaved theme not exported')
   pg.locator('#web-save-design').click();pg.get_by_text('Saved revision 2. Live website and source export ready.').wait_for()
   fr.locator('body[data-preset=aurora]').wait_for();check(fr.locator('#landing').evaluate("e=>e.classList.contains('centered')"),'saved Aurora layout')
   c=pg.request;cq=c.get(BASE+'/api/web-projects').json();pr=next(x for x in cq if x['definition']['name']=='ClientFlow CRM')
   check(pr['definition']['preset']=='aurora' and pr['definition']['color']=='#764b99','design persisted in DB')
   pg.set_viewport_size({'width':1440,'height':1270});pg.evaluate('window.scrollTo(0,0)');pg.wait_for_timeout(250);pg.screenshot(path=str(ROOT/'Theme_Gallery.png'),full_page=False)
   with pg.expect_download() as dl:pg.locator('#web-export').click()
   z=zipfile.ZipFile(dl.value.path());check(json.loads(z.read('schema.json'))['preset']=='aurora','export includes saved theme')
   out=tmp/'export';z.extractall(out)
   (ROOT/'sample-exports'/'Aurora_CRM_fullstack.zip').write_bytes(Path(dl.value.path()).read_bytes())
   s=launch(out,['start.py','--port','8083'])
   try:
    stand='http://127.0.0.1:8083';ready(s,stand);q=b.new_page(viewport={'width':1200,'height':850});q.on('pageerror',lambda e:errors.append(str(e)));q.goto(stand);q.locator('body[data-preset=aurora]').wait_for()
    check(q.locator('#landing').evaluate("e=>e.classList.contains('centered')"),'standalone exported theme renders')
    q.screenshot(path=str(ROOT/'Aurora_Website.png'))
    q.locator('#email').fill('theme-test@example.test');q.locator('#password').fill('Synthetic-QA-12345');q.locator('#authSubmit').click();q.locator('#app').wait_for(state='visible')
    check(q.locator('body').get_attribute('data-preset')=='aurora','theme retained in signed-in dashboard')
    q.locator('[data-entity=clients]').click();q.locator('#newBtn').click();q.locator('[name=name]').fill('Theme QA client');q.get_by_role('button',name='Save record').click();q.get_by_text('Theme QA client',exact=True).wait_for()
    check(True,'actual styled app signup and record write')
   finally:stop(s)
   pg.reload();pg.get_by_role('button',name='Build full-stack website').click();pg.wait_for_function("document.querySelector('#web-name').value==='ClientFlow CRM'")
   check(pg.locator('.theme-tile[data-preset=aurora]').get_attribute('aria-pressed')=='true','selection restored on reload')
   for key in ['classic','aurora','noir','linen','ocean','forest','sunset','studio']:
    pg.locator('.theme-tile[data-preset='+key+']').click();fr.locator('body[data-preset='+key+']').wait_for()
    pg.wait_for_timeout(300);pg.locator('#web-frame').screenshot(path=str(tmp/(key+'.png')))
   from PIL import Image, ImageOps, ImageDraw
   sheet=Image.new('RGB',(1440,810),'#f9f4f7');draw=ImageDraw.Draw(sheet)
   draw.text((24,16),'SHIPCRAFT  /  8 WEBSITE THEMES',fill='#34253b')
   for i,key in enumerate(['classic','aurora','ocean','noir','linen','forest','studio','sunset']):
    x=20+(i%4)*355;y=45+(i//4)*380
    im=Image.open(tmp/(key+'.png')).convert('RGB');im.thumbnail((335,330),Image.Resampling.LANCZOS)
    sheet.paste(im,(x+(335-im.width)//2,y+35))
    draw.text((x+3,y+5),key.upper(),fill='#34253b')
   sheet.save(ROOT/'Website_Theme_Previews.png')
   pg.set_viewport_size({'width':390,'height':844});pg.locator('.theme-tile[data-preset=noir]').click();check(pg.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'mobile builder no horizontal overflow')
   check(fr.locator('body').evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'mobile generated preview no horizontal overflow')
   check(not errors,'no browser JavaScript errors '+str(errors));b.close()
 finally:stop(p)
print('TOTAL',n,'checks passed')
