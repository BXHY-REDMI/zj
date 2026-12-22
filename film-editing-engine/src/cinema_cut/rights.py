from __future__ import annotations
import json
from datetime import date
from pathlib import Path
from .errors import RightsGateError, ValidationError

VALID = {"CLEARED", "HOLD", "REJECTED", "EXPIRED"}


def load_rights(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise ValidationError(f"Rights register not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid rights JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("tracks", []), list):
        raise ValidationError("Rights file must be an object containing a tracks array")
    return data


def assert_music_cleared(track_id: str, rights_data: dict, *, platform: str | None = None, territory: str | None = None, commercial_use: bool = True) -> dict:
    matches = [t for t in rights_data.get("tracks", []) if t.get("track_id") == track_id]
    if len(matches) != 1:
        raise RightsGateError(f"Music track '{track_id}' must have exactly one rights record; found {len(matches)}")
    track = matches[0]
    status = track.get("license_status", "HOLD")
    if status not in VALID:
        raise RightsGateError(f"Invalid rights status for '{track_id}': {status}")
    if status != "CLEARED":
        raise RightsGateError(f"Music track '{track_id}' is {status}; release render blocked")
    required = ["evidence", "platforms", "territories", "sync_rights", "valid_until"]
    if commercial_use:
        required.append("commercial_use")
    missing = [k for k in required if k not in track or track[k] in (None, "", [])]
    if missing:
        raise RightsGateError(f"Music track '{track_id}' marked CLEARED but missing scope/evidence fields: {', '.join(missing)}")
    if not isinstance(track["evidence"], list) or not track["evidence"]:
        raise RightsGateError(f"Music track '{track_id}' has no evidence references")
    if track["sync_rights"] is not True:
        raise RightsGateError(f"Music track '{track_id}' lacks confirmed synchronization rights")
    if commercial_use and track.get("commercial_use") is not True:
        raise RightsGateError(f"Music track '{track_id}' lacks confirmed commercial-use permission")
    try:
        if date.fromisoformat(track["valid_until"]) < date.today():
            raise RightsGateError(f"Music track '{track_id}' license has expired")
        if track.get("valid_from") and date.fromisoformat(track["valid_from"]) > date.today():
            raise RightsGateError(f"Music track '{track_id}' license is not yet valid")
    except ValueError as exc:
        raise RightsGateError(f"Music track '{track_id}' has an invalid license date") from exc
    if platform and platform not in track["platforms"] and "*" not in track["platforms"]:
        raise RightsGateError(f"Music track '{track_id}' is not cleared for platform '{platform}'")
    if territory and territory not in track["territories"] and "*" not in track["territories"]:
        raise RightsGateError(f"Music track '{track_id}' is not cleared for territory '{territory}'")
    return track
