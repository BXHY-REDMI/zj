from __future__ import annotations
import re
from pathlib import Path
from .ffmpeg import require_tool, run_checked
from .errors import ValidationError

PTS_RE = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")


def detect_scene_changes(path: str | Path, threshold: float = 0.35) -> dict:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise ValidationError(f"Media file does not exist: {p}")
    if not 0.05 <= threshold <= 0.95:
        raise ValidationError("Scene threshold must be between 0.05 and 0.95")
    ffmpeg = require_tool("ffmpeg")
    proc = run_checked([ffmpeg, "-hide_banner", "-i", str(p), "-vf", f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"], timeout=3600)
    times = sorted({round(float(m.group(1)), 3) for m in PTS_RE.finditer(proc.stderr)})
    return {"source": str(p), "threshold": threshold, "scene_change_count": len(times), "cut_times_seconds": times, "method": "FFmpeg scene-change score", "semantic_understanding": False}
