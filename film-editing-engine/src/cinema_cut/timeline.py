from __future__ import annotations
import json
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
        for key in ("source", "in", "out"):
            if key not in clip:
                raise ValidationError(f"Clip {i} missing '{key}'")
        if float(clip["in"]) < 0 or float(clip["out"]) <= float(clip["in"]):
            raise ValidationError(f"Clip {i} has invalid in/out points")
    return data
