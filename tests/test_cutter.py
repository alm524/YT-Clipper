import shutil
import subprocess

import pytest

from clipper.clips import Clip
from clipper.cutter import make_clips

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg no disponible")


def _duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout)


def test_cut_local(tmp_path):
    src = tmp_path / "fuente.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=duration=20:size=320x240:rate=25",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=20", "-shortest", str(src)],
        check=True,
    )
    title, files = make_clips(str(src), [Clip(2, 5, "Primero"), Clip(10, 17)], tmp_path / "out", log=lambda m: None)
    assert title == "fuente"
    assert [f.name for f in files] == ["01 - Primero.mp4", "02 - fuente 00-00-10_00-00-17.mp4"]
    assert abs(_duration(files[0]) - 3) < 0.3
    assert abs(_duration(files[1]) - 7) < 0.3
