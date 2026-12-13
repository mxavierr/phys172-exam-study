"""Pre-rendered Manim videos: drill/videos/manifest.json maps archetype -> mp4 file."""
from __future__ import annotations

import json
from pathlib import Path

VIDEO_DIR = Path(__file__).resolve().parents[2] / "videos" / "out"
MANIFEST = VIDEO_DIR / "manifest.json"

_cache: dict | None = None
_mtime: float | None = None


def manifest() -> dict:
    global _cache, _mtime
    if not MANIFEST.exists():
        return {}
    mt = MANIFEST.stat().st_mtime
    if _cache is None or mt != _mtime:
        _cache, _mtime = json.loads(MANIFEST.read_text()), mt
    return _cache


def url_for(archetype: str, dark: bool = False) -> str | None:
    """Light video URL, or the dark-palette variant (render.py --dark) when asked and present."""
    entry = manifest().get(archetype)
    if not entry:
        return None
    if dark:
        entry = entry.get("dark")
        if not entry:
            return None
    f = VIDEO_DIR / entry["file"]
    return f"/videos/{entry['file']}" if f.exists() else None
