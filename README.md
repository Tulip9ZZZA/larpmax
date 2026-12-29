![larpmax banner](./assets/banner.svg)

# larpmax

[![CI](https://github.com/Tulip9ZZZA/larpmax/actions/workflows/ci.yml/badge.svg)](https://github.com/Tulip9ZZZA/larpmax/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Repo in, mastery out. Point your coding agent at a project you built with AI, or any codebase sitting on your machine, and `larpmax` plans a full Level 1 to Mastery curriculum (10 to 15 minutes per module), builds browser-playable HTML5 explainers and static SVG architecture sheets, pairs each module with a 3D-flip Study Lab (FSRS flashcards + one-shot quiz + RSI JSON export), and runs an adaptive closed-code Feynman "Let's Cook" exam.

**Real 12-minute Rust example (pure code, zero MP4 bloat):** Open [`examples/safedupes-level1-paper/scene.html`](./examples/safedupes-level1-paper/scene.html) and [`examples/safedupes-level1-paper/study-lab.html`](./examples/safedupes-level1-paper/study-lab.html) locally in any browser (or enable GitHub Pages via `.github/workflows/pages.yml` for a 1-click hosted player).

![SafeDupes Level 1 Monochrome Paper preview rendered via headless Chromium](./examples/safedupes-level1-paper/preview.png)

**1-click hosted demos (GitHub Pages):** [Try Interactive 12-Min Paper Player](https://tulip9zzza.github.io/larpmax/scene.html) | [Try 3D-Flip Study Lab](https://tulip9zzza.github.io/larpmax/study-lab.html)

## Why build with AI first and learn second

The industry moves fast, so waiting until you memorize every doc before shipping usually leaves you with zero proof of work. Build the thing with AI first so you have a working project in your hands, then pay down the comprehension debt one module at a time. You can also point `larpmax` at any existing repo you wrote yourself or inherited at work.

Skipping the second half is where people get burned. In [Anthropic's 2026 randomized trial](https://www.anthropic.com/research/AI-assistance-coding-skills) ([arXiv:2601.20245](https://arxiv.org/html/2601.20245v1)) of 52 developers learning Python's `trio` library, the group using an AI assistant scored 50% on the comprehension test compared to 67% for the group coding by hand (a 17-point drop, with debugging taking the biggest hit). The few developers who kept high scores either asked conceptual questions or generated code first and then forced themselves to understand what was written. `larpmax` automates that second habit.

## How it works

1. **Map and auto-plan the curriculum (`scripts/larpmax.py map` + `plan`)**: Before any model writes a word, an AST and regex parser extracts real `file:symbol:line` anchors (including Python `ClassName.method` symbols, Rust `pub(crate)`/`const`/`unsafe` items, and workspace crate buckets) into `module_truth.json`. If you do not ask for a specific file, `larpmax` automatically plans a dependency-ordered **Level 1 (Foundation) to Level N (Mastery)** roadmap at 10 to 15 minutes per module, and lets you drill deeper inside any level (Level 1.1, 1.2) on demand.
2. **Generate the passive explainer**: For each level, the agent builds a static `1600x900` `architecture.svg`, a portable narration script (`narration.ssml` + `narration.plain.txt`), and an interactive `scene.html` player with active-node camera push, traveling SVG data packets, staggered Code Lens reveals, and phrase-level auto-captions grounded in `module_truth.json`.
3. **Watch in the browser or render to MP4**: Opening `scene.html` in any browser gives you 60fps playback, chapter jumping, a live style switcher, and optional audio sync (`Load VO MP3`) with zero rendering wait. When you want a standalone video file, run `scripts/larpmax.py render` (backed by Motion Craft's zero-dep `render.mjs` with headless Chromium and FFmpeg).
4. **Train active recall in the 3D-flip Study Lab (`templates/study-lab.html`)**: Each module ships with a de-slopped HTML Study Lab featuring physical 3D-flip FSRS flashcards (`Space` to flip, `1-4` to rate) and a one-shot Schulte Block Model quiz that locks after submission and exports a `larpmax.rsi.v1` JSON report.
5. **Close the RSI loop & escalate Let's Cook (`scripts/larpmax.py ingest` + `cook`)**: Feed your exported `study_result.json` back into `larpmax` and run the 5-pass Feynman + First Principles + HypoCompass oral exam. Every follow-up quiz, flashcard deck, and Let's Cook pass adapts from `.larpmax/telemetry.jsonl` and `.larpmax/diary.md`: weak anchors return from a new diagnostic angle, mastered anchors (`>= 80%`) escalate to invariant-breaking and adversarial transfer probes, and 30% of items interleave earlier levels so prior foundations stick.

## Real example: SafeDupes Level 1 (12 min, Monochrome Paper)

Inside [`examples/safedupes-level1-paper/`](./examples/safedupes-level1-paper/), you can inspect a complete code-only module generated from a real 3-crate Rust workspace (`safedupes`, 24 files, 301 symbols) without any heavy video binaries checked into Git:

- [`scene.html`](./examples/safedupes-level1-paper/scene.html): 12 deep-dive beats across `lib.rs`, `config.rs`, `models.rs`, `errors.rs`, and `scanner.rs:Progress` in Monochrome Paper style (48 phrase-level auto-captions, chapter selector, `Load VO MP3` sync).
- [`study-lab.html`](./examples/safedupes-level1-paper/study-lab.html): 6 physical 3D-flip FSRS flashcards + 5 one-shot Block Model quiz questions with `larpmax.rsi.v1` JSON export.
- [`architecture.svg`](./examples/safedupes-level1-paper/architecture.svg): `1600x900` static diagram with verified Rust `file:symbol:line` labels.
- [`narration.ssml`](./examples/safedupes-level1-paper/narration.ssml) & [`narration.plain.txt`](./examples/safedupes-level1-paper/narration.plain.txt): Portable 12-minute voiceover script ready for any TTS provider (or run `larpmax render` locally to export an MP4).

## Three visual styles

Every `scene.html` and `study-lab.html` ships with three built-in themes tuned for Mayer's Coherence and Signaling principles (one focal highlight per beat, dimmed background nodes, subtitles capped at 48 characters, code blocks capped at 6 lines and enforced by `M-CODE`, zero background music, and `references/ai-video-deslop.md` S1-S15 decontamination). Switch live with `?style=obsidian`, `?style=paper`, or `?style=chalk`:

| Style | Spec | Palette | Best fit |
|---|---|---|---|
| Obsidian Signal | `styles/obsidian-signal.md` | `#07090F` canvas, `#00E5FF` focal accent | Backends, pipelines, compilers, APIs |
| Monochrome Paper | `styles/monochrome-paper.md` | `#F7F6F3` paper, `#1A1A1A` ink, `#D9480F` signal | Web apps, editorial docs, print-ready SVGs |
| Chalkboard Proof | `styles/chalkboard-proof.md` | `#1A2B24` slate, `#F3F4F6` chalk, `#FDE68A` accent | Algorithms, math, first-principles proofs |

## Multi-repo verified scoreboard

Verified across `larpmax` itself (`examples/demo-module/`), `motion-craft` (`examples/external-motion-craft/`), and `safedupes` (`examples/safedupes-level1-paper/`):

| Check | Result | Target | Tool |
|---|---|---|---|
| Citation accuracy (`safedupes` Rust Level 1 + Study Lab) | 100.0% (23/23 anchors, 301 mapped symbols) | >= 98.0% | `scripts/larpmax.py verify` |
| Citation accuracy (`larpmax` dogfood) | 100.0% (11/11 anchors, 47 mapped symbols) | >= 98.0% | `scripts/larpmax.py verify` |
| Citation accuracy (`motion-craft` external) | 100.0% (9/9 anchors, 25 mapped symbols) | >= 98.0% | `scripts/larpmax.py verify` |
| Deterministic Pre-Check (Precision / Recall / F1) | Recall 100.0%, Precision 90.91%, F1 95.24% (20 cases) | >= 90% R & P | `scripts/verify_citations.py --eval-feynman` |
| Visual de-slop scan (`S1`-`S15`, `M-SUB`, `M-CODE`) | 0 errors (CLEAN across all templates & examples) | 0 errors | `scripts/deslop_scan.mjs` |
| Seam and self-test suite | 5/5 test groups passed (7 script self-tests) | 100% | `python3 -m unittest tests/test_larpmax.py` |

## Quickstart

Requirements: Python 3.10+ and Node 18+ (standard library only, zero `pip` or `npm` packages needed for the core pipeline). Chrome/Chromium and FFmpeg are only needed if you export MP4 files.

```bash
# 1. Map any repository and auto-plan the Level 1 to Mastery curriculum
python3 scripts/larpmax.py map /path/to/your/repo --out .larpmax/module_truth.json
python3 scripts/larpmax.py plan .larpmax/module_truth.json

# 2. Verify a module's visual de-slop + code citations + 20-case pre-check eval
python3 scripts/larpmax.py verify examples/safedupes-level1-paper --eval-feynman

# 3. Ingest an exported Study Lab RSI result (larpmax.rsi.v1)
python3 scripts/larpmax.py ingest study_result.json

# 4. Log a Let's Cook closed-code attempt to .larpmax/telemetry.jsonl
python3 scripts/larpmax.py cook \
  --truth examples/safedupes-level1-paper/module_truth.json \
  --module mod-01-safedupes-foundation-paper \
  --answer "FileRecord tracks dev and inode so two hardlinks sharing one disk block are never counted as reclaimable duplicate bytes." \
  --require dev,inode

# 5. Watch in your browser (zero compute) or render to MP4 locally
open examples/safedupes-level1-paper/scene.html
open examples/safedupes-level1-paper/study-lab.html
python3 scripts/larpmax.py render examples/safedupes-level1-paper/scene.html --out safedupes_m1.mp4 --fps 30

# 6. Run the full test suite
python3 -m unittest tests/test_larpmax.py -v
```

To use `larpmax` as an agent skill, drop this folder into your agent's skills directory (for example `.claude/skills/larpmax/` or your custom skills path) and ask the agent to run `larpmax` on your repository.

## Repository layout

```text
larpmax/
├── .github/workflows/
│   ├── ci.yml                        # Automated tests, deslop, and citation evals
│   └── pages.yml                     # 1-click GitHub Pages deploy for scene.html
├── LICENSE                           # MIT
├── README.md
├── SKILL.md                          # Tight-loop agent orchestrator + Auto-Curriculum
├── assets/
│   └── banner.svg                    # Project banner
├── styles/
│   ├── obsidian-signal.md            # Dark high-contrast architecture theme
│   ├── monochrome-paper.md           # Warm paper editorial theme
│   └── chalkboard-proof.md           # Matte slate Feynman blackboard theme
├── references/
│   ├── ai-video-deslop.md            # S1-S15 video decontamination profile
│   ├── lets-cook-loop.md             # 5-pass Feynman + HypoCompass rubric
│   ├── video-and-infographic.md      # Mayer rules, 4 checkpoints, SSML/MP4 flow
│   └── rsi-and-memory.md             # Diary memory, RSI telemetry, adaptive escalation
├── templates/
│   ├── module-player.html            # Browser-playable + render.mjs HTML5 player
│   └── study-lab.html                # 3D-flip FSRS flashcards + one-shot quiz + RSI JSON
├── scripts/
│   ├── larpmax.py                    # Thin CLI wrapper (map, plan, verify, cook, ingest, render)
│   ├── repo_mapper.py                # Deterministic AST/regex + Auto-Curriculum planner
│   ├── ssml_export.py                # Portable SSML + optional local Python TTS
│   ├── verify_citations.py           # Anchor verifier + 20-case P/R/F1 pre-check
│   ├── deslop_scan.mjs               # Mayer coherence, 48-char sub, 6-line code linter
│   ├── render.mjs                    # Motion Craft zero-dep HTML-to-MP4 renderer
│   └── vo_pauses.py                  # Voiceover pause detector for beat sync
├── examples/
│   ├── safedupes-level1-paper/       # Real 12-min Rust example (code, Study Lab, SSML, preview)
│   ├── demo-module/                  # Dogfooded output + rendered preview.png
│   └── external-motion-craft/        # External repo proof mapped & verified
└── tests/
    └── test_larpmax.py               # Unittest seam suite
```

## License

MIT. See `LICENSE`.
