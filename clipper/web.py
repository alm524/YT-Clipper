"""Interfaz web + API JSON."""
from __future__ import annotations

import os
import secrets
import threading
import time
import uuid
from html import escape

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from .clips import parse_clips
from .jobs import run_job

app = FastAPI(title="Clipeador de YouTube a Drive")
_security = HTTPBasic(auto_error=False)
_JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()


def check_auth(creds: HTTPBasicCredentials | None = Depends(_security)) -> None:
    password = os.environ.get("APP_PASSWORD")
    if not password:
        return
    if not creds or not secrets.compare_digest(creds.password.encode(), password.encode()):
        raise HTTPException(401, "Contraseña incorrecta", headers={"WWW-Authenticate": "Basic"})


class JobIn(BaseModel):
    url: str
    clips: str
    drive_folder: str | None = None


def _start(job_in: JobIn) -> str:
    clips = parse_clips(job_in.clips)
    job_id = uuid.uuid4().hex[:12]
    job = {"id": job_id, "status": "en cola", "log": [], "result": None, "error": None,
           "url": job_in.url, "created": time.time()}
    with _LOCK:
        _JOBS[job_id] = job

    def log(msg: str) -> None:
        job["log"].append(msg)

    def work() -> None:
        job["status"] = "procesando"
        try:
            job["result"] = run_job(job_in.url, clips, drive_root=job_in.drive_folder or None, log=log)
            job["status"] = "listo"
        except Exception as exc:  # noqa: BLE001
            job["error"] = str(exc)
            job["status"] = "error"
            log(f"Error: {exc}")

    threading.Thread(target=work, daemon=True).start()
    return job_id


@app.post("/api/jobs", dependencies=[Depends(check_auth)])
def create_job(job_in: JobIn) -> dict:
    try:
        return {"id": _start(job_in)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/jobs/{job_id}", dependencies=[Depends(check_auth)])
def get_job(job_id: str) -> dict:
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "No existe ese trabajo")
    return job


@app.get("/healthz")
def health() -> dict:
    return {"ok": True}


PAGE = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Clipeador YouTube → Drive</title>
<style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem;color:#222}
h1{font-size:1.4rem}label{display:block;margin:.9rem 0 .3rem;font-weight:600}
input,textarea{width:100%;box-sizing:border-box;padding:.6rem;font:inherit;border:1px solid #bbb;border-radius:8px}
textarea{min-height:8rem;font-family:ui-monospace,monospace}
button{margin-top:1rem;padding:.7rem 1.4rem;font:inherit;border:0;border-radius:8px;background:#c00;color:#fff;cursor:pointer}
button:disabled{opacity:.5}small{color:#666}
pre{background:#f4f4f4;padding:.8rem;border-radius:8px;white-space:pre-wrap}
a{color:#06c}
</style></head><body>
<h1>✂️ Clipeador YouTube → Google Drive</h1>
<form id="f">
<label for="url">Link del video</label>
<input id="url" name="url" required placeholder="https://www.youtube.com/watch?v=...">
<label for="clips">Clips (uno por línea: <code>inicio-fin nombre</code>)</label>
<textarea id="clips" name="clips" required placeholder="0:15-0:42 Intro
1:02:10-1:03:00 Mejor momento
90-120"></textarea>
<small>Formatos válidos: 75, 1:15, 01:01:15, 1m15s. El nombre es opcional.</small>
<label for="folder">Carpeta en Drive <small>(opcional, por defecto «__ROOT__»)</small></label>
<input id="folder" name="folder" placeholder="__ROOT__">
<button id="go">Clipear y subir</button>
</form>
<div id="out"></div>
<script>
const f=document.getElementById('f'),out=document.getElementById('out'),go=document.getElementById('go');
f.onsubmit=async e=>{e.preventDefault();go.disabled=true;out.innerHTML='<p>Enviando…</p>';
 const r=await fetch('api/jobs',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({url:f.url.value,clips:f.clips.value,drive_folder:f.folder.value||null})});
 const j=await r.json();if(!r.ok){out.innerHTML='<pre>'+(j.detail||'Error')+'</pre>';go.disabled=false;return}
 poll(j.id)};
async function poll(id){const r=await fetch('api/jobs/'+id),j=await r.json();
 let h='<p><b>Estado:</b> '+j.status+'</p><pre>'+j.log.map(esc).join('\\n')+'</pre>';
 if(j.result&&j.result.drive){h+='<p><a target="_blank" href="'+j.result.drive.folder_link+'">📁 Abrir carpeta en Drive</a></p><ul>'+
  j.result.drive.files.map(x=>'<li><a target="_blank" href="'+x.webViewLink+'">'+esc(x.name)+'</a></li>').join('')+'</ul>'}
 out.innerHTML=h;if(j.status==='listo'||j.status==='error'){go.disabled=false}else setTimeout(()=>poll(id),2000)}
function esc(s){return s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
</script></body></html>"""


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(check_auth)])
def index(_: Request) -> str:
    from .drive import DEFAULT_ROOT

    return PAGE.replace("__ROOT__", escape(DEFAULT_ROOT))
