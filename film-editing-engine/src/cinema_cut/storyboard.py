from __future__ import annotations
from pathlib import Path
from .ffmpeg import require_tool, run_checked, ffprobe_json
from .errors import ValidationError


def create_contact_sheet(video: str | Path, output: str | Path, *, sample_count: int = 16, columns: int = 4, cell_width: int = 320) -> Path:
    source = Path(video).expanduser().resolve()
    target = Path(output).expanduser().resolve()
    if not source.is_file():
        raise ValidationError(f"Video not found: {source}")
    if sample_count < 1 or columns < 1 or cell_width < 80:
        raise ValidationError("Invalid contact-sheet sampling parameters")
    duration = float(ffprobe_json(source).get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise ValidationError("Video duration is unavailable for storyboard sampling")
    target.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = require_tool("ffmpeg")
    rows = (sample_count + columns - 1) // columns
    vf = f"fps={sample_count}/{duration:.6f},scale={cell_width}:-1,tile={columns}x{rows}:padding=8:margin=8:color=white"
    run_checked([ffmpeg, "-y", "-i", str(source), "-vf", vf, "-frames:v", "1", str(target)], timeout=3600)
    if not target.is_file() or target.stat().st_size == 0:
        raise ValidationError(f"Contact sheet was not created: {target}")
    return target
