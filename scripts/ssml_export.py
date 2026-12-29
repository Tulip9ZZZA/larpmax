#!/usr/bin/env python3
"""Portable SSML compiler and optional local TTS runner (edge-tts / kokoro).

Enforces the 5 portability rules:
1. Portable core subset only: <speak>, <break time="..."/> (<= 10s), <prosody rate="...">, <sub alias="...">.
2. Punctuation first, <break> only for deliberate cognitive pauses.
3. No <emphasis> or <prosody pitch> tags (silently dropped by modern neural engines).
4. Strict XML escaping for code characters (&, <, >) and flat nesting (<= 3 levels).
5. Shared pronunciation lexicon JSON + dual plain-text/cue-tag export.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

DEFAULT_LEXICON = {
    "AST": "A S T",
    "CLI": "C L I",
    "HTTP": "H T T P",
    "JSON": "jay-son",
    "JWT": "J W T",
    "MP4": "M P 4",
    "SQL": "sequel",
    "SSML": "S S M L",
    "SVG": "S V G",
    "TTS": "T T S",
    "WCAG": "W-CAG",
}

BREAK_RE = re.compile(r"\[break\s+(\d+(?:\.\d+)?)(ms|s)\]", re.IGNORECASE)
SLOW_RE = re.compile(r"\[slow\](.*?)\[/slow\]", re.DOTALL | re.IGNORECASE)


def _clamp_break_ms(value: float, unit: str) -> str:
    ms = value if unit.lower() == "ms" else value * 1000.0
    ms = max(100.0, min(10000.0, ms))
    return f"{int(round(ms))}ms"


def compile_ssml(raw_text: str, lexicon: dict[str, str] | None = None) -> dict:
    lex = {**DEFAULT_LEXICON, **(lexicon or {})}
    # Normalize line endings and strip accidental unsupported tags
    text = raw_text.strip()

    # Protect our inline markers before XML-escaping code characters like Array<User> or &&
    placeholders: list[tuple[str, str]] = []

    def stash(replacement: str) -> str:
        token = f"__LARPMAX_TAG_{len(placeholders)}__"
        placeholders.append((token, replacement))
        return token

    def replace_slow(match: re.Match) -> str:
        inner = html.escape(match.group(1).strip(), quote=False)
        return stash(f'<prosody rate="92%">{inner}</prosody>')

    def replace_break(match: re.Match) -> str:
        clamped = _clamp_break_ms(float(match.group(1)), match.group(2))
        return stash(f'<break time="{clamped}"/>')

    working = SLOW_RE.sub(replace_slow, text)
    working = BREAK_RE.sub(replace_break, working)
    escaped = html.escape(working, quote=False)

    # Apply pronunciation lexicon as <sub alias="..."> on whole word boundaries
    for term in sorted(lex.keys(), key=len, reverse=True):
        alias = html.escape(lex[term], quote=True)
        pattern = re.compile(rf"\b{re.escape(html.escape(term, quote=False))}\b")
        escaped = pattern.sub(lambda m, a=alias: stash(f'<sub alias="{a}">{m.group(0)}</sub>'), escaped)

    # Convert paragraph breaks into 800ms cognitive shift pauses
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", escaped) if p.strip()]
    joined = '\n  <break time="800ms"/>\n  '.join(paragraphs)

    for token, tag in placeholders:
        joined = joined.replace(token, tag)

    ssml = f"<speak>\n  {joined}\n</speak>\n"

    # Validate well-formed XML and max nesting depth <= 3
    root = ET.fromstring(ssml)

    def max_depth(el: ET.Element, depth: int = 1) -> int:
        children = list(el)
        return depth if not children else max(max_depth(c, depth + 1) for c in children)

    depth = max_depth(root)
    if depth > 3:
        raise ValueError(f"SSML nesting depth {depth} exceeds portable limit of 3")

    # Plain-text / cue-tag version for ElevenLabs / Kokoro / edge-tts
    plain = SLOW_RE.sub(lambda m: f"[slowly] {m.group(1).strip()}", text)
    plain = BREAK_RE.sub("[pause]", plain)
    words = len(re.findall(r"\b[\w'-]+\b", plain))
    break_count = len(re.findall(r"<break\s", ssml))
    est_seconds = round((words / 175.0) * 60.0 + break_count * 0.6, 1)

    return {
        "ssml": ssml,
        "plain": plain + "\n",
        "word_count": words,
        "estimated_seconds": est_seconds,
        "exceeds_six_min_ceiling": est_seconds > 360.0,
    }


def run_local_tts(plain_text: str, engine: str, audio_out: str, voice: str) -> None:
    if engine == "edge":
        exe = shutil.which("edge-tts")
        if not exe:
            raise RuntimeError("edge-tts not installed. Install with: pip install edge-tts")
        clean = re.sub(r"\[(?:pause|slowly)\]", "...", plain_text)
        subprocess.run([exe, "--voice", voice, "--text", clean, "--write-media", audio_out], check=True)
    elif engine == "kokoro":
        raise RuntimeError(
            "kokoro local runner expects kokoro-onnx or kokoro-82m Python package. "
            "Export plain text with --plain and feed it to your local Kokoro script."
        )
    else:
        raise ValueError(f"Unsupported TTS engine: {engine}")


def self_test() -> None:
    sample = (
        "When Array<User> && cache fail, check JWT.\n\n"
        "[break 400ms] [slow]Never trust stale state.[/slow]"
    )
    res = compile_ssml(sample)
    assert "<speak>" in res["ssml"]
    assert "Array&lt;User&gt; &amp;&amp;" in res["ssml"]
    assert '<sub alias="J W T">JWT</sub>' in res["ssml"]
    assert '<break time="400ms"/>' in res["ssml"]
    assert '<prosody rate="92%">Never trust stale state.</prosody>' in res["ssml"]
    assert "<emphasis" not in res["ssml"]
    assert res["exceeds_six_min_ceiling"] is False
    print("ssml_export.py self-test passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile narration script into Portable SSML and plain-text cues.")
    parser.add_argument("script", nargs="?", help="Path to plain narration script (.txt or .md)")
    parser.add_argument("--lexicon", help="Optional JSON pronunciation lexicon path")
    parser.add_argument("--out", help="Output SSML file path")
    parser.add_argument("--plain", help="Optional plain-text / cue-tag output file path")
    parser.add_argument("--tts", choices=["edge", "kokoro"], help="Optional local Python TTS engine")
    parser.add_argument("--voice", default="en-US-AndrewNeural", help="Voice name for edge-tts")
    parser.add_argument("--audio", help="Output audio path when using --tts")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test and exit")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return
    if not args.script:
        parser.print_help()
        sys.exit(1)

    lex = json.loads(Path(args.lexicon).read_text(encoding="utf-8")) if args.lexicon else None
    raw = Path(args.script).read_text(encoding="utf-8")
    result = compile_ssml(raw, lex)

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(result["ssml"], encoding="utf-8")
    else:
        print(result["ssml"])

    if args.plain:
        Path(args.plain).parent.mkdir(parents=True, exist_ok=True)
        Path(args.plain).write_text(result["plain"], encoding="utf-8")

    if result["exceeds_six_min_ceiling"]:
        print(
            f"WARNING: Estimated duration {result['estimated_seconds']}s exceeds 360s (6 min). Split into two modules.",
            file=sys.stderr,
        )

    if args.tts:
        if not args.audio:
            print("ERROR: --audio is required when --tts is set.", file=sys.stderr)
            sys.exit(2)
        run_local_tts(result["plain"], args.tts, args.audio, args.voice)


if __name__ == "__main__":
    main()
