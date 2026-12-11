"""Descarga de tramos de YouTube (yt-dlp) y corte con ffmpeg."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from .clips import Clip, format_time, safe_filename

Log = Callable[[str], None]


def _ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg no está instalado o no está en el PATH")
    return exe


def video_info(url: str) -> dict:
    import yt_dlp

    with yt_dlp.YoutubeDL(_ydl_base_opts()) as ydl:
        return ydl.extract_info(url, download=False)


def _ydl_base_opts() -> dict:
    opts: dict = {"quiet": True, "no_warnings": True, "noplaylist": True}
    cookies = os.environ.get("YTDLP_COOKIES_FILE")
    if not cookies and os.environ.get("YTDLP_COOKIES"):
        # Contenido de cookies.txt en una variable (p.ej. un secreto de GitHub)
        import tempfile

        fd, cookies = tempfile.mkstemp(prefix="yt-cookies-", suffix=".txt")
        with os.fdopen(fd, "w") as fh:
            fh.write(os.environ["YTDLP_COOKIES"])
        os.environ["YTDLP_COOKIES_FILE"] = cookies
    if cookies:
        opts["cookiefile"] = cookies
    proxy = os.environ.get("YTDLP_PROXY")
    if proxy:
        opts["proxy"] = proxy
    return opts


def clip_filename(index: int, clip: Clip, title: str) -> str:
    label = clip.name or f"{title} {format_time(clip.start)}_{format_time(clip.end)}"
    return f"{index:02d} - {safe_filename(label)}.mp4"


def download_clip(url: str, clip: Clip, out_path: Path, log: Log = print) -> Path:
    """Descarga sólo el tramo pedido del video y lo recorta exacto."""
    import yt_dlp

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_tpl = str(out_path.with_suffix("")) + ".part-dl.%(ext)s"
    opts = _ydl_base_opts() | {
        "format": os.environ.get(
            "YTDLP_FORMAT", "bv*[ext=mp4][height<=1080]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b"
        ),
        "merge_output_format": "mp4",
        "outtmpl": tmp_tpl,
        "download_ranges": yt_dlp.utils.download_range_func(None, [(clip.start, clip.end)]),
        "force_keyframes_at_cuts": True,
    }
    log(f"Descargando tramo {clip.start:.1f}s → {clip.end:.1f}s …")
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        downloaded = Path(ydl.prepare_filename(info)).with_suffix(".mp4")
    if not downloaded.exists():
        candidates = sorted(out_path.parent.glob(out_path.stem + ".part-dl.*"))
        if not candidates:
            raise RuntimeError("yt-dlp no generó ningún archivo")
        downloaded = candidates[0]
    downloaded.replace(out_path)
    return out_path


def cut_local(source: Path, clip: Clip, out_path: Path, log: Log = print) -> Path:
    """Corta un clip de un archivo local con ffmpeg (re-encode para cortes exactos)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    log(f"Cortando {clip.start:.1f}s → {clip.end:.1f}s de {source.name} …")
    cmd = [
        _ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{clip.start:.3f}", "-i", str(source), "-t", f"{clip.duration:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    return out_path


def make_clips(
    source: str,
    clips: list[Clip],
    workdir: Path,
    log: Log = print,
) -> tuple[str, list[Path]]:
    """Genera los clips. `source` puede ser una URL o un archivo local.

    Devuelve (título del video, lista de archivos generados).
    """
    local = Path(source)
    if local.exists():
        title = safe_filename(local.stem)
        outputs = [cut_local(local, c, workdir / clip_filename(i, c, title), log)
                   for i, c in enumerate(clips, 1)]
        return title, outputs

    info = video_info(source)
    title = safe_filename(info.get("title") or info.get("id") or "video")
    duration = info.get("duration")
    log(f"Video: {title}" + (f" ({duration}s)" if duration else ""))
    outputs = []
    for i, c in enumerate(clips, 1):
        if duration and c.start >= duration:
            raise ValueError(f"el clip {i} empieza después del final del video")
        outputs.append(download_clip(source, c, workdir / clip_filename(i, c, title), log))
    return title, outputs
