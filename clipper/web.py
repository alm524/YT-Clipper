"""Interfaz web + API JSON."""
from __future__ import annotations

import os
import secrets
import threading
import time
import uuid
from html import escape

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from pathlib import Path

from .clips import Clip, parse_clips, parse_time
from .jobs import run_job

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Clipeador de YouTube a Drive")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
_security = HTTPBasic(auto_error=False)
_JOBS: dict[str, dict] = {}
_LOCK = threading.Lock()


def check_auth(creds: HTTPBasicCredentials | None = Depends(_security)) -> None:
    password = os.environ.get("APP_PASSWORD")
    if not password:
        return
    if not creds or not secrets.compare_digest(creds.password.encode(), password.encode()):
        raise HTTPException(401, "Contraseña incorrecta", headers={"WWW-Authenticate": "Basic"})


class ClipIn(BaseModel):
    start: str
    end: str
    name: str | None = None


class JobIn(BaseModel):
    url: str
    # Texto "inicio-fin nombre" (uno por línea) o lista de {start, end, name}
    clips: str | list[ClipIn]
    drive_folder: str | None = None


def _to_clips(raw: str | list[ClipIn]) -> list[Clip]:
    if isinstance(raw, str):
        return parse_clips(raw)
    if not raw:
        raise ValueError("no hay clips")
    clips = []
    for i, c in enumerate(raw, 1):
        try:
            start, end = parse_time(c.start), parse_time(c.end)
        except ValueError as exc:
            raise ValueError(f"clip {i}: {exc}") from exc
        if end <= start:
            raise ValueError(f"clip {i}: el fin debe ser mayor que el inicio")
        clips.append(Clip(start, end, (c.name or "").strip() or None))
    return clips


def _start(job_in: JobIn) -> str:
    if not job_in.url.strip():
        raise ValueError("falta el link del video")
    clips = _to_clips(job_in.clips)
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





@app.get("/", response_class=HTMLResponse, dependencies=[Depends(check_auth)])
def index(_: Request) -> str:
    from .drive import DEFAULT_ROOT

    return (STATIC / "index.html").read_text(encoding="utf-8").replace("__ROOT__", escape(DEFAULT_ROOT))


@app.get("/sw.js", include_in_schema=False)
def service_worker() -> FileResponse:
    # Servido desde la raíz para que el service worker controle toda la app.
    return FileResponse(STATIC / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache"})
