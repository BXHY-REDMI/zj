from __future__ import annotations
import json
import math
from pathlib import Path
from .errors import ValidationError


def load_timeline(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"Timeline not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid timeline JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("clips"), list) or not data["clips"]:
        raise ValidationError("Timeline must contain a non-empty clips array")
    for i, clip in enumerate(data["clips"]):
        if not isinstance(clip, dict):
            raise ValidationError(f"Clip {i} must be an object")
        for key in ("source", "in", "out"):
            if key not in clip:
                raise ValidationError(f"Clip {i} missing '{key}'")
        if not isinstance(clip["source"], str) or not clip["source"].strip():
            raise ValidationError(f"Clip {i} source must be a non-empty path")
        try:
            start, end = float(clip["in"]), float(clip["out"])
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Clip {i} in/out must be numeric") from exc
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            raise ValidationError(f"Clip {i} has invalid in/out points")
    return data
