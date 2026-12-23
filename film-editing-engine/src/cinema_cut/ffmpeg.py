from __future__ import annotations
import shutil
import subprocess
from pathlib import Path
from .errors import ToolMissingError, RenderError


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise ToolMissingError(f"Required executable not found on PATH: {name}")
    return path


def run_checked(args: list[str], *, timeout: int = 3600) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"Command timed out after {timeout}s: {args[0]}") from exc
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout)[-5000:]
        raise RenderError(f"Command failed ({proc.returncode}): {' '.join(args[:4])}\n{tail}")
    return proc


def ffprobe_json(path: str | Path) -> dict:
    import json
    exe = require_tool("ffprobe")
    proc = run_checked([exe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    return json.loads(proc.stdout)
