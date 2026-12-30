"""Optional real Linux Electron and MV3 extension compatibility tests."""
from pathlib import Path
import os,tempfile,subprocess,time,json,httpx,io,zipfile
from playwright.sync_api import sync_playwright
from engine import bundle,TEMPLATES
exe=os.environ['SC_ELECTRON']
def exercise(path,port,profile,extension=False):
 log=open(profile/'desktop.log','w')
 args=[exe,'--no-sandbox','--headless','--ozone-platform=headless','--disable-gpu',f'--remote-debugging-port={port}',f'--user-data-dir={profile/"userdata"}',str(path)]
 p=subprocess.Popen(args,stdout=log,stderr=log,env=dict(os.environ,XDG_CACHE_HOME=str(profile/"cache"),XDG_CONFIG_HOME=str(profile/"config")))
 try:
  for _ in range(100):
   if p.poll() is not None:raise RuntimeError('Electron exited')
   try:
    data=httpx.get(f'http://127.0.0.1:{port}/json/list',trust_env=False,timeout=1).json()
    if any(x.get('url','').startswith('chrome-extension:' if extension else 'file:') for x in data):break
   except Exception:pass
   time.sleep(.2)
  else:raise RuntimeError('App was not ready')
  with sync_playwright() as pw:
   b=pw.chromium.connect_over_cdp(f'http://127.0.0.1:{port}')
   pg=next(x for x in b.contexts[0].pages if x.url.startswith('chrome-extension:' if extension else 'file:'));pg.set_viewport_size({'width':800,'height':800})
   field=pg.get_by_label('Expense',exact=True);field.fill('Synthetic taxi');pg.get_by_label('Amount',exact=True).fill('200');field.press('Enter')
   pg.get_by_text('Synthetic taxi',exact=True).wait_for(timeout=10000);pg.reload();pg.get_by_text('Synthetic taxi',exact=True).wait_for(timeout=10000)
 finally:p.terminate();p.wait(timeout=10);log.close()
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);desktop=t/'desktop';extension=t/'extension';h=t/'harness'
 for name,folder in [('desktop',desktop),('extension',extension)]:
  folder.mkdir();zipfile.ZipFile(io.BytesIO(bundle('a'*32,TEMPLATES['expenses'],name))).extractall(folder)
 h.mkdir();(h/'package.json').write_text('{"name":"test","version":"1.0.0","main":"main.cjs"}')
 path=json.dumps(str(extension))
 (h/'main.cjs').write_text("const {app,session,BrowserWindow}=require('electron');app.whenReady().then(async()=>{const ext=await session.defaultSession.extensions.loadExtension("+path+",{allowFileAccess:false});const w=new BrowserWindow({width:900,height:700,webPreferences:{nodeIntegration:false,sandbox:true,contextIsolation:true}});await w.loadURL('chrome-extension://'+ext.id+'/index.html')}).catch(e=>{console.error(e);app.exit(1)})")
 for name,path,port,ext in [('desktop',desktop,9334,False),('extension',h,9335,True)]:
  profile=t/(name+'-profile');profile.mkdir();exercise(path,port,profile,ext);print('PASS: '+name,flush=True)
