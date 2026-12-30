import io,json,zipfile
from pathlib import Path
from fullstack_schema import validate_full
ROOT=Path(__file__).parent
def compile_web(project,definition,revision):
 d=validate_full(definition);build=io.BytesIO()
 files={
  "app.py":'''from pathlib import Path
import os,json
from fullstack_runtime import create_web
ROOT=Path(__file__).parent
app=create_web(json.loads((ROOT/"schema.json").read_text(encoding="utf-8")),Path(os.getenv("SHIPCRAFT_APP_DB",str(ROOT/"data"/"app.sqlite3"))))
''',
  "schema.json":json.dumps(d,indent=2,ensure_ascii=False),
  "build.json":json.dumps({"project":project,"revision":revision,"backend":"FastAPI","database":"SQLite","auth":"PBKDF2+opaque sessions","frontend":"HTML/CSS/JS"},indent=2),
  "requirements.txt":"fastapi>=0.115,<1\nuvicorn>=0.34,<1\n",
  "start.py":'''import os,argparse,uvicorn
p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8080);a=p.parse_args()
if not 1024<=a.port<=65535:p.error("Choose port 1024–65535")
os.environ["SHIPCRAFT_APP_ORIGIN"]=f"http://127.0.0.1:{a.port}"
uvicorn.run("app:app",host="127.0.0.1",port=a.port)
''',
  "Start-Web-App.cmd":'@echo off\r\ncd /d "%~dp0"\r\npy -3 -m venv .venv\r\nif errorlevel 1 goto fail\r\n.venv\\Scripts\\python.exe -m pip install -r requirements.txt\r\nif errorlevel 1 goto fail\r\necho Open http://127.0.0.1:8080\r\n.venv\\Scripts\\python.exe start.py\r\n:fail\r\npause\r\n',
  "Dockerfile":'''FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m appuser && mkdir /data && chown appuser /data
COPY app.py fullstack_runtime.py fullstack_schema.py schema.json ./
COPY fullstack_assets ./fullstack_assets
USER appuser
ENV SHIPCRAFT_APP_DB=/data/app.sqlite3
EXPOSE 8080
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8080"]
''',
  ".gitignore":".venv/\n__pycache__/\ndata/\n*.sqlite3*\n.env\n",
  "README.md":'''# Generated full-stack app

Run independently of ShipCraft: Python 3.11+, install requirements, then
`python start.py`. Open http://127.0.0.1:8080. Windows: Start-Web-App.cmd.
Register your own account; there is no built-in admin or password. Each
account has its own records. The public landing page and private data
workspace are backed by an actual SQLite database. Preview data is NOT exported.

Frontend: fullstack_assets/index.html, app.css, app.js.
Backend: app.py, fullstack_runtime.py. Schema: schema.json.
API: /api/config (public), /api/register, /api/login, /api/me, /api/logout,
 /api/dashboard, /api/resources/{collection}, /api/resources/{collection}/{id}.
Mutations require same-origin Origin header; authenticate via opaque
HttpOnly cookie. Record edits/deletion require version, and relational links
must refer to your account's records. Keep data/ private and backed up.

For deployment on your own server, set SHIPCRAFT_APP_ORIGIN to your exact
HTTPS origin (no trailing slash) and SHIPCRAFT_APP_DB to a persistent path.
A TLS reverse proxy, HTTPS, secret-free backups, monitoring, email verification,
password recovery, abuse mitigation, production database and independent
security review are still needed for public production. Dockerfile is supplied,
not a verified production deployment. No checkout/payment/third-party
integration or unlimited arbitrary website generation is implied.
'''}
 for name in ["fullstack_runtime.py","fullstack_schema.py"]:
  files[name]=(ROOT/name).read_bytes()
 for name in ["index.html","app.css","app.js"]:
  files["fullstack_assets/"+name]=(ROOT/"fullstack_assets"/name).read_bytes()
 with zipfile.ZipFile(build,"w",zipfile.ZIP_DEFLATED) as z:
  for name,v in files.items():z.writestr(name,v)
 return build.getvalue()
