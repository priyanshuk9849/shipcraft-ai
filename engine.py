from __future__ import annotations
import hashlib, io, json, re, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).parent
KINDS = {"text", "number", "date", "status"}
TEMPLATES = {
    "tasks": {"name":"Taskboard","description":"Organize your work, prioritize tasks, and track progress.","color":"#7c6dff","fields":[{"key":"title","label":"Task","type":"text"},{"key":"due","label":"Due date","type":"date"},{"key":"status","label":"Status","type":"status"}]},
    "expenses": {"name":"Expense Tracker","description":"Record and review expenses in one place.","color":"#14b8a6","fields":[{"key":"title","label":"Expense","type":"text"},{"key":"amount","label":"Amount","type":"number"},{"key":"date","label":"Date","type":"date"},{"key":"category","label":"Category","type":"text"}]},
    "crm": {"name":"Client CRM","description":"Manage clients, follow-ups and opportunities.","color":"#a855f7","fields":[{"key":"title","label":"Company","type":"text"},{"key":"contact","label":"Contact","type":"text"},{"key":"next","label":"Follow-up","type":"date"},{"key":"status","label":"Stage","type":"status"}]}
}
def validate(data):
    if not isinstance(data,dict): raise ValueError("App definition must be an object")
    name=data.get("name"); description=data.get("description",""); color=data.get("color"); fields=data.get("fields")
    if not isinstance(name,str) or not 1<=len(name.strip())<=70: raise ValueError("App name: 1–70 characters")
    if not isinstance(description,str) or len(description)>250: raise ValueError("Description: max 250 characters")
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color): raise ValueError("Choose a valid color")
    if not isinstance(fields,list) or not 1<=len(fields)<=12: raise ValueError("Use 1–12 fields")
    clean=[]; seen=set()
    for f in fields:
        if not isinstance(f,dict): raise ValueError("Invalid field")
        k=f.get("key"); l=f.get("label"); t=f.get("type")
        if not isinstance(k,str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",k) or k in seen or k in {"id","__proto__","constructor","prototype"}:raise ValueError("Field keys must be unique safe identifiers")
        if not isinstance(l,str) or not 1<=len(l.strip())<=40 or t not in KINDS: raise ValueError("Invalid field label or type")
        seen.add(k);clean.append({"key":k,"label":l.strip(),"type":t})
    if clean[0]["type"]!="text": raise ValueError("First field must be text")
    return {"name":name.strip(),"description":description.strip(),"color":color.lower(),"fields":clean}
def icon(color,size):
    img=Image.new("RGBA",(size,size),"#101125");d=ImageDraw.Draw(img)
    d.rounded_rectangle((size*.15,size*.15,size*.85,size*.85),radius=size*.2,fill=color)
    d.line([(size*.32,size*.55),(size*.47,size*.68),(size*.69,size*.35)],fill="white",width=max(3,int(size*.09)),joint="curve")
    b=io.BytesIO();img.save(b,format="PNG");return b.getvalue()
def files_for(project_id,definition,target):
    s=validate(definition)
    if not re.fullmatch(r"[a-f0-9]{32}",project_id): raise ValueError("Invalid project ID")
    if target not in {"pwa","extension","desktop"}:raise ValueError("Unknown export")
    name=s["name"]
    # All data is external JSON-as-JS, never interpolated into HTML.
    config=dict(s,id=project_id,target=target)
    files={"index.html":(ROOT/"static/runtime.html").read_bytes(),
           "runtime.js":(ROOT/"static/runtime.js").read_bytes(),
           "runtime.css":(ROOT/"static/runtime.css").read_bytes(),
           "config.js":("window.APP_CONFIG = "+json.dumps(config,ensure_ascii=True)+";\n").encode(),
           "icon128.png":icon(s["color"],128)}
    if target=="pwa":
        files.update({"icon192.png":icon(s["color"],192),"icon512.png":icon(s["color"],512),
        "manifest.webmanifest":json.dumps({"id":"./","name":name,"short_name":name[:20],"start_url":"./index.html","scope":"./","display":"standalone","theme_color":s["color"],"background_color":"#111126","icons":[{"src":f"icon{x}.png","sizes":f"{x}x{x}","type":"image/png"} for x in [192,512]]}).encode()})
        fingerprint=hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()[:12]
        files["sw.js"]=("const C='shipcraft-"+project_id+"-"+fingerprint+"';const A=['./index.html','./runtime.js','./runtime.css','./config.js','./manifest.webmanifest','./icon192.png','./icon512.png'];self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(A))));self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('shipcraft-"+project_id+"-')&&k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).catch(()=>e.request.mode==='navigate'?caches.match('./index.html'):Response.error())))})").encode()
        files["README.txt"]=b"Serve this folder on HTTPS or localhost (python -m http.server 8080). Install from your supported browser menu. First visit caches the app for offline use. Records live locally in this browser, not in a shared cloud database. Export CSV or JSON to move records.\n"
    elif target=="extension":
        files["manifest.json"]=json.dumps({"manifest_version":3,"name":name,"version":"1.0.0","description":s["description"][:132],"action":{"default_popup":"index.html","default_title":name,"default_icon":{"128":"icon128.png"}},"icons":{"128":"icon128.png"}},indent=2).encode()
        files["README.txt"]=b"Unzip into a dedicated folder. In Chrome/Edge extensions, enable developer mode then Load unpacked for local testing. No host permissions or remote executable code. Store listing, privacy disclosures and review are separate. Records are local to this extension.\n"
    else:
        files["package.json"]=json.dumps({"name":"shipcraft-"+project_id[:8],"version":"1.0.0","private":True,"main":"main.cjs","scripts":{"start":"electron .","package:win":"electron-builder --win nsis","package:linux":"electron-builder --linux AppImage"},"devDependencies":{"electron":"45.8.3","electron-builder":"26.8.1"},"build":{"appId":"com.shipcraft."+project_id,"productName":"ShipCraft "+project_id[:8],"files":["index.html","runtime.js","runtime.css","config.js","icon128.png","main.cjs"],"win":{"target":"nsis","icon":"icon128.png"},"linux":{"target":"AppImage"}}},indent=2).encode()
        files["main.cjs"]=b"""const {app,BrowserWindow,session}=require('electron');
const path=require('node:path');const {pathToFileURL}=require('node:url');
app.whenReady().then(()=>{const w=new BrowserWindow({width:920,height:760,minWidth:380,minHeight:500,webPreferences:{nodeIntegration:false,contextIsolation:true,sandbox:true,webSecurity:true}});const allowed=pathToFileURL(path.join(__dirname,'index.html')).href;w.webContents.setWindowOpenHandler(()=>({action:'deny'}));w.webContents.on('will-navigate',(e,url)=>{if(url!==allowed)e.preventDefault()});session.defaultSession.setPermissionRequestHandler((_w,_p,cb)=>cb(false));w.loadFile('index.html');});app.on('window-all-closed',()=>app.quit());"""
        files["README.txt"]=b"Desktop source project (not a signed installer). Requires Node.js. Run npm install then npm start. Build Windows installer on Windows with npm run package:win. Code signing and platform build requirements are external. Local records are isolated to this app.\n"
    return files
def bundle(project_id,definition,target):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
        for n,v in files_for(project_id,definition,target).items(): z.writestr(n,v)
    return b.getvalue()
