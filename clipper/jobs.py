"""Orquestación: cortar clips y subirlos a Drive."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Callable

from .clips import Clip
from .cutter import make_clips


def run_job(
    source: str,
    clips: list[Clip],
    upload: bool = True,
    out_dir: Path | None = None,
    drive_root: str | None = None,
    log: Callable[[str], None] = print,
) -> dict:
    work = Path(tempfile.mkdtemp(prefix="clipper-"))
    try:
        title, files = make_clips(source, clips, work, log)
        result: dict = {"title": title, "clips": [f.name for f in files]}
        if out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)
            for f in files:
                shutil.copy2(f, out_dir / f.name)
            result["local_dir"] = str(out_dir.resolve())
            log(f"Clips guardados en {out_dir}")
        if upload:
            from .drive import upload_files

            result["drive"] = upload_files(files, subfolder=title, root=drive_root, log=log)
            log(f"Listo: {result['drive']['folder_link']}")
        return result
    finally:
        shutil.rmtree(work, ignore_errors=True)
