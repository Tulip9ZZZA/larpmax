#!/usr/bin/env python3
"""Deterministic repository mapper producing module_truth.json with exact file:symbol:line anchors.

Zero external dependencies (Python 3.11+ stdlib). Uses Python's ast module for .py files
(including class methods as ClassName.method) and regex extractors for JS/TS/Go/Rust.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".venv",
    "venv",
    ".next",
    ".cache",
    "vendor",
    "target",
    "coverage",
    ".scratch",
}

LANG_MAP = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".go": "go",
    ".rs": "rust",
}

JS_SYMBOL_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
    r"(?:(function)\s+([A-Za-z_$][\w$]*)|(class)\s+([A-Za-z_$][\w$]*)|"
    r"(const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>)"
)
JS_IMPORT_RE = re.compile(r"""(?:import\s+.*?from\s+|require\()\s*['"]([^'"]+)['"]""")
GO_SYMBOL_RE = re.compile(r"^\s*(?:func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)|type\s+([A-Za-z_]\w*)\s+(?:struct|interface))")
RS_SYMBOL_RE = re.compile(
    r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:const\s+)?(?:async\s+)?(?:unsafe\s+)?(?:fn|struct|enum|trait|impl)\s+([A-Za-z_]\w*)"
)


def extract_python(rel_path: str, source: str) -> tuple[list[dict], list[str]]:
    symbols: list[dict] = []
    imports: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return symbols, imports

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
            symbols.append(
                {
                    "name": node.name,
                    "kind": kind,
                    "start_line": node.lineno,
                    "end_line": end_line,
                    "anchor": f"{rel_path}:{node.name}:{node.lineno}-{end_line}",
                }
            )
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        c_end = getattr(child, "end_lineno", child.lineno) or child.lineno
                        qname = f"{node.name}.{child.name}"
                        symbols.append(
                            {
                                "name": qname,
                                "kind": "method",
                                "start_line": child.lineno,
                                "end_line": c_end,
                                "anchor": f"{rel_path}:{qname}:{child.lineno}-{c_end}",
                            }
                        )
    return symbols, sorted(set(imports))


def extract_regex_lang(rel_path: str, source: str, lang: str) -> tuple[list[dict], list[str]]:
    # shortcut: regex extraction for non-Python files (JS/TS/Go/Rust), upgrade to tree-sitter if nested scopes need exact end lines
    symbols: list[dict] = []
    imports: list[str] = []
    lines = source.splitlines()

    for idx, line in enumerate(lines, start=1):
        if lang in ("javascript", "typescript"):
            m = JS_SYMBOL_RE.match(line)
            if m:
                kind = "class" if m.group(3) else "function"
                name = m.group(2) or m.group(4) or m.group(6)
                if name:
                    symbols.append(
                        {
                            "name": name,
                            "kind": kind,
                            "start_line": idx,
                            "end_line": idx,
                            "anchor": f"{rel_path}:{name}:{idx}",
                        }
                    )
            for im in JS_IMPORT_RE.findall(line):
                imports.append(im)
        elif lang == "go":
            m = GO_SYMBOL_RE.match(line)
            if m:
                name = m.group(1) or m.group(2)
                kind = "function" if m.group(1) else "type"
                symbols.append({"name": name, "kind": kind, "start_line": idx, "end_line": idx, "anchor": f"{rel_path}:{name}:{idx}"})
        elif lang == "rust":
            m = RS_SYMBOL_RE.match(line)
            if m:
                name = m.group(1)
                symbols.append({"name": name, "kind": "symbol", "start_line": idx, "end_line": idx, "anchor": f"{rel_path}:{name}:{idx}"})
    return symbols, sorted(set(imports))


def resolve_internal_edge(src_rel: str, imp: str, known_files: set[str]) -> str | None:
    if imp.startswith("."):
        base = Path(src_rel).parent / imp
        for ext in ("", ".ts", ".tsx", ".js", ".mjs", ".py", "/index.ts", "/index.js"):
            cand = Path(os.path.normpath(str(base) + ext)).as_posix()
            if cand in known_files:
                return cand
    dotted = imp.replace(".", "/")
    for ext in (".py", "/__init__.py"):
        cand = dotted + ext
        if cand in known_files:
            return cand
    for known in known_files:
        if Path(known).stem == imp.split(".")[-1] and known != src_rel:
            return known
    return None


def map_repo(repo_root: str | Path, max_files: int = 200) -> dict:
    root = Path(repo_root).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Repository path not found: {root}")

    file_records: list[dict] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            ext = Path(fname).suffix.lower()
            if ext not in LANG_MAP:
                continue
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(root).as_posix()
            try:
                source = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            lang = LANG_MAP[ext]
            symbols, imports = extract_python(rel, source) if lang == "python" else extract_regex_lang(rel, source, lang)
            file_records.append(
                {
                    "path": rel,
                    "language": lang,
                    "lines": len(source.splitlines()),
                    "symbols": symbols,
                    "imports": imports,
                }
            )
            if len(file_records) >= max_files:
                break
        if len(file_records) >= max_files:
            break

    known_files = {f["path"] for f in file_records}
    edges: list[dict] = []
    for rec in file_records:
        for imp in rec["imports"]:
            target = resolve_internal_edge(rec["path"], imp, known_files)
            if target and target != rec["path"]:
                edges.append({"from": rec["path"], "to": target, "import": imp})

    workspace_containers = {"crates", "packages", "apps", "services", "libs", "modules"}
    groups: dict[str, list[dict]] = defaultdict(list)
    file_to_bucket: dict[str, str] = {}
    for rec in file_records:
        parts = Path(rec["path"]).parts
        if len(parts) > 2 and parts[0].lower() in workspace_containers:
            bucket = f"{parts[0]}/{parts[1]}"
        elif len(parts) > 1:
            bucket = parts[0]
        else:
            bucket = "root"
        groups[bucket].append(rec)
        file_to_bucket[rec["path"]] = bucket

    in_deg: dict[str, set[str]] = defaultdict(set)
    out_deg: dict[str, set[str]] = defaultdict(set)
    for e in edges:
        src_b = file_to_bucket.get(e["from"])
        dst_b = file_to_bucket.get(e["to"])
        if src_b and dst_b and src_b != dst_b:
            out_deg[src_b].add(dst_b)
            in_deg[dst_b].add(src_b)

    def _layer_rank(bucket: str) -> tuple[int, str]:
        low = bucket.lower()
        if any(k in low for k in ("core", "common", "shared", "model", "type", "config", "lib")) or low == "root":
            return (0, "Foundation")
        if any(k in low for k in ("script", "test", "bench", "tool", "example")):
            return (3, "Verification")
        if any(k in low for k in ("cli", "app", "ui", "web", "frontend", "bin", "cmd")):
            return (2, "Surface")
        return (1, "Engine")

    ordered_buckets = sorted(
        groups.items(),
        key=lambda kv: (_layer_rank(kv[0])[0], len(out_deg[kv[0]]), -len(in_deg[kv[0]]), kv[0]),
    )

    modules = []
    bucket_to_id: dict[str, str] = {}
    for idx, (bucket, recs) in enumerate(ordered_buckets, start=1):
        mod_id = f"mod-{idx:02d}-{re.sub(r'[^a-z0-9]+', '-', bucket.lower()).strip('-') or 'core'}"
        bucket_to_id[bucket] = mod_id
        total_lines = sum(r["lines"] for r in recs)
        video_min = max(4, min(6, round(total_lines / 220) or 4))
        study_min = max(10, min(15, video_min + max(6, min(9, round(len(recs) * 1.2) or 6))))
        anchors = [s["anchor"] for r in recs for s in r["symbols"][:6]]
        modules.append(
            {
                "id": mod_id,
                "level": idx,
                "layer": _layer_rank(bucket)[1],
                "subgoal_group": bucket,
                "files": [r["path"] for r in recs],
                "total_lines": total_lines,
                "recommended_video_minutes": video_min,
                "recommended_study_minutes": study_min,
                "key_anchors": anchors[:12],
            }
        )

    curriculum = []
    for mod in modules:
        bucket = mod["subgoal_group"]
        prereqs = sorted(
            bucket_to_id[dep]
            for dep in out_deg[bucket]
            if dep in bucket_to_id and bucket_to_id[dep] != mod["id"]
        )
        if not prereqs and mod["level"] > 1:
            prereqs = [modules[mod["level"] - 2]["id"]]
        curriculum.append(
            {
                "level": mod["level"],
                "module_id": mod["id"],
                "title": f"Level {mod['level']}: {mod['layer']} ({bucket})",
                "layer": mod["layer"],
                "study_minutes": mod["recommended_study_minutes"],
                "video_minutes": mod["recommended_video_minutes"],
                "practice_minutes": mod["recommended_study_minutes"] - mod["recommended_video_minutes"],
                "prerequisites": prereqs,
                "file_count": len(mod["files"]),
                "key_anchors": mod["key_anchors"][:6],
            }
        )

    return {
        "schema_version": "1.1",
        "repo_name": root.name,
        "summary": {
            "total_files": len(file_records),
            "total_symbols": sum(len(f["symbols"]) for f in file_records),
            "total_internal_edges": len(edges),
            "module_count": len(modules),
            "total_study_minutes": sum(c["study_minutes"] for c in curriculum),
        },
        "curriculum": curriculum,
        "modules": modules,
        "files": file_records,
        "edges": edges,
    }


def self_test() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "auth").mkdir()
        (p / "auth" / "token.py").write_text(
            "class TokenService:\n"
            "    def issue_token(self, user_id):\n"
            "        return f'tok:{user_id}'\n",
            encoding="utf-8",
        )
        (p / "app.py").write_text("from auth.token import TokenService\n\ndef login():\n    return TokenService().issue_token(1)\n", encoding="utf-8")
        (p / "core.rs").write_text(
            "pub(crate) const unsafe fn fast_hash(x: u64) -> u64 { x }\n"
            "pub(super) struct Cache {}\n"
            "impl Cache {}\n",
            encoding="utf-8",
        )
        truth = map_repo(p)
        all_anchors = [s["anchor"] for f in truth["files"] for s in f["symbols"]]
        assert truth["summary"]["total_files"] == 3
        assert any(a.startswith("auth/token.py:TokenService.issue_token:2-") for a in all_anchors), all_anchors
        assert any(a == "core.rs:fast_hash:1" for a in all_anchors), all_anchors
        assert any(a == "core.rs:Cache:2" for a in all_anchors), all_anchors
        assert any(e["from"] == "app.py" and e["to"] == "auth/token.py" for e in truth["edges"])
        assert len(truth["curriculum"]) == len(truth["modules"]) >= 2
        assert truth["curriculum"][0]["level"] == 1
        assert 10 <= truth["curriculum"][0]["study_minutes"] <= 15
    print("repo_mapper.py self-test passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build deterministic module_truth.json from a repository.")
    parser.add_argument("repo", nargs="?", help="Path to repository root")
    parser.add_argument("--out", help="Write JSON output to file (default: stdout)")
    parser.add_argument("--max-files", type=int, default=200, help="Max source files to scan (default: 200)")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return
    if not args.repo:
        parser.print_help()
        sys.exit(1)

    truth = map_repo(args.repo, max_files=args.max_files)
    payload = json.dumps(truth, indent=2)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        print(f"Wrote {out_path} ({truth['summary']['total_files']} files, {truth['summary']['total_symbols']} symbols)")
    else:
        print(payload)


if __name__ == "__main__":
    main()
