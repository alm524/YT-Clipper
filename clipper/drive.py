"""Subida de archivos a Google Drive con OAuth de usuario.

Usa el scope `drive.file`: la app sólo ve los archivos y carpetas que ella misma crea,
nunca el resto de tu Drive.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER_MIME = "application/vnd.google-apps.folder"
DEFAULT_ROOT = os.environ.get("DRIVE_ROOT_FOLDER", "Clips YouTube")

Log = Callable[[str], None]


def _config_dir() -> Path:
    return Path(os.environ.get("CLIPPER_CONFIG_DIR", Path.home() / ".yt-clipper"))


def token_path() -> Path:
    return _config_dir() / "token.json"


def authorize(client_secret_file: str) -> Path:
    """Abre el navegador para autorizar la app y guarda el token."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    path = token_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(creds.to_json())
    os.chmod(path, 0o600)
    return path


def load_credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    raw = os.environ.get("GOOGLE_TOKEN_JSON")
    if raw:
        creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES)
    elif token_path().exists():
        creds = Credentials.from_authorized_user_file(str(token_path()), SCOPES)
    else:
        raise RuntimeError(
            "Falta autorizar Google Drive: corré `python -m clipper auth client_secret.json` "
            "o definí la variable GOOGLE_TOKEN_JSON."
        )
    if not creds.valid:
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            if not raw:
                token_path().write_text(creds.to_json())
        else:
            raise RuntimeError("El token de Drive no es válido; volvé a correr `python -m clipper auth`.")
    return creds


def _service():
    from googleapiclient.discovery import build

    return build("drive", "v3", credentials=load_credentials(), cache_discovery=False)


def _escape(name: str) -> str:
    return name.replace("\\", "\\\\").replace("'", "\\'")


def ensure_folder(service, name: str, parent: str | None = None) -> str:
    q = f"mimeType='{FOLDER_MIME}' and name='{_escape(name)}' and trashed=false"
    if parent:
        q += f" and '{parent}' in parents"
    found = service.files().list(q=q, fields="files(id)", pageSize=1).execute().get("files", [])
    if found:
        return found[0]["id"]
    meta = {"name": name, "mimeType": FOLDER_MIME}
    if parent:
        meta["parents"] = [parent]
    return service.files().create(body=meta, fields="id").execute()["id"]


def upload_files(
    files: list[Path],
    subfolder: str | None = None,
    root: str | None = None,
    log: Log = print,
) -> dict:
    """Sube los archivos a «root/subfolder» y devuelve enlaces."""
    from googleapiclient.http import MediaFileUpload

    service = _service()
    folder_id = ensure_folder(service, root or DEFAULT_ROOT)
    if subfolder:
        folder_id = ensure_folder(service, subfolder, folder_id)
    uploaded = []
    for f in files:
        log(f"Subiendo {f.name} a Drive …")
        media = MediaFileUpload(str(f), mimetype="video/mp4", resumable=True)
        res = service.files().create(
            body={"name": f.name, "parents": [folder_id]},
            media_body=media,
            fields="id,name,webViewLink",
        ).execute()
        uploaded.append(res)
    return {
        "folder_id": folder_id,
        "folder_link": f"https://drive.google.com/drive/folders/{folder_id}",
        "files": uploaded,
    }
