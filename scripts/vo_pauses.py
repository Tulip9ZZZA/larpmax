#!/usr/bin/env python3
"""Extract total duration and speech/pause beat windows from a voiceover via ffprobe/ffmpeg."""

import argparse
import json
import re
import subprocess
import sys


def parse_silences(stderr_text: str):
    starts = [float(m.group(1)) for m in re.finditer(r"silence_start:\s*([0-9.]+)", stderr_text)]
    ends = [float(m.group(1)) for m in re.finditer(r"silence_end:\s*([0-9.]+)", stderr_text)]
    pauses = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else None
        if e is not None:
            pauses.append({"start": round(s, 3), "end": round(e, 3), "duration": round(e - s, 3)})
    return pauses


def analyze_audio(path: str, noise_db: float, min_silence: float):
    dur_out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
        text=True,
    ).strip()
    duration = round(float(dur_out), 3)
    proc = subprocess.run(
        ["ffmpeg", "-i", path, "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    pauses = parse_silences(proc.stderr)
    return {"file": path, "duration": duration, "pauses": pauses}


def self_test():
    sample = "silence_start: 5.87\nsilence_end: 6.75 | silence_duration: 0.88\n"
    res = parse_silences(sample)
    assert len(res) == 1 and res[0]["start"] == 5.87 and res[0]["end"] == 6.75
    print("vo_pauses.py self-test passed.")


def main():
    p = argparse.ArgumentParser(description="Detect voiceover duration and pause timestamps.")
    p.add_argument("audio", nargs="?", help="Path to WAV/MP3/M4A voiceover file")
    p.add_argument("--noise", type=float, default=-32.0, help="Silence threshold in dB (default: -32)")
    p.add_argument("--min-silence", type=float, default=0.35, help="Minimum pause length in seconds (default: 0.35)")
    p.add_argument("--self-test", action="store_true", help="Run built-in unit self-check and exit")
    args = p.parse_args()

    if args.self_test:
        self_test()
        return
    if not args.audio:
        p.print_help()
        sys.exit(1)

    print(json.dumps(analyze_audio(args.audio, args.noise, args.min_silence), indent=2))


if __name__ == "__main__":
    main()
