"""Parseo de tiempos y especificaciones de clips."""
from __future__ import annotations

import re
from dataclasses import dataclass

_TIME_RE = re.compile(r"^\s*(?:(\d+):)?(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*$")


def parse_time(value: str) -> float:
    """Convierte '1:02:03.5', '02:03', '123' o '1h2m3s' en segundos."""
    v = value.strip().lower()
    if not v:
        raise ValueError("tiempo vacío")
    hms = re.fullmatch(r"(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+(?:[.,]\d+)?)s)?", v)
    if hms and any(hms.groups()):
        h, m, s = hms.groups()
        return int(h or 0) * 3600 + int(m or 0) * 60 + float((s or "0").replace(",", "."))
    parts = v.split(":")
    if len(parts) > 3 or not _TIME_RE.match(v):
        raise ValueError(f"tiempo inválido: {value!r}")
    try:
        nums = [float(p.replace(",", ".")) for p in parts]
    except ValueError as exc:
        raise ValueError(f"tiempo inválido: {value!r}") from exc
    seconds = 0.0
    for n in nums:
        seconds = seconds * 60 + n
    return seconds


def format_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h, rem = divmod(int(seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}-{m:02d}-{s:02d}"


@dataclass
class Clip:
    start: float
    end: float
    name: str | None = None

    @property
    def duration(self) -> float:
        return self.end - self.start


def parse_clip(spec: str) -> Clip:
    """Parsea una línea tipo '1:10-1:45 Nombre del clip' (también acepta ' a ' o '–')."""
    line = spec.strip()
    m = re.match(
        r"^\s*([0-9hms:.,]+)\s*(?:-|–|—|a|to)\s*([0-9hms:.,]+)\s*(?:[|,;:]?\s*(.*))?$",
        line,
        re.IGNORECASE,
    )
    if not m:
        raise ValueError(f"no entiendo el clip {spec!r}; usá 'inicio-fin [nombre]', p.ej. '1:10-1:45 Gol'")
    start, end = parse_time(m.group(1)), parse_time(m.group(2))
    if end <= start:
        raise ValueError(f"en {spec!r} el fin debe ser mayor que el inicio")
    name = (m.group(3) or "").strip() or None
    return Clip(start, end, name)


def parse_clips(text: str) -> list[Clip]:
    clips = []
    for raw in re.split(r"[\n;]+", text):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        clips.append(parse_clip(line))
    if not clips:
        raise ValueError("no hay clips")
    return clips


def safe_filename(name: str, max_len: int = 80) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return (cleaned or "clip")[:max_len].rstrip(" .")
