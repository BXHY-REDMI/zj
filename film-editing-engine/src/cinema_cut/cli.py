from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .media import inspect_media, scan_directory
from .render import render_timeline
from .qa import validate_output
from .scenes import detect_scene_changes
from .director import generate_edit_plan
from .errors import CinemaCutError


def _write_json(data: dict, output: str | None) -> None:
    rendered = json.dumps(data, ensure_ascii=False, indent=2)
    if output:
        Path(output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cinema-cut", description="Rights-aware film editing execution core")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("inspect", help="Inspect one media file"); p.add_argument("source")
    p = sub.add_parser("scan", help="Recursively index a media directory"); p.add_argument("directory"); p.add_argument("--output")
    p = sub.add_parser("render", help="Render an EDL JSON timeline"); p.add_argument("timeline"); p.add_argument("output"); p.add_argument("--rights-register"); p.add_argument("--release", action="store_true"); p.add_argument("--overwrite", action="store_true")
    p = sub.add_parser("qa", help="Probe and fully decode a rendered video"); p.add_argument("video")
    p = sub.add_parser("scenes", help="Detect likely visual cut points"); p.add_argument("video"); p.add_argument("--threshold", type=float, default=0.35)
    p = sub.add_parser("plan", help="Ask a vision model to propose a first-pass edit decision list"); p.add_argument("directory"); p.add_argument("--brief", required=True); p.add_argument("--duration", type=float); p.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect": _write_json(inspect_media(args.source), None)
        elif args.command == "scan": _write_json({"files": scan_directory(args.directory)}, args.output)
        elif args.command == "render": _write_json(render_timeline(args.timeline, args.output, rights_path=args.rights_register, release=args.release, overwrite=args.overwrite), None)
        elif args.command == "qa": _write_json(validate_output(args.video), None)
        elif args.command == "scenes": _write_json(detect_scene_changes(args.video, args.threshold), None)
        elif args.command == "plan":
            plan = generate_edit_plan(args.directory, args.brief, target_duration=args.duration)
            Path(args.output).write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            _write_json(plan, None)
        return 0
    except CinemaCutError as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 2
    except Exception as exc:
        print(f"UNEXPECTED ERROR: {type(exc).__name__}: {exc}", file=sys.stderr); return 3

if __name__ == "__main__":
    raise SystemExit(main())
