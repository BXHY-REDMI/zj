from __future__ import annotations
from pathlib import Path
from .ffmpeg import ffprobe_json, require_tool, run_checked
from .errors import ValidationError


def validate_output(path: str | Path) -> dict:
    p = Path(path).expanduser().resolve()
    if not p.is_file() or p.stat().st_size == 0:
        raise ValidationError(f"Output missing or empty: {p}")
    probe = ffprobe_json(p)
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValidationError("Output has no video stream")
    duration = float(probe.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise ValidationError("Output duration is zero or unavailable")
    ffmpeg = require_tool("ffmpeg")
    run_checked([ffmpeg, "-v", "error", "-i", str(p), "-f", "null", "-"])
    return {"status": "PASS", "path": str(p), "bytes": p.stat().st_size, "duration": duration, "width": video.get("width"), "height": video.get("height"), "video_codec": video.get("codec_name"), "audio_stream_count": sum(1 for s in streams if s.get("codec_type") == "audio"), "full_decode": "PASS"}
