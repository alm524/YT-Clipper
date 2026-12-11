"""Punto de entrada para GitHub Actions.

Lee el pedido del evento (no de variables de entorno, para que no aparezca en los logs),
corre el trabajo y deja el resultado como anotación y resumen del run, que la app del
celular lee por la API de GitHub.
"""
from __future__ import annotations

import json
import os
import sys

from .clips import parse_clips
from .jobs import run_job


def _annotate(level: str, title: str, msg: str) -> None:
    msg = msg.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
    print(f"::{level} title={title}::{msg}")


def main(event_path: str) -> int:
    inputs = json.load(open(event_path, encoding="utf-8")).get("inputs", {})
    url = (inputs.get("url") or "").strip()
    folder = (inputs.get("drive_folder") or "").strip() or None
    steps: list[str] = []
    real_stderr = sys.stderr
    sys.stderr = open(os.devnull, "w")  # yt-dlp imprime el título y el link en sus errores
    try:
        clips = parse_clips(inputs.get("clips") or "")
        result = run_job(url, clips, drive_root=folder, log=steps.append)
    except Exception as exc:  # noqa: BLE001
        detail = str(exc)
        if "not a bot" in detail or "Sign in to confirm" in detail:
            detail = ("YouTube bloqueó la descarga desde el servidor (detección de bots). "
                      "Probá cargando el secreto YTDLP_COOKIES o YTDLP_PROXY. Detalle: " + detail)
        sys.stderr = real_stderr
        _annotate("error", "Clipeador", detail[:1500])
        return 1
    sys.stderr = real_stderr
    drive = result["drive"]
    # Sólo el link de la carpeta (que nadie más puede abrir): los nombres no quedan públicos.
    payload = {"folder_link": drive["folder_link"], "count": len(drive["files"])}
    _annotate("notice", "Resultado", json.dumps(payload, ensure_ascii=False))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### ✂️ {payload['count']} clip(s) subidos\n\n[📁 Abrir carpeta en Drive]({payload['folder_link']})\n")
    print(f"{payload['count']} clip(s) subidos a Drive.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
