# AI Video Deslop Profile for larpmax

Project-level decontamination config adapted from `ai-video-deslop` v1.0 for `larpmax` 16:9 technical explainers and interactive Study Labs.

```yaml
profile:
  name: larpmax-explainer
  platform: horizontal-169
  language: auto
  genre: tutorial

safe_zones:
  use_platform_preset: true   # 5% all edges, title-safe 90% center

typography:
  max_line_chars: 48          # 22-32 for Thai/CJK no-space scripts
  protect_combining_marks: auto
  font_budget: 2

motion:
  easing: cubic-bezier(0.16, 1, 0.3, 1)
  hard_cuts_only: true
  camera_never_static: true   # continuous subtle camera push + traveling data packets

audio:
  allowed_sfx: [tactile-click, sub-thump, room-tone, silence]
  banned_sfx: [whoosh, pop, ding, swoosh, applause, laugh-track]
  music_beds: forbidden

captions:
  karaoke_highlighting: banned   # phrase-level timed sync + 1 focal highlight word max
  duplicate_subtitles: banned

rules:
  disabled: []
  enabled_extra: [S15]

routes:
  claims: scripts/verify_citations.py
```

## Active Purge Rules (S1 to S15)

- **S1 / S2 / S3**: Zero progress counters (`1/7`, `STEP 01`), zero meta-labels/intro bumpers, zero production chrome inside export frames.
- **S4**: Zero decorative box-shadow plaques or nested border bloat. Typography, hairline dividers, and negative space carry hierarchy.
- **S5 / S6**: Timed phrase-level auto-captions synced to voiceover timestamps with at most 1 focal accent phrase; zero karaoke word-hopping.
- **S7**: Zero `linear` timing or gimmick bounce/shake/spin. Use `easeOutExpo` (`cubic-bezier(0.16, 1, 0.3, 1)`), continuous subtle camera push into the active node, and traveling SVG data packets along active edges.
- **S8 / S9 / S14**: Zero cheap SFX, zero fake audio waveforms/EQ bars, zero per-frame `feTurbulence` filters.
- **S13 (ROUTE)**: Never invent code symbols or statistics. Route all code claims through `scripts/verify_citations.py`.
- **S15**: Frame 0 starts directly on value (zero dead intro seconds).
