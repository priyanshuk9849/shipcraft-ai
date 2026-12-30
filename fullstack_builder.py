"""Full-stack builder routes and version-isolated real preview dispatch."""
import json,copy,uuid,time,secrets,threading,urllib.request,urllib.error,re
from collections import OrderedDict
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import Response,JSONResponse
from fullstack_schema import validate_full,template,TEMPLATES,rules,normalize_model_output
from fullstack_runtime import create_web
from fullstack_compiler import compile_web
def install(app,db,DB,PORT,model_enabled,model_token,model_lock):
 with db() as c:c.executescript("""
 CREATE TABLE IF NOT EXISTS web_projects(id TEXT PRIMARY KEY,def TEXT NOT NULL,version INTEGER NOT NULL,updated REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS web_history(project_id TEXT NOT NULL,version INTEGER NOT NULL,def TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(project_id,version));
 """)
 def row(r):return {"id":r["id"],"version":r["version"],"definition":json.loads(r["def"]),"updated":r["updated"]}
 def get(pid):
  with db() as c:r=c.execute("SELECT * FROM web_projects WHERE id=?",(pid,)).fetchone()
  if not r:raise HTTPException(404,"Full-stack project not found")
  return row(r)
 def validated(raw):
  try:return validate_full(raw)
  except (ValueError,TypeError) as e:raise HTTPException(422,str(e))
 def persist(d):
  d=validated(d);pid=uuid.uuid4().hex;n=time.time();s=json.dumps(d)
  with db() as c:
   c.execute("INSERT INTO web_projects VALUES(?,?,1,?)",(pid,s,n));c.execute("INSERT INTO web_history VALUES(?,1,?,?)",(pid,s,n))
  return get(pid)
 @app.get("/api/web-projects")
 def listing():
  with db() as c:return [row(r) for r in c.execute("SELECT * FROM web_projects ORDER BY updated DESC LIMIT 100")]
 @app.post("/api/web-projects")
 def new(body:dict):
  if "definition" in body:
   if set(body)!={"definition"}:raise HTTPException(422,"Send only the validated project definition")
   return persist(body["definition"])
  try:d=template(body.get("template"))
  except (ValueError,TypeError):raise HTTPException(422,"Choose a valid template")
  return persist(d)
 @app.get("/api/web-projects/{pid}")
 def read(pid:str):return get(pid)
 @app.put("/api/web-projects/{pid}")
 def save(pid:str,body:dict):
  cur=get(pid);d=validated(body.get("definition"));v=body.get("version")
  if type(v) is not int or v!=cur["version"]:raise HTTPException(409,"Revision changed")
  if d==cur["definition"]:return cur
  s=json.dumps(d);n=time.time()
  with db() as c:
   if c.execute("UPDATE web_projects SET def=?,version=version+1,updated=? WHERE id=? AND version=?",(s,n,pid,v)).rowcount!=1:raise HTTPException(409,"Revision changed")
   c.execute("INSERT INTO web_history VALUES(?,?,?,?)",(pid,v+1,s,n))
  return get(pid)
 @app.get("/api/web-projects/{pid}/history")
 def history(pid:str):
  get(pid)
  with db() as c:return [{"version":r["version"],"created":r["created"]} for r in c.execute("SELECT version,created FROM web_history WHERE project_id=? ORDER BY version DESC LIMIT 50",(pid,))]
 @app.post("/api/web-projects/{pid}/restore")
 def restore(pid:str,body:dict):
  cur=get(pid);rev=body.get("revision")
  if type(rev) is not int:raise HTTPException(422,"Revision required")
  with db() as c:r=c.execute("SELECT def FROM web_history WHERE project_id=? AND version=?",(pid,rev)).fetchone()
  if not r:raise HTTPException(404,"Revision not found")
  return save(pid,{"version":cur["version"],"definition":json.loads(r["def"])})
 @app.post("/api/web-generate")
 def generate(body:dict):
  prompt=body.get("prompt")
  if not isinstance(prompt,str) or not 3<=len(prompt.strip())<=500:raise HTTPException(422,"Describe the website in 3–500 characters")
  if not model_enabled:
   d,t=rules(prompt);return {"project":persist(d),"mode":"template","message":"Matched "+t+" template. AI model is not running; customize the collections."}
  if not model_lock.acquire(blocking=False):raise HTTPException(429,"CPU model busy")
  try:
   sys='''Return ONLY JSON for a full-stack CRUD web app, no executable code. name <=70, description <=250, color "#RRGGBB", entities 1-3. Entity key unique lowercase snake_case, label, fields 1-5. Field key lowercase snake_case, label, type text/number/date/email/status/reference, required boolean. First field required text. For reference include entity key of another existing entity; for status options list. Optional pages (up to 2) have slug, label, heading, body; layout split or centered, theme light or dark. Example {"name":"Book Club","description":"Track books and readers","color":"#5978bc","entities":[{"key":"books","label":"Books","fields":[{"key":"title","label":"Title","type":"text","required":true}]},{"key":"loans","label":"Loans","fields":[{"key":"reader","label":"Reader","type":"text","required":true},{"key":"book","label":"Book","type":"reference","required":true,"entity":"books"}]}]}. Do not promise payments, external services or features outside CRUD.'''
   payload={"model":"local","messages":[{"role":"system","content":sys},{"role":"user","content":prompt}],"temperature":0.1,"max_tokens":950,"response_format":{"type":"json_object"}}
   rq=urllib.request.Request("http://127.0.0.1:8771/v1/chat/completions",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json","Authorization":"Bearer "+model_token},method="POST")
   with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(rq,timeout=160) as r:result=json.loads(r.read(65536))
   d=validate_full(normalize_model_output(json.loads(result["choices"][0]["message"]["content"]),prompt))
   return {"project":persist(d),"mode":"local_model","message":"Local CPU Qwen planned the website schema; compiler validated and generated the app. Review before exporting."}
  except (ValueError,TypeError,KeyError,IndexError,OSError,TimeoutError) as e:raise HTTPException(502,"Local model response invalid or unavailable; choose a template or try a simpler request") from e
  finally:model_lock.release()
 @app.get("/api/web-projects/{pid}/export")
 def export(pid:str):
  p=get(pid);data=compile_web(pid,p["definition"],p["version"])
  return Response(data,media_type="application/zip",headers={"Content-Disposition":f'attachment; filename="shipcraft-web-{pid[:8]}-v{p["version"]}.zip"'})
 cache=OrderedDict();lock=threading.Lock()
 class Dispatcher:
  async def __call__(self,scope,receive,send):
   # Starlette preserves the original path; update root_path for sub-router.
   root=scope.get("root_path","");path=scope["path"]
   rel=path[len(root):] if path.startswith(root) else path
   m=re.fullmatch(r"/([a-f0-9]{32})/([1-9][0-9]{0,6})(/.*)",rel)
   if not m:
    await JSONResponse({"detail":"Preview not found"},404)(scope,receive,send);return
   pid,rev,remaining=m.groups();rev=int(rev)
   host=next((v.decode("ascii") for k,v in scope["headers"] if k==b"host"),"")
   k=(pid,rev,host);prefix=root+f"/{pid}/{rev}"
   with lock:
    sub=cache.get(k)
    if sub is None:
     with db() as c:r=c.execute("SELECT def FROM web_history WHERE project_id=? AND version=?",(pid,rev)).fetchone()
     if r:
      sub=create_web(json.loads(r["def"]),DB.parent/(DB.stem+"_previews")/pid/f"v{rev}.sqlite3",prefix=prefix,expected_origin="http://"+host,preview=True)
      cache[k]=sub
      while len(cache)>12:cache.popitem(last=False)
    else:cache.move_to_end(k)
   if sub is None:
    await JSONResponse({"detail":"Unknown project revision"},404)(scope,receive,send);return
   scope=dict(scope,root_path=prefix)
   await sub(scope,receive,send)
 app.mount("/fullstack-preview",Dispatcher())
