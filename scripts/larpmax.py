#!/usr/bin/env python3
"""Thin stdlib-only CLI wrapper for larpmax: map, verify, cook, ingest, render."""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import verify_citations as vc  # noqa: E402


def cmd_map(args: argparse.Namespace) -> int:
    cmd = [sys.executable, str(SCRIPTS_DIR / "repo_mapper.py"), args.repo]
    if args.out:
        cmd += ["--out", args.out]
    return subprocess.run(cmd, check=False).returncode


def cmd_plan(args: argparse.Namespace) -> int:
    """Print the auto-planned Level 1 to Level N curriculum (10-15 min per module)."""
    truth = json.loads(Path(args.truth).read_text(encoding="utf-8"))
    curriculum = truth.get("curriculum", [])
    if not curriculum:
        print("No curriculum found in truth file. Re-run `larpmax map`.", file=sys.stderr)
        return 1
    total_min = sum(c["study_minutes"] for c in curriculum)
    print(f"Auto-Curriculum for {truth.get('repo_name', 'repo')} ({len(curriculum)} levels, ~{total_min} min total):")
    for c in curriculum:
        prereq = ", ".join(c["prerequisites"]) if c["prerequisites"] else "None"
        print(
            f"  [Level {c['level']}] {c['module_id']} | {c['layer']} | "
            f"{c['study_minutes']}m ({c['video_minutes']}m video + {c['practice_minutes']}m lab) | "
            f"{c['file_count']} files | prereq: {prereq}"
        )
    print(f"Start at Level 1: {curriculum[0]['module_id']}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    mod_dir = Path(args.module_dir)
    truth = Path(args.truth) if args.truth else mod_dir / "module_truth.json"
    scene = mod_dir / "scene.html"
    svg = mod_dir / "architecture.svg"

    rc = 0
    if scene.exists():
        print(f"[deslop] scanning {scene}...")
        rc |= subprocess.run(["node", str(SCRIPTS_DIR / "deslop_scan.mjs"), str(scene)], check=False).returncode

    targets = [str(p) for p in (scene, svg) if p.exists()]
    if truth.exists() and targets:
        print(f"[citations] verifying {len(targets)} file(s) against {truth}...")
        cmd = [sys.executable, str(SCRIPTS_DIR / "verify_citations.py"), "--truth", str(truth), "--files", *targets]
        if args.eval_feynman:
            cmd.append("--eval-feynman")
        rc |= subprocess.run(cmd, check=False).returncode
    else:
        print(f"Missing truth ({truth}) or artifacts in {mod_dir}", file=sys.stderr)
        return 1
    return 1 if rc else 0


def cmd_cook(args: argparse.Namespace) -> int:
    truth = json.loads(Path(args.truth).read_text(encoding="utf-8"))
    required = [t.strip() for t in args.require.split(",") if t.strip()] if args.require else []
    res = vc.deterministic_cook_precheck(args.answer, required)
    tier = "Raw" if res["caught"] else "Ready for LLM rubric"

    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "repo": truth.get("repo_name", "unknown"),
        "module_id": args.module,
        "precheck_caught": res["caught"],
        "flags": res["flags"],
        "tier_hint": tier,
    }
    telem_path = Path(args.telemetry)
    telem_path.parent.mkdir(parents=True, exist_ok=True)
    with telem_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")

    print(json.dumps(entry, indent=2))
    return 1 if res["caught"] else 0


def cmd_ingest(args: argparse.Namespace) -> int:
    """Ingest exported JSON from templates/study-lab.html into .larpmax/telemetry.jsonl for RSI."""
    data = json.loads(Path(args.result_json).read_text(encoding="utf-8"))
    if data.get("schema") != "larpmax.rsi.v1":
        print("Invalid study_result.json: expected schema 'larpmax.rsi.v1'", file=sys.stderr)
        return 1
    telem_path = Path(args.telemetry)
    telem_path.parent.mkdir(parents=True, exist_ok=True)
    with telem_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(data) + "\n")
    print(
        json.dumps(
            {
                "ingested_to": str(telem_path),
                "module_id": data.get("module_id"),
                "quiz_score_pct": data.get("quiz_score_pct"),
                "tier_hint": data.get("tier_hint"),
                "missed_anchors": data.get("missed_anchors", []),
            },
            indent=2,
        )
    )
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    cmd = ["node", str(SCRIPTS_DIR / "render.mjs"), args.scene, "--out", args.out, "--fps", str(args.fps)]
    if args.audio:
        cmd += ["--audio", args.audio]
    return subprocess.run(cmd, check=False).returncode


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        truth = tdir / "module_truth.json"
        telem = tdir / "telemetry.jsonl"
        assert cmd_map(argparse.Namespace(repo=str(SCRIPTS_DIR.parent), out=str(truth))) == 0
        assert truth.exists()
        assert cmd_plan(argparse.Namespace(truth=str(truth))) == 0
        rc_bad = cmd_cook(argparse.Namespace(truth=str(truth), module="mod-01", answer="It parses files.", require="ast,line", telemetry=str(telem)))
        assert rc_bad == 1
        rc_good = cmd_cook(
            argparse.Namespace(
                truth=str(truth),
                module="mod-01",
                answer="It parses Python into an AST and records exact line anchors so downstream prompts cannot invent fake symbols.",
                require="ast,line",
                telemetry=str(telem),
            )
        )
        assert rc_good == 0
        sample_res = tdir / "study_result.json"
        sample_res.write_text(
            json.dumps({"schema": "larpmax.rsi.v1", "module_id": "mod-01", "quiz_score_pct": 75, "tier_hint": "Simmering", "missed_anchors": ["scripts/repo_mapper.py:map_repo:160-236"]}),
            encoding="utf-8",
        )
        assert cmd_ingest(argparse.Namespace(result_json=str(sample_res), telemetry=str(telem))) == 0
        lines = telem.read_text(encoding="utf-8").strip().splitlines()
        assert len(lines) == 3
    print("larpmax.py self-test passed.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="larpmax", description="Thin CLI wrapper for larpmax.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit")
    sub = parser.add_subparsers(dest="cmd")

    p_map = sub.add_parser("map", help="Map repository to module_truth.json")
    p_map.add_argument("repo")
    p_map.add_argument("--out", default=".larpmax/module_truth.json")

    p_plan = sub.add_parser("plan", help="Print auto-planned Level 1 to N curriculum (10-15 min/module)")
    p_plan.add_argument("truth", nargs="?", default=".larpmax/module_truth.json")

    p_ver = sub.add_parser("verify", help="Run deslop_scan + verify_citations on a module dir")
    p_ver.add_argument("module_dir")
    p_ver.add_argument("--truth", help="Path to module_truth.json (default: <module_dir>/module_truth.json)")
    p_ver.add_argument("--eval-feynman", action="store_true")

    p_cook = sub.add_parser("cook", help="Run Feynman pre-check and log to telemetry.jsonl")
    p_cook.add_argument("--truth", required=True)
    p_cook.add_argument("--module", default="mod-01")
    p_cook.add_argument("--answer", required=True)
    p_cook.add_argument("--require", default="", help="Comma-separated required causal terms")
    p_cook.add_argument("--telemetry", default=".larpmax/telemetry.jsonl")

    p_ing = sub.add_parser("ingest", help="Ingest study-lab.html exported JSON into telemetry.jsonl")
    p_ing.add_argument("result_json", help="Path to exported study_result.json")
    p_ing.add_argument("--telemetry", default=".larpmax/telemetry.jsonl")

    p_ren = sub.add_parser("render", help="Render scene.html to MP4 via Motion Craft render.mjs")
    p_ren.add_argument("scene")
    p_ren.add_argument("--out", required=True)
    p_ren.add_argument("--fps", type=int, default=30)
    p_ren.add_argument("--audio")

    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if args.cmd == "map":
        sys.exit(cmd_map(args))
    if args.cmd == "plan":
        sys.exit(cmd_plan(args))
    if args.cmd == "verify":
        sys.exit(cmd_verify(args))
    if args.cmd == "cook":
        sys.exit(cmd_cook(args))
    if args.cmd == "ingest":
        sys.exit(cmd_ingest(args))
    if args.cmd == "render":
        sys.exit(cmd_render(args))
    parser.print_help()
    sys.exit(1)


if __name__ == "__main__":
    main()
