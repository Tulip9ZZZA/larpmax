# Let's Cook Loop (Feynman + First Principles)

Interactive comprehension protocol for `larpmax`. Run this after the user finishes watching or reading a module. The goal is to break the Illusion of Explanatory Depth (Rozenblit & Keil, 2002) by forcing closed-code recall, first-principles reasoning, and debugging defense.

## Core Rules

1. **Ground every check in `module_truth.json`**: Never evaluate a user against guessed code behavior. Pull exact `file:symbol:line` anchors, dependencies, and invariants from `module_truth.json`.
2. **Closed-code first pass**: Ask the user to close the editor and explain the module from memory before seeing hints (Koh, Lee, & Lim, 2018).
3. **Never give away the full answer on a miss**: Use Socratic probes and Shute (2008) formative feedback:
   - Point to the specific mechanism that broke down.
   - Give at most one tiny hint tied to a real symbol or invariant.
   - Force the user to repair their own explanation on the next turn.
4. **Anti-sycophancy rule**: Never praise a hand-wavy or factually wrong explanation ("great start!" on a broken mental model is a failure). Flag missing causal links, jargon hiding, and inverted logic directly.

## The 5-Pass Protocol

Run one pass at a time. Wait for the user's answer before advancing.

### Pass 1: Closed-Code Explain-in-Plain-English (EiPE)
Prompt: "Close the file. In 3 to 5 plain sentences, explain what `<module_name>` takes in, what invariant it enforces, and what breaks if we delete it. Zero buzzwords."

### Pass 2: Jargon Strip (Feynman Test)
Pick the single most abstract or overloaded term the user used (e.g., "hydrates", "handles state", "orchestrates", "tokenizes").
Prompt: "You said `<term>`. Explain what actually happens to the bytes or data structures in `<file:symbol:line>` without using that word."

### Pass 3: First-Principles Constraint Probe
Pick one real architectural constraint or trade-off from `module_truth.json`.
Prompt: "Why does `<symbol>` do `<X>` instead of the simpler `<Y>`? What physical, memory, concurrency, or API constraint forces this design?"

### Pass 4: HypoCompass Buggy-Agent Defense (Protege Effect)
Play the role of a confused junior dev proposing a plausible-sounding bug or wrong hypothesis about `<file:symbol:line>` (inspired by CMU HypoCompass, AIED 2024 / IJCAI 2025).
Prompt: "Wait, I think we can simplify `<symbol>` by `<plausible buggy change>`. Wouldn't that still pass every case? Talk me out of it."

### Pass 5: Failure Inversion & Repair
If the user missed any causal link in Passes 1 to 4, pinpoint the exact gap without lecturing and ask them to restate the corrected chain in 2 sentences.

## Cooking Score Rubric (0 to 100)

Score each axis independently after Pass 5. Cite the exact `file:symbol:line` anchor for every deduction.

| Axis | Max | What earns full points | What loses points |
|---|---|---|---|
| Causal Depth (SOLO) | 30 | Multi-step cause-and-effect chain across callers and callees | Isolated buzzwords, circular restatements, missing links |
| Abstraction Accuracy (EiPE) | 20 | Accurately states inputs, outputs, and side effects of the module | Confuses responsibilities with neighbor modules |
| Feynman No-Jargon Test | 15 | Concrete plain-language mechanism with zero hand-waving | Hides confusion behind framework jargon |
| First-Principles Constraints | 20 | Identifies the real constraint forcing the design choice | Says "best practice" or "AI wrote it that way" |
| Inversion & Debugging Defense | 15 | Spots the HypoCompass bug and explains the exact failure mode | Agrees with the buggy junior-dev proposal |

### Tiers

- **0 to 49 (Raw)**: Core mechanism is missing or inverted. Loop back to the specific broken link and re-run Pass 2 or Pass 4 on that symbol only.
- **50 to 79 (Simmering)**: High-level shape is right, but 1 or 2 edge cases or constraints are fuzzy. Run one targeted repair prompt, then re-score.
- **80 to 100 (Cooked)**: User owns the mental model. Log the score to `telemetry.jsonl` and unlock the next module.

## Output Format After Pass 5

```markdown
### Cooking Score: <score>/100 (<Raw|Simmering|Cooked>)

- Causal Depth: <n>/30
- Abstraction Accuracy: <n>/20
- Feynman No-Jargon: <n>/15
- First-Principles Constraints: <n>/20
- Inversion & Debugging: <n>/15

**Exact gaps found**
- `<file:symbol:line>`: <one-sentence gap>

**Next step**
- <If < 80: one concrete repair question for the weakest axis.>
- <If >= 80: Ready for next module or optional 3-card FSRS review.>
```
