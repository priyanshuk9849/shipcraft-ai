"""Local AI code studio. Generated code never executes in the Python process."""
from __future__ import annotations
import io,json,re,secrets,time,uuid,zipfile,urllib.request,html,shutil,subprocess
from html.parser import HTMLParser
from fastapi import HTTPException
from fastapi.responses import HTMLResponse,Response
from fullstack_schema import validate_full
from fullstack_compiler import compile_web

NAMES=("index.html","style.css","app.js")
MAX_CODE=12000
class MarkupCheck(HTMLParser):
 allowed=set("main header footer nav section article aside div span p h1 h2 h3 h4 h5 h6 ul ol li a button input label textarea select option table thead tbody tr th td strong b em i small hr br figure figcaption details summary progress output blockquote address time".split())
 def handle_starttag(self,tag,attrs):
  if tag not in self.allowed:raise ValueError("Unsupported markup: "+tag)
  for k,v in attrs:
   if k.startswith("on") or k in {"src","srcset","action","formaction","target","ping","style","autofocus"}:raise ValueError("Unsupported HTML attribute: "+k)
   if k=="href" and not (v or "").startswith("#"):raise ValueError("Only internal anchor links allowed")
   if k=="type" and tag=="input" and v in {"file","password"}:raise ValueError("Preview cannot request files or passwords")
 def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs)

def clean_text(v,n):
 if not isinstance(v,str) or not v.strip() or len(v)>n:raise ValueError("Invalid text")
 return v.strip()
def validate_files(files):
 if not isinstance(files,dict) or set(files)!=set(NAMES):raise ValueError("Exactly index.html, style.css and app.js are required")
 for k,v in files.items():
  if not isinstance(v,str) or len(v)>MAX_CODE or "\x00" in v:raise ValueError("Invalid source file")
 markup=files["index.html"]
 full=re.fullmatch(r"\s*(?:<!doctype html>\s*)?<html[^>]*>\s*(?:<head[^>]*>.*?</head>\s*)?<body[^>]*>(.*?)</body>\s*</html>\s*",markup,re.I|re.S)
 if full:
  # Discard wrapper and external source references; model's separate code files are used.
  markup=re.sub(r'<script\s+src=["\'](?:\./)?app\.js["\']\s*>\s*</script>',"",full.group(1),flags=re.I)
  files={**files,"index.html":markup}
 if not markup.strip() or not files["style.css"].strip():raise ValueError("HTML and CSS must not be empty")
 # The generated HTML is a body fragment. No executable markup or imported assets.
 if re.search(r"<\s*/?\s*(?:script|style|link|meta|base|iframe|frame|object|embed|svg|math|html|head|body|form)\b|\bon[a-z]+\s*=|(?:src|href|action)\s*=\s*[\"']?\s*(?:https?:|//|javascript:|data:)",markup,re.I):raise ValueError("Unsafe or unsupported HTML element/attribute")
 if re.search(r"@import|url\s*\(|</style",files["style.css"],re.I):raise ValueError("External CSS resources not supported")
 if re.search(r"</script|\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|localStorage|sessionStorage|indexedDB|location|sendBeacon)\b",files["app.js"],re.I):raise ValueError("External access or persistence is not supported by the preview")
 MarkupCheck().feed(markup)
 node=shutil.which("node")
 if node and files["app.js"].strip():
  try:
   check=subprocess.run([node,"--check","-"],input=files["app.js"],text=True,capture_output=True,timeout=4)
   if check.returncode:raise ValueError("JavaScript syntax check failed")
  except subprocess.TimeoutExpired:raise ValueError("JavaScript syntax check timed out")
 return dict(files)
def interactive_warning(files):
 if re.search(r"<button\b",files["index.html"],re.I) and not re.search(r"addEventListener|\.on(?:click|change|input|submit)\s*=",files["app.js"]):
  return "Buttons exist but no event binding was identified; review interaction behavior."
 return None
def validate_plan(raw):
 if not isinstance(raw,dict):raise ValueError("Invalid plan")
 name=clean_text(raw.get("name"),70); summary=clean_text(raw.get("summary"),600)
 questions=raw.get("questions",[]);features=raw.get("features",[])
 def entries(v,maxn):
  if isinstance(v,str):v=[v]
  if not isinstance(v,list):return []
  return [str(x.get("question",x.get("description",x.get("name","")))) if isinstance(x,dict) else x for x in v[:maxn] if isinstance(x,(str,dict))]
 questions=[x for x in entries(questions,4) if x.strip()]
 features=[x for x in entries(features,8) if x.strip()]
 if not features:raise ValueError("AI did not provide features; please retry")
 return {"name":name,"summary":summary,"questions":[clean_text(x,220) for x in questions],"features":[clean_text(x,180) for x in features],"kind":"data" if raw.get("kind")=="data" else "site"}
def document(files,interactive=True):
 # Opaque sandbox preview, no network access, no forms or top-level navigation.
 files=validate_files(files); boundary="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; connect-src 'none'; font-src 'none'; media-src 'none'; form-action 'none'; base-uri 'none'; frame-src 'none'; object-src 'none'"
 return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="'+boundary+'"><style>'+files["style.css"]+'</style></head><body>'+files["index.html"]+('<script>'+files["app.js"]+'</script>' if interactive else '')+'</body></html>'
def artifact(files,schema,pid,version):
 # Standalone custom frontend, and an independent vetted data workspace if requested.
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:
  z.writestr("website/index.html",document(files))
  for k,v in files.items():z.writestr("website/source/"+k,v)
  if schema:
   with zipfile.ZipFile(io.BytesIO(compile_web(pid,schema,version))) as r:
    for n in r.namelist():z.writestr("data-app/"+n,r.read(n))
  z.writestr("README.md","ShipCraft Agent Studio\n\nOpen website/index.html for the AI-generated offline frontend. Source is in website/source. Review generated JavaScript before deployment. No network or external integrations in this frontend. If data-app is present, it contains a separately runnable authenticated database workspace; follow data-app/README.md. The two are not automatically connected. Production hosting and security audit are not included.\n")
 return b.getvalue()

def install(app,db,root,model_enabled,model_token,model_lock,session):
 with db() as c:c.executescript("""
 CREATE TABLE IF NOT EXISTS agent_projects(id TEXT PRIMARY KEY,name TEXT NOT NULL,brief TEXT NOT NULL,plan TEXT NOT NULL,history TEXT NOT NULL,revision INTEGER NOT NULL,updated REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS agent_versions(pid TEXT NOT NULL,revision INTEGER NOT NULL,files TEXT NOT NULL,schema_json TEXT,created REAL NOT NULL,note TEXT NOT NULL,PRIMARY KEY(pid,revision));
 """)
 def model(system,user,limit,shape=None,raw=False):
  if not model_enabled:raise HTTPException(503,"Start ShipCraft With AI to use the coding agent. No template fallback.")
  if not model_lock.acquire(False):raise HTTPException(429,"Local model is busy. Try again when the current task finishes.")
  try:
   payload={"model":"local","messages":[{"role":"system","content":system},{"role":"user","content":user}],"temperature":0.2,"max_tokens":limit,"response_format":{"type":"json_object"}}
   if raw:payload.pop("response_format",None)
   elif shape:payload["response_format"]["schema"]=shape
   req=urllib.request.Request("http://127.0.0.1:8771/v1/chat/completions",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+model_token})
   with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=240) as r:out=json.loads(r.read(180000))
   ans=out["choices"][0]["message"]["content"]
   if raw:
    ans=ans.strip()
    fenced=re.fullmatch(r"```(?:javascript|js)?\s*\n(.*?)\n?```",ans,re.S|re.I)
    return {"content":fenced.group(1).strip() if fenced else ans}
   return json.loads(ans)
  except (ValueError,KeyError,IndexError,TypeError,OSError,TimeoutError) as e:raise HTTPException(502,"AI did not return valid code. No previous revision changed; retry with a shorter request.") from e
  finally:model_lock.release()
 def get(pid):
  with db() as c:r=c.execute("SELECT * FROM agent_projects WHERE id=?",(pid,)).fetchone()
  if not r:raise HTTPException(404,"Project not found")
  return {"id":r["id"],"name":r["name"],"brief":r["brief"],"plan":json.loads(r["plan"]),"history":json.loads(r["history"]),"revision":r["revision"],"updated":r["updated"]}
 def version(pid,n):
  with db() as c:r=c.execute("SELECT * FROM agent_versions WHERE pid=? AND revision=?",(pid,n)).fetchone()
  if not r:raise HTTPException(404,"Revision not found")
  return {"files":json.loads(r["files"]),"schema":json.loads(r["schema_json"]) if r["schema_json"] else None,"revision":r["revision"],"note":r["note"],"created":r["created"]}
 def save(pid,p,files,schema,note,history=None):
  n=p["revision"]+1
  with db() as c:
   if c.execute("UPDATE agent_projects SET revision=?,updated=?,history=? WHERE id=? AND revision=?",(n,time.time(),json.dumps(history if history is not None else p["history"]),pid,p["revision"])).rowcount!=1:raise HTTPException(409,"Project changed. Reload first.")
   c.execute("INSERT INTO agent_versions VALUES(?,?,?,?,?,?)",(pid,n,json.dumps(files),json.dumps(schema) if schema else None,time.time(),note))
  return {**get(pid),"source":version(pid,n)}
 def bounded(fn,value):
  try:return fn(value)
  except (ValueError,TypeError,KeyError) as e:raise HTTPException(422,str(e)) from e
 @app.get("/agent-studio/",response_class=HTMLResponse)
 def studio():
  r=HTMLResponse((root/"static/agent-studio.html").read_text());r.set_cookie("sc_session",session,httponly=True,samesite="strict",path="/");return r
 @app.get("/api/agent-projects")
 def listing():
  with db() as c:return [{"id":r["id"],"name":r["name"],"revision":r["revision"]} for r in c.execute("SELECT id,name,revision FROM agent_projects ORDER BY updated DESC LIMIT 80")]
 @app.post("/api/agent-projects")
 def create(body:dict):
  brief=bounded(lambda x:clean_text(x,2000),body.get("prompt"))
  plan=bounded(validate_plan,model('You are a product architect. Understand Hindi, Hinglish and English. Return ONLY JSON with this exact shape: {"name":"Project name","summary":"Brief overview","features":["Feature 1","Feature 2","Feature 3"],"questions":["One question, if needed"],"kind":"site"}. Use kind "data" only for CRUD database apps. Use [] if no questions. Identify missing requirements, do not promise external services. Never ask for secrets. Keep summary precise.',brief,500))
  pid=uuid.uuid4().hex
  with db() as c:c.execute("INSERT INTO agent_projects VALUES(?,?,?,?,?,0,?)",(pid,plan["name"],brief,json.dumps(plan),json.dumps([{"role":"user","content":brief}]),time.time()))
  return get(pid)
 @app.get("/api/agent-projects/{pid}")
 def read(pid:str):
  p=get(pid);return {**p,"source":version(pid,p["revision"]) if p["revision"] else None}
 @app.post("/api/agent-projects/{pid}/plan")
 def refine(pid:str,body:dict):
  p=get(pid)
  if p["revision"]:raise HTTPException(409,"Use the revision action after build.")
  message=bounded(lambda x:clean_text(x,1500),body.get("message"))
  hist=(p["history"]+[{"role":"user","content":message}])[-6:]
  plan=bounded(validate_plan,model("Revise the product plan using the latest user answer. Return JSON name, summary, features, questions, kind (site or data). Only ask questions still unresolved. Support Hinglish. No secrets.",json.dumps({"brief":p["brief"],"previous":p["plan"],"latest":message},ensure_ascii=False),500))
  with db() as c:
   if c.execute("UPDATE agent_projects SET name=?,plan=?,history=?,updated=? WHERE id=? AND revision=0 AND history=?",(plan["name"],json.dumps(plan),json.dumps(hist),time.time(),pid,json.dumps(p["history"]))).rowcount!=1:raise HTTPException(409,"Plan changed. Reload.")
  return get(pid)
 @app.post("/api/agent-projects/{pid}/build")
 def build(pid:str,body:dict):
  p=get(pid)
  if p["revision"] or body.get("confirm") is not True:raise HTTPException(409,"Confirm initial plan explicitly.")
  prompt=json.dumps({"brief":p["brief"],"plan":p["plan"],"history":p["history"][-4:]},ensure_ascii=False)
  code_system="""You are a skilled frontend engineer. Generate real responsive custom website source, not a template/schema. Return ONLY JSON with exact keys "index.html", "style.css", "app.js" mapping to strings (not nested objects). Example {"index.html":"<main><h1>Heading</h1></main>","style.css":"body{margin:0}","app.js":""}. Design expressive premium layouts, responsive typography and useful interactions; use semantic tags and accessible controls. Use CSS gradients and shapes instead of external images. HTML must not contain html/head/body/script/style/link/meta/base/iframe/svg/form tags, inline event handlers, inline style attributes, img, external URLs. Only href="#section". No CSS url() or imports. JS may implement local interactions but no network, no storage, no navigation. Keep under 1800 tokens total. All functionality described must be honest. For database apps build a public presentation page; a separate validated data app will be generated."""
  shape={"type":"object","properties":{k:{"type":"string"} for k in NAMES},"required":list(NAMES),"additionalProperties":False}
  generated=model(code_system,prompt,2200,shape)
  try:files=validate_files(generated)
  except ValueError as e:
   repair=json.dumps({"original_request":prompt,"invalid_source":generated,"validation_error":str(e)},ensure_ascii=False)
   files=bounded(validate_files,model(code_system+" Repair the reported validation error and return all three complete files.",repair,2200,shape))
  if interactive_warning(files):
   js=model("You are a JavaScript engineer. Return only executable browser JavaScript, no JSON or prose. Implement the given HTML controls with DOM event listeners. Example: const b=document.getElementById('toggle'); if(b) b.addEventListener('click',()=>{document.getElementById('result').textContent='Selected';}); No network, storage or navigation. Use existing element ids and classes.", "Requirement: "+p["brief"]+"\nHTML:\n"+files["index.html"]+"\nWrite the complete app.js now.",1000,raw=True)
   if not isinstance(js,dict) or not isinstance(js.get("content"),str):raise HTTPException(422,"AI did not implement the interaction")
   files=bounded(validate_files,{**files,"app.js":js["content"]})
   if interactive_warning(files):raise HTTPException(422,"AI did not return identifiable event handlers; retry. No revision saved.")
  schema=None
  if p["plan"]["kind"]=="data":
   spec="""Return ONLY valid JSON for an authenticated CRUD data app: name, description, color (hex), entities (1-4). Entity key lowercase snake_case, label, fields 1-6. Field key, label, type text/number/date/email/status/reference, required true/false. First field required text. References include entity key of other entity. Status options list. No external integration. Example {"name":"Book Club","description":"Track books","color":"#5978bc","entities":[{"key":"books","label":"Books","fields":[{"key":"title","label":"Title","type":"text","required":true}]}]}."""
   schema=bounded(validate_full,model(spec,prompt,1200))
  return save(pid,p,files,schema,"Initial AI-generated code")
 @app.post("/api/agent-projects/{pid}/revise")
 def revise(pid:str,body:dict):
  p=get(pid)
  if not p["revision"] or body.get("revision")!=p["revision"]:raise HTTPException(409,"Reload current source revision")
  message=bounded(lambda x:clean_text(x,1500),body.get("message"));old=version(pid,p["revision"])
  target=body.get("file","auto")
  if target not in ("auto",*NAMES):raise HTTPException(422,"Select automatic or a source file")
  if target=="auto":
   if sum(len(v) for v in old["files"].values())>13000:raise HTTPException(422,"Large project: select an individual source file for this edit")
   changed=model("You are a coding agent. Read all existing files. Make requested changes across only the necessary files. Return JSON mapping changed filenames (index.html, style.css, app.js) to complete replacement contents. Omit untouched files. Keep existing functionality. HTML body fragment, no script/style/form/inline handlers/inline styles/external links/SVG. CSS no imports or URLs. JS no network/storage/navigation. Do not invent backend changes.",json.dumps({"request":message,"files":old["files"]},ensure_ascii=False),2500,{"type":"object","properties":{k:{"type":"string"} for k in NAMES},"additionalProperties":False})
   if not isinstance(changed,dict) or not changed or not set(changed)<=set(NAMES):raise HTTPException(422,"AI returned an invalid file patch; no changes saved")
   files=bounded(validate_files,{**old["files"],**changed})
  else:
   if target=="app.js":
    changed=model("You are a JavaScript engineer. Return only executable JavaScript, no JSON or explanation. Use existing HTML IDs/classes and DOM listeners. No network, storage or navigation. Example: const b=document.getElementById('toggle'); if(b) b.addEventListener('click',()=>{document.getElementById('result').textContent='Selected';});","HTML:\n"+old["files"]["index.html"]+"\nCurrent JavaScript:\n"+old["files"]["app.js"]+"\nRequested change: "+message+"\nWrite complete app.js.",1500,raw=True)
   else:
    changed=model("Modify ONLY selected source file to satisfy request, retain existing behavior. Return JSON with only content (complete replacement source). HTML body fragment; no scripts, styles, forms, inline handlers, inline styles, external URLs or SVG. CSS no URL/import. JS no network, storage or navigation. Do not claim changes outside this file.",json.dumps({"request":message,"file":target,"source":old["files"][target],"other_file_context":{k:v[:1000] for k,v in old["files"].items() if k!=target}},ensure_ascii=False),2300,{"type":"object","properties":{"content":{"type":"string"}},"required":["content"],"additionalProperties":False})
   if not isinstance(changed,dict) or not isinstance(changed.get("content"),str):raise HTTPException(422,"Malformed edit")
   files=bounded(validate_files,{**old["files"],target:changed["content"]})
   if target=="app.js" and interactive_warning(files):raise HTTPException(422,interactive_warning(files))
  return save(pid,p,files,old["schema"],"AI edit: "+message[:120],(p["history"]+[{"role":"user","content":message}])[-12:])
 @app.post("/api/agent-projects/{pid}/save")
 def manual(pid:str,body:dict):
  p=get(pid)
  if not p["revision"] or body.get("revision")!=p["revision"]:raise HTTPException(409,"Reload before saving")
  old=version(pid,p["revision"])
  return save(pid,p,bounded(validate_files,body.get("files")),old["schema"],"Manual code edit")
 @app.get("/api/agent-projects/{pid}/history")
 def history(pid:str):
  get(pid)
  with db() as c:return [dict(r) for r in c.execute("SELECT revision,created,note FROM agent_versions WHERE pid=? ORDER BY revision DESC LIMIT 50",(pid,))]
 @app.post("/api/agent-projects/{pid}/restore")
 def restore(pid:str,body:dict):
  p=get(pid);n=body.get("revision")
  if type(n) is not int:raise HTTPException(422,"Revision is required")
  old=version(pid,n)
  return save(pid,p,old["files"],old["schema"],"Restored revision "+str(n))
 @app.get("/api/agent-projects/{pid}/qa")
 def qa(pid:str):
  p=get(pid);v=version(pid,p["revision"])
  bounded(validate_files,v["files"])
  checks=[{"name":"HTML allowlist and internal links","status":"passed"},{"name":"CSS external-resource restrictions","status":"passed"},{"name":"JavaScript restricted-source scan","status":"passed"},{"name":"JavaScript syntax parser","status":"passed" if shutil.which("node") else "not run (Node unavailable)"},{"name":"Preview isolation configuration","status":"configured"},{"name":"Browser business-logic tests","status":"manual review required"}]
  warning=interactive_warning(v["files"])
  checks.append({"name":"Interactive controls / script presence","status":"review needed: "+warning if warning else "no empty-script warning"})
  if v["schema"]:
   bounded(validate_full,v["schema"])
   checks.append({"name":"Database schema / reference validation","status":"passed"})
  return {"revision":p["revision"],"checks":checks,"files":[{"name":k,"bytes":len(val.encode())} for k,val in v["files"].items()],"notes":"Static checks only. Generated JavaScript is untrusted. Verify functionality in the preview before export."}
 @app.get("/api/agent-projects/{pid}/export")
 def export(pid:str):
  p=get(pid);v=version(pid,p["revision"])
  return Response(artifact(v["files"],v["schema"],pid,v["revision"]),media_type="application/zip",headers={"Content-Disposition":f'attachment; filename="shipcraft-agent-{pid[:8]}-v{v["revision"]}.zip"'})
 @app.get("/api/agent-projects/{pid}/preview")
 def preview(pid:str):
  p=get(pid);v=version(pid,p["revision"])
  # Serve as inert JSON; client uses an opaque sandbox and explicit run control.
  return {"html":document(v["files"],interactive=True)}
 @app.get("/agent-preview/{pid}/{rev}",response_class=HTMLResponse)
 def isolated_preview(pid:str,rev:int):
  v=version(pid,rev)
  csp="sandbox allow-scripts; default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; connect-src 'none'; font-src 'none'; media-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
  return HTMLResponse(document(v["files"]),headers={"Content-Security-Policy":csp,"Permissions-Policy":"microphone=(), camera=(), geolocation=(), payment=(), usb=()"})

