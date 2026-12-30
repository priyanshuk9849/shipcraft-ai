"""Deterministic generated web runtime: real user accounts, sessions, relational CRUD and persistent SQLite."""
from pathlib import Path
import json,sqlite3,secrets, hashlib,hmac,time,re,math,os,datetime,contextlib,threading,collections
from urllib.parse import urlsplit
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import HTMLResponse,JSONResponse,Response
from fullstack_schema import validate_full
ASSETS=Path(__file__).parent/"fullstack_assets"
def create_web(definition,db_path,prefix="",expected_origin=None,preview=False):
 d=validate_full(definition);entities={e["key"]:e for e in d["entities"]};db_path=Path(db_path);db_path.parent.mkdir(parents=True,exist_ok=True)
 cookie="sf_"+hashlib.sha256(str(db_path.resolve()).encode()).hexdigest()[:16]
 app=FastAPI(title=d["name"],docs_url=None,redoc_url=None,openapi_url=None)
 origin=expected_origin or os.getenv("SHIPCRAFT_APP_ORIGIN","http://127.0.0.1:8080")
 u=urlsplit(origin)
 if u.scheme not in ("http","https") or not u.netloc or u.path or u.query or u.fragment or u.username or u.password:raise ValueError("Invalid application origin")
 if u.scheme!="https" and u.hostname not in ("127.0.0.1","localhost"):raise ValueError("Non-local deployment requires HTTPS origin")
 @contextlib.contextmanager
 def db():
  c=sqlite3.connect(db_path,timeout=10);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA journal_mode=WAL")
  try:yield c;c.commit()
  except:c.rollback();raise
  finally:c.close()
 with db() as c:c.executescript("""
 CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,created REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,entity TEXT NOT NULL,data TEXT NOT NULL,version INTEGER NOT NULL,created REAL NOT NULL,updated REAL NOT NULL);
 CREATE INDEX IF NOT EXISTS records_owner ON records(owner_id,entity,updated);
 CREATE TABLE IF NOT EXISTS links(source_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,field TEXT NOT NULL,target_id TEXT NOT NULL REFERENCES records(id) ON DELETE RESTRICT,PRIMARY KEY(source_id,field));
 CREATE INDEX IF NOT EXISTS links_target ON links(target_id);
 """)
 # Use bounded, process-local IP+route limiter; no log of password or bearer.
 limit=collections.OrderedDict();lock=threading.Lock()
 def guard(r,kind):
  k=(r.client.host if r.client else "unknown",kind);n=time.monotonic();window=60;max_n=12 if kind=="auth" else 240
  with lock:
   old=limit.get(k,(n,0))
   if n-old[0]>=window:old=(n,0)
   if old[1]>=max_n:raise HTTPException(429,"Rate limit; try again shortly")
   limit[k]=(old[0],old[1]+1);limit.move_to_end(k)
   while len(limit)>2048:limit.popitem(last=False)
 def protect(res):
  res.headers["X-Content-Type-Options"]="nosniff";res.headers["Referrer-Policy"]="no-referrer";res.headers["Cache-Control"]="no-store"
  res.headers["X-Frame-Options"]="SAMEORIGIN" if preview else "DENY"
  res.headers["Content-Security-Policy"]="default-src 'self';script-src 'self';style-src 'self' 'unsafe-inline';img-src 'self' data:;connect-src 'self';object-src 'none';base-uri 'none';form-action 'self';frame-ancestors "+("'self'" if preview else "'none'")
  res.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=(), payment=(), usb=()"
  res.headers["X-Permitted-Cross-Domain-Policies"]="none";res.headers["Cross-Origin-Resource-Policy"]="same-origin"
  if not preview:res.headers["Cross-Origin-Opener-Policy"]="same-origin"
  if u.scheme=="https":res.headers["Strict-Transport-Security"]="max-age=31536000"
  return res
 def reject(message,status):
  return protect(JSONResponse({"detail":message},status))
 @app.middleware("http")
 async def security(r,call_next):
  host=r.headers.get("host","")
  allowed={u.netloc}
  if u.hostname in ("localhost","127.0.0.1"):allowed|={f"localhost:{u.port}",f"127.0.0.1:{u.port}"}
  if host not in allowed:return reject("Host not allowed",403)
  if r.method not in ("GET","HEAD","POST","PUT","DELETE"):return reject("Method not allowed",405)
  if r.method not in ("GET","HEAD"):
   if r.headers.get("origin") not in {f"{u.scheme}://{h}" for h in allowed}:return reject("Same-origin mutation required",403)
   length=r.headers.get("content-length")
   if not length or not length.isdecimal() or int(length)>32768 or r.headers.get("transfer-encoding"):return reject("Invalid body length",413)
   if r.headers.get("content-type","").split(";",1)[0].strip().lower()!="application/json":return reject("JSON required",415)
   body=await r.body()
   if len(body)!=int(length) or len(body)>32768:return reject("Invalid body length",413)
  return protect(await call_next(r))
 def sha(t):return hashlib.sha256(t.encode()).hexdigest()
 def pw(p,s):return hashlib.pbkdf2_hmac("sha256",p.encode(),bytes.fromhex(s),350000).hex()
 def user(r):
  t=r.cookies.get(cookie,"")
  if not t or len(t)>200:raise HTTPException(401,"Sign in first")
  with db() as c:x=c.execute("SELECT users.id,users.email FROM sessions JOIN users ON users.id=sessions.user_id WHERE token_hash=? AND expires>?",(sha(t),time.time())).fetchone()
  if not x:raise HTTPException(401,"Sign in first")
  return dict(x)
 def credentials(body):
  email=body.get("email");p=body.get("password")
  if not isinstance(email,str) or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or len(email)>200 or not isinstance(p,str) or not 10<=len(p)<=128:raise HTTPException(422,"Valid email and password of 10–128 characters required")
  return email.lower(),p
 def session(uid,email):
  t=secrets.token_urlsafe(32);now=time.time()
  with db() as c:
   c.execute("DELETE FROM sessions WHERE expires<=?",(now,));c.execute("INSERT INTO sessions VALUES(?,?,?)",(sha(t),uid,now+43200))
  res=JSONResponse({"id":uid,"email":email});res.set_cookie(cookie,t,max_age=43200,httponly=True,samesite="strict",secure=u.scheme=="https",path=prefix+"/");return res
 @app.get("/")
 def home():return HTMLResponse((ASSETS/"index.html").read_text())
 @app.get("/assets/{name}")
 def asset(name:str):
  types={"app.js":"application/javascript","app.css":"text/css"}
  if name not in types:raise HTTPException(404)
  return Response((ASSETS/name).read_bytes(),media_type=types[name])
 @app.get("/api/config")
 def config():return {"name":d["name"],"description":d["description"],"color":d["color"],"entities":d["entities"],"pages":d["pages"],"layout":d["layout"],"theme":d["theme"],"preset":d["preset"],"preview":preview}
 @app.post("/api/register")
 def register(r:Request,body:dict):
  guard(r,"auth");email,p=credentials(body);salt=secrets.token_hex(16);uid=secrets.token_hex(16)
  try:
   with db() as c:c.execute("INSERT INTO users VALUES(?,?,?,?)",(uid,email,salt+":"+pw(p,salt),time.time()))
  except sqlite3.IntegrityError:raise HTTPException(409,"Account already exists; sign in")
  return session(uid,email)
 @app.post("/api/login")
 def login(r:Request,body:dict):
  guard(r,"auth");email,p=credentials(body)
  with db() as c:x=c.execute("SELECT id,password_hash FROM users WHERE email=?",(email,)).fetchone()
  salt,known=x["password_hash"].split(":") if x else ("0"*32,"0"*64)
  correct=hmac.compare_digest(pw(p,salt),known)
  if not x or not correct:raise HTTPException(401,"Invalid email or password")
  return session(x["id"],email)
 @app.get("/api/me")
 def me(r:Request):return user(r)
 @app.post("/api/logout")
 def logout(r:Request):
  t=r.cookies.get(cookie,"")
  if t:
   with db() as c:c.execute("DELETE FROM sessions WHERE token_hash=?",(sha(t),))
  res=JSONResponse({"ok":True});res.delete_cookie(cookie,path=prefix+"/");return res
 def collection(k):
  if k not in entities:raise HTTPException(404,"Collection not found")
  return entities[k]
 def row(x):return {"id":x["id"],"data":json.loads(x["data"]),"version":x["version"],"created":x["created"],"updated":x["updated"]}
 def values(c,uid,k,body):
  e=collection(k);fields={f["key"]:f for f in e["fields"]}
  if not isinstance(body,dict) or set(body)-set(fields):raise HTTPException(422,"Unexpected fields")
  clean={};links=[]
  for name,f in fields.items():
   v=body.get(name);kind=f["type"]
   if v is None or v=="":
    if f["required"]:raise HTTPException(422,f"{f['label']} is required")
    clean[name]=None;continue
   if kind in ("text","email","date","status","reference"):
    if not isinstance(v,str) or not 1<=len(v.strip())<=500:raise HTTPException(422,f"Invalid {f['label']}")
    v=v.strip()
   if kind=="email" and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",v):raise HTTPException(422,"Invalid email field")
   if kind=="date":
    try:datetime.date.fromisoformat(v)
    except ValueError:raise HTTPException(422,"Invalid date")
   if kind=="number" and (type(v) not in (float,int) or abs(v)>1e12 or not math.isfinite(v)):raise HTTPException(422,"Invalid numeric field")
   if kind=="status" and v not in f["options"]:raise HTTPException(422,"Invalid status")
   if kind=="reference":
    if not c.execute("SELECT 1 FROM records WHERE id=? AND owner_id=? AND entity=?",(v,uid,f["entity"])).fetchone():raise HTTPException(422,"Referenced record is unavailable")
    links.append((name,v))
   clean[name]=v
  return clean,links
 @app.get("/api/dashboard")
 def dashboard(r:Request):
  who=user(r);guard(r,"records")
  with db() as c:rows=c.execute("SELECT entity,COUNT(*) AS n FROM records WHERE owner_id=? GROUP BY entity",(who["id"],)).fetchall()
  counts={x["entity"]:x["n"] for x in rows};return {"counts":{k:counts.get(k,0) for k in entities}}
 @app.get("/api/resources/{entity}")
 def listing(r:Request,entity:str):
  uid=user(r)["id"];guard(r,"records");collection(entity)
  with db() as c:return [row(x) for x in c.execute("SELECT * FROM records WHERE owner_id=? AND entity=? ORDER BY updated DESC LIMIT 500",(uid,entity))]
 @app.post("/api/resources/{entity}")
 def add(r:Request,entity:str,body:dict):
  uid=user(r)["id"];guard(r,"records");key=secrets.token_hex(16);now=time.time()
  with db() as c:
   c.execute("BEGIN IMMEDIATE");clean,links=values(c,uid,entity,body)
   if c.execute("SELECT COUNT(*) FROM records WHERE owner_id=? AND entity=?",(uid,entity)).fetchone()[0]>=500:raise HTTPException(409,"Collection limit reached (500)")
   c.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?)",(key,uid,entity,json.dumps(clean),1,now,now))
   c.executemany("INSERT INTO links VALUES(?,?,?)",[(key,f,target) for f,target in links])
   return row(c.execute("SELECT * FROM records WHERE id=?",(key,)).fetchone())
 @app.get("/api/resources/{entity}/{rid}")
 def detail(r:Request,entity:str,rid:str):
  uid=user(r)["id"];collection(entity);guard(r,"records")
  with db() as c:x=c.execute("SELECT * FROM records WHERE id=? AND owner_id=? AND entity=?",(rid,uid,entity)).fetchone()
  if not x:raise HTTPException(404,"Record not found")
  return row(x)
 @app.put("/api/resources/{entity}/{rid}")
 def edit(r:Request,entity:str,rid:str,body:dict):
  uid=user(r)["id"];guard(r,"records");collection(entity);v=body.get("version")
  if type(v) is not int:raise HTTPException(422,"Version required")
  with db() as c:
   c.execute("BEGIN IMMEDIATE");x=c.execute("SELECT version FROM records WHERE id=? AND owner_id=? AND entity=?",(rid,uid,entity)).fetchone()
   if not x:raise HTTPException(404,"Record not found")
   if x["version"]!=v:raise HTTPException(409,"Record changed; reload first")
   clean,links=values(c,uid,entity,body.get("data"));c.execute("DELETE FROM links WHERE source_id=?",(rid,))
   c.execute("UPDATE records SET data=?,version=version+1,updated=? WHERE id=? AND owner_id=? AND entity=?",(json.dumps(clean),time.time(),rid,uid,entity))
   c.executemany("INSERT INTO links VALUES(?,?,?)",[(rid,f,target) for f,target in links])
   return row(c.execute("SELECT * FROM records WHERE id=?",(rid,)).fetchone())
 @app.delete("/api/resources/{entity}/{rid}")
 def delete(r:Request,entity:str,rid:str,body:dict):
  uid=user(r)["id"];guard(r,"records");collection(entity);v=body.get("version")
  if type(v) is not int:raise HTTPException(422,"Version required")
  with db() as c:
   c.execute("BEGIN IMMEDIATE");x=c.execute("SELECT version FROM records WHERE id=? AND owner_id=? AND entity=?",(rid,uid,entity)).fetchone()
   if not x:raise HTTPException(404,"Record not found")
   if x["version"]!=v:raise HTTPException(409,"Record changed; reload first")
   if c.execute("SELECT 1 FROM links WHERE target_id=?",(rid,)).fetchone():raise HTTPException(409,"Delete or update dependent records first")
   c.execute("DELETE FROM records WHERE id=? AND owner_id=? AND entity=?",(rid,uid,entity));return {"ok":True}
 return app
