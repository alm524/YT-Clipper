"""CLI: python -m clipper URL "1:10-1:45 Nombre" "2:00-2:30" ..."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .clips import parse_clip, parse_clips


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "auth":
        p = argparse.ArgumentParser(prog="clipper auth", description="Autorizar Google Drive")
        p.add_argument("client_secret", help="JSON del cliente OAuth (tipo 'App de escritorio')")
        a = p.parse_args(argv[1:])
        from .drive import authorize

        path = authorize(a.client_secret)
        print(f"Token guardado en {path}")
        print("Para un servidor, copiá su contenido a la variable GOOGLE_TOKEN_JSON.")
        return 0
    if argv and argv[0] == "auth-device":
        p = argparse.ArgumentParser(prog="clipper auth-device",
                                    description="Autorizar Drive con un código (google.com/device), sin navegador")
        p.add_argument("client_id")
        p.add_argument("client_secret")
        a = p.parse_args(argv[1:])
        from .drive import device_flow

        tok = device_flow(a.client_id, a.client_secret,
                          lambda url, code: print(f"Abrí {url} e ingresá el código {code}", file=sys.stderr))
        print(tok["refresh_token"])
        return 0
    if argv and argv[0] == "serve":
        p = argparse.ArgumentParser(prog="clipper serve", description="Levantar la interfaz web")
        p.add_argument("--host", default="127.0.0.1")
        p.add_argument("--port", type=int, default=8000)
        a = p.parse_args(argv[1:])
        import uvicorn

        uvicorn.run("clipper.web:app", host=a.host, port=a.port)
        return 0

    p = argparse.ArgumentParser(
        prog="clipper",
        description="Corta clips de un video de YouTube (o archivo local) y los sube a Google Drive.",
        epilog='Ej: python -m clipper "https://youtu.be/XXXX" "0:10-0:25 Intro" "1:02:00-1:02:45 Final"',
    )
    p.add_argument("source", help="URL de YouTube o ruta a un video local")
    p.add_argument("clips", nargs="*", help="Clips 'inicio-fin [nombre]'")
    p.add_argument("-f", "--file", help="Archivo de texto con un clip por línea")
    p.add_argument("-o", "--out", help="Además, guardar los clips en esta carpeta local")
    p.add_argument("--no-drive", action="store_true", help="No subir a Drive (sólo local)")
    p.add_argument("--drive-folder", help="Carpeta raíz en Drive (por defecto 'Clips YouTube')")
    p.add_argument("--json", action="store_true", help="Imprimir el resultado como JSON")
    a = p.parse_args(argv)

    clips = [parse_clip(c) for c in a.clips]
    if a.file:
        clips += parse_clips(Path(a.file).read_text(encoding="utf-8"))
    if not clips:
        p.error("indicá al menos un clip")
    if a.no_drive and not a.out:
        a.out = "clips"

    from .jobs import run_job

    result = run_job(
        a.source, clips, upload=not a.no_drive,
        out_dir=Path(a.out) if a.out else None, drive_root=a.drive_folder,
        log=lambda m: print(m, file=sys.stderr),
    )
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if "drive" in result:
            print(f"Carpeta en Drive: {result['drive']['folder_link']}")
            for f in result["drive"]["files"]:
                print(f"  {f['name']}: {f.get('webViewLink', '')}")
        if "local_dir" in result:
            print(f"Carpeta local: {result['local_dir']}")
    return 0


def run() -> int:
    try:
        return main()
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run())
