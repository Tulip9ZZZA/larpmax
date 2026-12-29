# Video, Infographic, and Voiceover Pipeline

Rules for generating the passive comprehension layer: one static SVG architecture infographic, one modular HTML5 explainer (`scene.html`), and optional voiceover + MP4 export.

## Hard Cognitive Ceilings (Mayer + MOOC Research)

- **Module length**: Target **4 to 6 minutes** per module (hard max 10 to 15 minutes only if the user explicitly asks for deep-dive pacing). Guo, Kim, & Rubin (2014) found median engagement drops sharply past 6 minutes; 2025 EEG studies confirm a 4.9 to 5.9 minute sweet spot.
- **Coherence (d = 1.66)**: Zero background music, zero decorative particles, zero stock icons, zero unrequested branding animations.
- **Signaling**: Exactly **1 focal highlight** per beat. Dim all non-active nodes to `<= 30%` opacity.
- **Spatial & Temporal Contiguity**: Put labels directly next to the node or edge they explain. Sync caption beats with the exact visual reveal.
- **Typography & Code Lens**:
  - Minimum readable font size: `>= 22px` on a `1920x1080` canvas (or `>= 18px` for secondary captions).
  - Subtitles: `<= 48` English characters per line, max 2 lines.
  - Code Lens: `<= 6` lines of real code from the repo, with at most 1 highlighted line per beat. Every shown snippet must match an anchor in `module_truth.json`.

## 4 Human Checkpoints

Do not burn tokens or compute rendering a full video blindly. Pause briefly at these seams when running interactively:

1. **Module Split**: Show the proposed module map from `scripts/repo_mapper.py` (3 to 6 modules, 4 to 6 min each) and let the user pick which module to start with.
2. **Visual Style**: Let the user pick one of the 3 curated styles (`obsidian`, `paper`, `chalk`), supply their own CSS tokens, or let the agent pick based on repo domain:
   - `styles/obsidian-signal.md` (`obsidian`): backend, pipelines, compilers, APIs.
   - `styles/monochrome-paper.md` (`paper`): web apps, UI state, print-ready docs.
   - `styles/chalkboard-proof.md` (`chalk`): algorithms, math, cryptography, first-principles proofs.
3. **Voiceover Mode**: Ask whether the user wants:
   - **Copy-Paste Portable SSML** (default, zero local TTS install): run `scripts/ssml_export.py` to emit `narration.ssml` + `narration.plain.txt` so they can paste into any trusted TTS provider (ElevenLabs, Speechma, Google Cloud, Azure, Polly).
   - **Local Python TTS**: generate `.wav` / `.mp3` locally with `edge-tts` or `kokoro-82m`, then run `scripts/vo_pauses.py` to measure exact speech timestamps for beat sync.
4. **Watch vs Render Mode**:
   - **Watch in browser (default, zero heavy compute)**: Open `scene.html` directly in any browser. Built-in Play/Pause, scrub bar, beat stepper, and live style switcher (`?style=obsidian|paper|chalk`) work offline with zero FFmpeg or Chromium rendering wait.
   - **Render to MP4 (optional)**: When the user wants an offline video file, run `scripts/render.mjs` against `scene.html` (with optional `--audio narration.wav`).

## Static SVG Architecture Infographic

Generate `architecture.svg` (`1600x900` viewBox) for each module before building `scene.html`:
- Show the module boundary, inputs, outputs, internal components, and exact `file:symbol:line` labels.
- Use the chosen style's palette tokens (`obsidian`, `paper`, or `chalk`).
- Keep text `>= 16px`, avoid overlapping boxes, and keep total nodes `<= 9` per diagram.

## Motion Craft Contract (`scene.html` -> `render.mjs`)

Every generated `scene.html` must expose:

```js
window.__MOTION = {
  duration: TOTAL_SECONDS,
  seek(t) { /* deterministic pure render for timestamp t in seconds */ }
};
```

And pass the Mayer de-slop linter before handoff:

```bash
node scripts/deslop_scan.mjs path/to/scene.html
```

To export MP4 when requested:

```bash
node scripts/render.mjs path/to/scene.html --out module.mp4 --fps 30
# With voiceover audio:
node scripts/render.mjs path/to/scene.html --out module.mp4 --fps 30 --audio narration.wav
```

## Portable SSML Rules (`scripts/ssml_export.py`)

When generating `narration.txt` for SSML export:
- Put beat markers like `[beat:01]` and short pause hints like `[pause:400ms]` in plain text.
- `scripts/ssml_export.py` converts narration to a strict cross-engine SSML subset: `<speak>`, `<p>`, `<s>`, `<break time="..."/>`, `<sub alias="...">`.
- Never use engine-specific tags (`<emphasis>`, `<prosody pitch>`, `<mstts:*>`, `<amazon:*>`).
- Always escape XML entities (`&`, `<`, `>`), cap `<break>` at `<= 10s`, keep nesting depth `<= 3`, and supply a `lexicon.json` for tricky code identifiers (e.g., `FSRS`, `SSML`, `AST`, `SQLite`).
