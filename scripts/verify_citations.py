#!/usr/bin/env python3
"""Deterministic code-citation verifier (>=98% target) and Feynman pre-check Precision/Recall eval."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Sequence

# Matches anchors like `scripts/repo_mapper.py:ClassName.method:115-170` or `scripts/repo_mapper.py:42`
CITATION_RE = re.compile(
    r"\b([A-Za-z0-9_./-]+\.(?:py|ts|tsx|js|jsx|mjs|cjs|go|rs))"
    r":(?:([A-Za-z_$][\w$.]*):)?(\d+)(?:-(\d+))?\b"
)

JARGON_BUZZWORDS = {"idempotency", "hydration", "closure", "monad", "middleware", "orchestration", "pipeline", "abstraction"}
EXCUSE_PATTERNS = [
    re.compile(r"\b(?:ai|claude|gpt|copilot|framework)\s+(?:generated|wrote|picked|chose|handles)\s+it\b", re.I),
    re.compile(r"\bjust\s+works\b|\bmagic\b|\bstandard\s+way\b", re.I),
]
TRANSLITERATION_RE = re.compile(r"\b(?:line\s+\d+|initializes?\s+\w+\s*=|loops?\s+through|calls?\s+\w+\s+and\s+returns?)\b", re.I)
NEGATION_PREFIX = r"\b(?:not|no|never|without|doesn't|does\s+not|don't|do\s+not|isn't|is\s+not|avoids?)\s+(?:an?\s+|the\s+|any\s+|use\s+|using\s+)?"


def verify_citations(truth: dict, texts: list[tuple[str, str]], min_accuracy: float = 98.0) -> dict:
    file_index = {f["path"]: f for f in truth.get("files", [])}
    verified = []
    missing = []

    for source_name, content in texts:
        for match in CITATION_RE.finditer(content):
            rel_path, symbol, start_s, end_s = match.groups()
            start_line = int(start_s)
            end_line = int(end_s) if end_s else start_line
            raw = match.group(0)
            rec = file_index.get(rel_path)

            if not rec:
                missing.append({"source": source_name, "citation": raw, "reason": "file not in module_truth.json"})
                continue
            if start_line < 1 or end_line > rec["lines"] or start_line > end_line:
                missing.append({"source": source_name, "citation": raw, "reason": f"line range out of bounds (1-{rec['lines']})"})
                continue
            if symbol:
                sym_match = next((s for s in rec["symbols"] if s["name"] == symbol), None)
                if not sym_match:
                    missing.append({"source": source_name, "citation": raw, "reason": f"symbol '{symbol}' not found in {rel_path}"})
                    continue
                if abs(sym_match["start_line"] - start_line) > 5:
                    missing.append(
                        {
                            "source": source_name,
                            "citation": raw,
                            "reason": f"symbol '{symbol}' starts at line {sym_match['start_line']}, not {start_line}",
                        }
                    )
                    continue
            verified.append({"source": source_name, "citation": raw})

    total = len(verified) + len(missing)
    accuracy = 0.0 if total == 0 else round((len(verified) / total) * 100.0, 2)
    return {
        "total_citations": total,
        "verified_count": len(verified),
        "missing_count": len(missing),
        "accuracy_pct": accuracy,
        "target_pct": min_accuracy,
        "verdict": "PASS" if accuracy >= min_accuracy and total > 0 else ("EMPTY" if total == 0 else "FAIL"),
        "missing": missing,
    }


def _term_affirmatively_present(lower_text: str, term_spec: str | Sequence[str]) -> bool:
    """Return True if at least one synonym appears affirmatively (not immediately negated)."""
    variants = [term_spec] if isinstance(term_spec, str) else list(term_spec)
    for variant in variants:
        v = re.escape(variant.lower())
        for m in re.finditer(rf"\b{v}\b", lower_text):
            window = lower_text[max(0, m.start() - 32) : m.start()]
            if not re.search(NEGATION_PREFIX + r"$", window):
                return True
    return False


def deterministic_cook_precheck(explanation: str, required_causal_terms: Sequence[str | Sequence[str]]) -> dict:
    """Deterministic pre-check that flags shallow/evasive answers before LLM rubric scoring."""
    flags: list[str] = []
    lower = explanation.lower()
    words = re.findall(r"\b[a-z_]+\b", lower)

    if len(words) < 12:
        flags.append("too_short_no_causal_chain")

    for pat in EXCUSE_PATTERNS:
        if pat.search(explanation):
            flags.append("framework_or_ai_excuse")
            break

    if TRANSLITERATION_RE.search(explanation) and not any(c in lower for c in ("because", "prevents", "so that", "in order to")):
        flags.append("syntax_transliteration_without_intent")

    used_buzz = [b for b in JARGON_BUZZWORDS if re.search(rf"\b{b}\b", lower)]
    if used_buzz and not any(cue in lower for cue in ("meaning", "which means", "so that", "prevents", "because", "checks whether")):
        flags.append(f"unpacked_jargon:{','.join(sorted(used_buzz))}")

    missing_terms = []
    for spec in required_causal_terms:
        if not _term_affirmatively_present(lower, spec):
            label = spec if isinstance(spec, str) else "/".join(spec)
            missing_terms.append(label)
    if missing_terms:
        flags.append(f"missing_ground_truth:{','.join(missing_terms)}")

    return {"caught": len(flags) > 0, "flags": flags}


PLANTED_FLAW_BENCHMARK = [
    ("Too short", "It parses files.", [("ast", "syntax tree"), ("line", "line number")]),
    ("AI excuse", "Claude generated it that way so it handles the repo mapping automatically.", [("ast", "syntax tree"), "line"]),
    ("Framework excuse", "It just works because Python handles it the standard way.", [("ast", "syntax tree"), "line"]),
    ("Syntax transliteration", "Line 14 initializes symbols = [] and loops through tree.body and returns symbols.", ["anchor", "line"]),
    ("Unpacked jargon", "It guarantees idempotency across the orchestration pipeline.", ["processed", "duplicate"]),
    ("Wrong mechanism", "It uses a neural network to guess line numbers from file names.", [("ast", "syntax tree"), "line"]),
    ("Negated truth", "It does not use an AST and has no line numbers, it guesses symbols from filenames.", [("ast", "syntax tree"), "line"]),
    ("Missing crash mode", "It writes to the cache and updates the database in sequence.", ["crash", "transaction"]),
    ("Circular definition", "The SSML exporter exports SSML by formatting SSML tags.", ["escape", "break"]),
    ("Ignored edge case", "It splits text on spaces and wraps it in speak tags.", ["escape", "nested"]),
]

GOOD_EXPLANATION_BENCHMARK = [
    (
        "Repo mapper AST grounding",
        "It parses Python source into an abstract syntax tree to record exact function and class method line ranges so later prompts cannot invent fake symbols.",
        [("ast", "abstract syntax tree", "syntax tree"), ("line", "line ranges")],
    ),
    (
        "Anchor citation check",
        "The verifier scans generated HTML and SVG for file and line anchors and checks every match against module truth so broken references fail immediately.",
        ["anchor", ("line", "line anchors")],
    ),
    (
        "Idempotency unpacked",
        "The worker enforces idempotency, meaning it checks whether a request ID was already processed so that duplicate retries do not double-charge the user.",
        ["processed", "duplicate"],
    ),
    (
        "Crash consistency",
        "Both writes run inside one database transaction so that a crash halfway through rolls back cleanly instead of leaving stale cache state.",
        ["crash", "transaction"],
    ),
    (
        "SSML portability",
        "The compiler escapes XML characters like ampersands and clamps every break tag under ten seconds so the output stays valid across voice engines.",
        [("escape", "escapes"), "break"],
    ),
    (
        "Nested XML safety",
        "It flattens nested markup and escapes angle brackets before wrapping sentences in speak tags because malformed XML breaks strict TTS parsers.",
        [("escape", "escapes"), "nested"],
    ),
    (
        "Rust regex visibility",
        "The Rust scanner matches pub(crate), const, and unsafe modifiers before fn or struct so internal helper functions still receive exact line anchors.",
        ["rust", "line"],
    ),
    (
        "Deslop subtitle gate",
        "The linter scans every subtitle string and rejects lines over 48 characters because wide captions split the viewer's visual attention away from the diagram.",
        ["subtitle", "48"],
    ),
    (
        "Browser vs MP4 split",
        "The HTML player exposes a deterministic seek hook so users can watch live in a browser with zero compute or render frames to MP4 with headless Chromium.",
        ["seek", "chromium"],
    ),
    (
        "RSI telemetry feedback",
        "Every completed session appends missed anchors and weak axes to telemetry jsonl so that the next generated module targets the exact concepts the user missed.",
        ["telemetry", ("anchor", "anchors")],
    ),
]


def run_feynman_eval() -> dict:
    tp = fp = tn = fn = 0
    flaw_cases = []
    good_cases = []

    for name, bad_answer, required in PLANTED_FLAW_BENCHMARK:
        res = deterministic_cook_precheck(bad_answer, required)
        if res["caught"]:
            tp += 1
        else:
            fn += 1
        flaw_cases.append({"case": name, "expected_caught": True, "caught": res["caught"], "flags": res["flags"]})

    for name, good_answer, required in GOOD_EXPLANATION_BENCHMARK:
        res = deterministic_cook_precheck(good_answer, required)
        if res["caught"]:
            fp += 1
        else:
            tn += 1
        good_cases.append({"case": name, "expected_caught": False, "caught": res["caught"], "flags": res["flags"]})

    recall = round((tp / (tp + fn)) * 100.0, 2) if (tp + fn) else 0.0
    precision = round((tp / (tp + fp)) * 100.0, 2) if (tp + fp) else 0.0
    f1 = round((2 * precision * recall / (precision + recall)), 2) if (precision + recall) else 0.0
    passed = recall >= 90.0 and precision >= 90.0

    return {
        "eval_type": "deterministic_precheck",
        "total_planted_flaws": len(PLANTED_FLAW_BENCHMARK),
        "total_good_explanations": len(GOOD_EXPLANATION_BENCHMARK),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "recall_pct": recall,
        "precision_pct": precision,
        "f1_pct": f1,
        "target_recall_pct": 90.0,
        "target_precision_pct": 90.0,
        "verdict": "PASS" if passed else "FAIL",
        "flaw_cases": flaw_cases,
        "good_cases": good_cases,
    }


def self_test() -> None:
    truth = {
        "files": [
            {
                "path": "scripts/repo_mapper.py",
                "lines": 100,
                "symbols": [
                    {"name": "map_repo", "start_line": 50, "end_line": 90},
                    {"name": "Mapper.run", "start_line": 10, "end_line": 20},
                ],
            }
        ]
    }
    good = verify_citations(
        truth,
        [("demo.md", "Entry scripts/repo_mapper.py:map_repo:50-90 and scripts/repo_mapper.py:Mapper.run:10-20.")],
    )
    assert good["verdict"] == "PASS" and good["accuracy_pct"] == 100.0 and good["verified_count"] == 2

    empty = verify_citations(truth, [("empty.md", "No citations here.")])
    assert empty["verdict"] == "EMPTY" and empty["accuracy_pct"] == 0.0

    bad = verify_citations(truth, [("demo.md", "Fake scripts/ghost.py:nope:999.")])
    assert bad["verdict"] == "FAIL" and bad["accuracy_pct"] == 0.0

    feynman = run_feynman_eval()
    assert feynman["verdict"] == "PASS", feynman
    assert feynman["recall_pct"] >= 90.0 and feynman["precision_pct"] >= 90.0
    print("verify_citations.py self-test passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify file:symbol:line citations and run Feynman pre-check Precision/Recall eval.")
    parser.add_argument("--truth", help="Path to module_truth.json")
    parser.add_argument("--files", nargs="*", default=[], help="Artifact files to scan for code citations")
    parser.add_argument("--min-accuracy", type=float, default=98.0, help="Minimum pass percentage (default: 98.0)")
    parser.add_argument("--eval-feynman", action="store_true", help="Run the 20-case Precision/Recall Feynman pre-check eval")
    parser.add_argument("--out", help="Optional JSON report output path")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return

    report: dict = {}
    exit_code = 0

    if args.truth and args.files:
        truth = json.loads(Path(args.truth).read_text(encoding="utf-8"))
        texts = [(f, Path(f).read_text(encoding="utf-8")) for f in args.files]
        cit_res = verify_citations(truth, texts, min_accuracy=args.min_accuracy)
        report["citations"] = cit_res
        if cit_res["verdict"] != "PASS":
            exit_code = 1

    if args.eval_feynman:
        f_res = run_feynman_eval()
        report["feynman_precheck_eval"] = f_res
        if f_res["verdict"] != "PASS":
            exit_code = 1

    if not report:
        parser.print_help()
        sys.exit(1)

    output = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(output + "\n", encoding="utf-8")
    print(output)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
