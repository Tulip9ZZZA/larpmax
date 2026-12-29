# Style 3: Chalkboard Proof

Distraction-free dark slate classroom board with chalk-white ink and pale-yellow chalk highlights. Designed for first-principles mental models, math, and Feynman derivations.

## Cognitive fit (Mayer principles)

- Coherence: Flat matte slate (`#1A2B24`) evokes a physical blackboard with zero UI chrome, zero glossy cards, and zero stock icons.
- Signaling: Core invariants and active causal steps appear in chalk yellow (`#FDE68A`); secondary derivations stay in chalk white (`#F3F4F6`) or muted sage (`#9CAFA6`).
- Contiguity: Step-by-step progressive reveal writes one idea at a time next to the exact invariant or code line it explains.

## Palette & typography tokens

```css
:root[data-style="chalk"] {
  --bg: #1A2B24;
  --surface: #21352D;
  --surface-2: #15231D;
  --ink: #F3F4F6;
  --muted: #9CAFA6;
  --accent: #FDE68A;
  --accent-soft: rgba(253, 230, 138, 0.14);
  --danger: #FCA5A5;
  --border: #4A665A;
  --font-sans: "STIX Two Text", "Lora", Georgia, serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --radius: 4px;
  --stroke-w: 2px;
}
```

## Motion & layout rules

- Background: flat `#1A2B24` matte slate. Use dashed reference lines (`stroke-dasharray="6 4"`) for boundaries, invariants, and proof steps.
- Easing: `cubic-bezier(0.22, 1, 0.36, 1)` for smooth chalk-stroke reveals (`stroke-dashoffset`).
- Code Lens: max 6 lines in `22px` monospace inside a dashed `#4A665A` frame; active line gets `#FDE68A` left bar and soft chalk highlight.
- Diagram connectors: `2px` crisp lines with dashed auxiliary edges for invariants or failure paths.
- Best for: algorithms, cryptography, database internals, ML math, first-principles system proofs.
