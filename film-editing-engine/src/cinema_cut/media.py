from __future__ import annotations
from pathlib import Path
from .ffmpeg import ffprobe_json
from .errors import ValidationError

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".m4v", ".avi", ".webm"}


def inspect_media(path: str | Path) -> dict:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise ValidationError(f"Media file does not exist: {p}")
    data = ffprobe_json(p)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValidationError(f"No video stream found: {p}")
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    fmt = data.get("format", {})
    return {
        "path": str(p), "filename": p.name,
        "duration": float(fmt.get("duration") or video.get("duration") or 0),
        "size_bytes": p.stat().st_size,
        "format": fmt.get("format_name"),
        "video": {"codec": video.get("codec_name"), "width": video.get("width"), "height": video.get("height"), "fps": video.get("avg_frame_rate"), "pixel_format": video.get("pix_fmt")},
        "audio_streams": [{"codec": s.get("codec_name"), "channels": s.get("channels"), "sample_rate": s.get("sample_rate")} for s in audio],
        "has_audio": bool(audio),
    }


def scan_directory(directory: str | Path) -> list[dict]:
    root = Path(directory).expanduser().resolve()
    if not root.is_dir():
        raise ValidationError(f"Not a directory: {root}")
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
    return [inspect_media(p) for p in files]
