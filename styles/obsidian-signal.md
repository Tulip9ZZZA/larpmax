# Style 1: Obsidian Signal

High-contrast dark canvas with a single bright accent for focal signaling. Adapted for technical architecture walkthroughs and data-flow explainers.

## Cognitive fit (Mayer principles)

- Coherence: Deep obsidian canvas (`#07090F`) removes ambient visual noise so only the active module and its edges draw the eye.
- Signaling: Exactly one active node or code line receives the `#00E5FF` cyan accent at any timestamp. Inactive nodes drop to `30%` opacity.
- Contiguity: Subtitles sit directly under the focal stage in crisp white, capped at 48 characters per line.

## Palette & typography tokens

```css
:root[data-style="obsidian"] {
  --bg: #07090F;
  --surface: #111827;
  --surface-2: #1A2234;
  --ink: #F8FAFC;
  --muted: #94A3B8;
  --accent: #00E5FF;
  --accent-soft: rgba(0, 229, 255, 0.14);
  --danger: #F43F5E;
  --border: #243047;
  --font-sans: "Plus Jakarta Sans", "Inter", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --radius: 10px;
  --stroke-w: 2px;
}
```

## Motion & layout rules

- Background: solid `#07090F` or subtle `1px` dot grid (`rgba(148,163,184,0.08)`). No ambient particle fields, no glowing gradients behind body text.
- Easing: `cubic-bezier(0.16, 1, 0.3, 1)` (fast settle, zero bounce).
- Code Lens: max 6 lines, `22px` mono font, highlighted line gets `3px solid #00E5FF` left bar and `rgba(0, 229, 255, 0.14)` fill.
- Diagram connectors: `2px` orthogonal or gentle bezier paths in `#243047`; active data-flow edge switches to `#00E5FF` with a single animated pulse dot.
- Best for: backend pipelines, distributed systems, compilers, state machines, API flows.
