from __future__ import annotations
import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from .errors import CinemaCutError


class VisionModelError(CinemaCutError):
    pass


def request_edit_plan(prompt: str, image_paths: list[str | Path]) -> dict:
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("CINEMA_CUT_API_KEY")
    model = os.environ.get("CINEMA_CUT_MODEL")
    base_url = os.environ.get("CINEMA_CUT_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    if not api_key:
        raise VisionModelError("Set OPENAI_API_KEY or CINEMA_CUT_API_KEY to enable vision-directed editing")
    if not model:
        raise VisionModelError("Set CINEMA_CUT_MODEL to a vision-capable model available to your endpoint")
    content = [{"type": "text", "text": prompt}]
    for item in image_paths:
        path = Path(item)
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{encoded}", "detail": "high"}})
    payload = {"model": model, "temperature": 0.2, "response_format": {"type": "json_object"}, "messages": [{"role": "system", "content": "You are a professional film editor. Return only valid JSON matching the requested schema. Never invent source media or timecodes."}, {"role": "user", "content": content}]}
    request = urllib.request.Request(base_url + "/chat/completions", data=json.dumps(payload).encode("utf-8"), headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[-3000:]
        raise VisionModelError(f"Vision endpoint returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise VisionModelError(f"Vision endpoint unavailable: {exc}") from exc
    try:
        envelope = json.loads(raw)
        text = envelope["choices"][0]["message"]["content"]
        if isinstance(text, list):
            text = "".join(part.get("text", "") for part in text if isinstance(part, dict))
        return json.loads(text)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise VisionModelError(f"Vision endpoint returned an invalid JSON plan: {exc}") from exc
