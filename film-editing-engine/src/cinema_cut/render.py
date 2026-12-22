from __future__ import annotations
import tempfile
import re
from fractions import Fraction
from pathlib import Path
from datetime import datetime, timezone
from .ffmpeg import require_tool, run_checked, ffprobe_json
from .timeline import load_timeline
from .rights import load_rights, assert_music_cleared
from .errors import ValidationError, RightsGateError


def render_timeline(timeline_path: str | Path, output_path: str | Path, *, rights_path: str | Path | None = None, release: bool = False, overwrite: bool = False) -> dict:
    timeline = load_timeline(timeline_path)
    music = timeline.get("music")
    if release and music:
        if not rights_path:
            raise RightsGateError("Release render with music requires --rights-register")
        if not timeline.get("target_platform") or not timeline.get("target_territory"):
            raise RightsGateError("Release render with music requires target_platform and target_territory in the timeline")
        rights = load_rights(rights_path)
        assert_music_cleared(music.get("track_id", ""), rights, platform=timeline.get("target_platform"), territory=timeline.get("target_territory"), commercial_use=bool(timeline.get("commercial_use", True)))
    elif release and timeline.get("music_track_id"):
        raise RightsGateError("Use a music object with track_id and provide a rights register")

    ffmpeg = require_tool("ffmpeg")
    output = Path(output_path).expanduser().resolve()
    source_paths = set()
    for clip in timeline["clips"]:
        candidate = Path(clip["source"]).expanduser()
        if not candidate.is_absolute():
            candidate = Path(timeline_path).expanduser().resolve().parent / candidate
        source_paths.add(candidate.resolve())
    if output in source_paths:
        raise ValidationError("Output path must not overwrite any source media file")
    if output.exists() and not overwrite:
        raise ValidationError(f"Output already exists; pass --overwrite to replace it: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="cinema-cut-"))
    normalized: list[Path] = []
    width = int(timeline.get("width", 1920)); height = int(timeline.get("height", 1080))
    fps = str(timeline.get("fps", "25"))
    if width <= 0 or height <= 0 or width % 2 or height % 2:
        raise ValidationError("Output width/height must be positive even numbers")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:/[0-9]+(?:\.[0-9]+)?)?", fps):
        raise ValidationError("FPS must be a positive number or rational value, e.g. 24, 23.976, or 30000/1001")
    try:
        if Fraction(fps) <= 0:
            raise ValidationError("FPS must be greater than zero")
    except (ValueError, ZeroDivisionError) as exc:
        raise ValidationError("FPS value is invalid") from exc
    try:
        for idx, clip in enumerate(timeline["clips"]):
            source_path = Path(clip["source"]).expanduser()
            if not source_path.is_absolute():
                source_path = Path(timeline_path).expanduser().resolve().parent / source_path
            source = source_path.resolve()
            if not source.is_file():
                raise ValidationError(f"Clip source missing: {source}")
            start, end = float(clip["in"]), float(clip["out"])
            probe = ffprobe_json(source)
            duration = float(probe.get("format", {}).get("duration") or 0)
            if end > duration + 0.05:
                raise ValidationError(f"Clip {idx} out point {end}s exceeds source duration {duration}s")
            segment = work / f"segment-{idx:04d}.mp4"
            vf = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p"
            source_has_audio = any(s.get("codec_type") == "audio" for s in probe.get("streams", []))
            base = [ffmpeg, "-y", "-ss", str(start), "-i", str(source)]
            if source_has_audio:
                base += ["-map", "0:v:0", "-map", "0:a:0?"]
            else:
                base += ["-f", "lavfi", "-t", str(end-start), "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-map", "0:v:0", "-map", "1:a:0"]
            base += ["-t", str(end-start), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-avoid_negative_ts", "make_zero", "-movflags", "+faststart", str(segment)]
            run_checked(base)
            normalized.append(segment)
        concat_file = work / "concat.txt"
        def concat_quote(path: Path) -> str:
            return path.as_posix().replace("'", "'\\''")
        concat_file.write_text("".join(f"file '{concat_quote(p)}'\n" for p in normalized), encoding="utf-8")
        silent_or_source = work / "picture-and-source-audio.mp4"
        run_checked([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", "-movflags", "+faststart", str(silent_or_source)])
        if music:
            music_path = Path(music["source"]).expanduser()
            if not music_path.is_absolute():
                music_path = Path(timeline_path).expanduser().resolve().parent / music_path
            music_path = music_path.resolve()
            if not music_path.is_file():
                raise ValidationError(f"Music file missing: {music_path}")
            if release:
                rights = load_rights(rights_path)
                assert_music_cleared(music["track_id"], rights, platform=timeline.get("target_platform"), territory=timeline.get("target_territory"), commercial_use=bool(timeline.get("commercial_use", True)))
            volume = float(music.get("volume", 0.18))
            if not 0 <= volume <= 2:
                raise ValidationError("Music volume must be between 0 and 2")
            streams = ffprobe_json(silent_or_source).get("streams", [])
            has_audio = any(s.get("codec_type") == "audio" for s in streams)
            if has_audio:
                filt = f"[0:a]volume=1.0[a0];[1:a]volume={volume}[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[a]"
                args = [ffmpeg, "-y", "-i", str(silent_or_source), "-stream_loop", "-1", "-i", str(music_path), "-filter_complex", filt, "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)]
            else:
                args = [ffmpeg, "-y", "-i", str(silent_or_source), "-stream_loop", "-1", "-i", str(music_path), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", f"volume={volume}", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)]
            run_checked(args)
        else:
            output.write_bytes(silent_or_source.read_bytes())
        return {
            "output": str(output), "bytes": output.stat().st_size,
            "rendered_at": datetime.now(timezone.utc).isoformat(),
            "clip_count": len(normalized), "release_render": bool(release),
            "music_track_id": music.get("track_id") if music else None,
            "probe": ffprobe_json(output),
        }
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)
