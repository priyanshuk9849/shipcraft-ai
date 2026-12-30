from __future__ import annotations
import argparse, os, pathlib, secrets, subprocess, sys, time, urllib.request
p=argparse.ArgumentParser();p.add_argument('--model',help='Path to verified Qwen GGUF');p.add_argument('--llama-server',help='Path to llama-server executable');p.add_argument('--port',type=int,default=8769);a=p.parse_args()
os.environ['SHIPCRAFT_PORT']=str(a.port)
model=None
try:
 if a.model or a.llama_server:
  if not (a.model and a.llama_server):p.error('--model and --llama-server are both required')
  modelpath=pathlib.Path(a.model).resolve();runtime=pathlib.Path(a.llama_server).resolve()
  if not modelpath.is_file() or not runtime.is_file():p.error('Model or runtime missing')
  key=secrets.token_urlsafe(32);os.environ['SHIPCRAFT_AI']='1';os.environ['SHIPCRAFT_MODEL_KEY']=key
  model=subprocess.Popen([str(runtime),'-m',str(modelpath),'--host','127.0.0.1','--port','8771','--api-key',key,'--ctx-size','8192','--threads','4','--n-gpu-layers','0','--parallel','1'])
  opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
  for _ in range(90):
   if model.poll() is not None:raise RuntimeError('CPU model process exited')
   try:
    rq=urllib.request.Request('http://127.0.0.1:8771/health',headers={'Authorization':'Bearer '+key})
    with opener.open(rq,timeout=2) as r:
     if r.status==200:break
   except OSError:time.sleep(1)
  else:raise RuntimeError('CPU model did not become healthy')
 import uvicorn
 print(f'ShipCraft: http://127.0.0.1:{a.port}',flush=True)
 uvicorn.run('app:app',host='127.0.0.1',port=a.port)
finally:
 if model is not None: model.terminate();model.wait(timeout=10)
