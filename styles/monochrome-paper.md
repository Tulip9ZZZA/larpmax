# Style 2: Monochrome Paper

Warm off-white editorial canvas with crisp charcoal ink and a single burnt-orange signal color. Built for long reading comfort and clean print-ready infographics.

## Cognitive fit (Mayer principles)

- Coherence: Warm `#F7F6F3` paper background eliminates screen glare and decorative gradients.
- Signaling: Structure lives in `2px` charcoal borders (`#1A1A1A`). Only the active focal step, pointer, or code line switches to `#D9480F` signal orange.
- Contiguity: Generous margins (`>= 48px` safe area) keep labels attached to their diagram nodes without overlap.

## Palette & typography tokens

```css
:root[data-style="paper"] {
  --bg: #F7F6F3;
  --surface: #FFFFFF;
  --surface-2: #EFECE6;
  --ink: #1A1A1A;
  --muted: #5C5C57;
  --accent: #D9480F;
  --accent-soft: rgba(217, 72, 15, 0.10);
  --danger: #C92A2A;
  --border: #1A1A1A;
  --font-sans: "Inter", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --radius: 6px;
  --stroke-w: 2px;
}
```

## Motion & layout rules

- Background: flat `#F7F6F3`, zero drop-shadow blur (use crisp `2px` borders or `3px 3px 0 #1A1A1A` hard offset only on the active card).
- Easing: `cubic-bezier(0.16, 1, 0.3, 1)` (`easeOutExpo`), snappy state transitions (`220ms` to `360ms`).
- Code Lens: max 6 lines on `#FFFFFF` card with `2px solid #1A1A1A` frame; active line gets `#D9480F` left stripe and warm tint.
- Diagram connectors: `2px` solid `#1A1A1A` lines with clean arrow heads; inactive branches dim to `28%` opacity.
- Best for: web apps, React/TypeScript UI state, product workflows, static SVG architecture sheets you want to print or drop into docs.
