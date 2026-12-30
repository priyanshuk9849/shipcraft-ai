from __future__ import annotations
import json, os, secrets, sqlite3, uuid, time, copy, pathlib, threading, urllib.request, urllib.error
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from engine import ROOT,TEMPLATES,validate,bundle,files_for
PORT=int(os.environ.get("SHIPCRAFT_PORT","8769"))
DB=pathlib.Path(os.environ.get("SHIPCRAFT_DB",str(ROOT/"workspace.sqlite3")))
TOKEN=secrets.token_urlsafe(32)
MODEL_TOKEN=os.environ.get("SHIPCRAFT_MODEL_KEY","")
MODEL_ENABLED=os.environ.get("SHIPCRAFT_AI")=="1"
MODEL_LOCK=threading.Lock()
app=FastAPI(title="ShipCraft local pilot",docs_url=None,redoc_url=None,openapi_url=None)
def db():
 c=sqlite3.connect(DB,timeout=10);c.row_factory=sqlite3.Row;return c
with db() as c:
 c.executescript("""CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,def TEXT NOT NULL,version INTEGER NOT NULL,updated REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS history(project_id TEXT,version INTEGER,def TEXT NOT NULL,created REAL,PRIMARY KEY(project_id,version));""")
@app.middleware("http")
async def security(r:Request,call_next):
 host=r.headers.get("host","")
 allowed={f"127.0.0.1:{PORT}",f"localhost:{PORT}"}
 if host not in allowed:return JSONResponse({"detail":"Loopback host required"},status_code=403)
 if r.url.path.startswith(("/api/","/preview/","/fullstack-preview/","/agent-preview/")) and not secrets.compare_digest(r.cookies.get("sc_session",""),TOKEN):
  return JSONResponse({"detail":"Open the local workspace first"},status_code=401)
 if r.method not in {"GET","HEAD"}:
  if r.headers.get("origin") not in {f"http://{host}"}:return JSONResponse({"detail":"Same-origin request required"},status_code=403)
  length=r.headers.get("content-length")
  if not length or not length.isdecimal() or int(length)>(65536 if r.url.path.startswith("/api/agent-projects/") else 32768):return JSONResponse({"detail":"Request too large or missing length"},status_code=413)
 res=await call_next(r)
 res.headers["X-Content-Type-Options"]="nosniff";res.headers["Referrer-Policy"]="no-referrer"
 res.headers["Cache-Control"]="no-store"
 res.headers["X-Frame-Options"]="SAMEORIGIN"
 if not r.url.path.startswith(("/preview/","/fullstack-preview/","/agent-preview/")):
  res.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'"
 return res
@app.get("/",response_class=HTMLResponse)
def home():
 r=HTMLResponse((ROOT/"static/index.html").read_text());r.set_cookie("sc_session",TOKEN,httponly=True,samesite="strict",path="/");return r
app.mount("/static",StaticFiles(directory=ROOT/"static"),name="static")
@app.get("/chat-builder/",response_class=HTMLResponse)
def chat_builder():
 r=HTMLResponse((ROOT/"docs/index.html").read_text(encoding="utf-8"));r.set_cookie("sc_session",TOKEN,httponly=True,samesite="strict",path="/");return r
@app.get("/chat-builder/{name}")
def chat_asset(name:str):
 types={"demo.css":"text/css","demo.js":"application/javascript","chat-planner.js":"application/javascript","compiler-files.json":"application/json"}
 if name not in types:raise HTTPException(404,"Not found")
 return Response((ROOT/"docs"/name).read_bytes(),media_type=types[name])

def row(r):
 return {"id":r["id"],"version":r["version"],"definition":json.loads(r["def"]),"updated":r["updated"]}
def get(p):
 with db() as c:r=c.execute("SELECT * FROM projects WHERE id=?",(p,)).fetchone()
 if not r:raise HTTPException(404,"Project not found")
 return row(r)
def persist(data):
 try:d=validate(data)
 except ValueError as e:raise HTTPException(422,str(e))
 pid=uuid.uuid4().hex;n=time.time();serialized=json.dumps(d)
 with db() as c:
  c.execute("INSERT INTO projects VALUES(?,?,1,?)",(pid,serialized,n))
  c.execute("INSERT INTO history VALUES(?,1,?,?)",(pid,serialized,n))
 return get(pid)
@app.get("/api/status")
def status():
 return {"engine":"Schema compiler","model":"Qwen2.5-Coder-1.5B-Instruct Q4_K_M" if MODEL_ENABLED else "Template planner (no LLM)","model_enabled":MODEL_ENABLED,"targets":["pwa","extension","desktop","fullstack-web"],"mode":"single user/local"}
@app.get("/api/projects")
def list_projects():
 with db() as c:return [row(r) for r in c.execute("SELECT * FROM projects ORDER BY updated DESC LIMIT 100")]
@app.post("/api/projects")
def create(body:dict):
 template=body.get("template")
 if not isinstance(template,str) or template not in TEMPLATES:raise HTTPException(422,"Select a supported template")
 d=copy.deepcopy(TEMPLATES[template])
 if body.get("name"):d["name"]=body["name"]
 return persist(d)
@app.get("/api/projects/{pid}")
def project(pid:str):return get(pid)
@app.put("/api/projects/{pid}")
def save(pid:str,body:dict):
 existing=get(pid)
 try:d=validate(body.get("definition"))
 except ValueError as e:raise HTTPException(422,str(e))
 if type(body.get("version")) is not int or body["version"]!=existing["version"]:raise HTTPException(409,"Version changed; reload before saving")
 n=time.time();v=existing["version"]+1;s=json.dumps(d)
 with db() as c:
  if c.execute("UPDATE projects SET def=?,version=?,updated=? WHERE id=? AND version=?",(s,v,n,pid,existing["version"])).rowcount!=1:raise HTTPException(409,"Version changed")
  c.execute("INSERT INTO history VALUES(?,?,?,?)",(pid,v,s,n))
 return get(pid)
@app.get("/api/projects/{pid}/history")
def history(pid:str):
 get(pid)
 with db() as c:return [{"version":r["version"],"definition":json.loads(r["def"]),"created":r["created"]} for r in c.execute("SELECT * FROM history WHERE project_id=? ORDER BY version DESC LIMIT 50",(pid,))]
@app.post("/api/projects/{pid}/restore")
def restore(pid:str,body:dict):
 current=get(pid)
 if type(body.get("revision")) is not int:raise HTTPException(422,"Invalid revision")
 with db() as c:r=c.execute("SELECT def FROM history WHERE project_id=? AND version=?",(pid,body["revision"])).fetchone()
 if not r:raise HTTPException(404,"Revision not found")
 return save(pid,{"version":current["version"],"definition":json.loads(r["def"])})
def rule_plan(prompt):
 q=prompt.lower()
 template="expenses" if any(x in q for x in ["expense","budget","spend","खर्च","cost","finance"]) else "crm" if any(x in q for x in ["crm","client","customer","lead","sales","ग्राहक"]) else "tasks"
 d=copy.deepcopy(TEMPLATES[template])
 return d,template
@app.post("/api/generate")
def generate(body:dict):
 prompt=body.get("prompt")
 if not isinstance(prompt,str) or not 3<=len(prompt.strip())<=500:raise HTTPException(422,"Describe the app in 3–500 characters")
 if not MODEL_ENABLED:
  d,t=rule_plan(prompt)
  return {"project":persist(d),"mode":"template","message":f"Matched {t} template. Edit fields manually; local model not started."}
 if not MODEL_LOCK.acquire(blocking=False):raise HTTPException(429,"CPU model is busy")
 try:
  sys="""You plan simple offline CRUD apps. Return only one JSON object with name (max 70 chars), description (max 250 chars), color (hex #RRGGBB), fields (1 to 8 items). Each field has unique lowercase snake_case key, label (max 40 chars), type one of text, number, date, status. First field type text, no id field. Status uses New/In progress/Done. No code, external APIs, auth, payments, or claims of unsupported features. Example: {"name":"Book Log","description":"Track books","color":"#6655cc","fields":[{"key":"book","label":"Book","type":"text"},{"key":"pages","label":"Pages","type":"number"}]}"""
  payload={"model":"local","messages":[{"role":"system","content":sys},{"role":"user","content":prompt}],"temperature":0.15,"max_tokens":450,"response_format":{"type":"json_object"}}
  url="http://127.0.0.1:8771/v1/chat/completions"
  req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+MODEL_TOKEN},method="POST")
  with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=100) as r:out=json.loads(r.read(65536))
  result=json.loads(out["choices"][0]["message"]["content"]);d=validate(result)
  return {"project":persist(d),"mode":"local_model","message":"Generated by local Qwen; schema validated. Review fields before exporting."}
 except (ValueError,KeyError,TypeError,TimeoutError,OSError,urllib.error.URLError) as e:
  raise HTTPException(502,"Local model output unavailable or invalid. Select a template instead.") from e
 finally:MODEL_LOCK.release()
@app.get("/api/projects/{pid}/export/{target}")
def export(pid:str,target:str):
 p=get(pid)
 try: b=bundle(pid,p["definition"],target)
 except ValueError as e:raise HTTPException(422,str(e))
 return Response(b,media_type="application/zip",headers={"Content-Disposition":f'attachment; filename="shipcraft-{pid[:8]}-{target}.zip"'})
@app.get("/preview/{pid}/{asset}")
def preview(pid:str,asset:str):
 p=get(pid)
 allowed={"index.html":"text/html","runtime.js":"application/javascript","runtime.css":"text/css","config.js":"application/javascript","icon128.png":"image/png"}
 if asset not in allowed:raise HTTPException(404,"Not found")
 if asset=="config.js":raw=("window.APP_CONFIG="+json.dumps(dict(p["definition"],id=pid,target="preview"),ensure_ascii=True)+";").encode()
 else:raw=files_for(pid,p["definition"],"pwa")[asset]
 return Response(raw,media_type=allowed[asset])

from fullstack_builder import install as install_fullstack
install_fullstack(app,db,DB,PORT,MODEL_ENABLED,MODEL_TOKEN,MODEL_LOCK)

from agent_studio import install as install_agent_studio
install_agent_studio(app,db,ROOT,MODEL_ENABLED,MODEL_TOKEN,MODEL_LOCK,TOKEN)
