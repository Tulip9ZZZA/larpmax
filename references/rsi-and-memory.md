# RSI Telemetry, Diary Memory, and Agentic Discipline

How `larpmax` stays cheap on tokens, avoids multi-agent bloat, and turns comprehension gaps into sharper future modules.

## 1. Minimal Agent Topology & Token Economy

- **1 Orchestrator, 1 ephemeral Worker, 1 optional Advisor**: One orchestrator runs the 4-stage pipeline and logs decisions. Spawn an ephemeral worker only for bounded per-module generation. Never run a 10-agent committee or wrap local file reads in an MCP server (direct file reads + `scripts/repo_mapper.py` cost zero tokens).
- **Model routing**: Use deterministic Python/Node scripts for repo mapping, SSML export, citation verification, and de-slop checks. Use fast/cheap models for narration cleanup or flashcard formatting. Reserve frontier models for first-principles architecture synthesis and the Let's Cook oral exam.
- **Risk-based module priority**: Start with the critical path (state mutations, auth, concurrency, core algorithms, error handling). Skip trivial config or boilerplate glue unless requested.

## 2. Plain Markdown Diary (`.larpmax/diary.md`) + Telemetry (`.larpmax/telemetry.jsonl`)

Skip graph databases and fancy knowledge graphs. Keep two plain files:

1. **`.larpmax/diary.md` (prunable AI diary)**: Short bullet notes recording what modules were mastered, what analogies worked, what misconceptions came up, and what to re-check after context compaction. Prune outdated or wrong notes immediately.
2. **`.larpmax/telemetry.jsonl` (structured failure log)**: Appended automatically by `python3 scripts/larpmax.py cook`:

```json
{
  "timestamp": "2026-12-28T18:00:00Z",
  "repo": "larpmax",
  "module_id": "mod-01-scripts",
  "precheck_caught": true,
  "flags": ["missing_ground_truth:ast,line"],
  "tier_hint": "Raw"
}
```

### RSI Loop & Stop Conditions
Before generating the next module, profile `.larpmax/telemetry.jsonl` for the highest-impact comprehension bottleneck:
- If `missing_ground_truth` or `first_principles_constraints` repeats, add a dedicated "Why Not the Naive Way?" beat to the next `scene.html`.
- If `unpacked_jargon` or `framework_or_ai_excuse` repeats, open Pass 2 of Let's Cook with a concrete memory/data-structure trace.
- **Stop conditions**:
  1. Cooking Score >= 80 (Cooked): mark module mastered in `.larpmax/diary.md` and advance.
  2. 3 failed repair rounds on the same symbol: stop looping, split that symbol into a 2-minute micro-module, and escalate to the user.
  3. Time or token budget reached: write a 3-line summary to `.larpmax/diary.md` and exit cleanly.

## 3. Interactive Study Lab & Adaptive Neuro-Cognitive RSI Loop

Pair each module with `templates/study-lab.html` (physical 3D-flip FSRS flashcards + one-shot Schulte Block Model quiz + `larpmax.rsi.v1` JSON export) and ingest results via `python3 scripts/larpmax.py ingest study_result.json`.

When the user asks for another round of flashcards, a harder quiz, or another Let's Cook pass, adapt strictly from `.larpmax/telemetry.jsonl` and `.larpmax/diary.md`:
- **Desirable difficulty on weak anchors**: Never repeat the exact same multiple-choice question verbatim. Re-probe `missed_anchors` and `Again`/`Hard` cards from a fresh diagnostic angle (trace state, predict failure, or patch a buggy snippet).
- **Progressive Bloom / Schulte escalation**: Once an anchor clears `>= 80%` (`Good`/`Easy`), raise the next round from **Atom/Block** recall to **Relation/Invariant** ("what breaks if this lock or check is removed?") and **Macro/Adversarial** transfer ("redesign this contract for a new constraint").
- **70/30 interleaved spacing**: Build every follow-up deck and quiz with 70% current-level/weak anchors and 30% interleaved anchors from earlier mastered levels so prior foundations do not decay.
- **Recursive level drill-down**: If a user wants deeper mastery inside any level (for example Level 1.1 on `FileRecord` inodes or Level 1.2 on TOCTOU `CoreError`), split that level into a focused 10-to-15-minute sub-module and run the same Study Lab + Let's Cook cycle.

## 4. Workflow Stack Compatibility (GStack / MStack / AStack)

- **GStack (build & ship loop)**: Build fast with AI, then run `larpmax` on the critical path before merging.
- **MStack (deep modules & TDD)**: `repo_mapper.py` extracts class methods and module seams directly so deep-module boundaries appear in `architecture.svg`.
- **AStack / LLM Wiki**: Copy mastered module notes from `.larpmax/diary.md` into your repo wiki (`docs/mental-models/<module>.md`) with verified `file:symbol:line` citations.
