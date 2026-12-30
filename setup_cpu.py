"""Download and verify pinned model/runtime, then launch exclusively on loopback."""
from pathlib import Path
import hashlib, platform, sys, urllib.request, zipfile, tarfile, shutil, subprocess
here=Path(__file__).resolve().parent
folder=here/"models";folder.mkdir(exist_ok=True)
def fetch(url,path,sha):
 def digest(f):
  h=hashlib.sha256()
  with f.open('rb') as s:
   for chunk in iter(lambda:s.read(1024*1024),b''):h.update(chunk)
  return h.hexdigest()
 if path.exists() and digest(path)==sha:return
 partial=path.with_suffix(path.suffix+'.part')
 print('Downloading '+path.name,flush=True)
 with urllib.request.urlopen(url,timeout=120) as r, partial.open('wb') as w:
  shutil.copyfileobj(r,w,1024*1024)
 if digest(partial)!=sha:partial.unlink();raise RuntimeError('Checksum mismatch')
 partial.replace(path)
model=folder/'qwen2.5-coder-1.5b-instruct-q4_k_m.gguf'
fetch('https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/f86cb2c1fa58255f8052cc32aeede1b7482d4361/'+model.name,model,'cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046')
system=platform.system();arch=platform.machine().lower()
if arch not in {'amd64','x86_64'}:raise RuntimeError('Automatic bootstrap supports x64 only; obtain the official CPU runtime for your architecture.')
if system=='Windows':filename='llama-b13759-bin-win-cpu-x64.zip';sha='d19bc55b02fa0d1ed29f3b7b5330b3b710a50a1c8bc63321d8b9d47fa9530027';binname='llama-server.exe'
elif system=='Linux':filename='llama-b13759-bin-ubuntu-x64.tar.gz';sha='4971de8851e40a2cc83d5ef77eac2f8757a36dfe4aea43cddb50bfc48c9b08f9';binname='llama-server'
else:raise RuntimeError('Automatic bootstrap supports Windows/Linux x64 only; obtain the official runtime manually.')
archive=folder/filename
fetch('https://github.com/ggml-org/llama.cpp/releases/download/b13759/'+filename,archive,sha)
runtime=folder/'llama-b13759';runtime.mkdir(exist_ok=True)
if filename.endswith('.zip'):
 with zipfile.ZipFile(archive) as z:
  for i in z.infolist():
   if not (runtime/i.filename).resolve().is_relative_to(runtime.resolve()):raise RuntimeError('Invalid archive path')
  z.extractall(runtime)
else:
 with tarfile.open(archive) as t:t.extractall(runtime,filter='data')
bins=list(runtime.rglob(binname))
if len(bins)!=1:raise RuntimeError('Could not resolve exactly one runtime')
subprocess.run([sys.executable,str(here/'start.py'),'--model',str(model),'--llama-server',str(bins[0])],cwd=here,check=True)
