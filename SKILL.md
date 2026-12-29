---
name: larpmax
description: Turn any codebase into grounded 4-to-6-minute visual explainers (browser-playable HTML5 or MP4), static SVG infographics, portable SSML voiceover scripts, and a Feynman + First Principles "Let's Cook" oral exam with a 0-100 Cooking Score. Use when the user wants to truly understand a project they built with AI or an existing repository.
---

# larpmax

Repo in, mastery out. Build with AI first, then pay down your comprehension debt one module at a time.

## Operating Discipline (Low-Agent, Low-Token, Tight-Loop)

- **Minimal topology**: Run as 1 Orchestrator. Spawn at most 1 short-lived Worker for a bounded module build, and consult `.larpmax/diary.md` (Advisor notes) only when stuck. Never spawn multi-agent theater or build MCP layers just to read local code.
- **Token economy**: Run deterministic local scripts (`scripts/larpmax.py`) first at zero token cost. Use fast/cheap models for SSML formatting or flashcards; reserve frontier reasoning for architecture mental models and the Let's Cook exam.
- **Risk-based focus**: Map critical-path modules first (auth, data mutations, state machines, core algorithms). Skip boilerplate glue unless the user asks for it.
- **Explicit stop conditions**: Stop Let's Cook when Cooking Score >= 80 (Cooked), after 3 failed repair passes on the same symbol (drop to a smaller subgoal), or when the user's time/token budget is reached.

## Pipeline Overview

Execute these 4 stages in order. Never skip Stage 1: every visual, code snippet, and Feynman probe must trace back to verified `file:symbol:line` anchors in `module_truth.json`.

### Stage 1: Deterministic Repo Mapping (Truth First)

```bash
python3 scripts/larpmax.py map <target_repo_path> --out .larpmax/module_truth.json
python3 scripts/larpmax.py plan .larpmax/module_truth.json
```

Read `.larpmax/module_truth.json`, `.larpmax/diary.md`, and `.larpmax/telemetry.jsonl` (if present).
- **Auto-Curriculum Mode (default when the user does not name a specific part)**: Automatically plan the full progressive roadmap from **Level 1 (Foundation)** to **Level N (End / Mastery)** at **10 to 15 minutes per module** (4 to 6 min explainer + 6 to 9 min Study Lab / Let's Cook). For large crates/directories (>8 files), split them into cohesive 10 to 15 minute sub-modules in dependency order so the learner achieves total comprehension. Present the complete roadmap and start immediately at **Level 1** unless the user picks another level.
- Confirm remaining preferences in one turn when unspecified:
1. Target level (default: Level 1 Foundation).
2. Visual style: `obsidian` (`styles/obsidian-signal.md`), `paper` (`styles/monochrome-paper.md`), `chalk` (`styles/chalkboard-proof.md`), custom CSS tokens, or auto-select.
3. Voiceover mode: Copy-Paste Portable SSML (default, zero local TTS setup) or Local Python TTS (`edge-tts` / `kokoro-82m`).
4. Playback mode: Watch directly in browser (default, zero heavy compute) or render to MP4.

### Stage 2: Passive Layer (Infographic + Modular Explainer + Voiceover)

Load `references/video-and-infographic.md` and the selected file in `styles/`.

For the chosen module, generate inside `.larpmax/<module_id>/`:
1. **`architecture.svg`**: `1600x900` static SVG diagram showing inputs, outputs, internal components (`<= 9` nodes), and exact `file:symbol:line` labels.
2. **`narration.txt`** -> Portable SSML & plain cues:
   ```bash
   python3 scripts/ssml_export.py .larpmax/<module_id>/narration.txt \
     --out .larpmax/<module_id>/narration.ssml \
     --plain .larpmax/<module_id>/narration.plain.txt
   ```
   If the user chose local Python TTS, pass `--tts edge --audio .larpmax/<module_id>/narration.mp3` (or `--tts kokoro`), then extract exact pause timestamps via `python3 scripts/vo_pauses.py <audio_file>`.
3. **`scene.html`**: Copy `templates/module-player.html` and populate `MODULE_DATA` with real beats synced to the narration. Respect Mayer's rules:
   - Target 4 to 6 minutes (hard max 10 to 15 minutes only on explicit request).
   - 1 active focal node/edge per beat; inactive nodes dim to `<= 30%`.
   - Code Lens `<= 6` lines with 1 highlighted line matching `module_truth.json`.
   - Subtitles `<= 48` characters per line; readable text `>= 22px`.
   - Zero background music, decorative particles, or on-canvas stepper counters.
4. **Automated Quality Gates (mandatory before showing the user)**:
   ```bash
   python3 scripts/larpmax.py verify .larpmax/<module_id> --truth .larpmax/module_truth.json
   ```
   Fix any de-slop errors (`S1` to `S14`, `M-SUB`, `M-CODE`) or invalid `file:symbol:line` citations before handoff.
5. **Optional MP4 Export** (only if user requested MP4):
   ```bash
   python3 scripts/larpmax.py render .larpmax/<module_id>/scene.html --out .larpmax/<module_id>/module.mp4 --fps 30
   ```
   Otherwise tell the user to open `scene.html` directly in their browser (`?style=obsidian|paper|chalk`).

### Stage 3: Interactive Layer ("Let's Cook" Loop)

Once the user finishes the module, load `references/lets-cook-loop.md` and run the 5-pass Feynman + First Principles + HypoCompass exam. Log the deterministic pre-check via:

```bash
python3 scripts/larpmax.py cook --truth .larpmax/module_truth.json --module <module_id> \
  --answer "<user explanation>" --require "<term1,term2>"
```

Grade strictly on the 0 to 100 Cooking Score rubric (0-49 Raw, 50-79 Simmering, 80-100 Cooked). Cite exact `file:symbol:line` anchors for every gap. Never flatter a broken mental model.

### Stage 4: Interactive Study Lab, RSI Ingestion & Adaptive Escalation

Load `references/rsi-and-memory.md`:
- Generate an interactive 3D-flip Study Lab (`templates/study-lab.html`) with atomic FSRS flashcards, a one-shot Schulte Block Model quiz, and `larpmax.rsi.v1` JSON export.
- When the user exports `study_result.json`, ingest it via `python3 scripts/larpmax.py ingest study_result.json`, update `.larpmax/diary.md`, and adapt every follow-up round:
  - **Recursive deep-dive**: If the user asks to go deeper inside any level, subdivide it into Level X.1, X.2 micro-modules targeting specific functions or invariants.
  - **Adaptive active recall**: Re-test `missed_anchors` and `Again`/`Hard` cards from a fresh diagnostic angle (trace or predict-before-run, never identical wording); escalate mastered anchors (`>= 80%`) from Atom/Block recall to Relation/Invariant and Macro/Adversarial transfer probes; mix 70% current/weak anchors with 30% interleaved anchors from earlier levels.
  - **Iterative Let's Cook**: Support repeated Let's Cook and harder quiz rounds using `.larpmax/telemetry.jsonl` until Cooking Score >= 80 holds under adversarial transfer.
