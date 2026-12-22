from __future__ import annotations
import json
import tempfile
from pathlib import Path
from .media import scan_directory
from .storyboard import create_contact_sheet
from .vision import request_edit_plan
from .errors import ValidationError


def validate_director_plan(plan: dict, media: list[dict], *, target_duration: float | None = None) -> dict:
    if not isinstance(plan, dict) or not isinstance(plan.get("clips"), list) or not plan["clips"]:
        raise ValidationError("Director model must return a non-empty clips array")
    known = {item["path"]: item for item in media}
    validated = []
    total = 0.0
    for index, clip in enumerate(plan["clips"]):
        source = str(Path(clip.get("source", "")).expanduser().resolve())
        if source not in known:
            raise ValidationError(f"Director selected unknown source at clip {index}: {source}")
        try:
            start, end = float(clip["in"]), float(clip["out"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValidationError(f"Director returned invalid in/out values for clip {index}") from exc
        if start < 0 or end <= start or end > known[source]["duration"] + 0.05:
            raise ValidationError(f"Director returned out-of-range timecodes for clip {index}: {start}-{end}")
        total += end - start
        validated.append({"source": source, "in": start, "out": end, "reason": str(clip.get("reason", ""))})
    if target_duration and total > target_duration * 1.15:
        raise ValidationError(f"Director plan duration {total:.1f}s exceeds target tolerance ({target_duration:.1f}s)")
    return {"title": str(plan.get("title", "Untitled Cut")), "creative_intent": str(plan.get("creative_intent", "")), "clips": [{k: v for k, v in c.items() if k != "reason"} for c in validated], "edit_notes": list(plan.get("edit_notes", [])), "planned_duration": round(total, 3), "director_rationale": [c["reason"] for c in validated]}


def generate_edit_plan(directory: str | Path, brief: str, *, target_duration: float | None = None) -> dict:
    media = scan_directory(directory)
    if not media:
        raise ValidationError("No supported video files found in the media directory")
    if len(media) > 8:
        raise ValidationError(f"This first-pass vision planner accepts at most 8 source files per request; found {len(media)}. Split the media into smaller bins rather than silently omitting footage.")
    with tempfile.TemporaryDirectory(prefix="cinema-cut-storyboards-") as temp:
        sheets = []
        for index, item in enumerate(media):
            sheet = create_contact_sheet(item["path"], Path(temp) / f"storyboard-{index:02d}.jpg")
            sheets.append(sheet)
        manifest = [{"source": m["path"], "duration_seconds": m["duration"], "width": m["video"]["width"], "height": m["video"]["height"], "fps": m["video"]["fps"], "has_audio": m["has_audio"]} for m in media]
        prompt = (
            "Create a coherent first-pass film edit from the supplied storyboard contact sheets and exact media manifest. "
            "Each image corresponds to the manifest item at the same index. Each contact sheet samples 16 frames evenly across the entire source; use them to infer broad visual content only. "
            "Never claim unseen action details. Select only from the exact source paths listed. Timecodes must be within each source duration. "
            "Prefer clear story progression, visual continuity, motivated cuts, and purposeful rhythm. Do not invent shots. "
            f"Creative brief: {brief}\nTarget duration seconds: {target_duration or 'use best editorial judgment'}\n"
            f"Media manifest: {json.dumps(manifest, ensure_ascii=False)}\n"
            "Return JSON with keys title, creative_intent, clips, edit_notes. Each clips item must contain source (exact absolute path), in (seconds), out (seconds), reason."
        )
        raw = request_edit_plan(prompt, sheets)
    return validate_director_plan(raw, media, target_duration=target_duration)
