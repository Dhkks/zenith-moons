---
name: roblox-quality-and-council
description: Run blind multi-agent council reviews for high-stakes Roblox decisions and score Roblox 3D models, materials, skyboxes, worlds, animations, VFX, UI, game systems, or tutorials 0-10 on weighted rubrics (minimum 8.5/10 pass bar). Use when asked for an objective second opinion, ship-readiness review, blind panel grading, rubric quality score, or pre-flight asset QA fixes.
---

# Roblox Quality and Council

Eliminate maker self-grading bias and anchoring by pairing blind multi-agent council verdicts with evidence-backed 0–10 rubric scoring (`8.5/10` pass bar) and targeted fix loops.

## When to use

- Running an objective, blind second opinion or ship-readiness verdict on hard-to-reverse Roblox decisions (economy tuning, architecture, art direction, pricing, release readiness). *(For picking a new game concept from scratch, use `roblox-concept-debate` instead.)*
- Scoring generated or built Roblox assets and systems (`model`, `material`, `sky`, `world`, `animation`, `vfx`, `ui`, `system`, `tutorial`) against hard gates and weighted criteria.
- Distilling recurring asset defects into pre-flight defaults and proven fixes across iterative build rounds.

## Rules

- **Pick the smallest council tier that fits.** Default to **Quick** (`1` blind Skeptic), escalate to **Standard** (`3` parallel blind seats, anonymized ranking) for real stakes, and use **Full** (`5` seats + `2` anonymized reviewers + `1` chair) only when explicitly requested or costly to reverse.
- **Frame neutrally and fix the rubric before answers.** Strip preferred answers and loaded phrasing, lock a 3–5 point rubric up front, and pass identical compact evidence to every blind seat.
- **8.5 / 10 minimum pass bar; never round up or self-grade.** Any failed automated hard gate caps the score at **`5.0`**. Use `1` blind reviewer during fix rounds and **3 independent blind reviewers taking per-criterion medians** for pass/fail decisions (recording spreads `>= 2`). Recompute weighted totals by formula (`10 * sum(w * pts/2) / sum(w)`).
- **Evidence beats eloquence.** Every score requires measured numbers, Studio captures, or test outputs — never descriptions of built work.
- **One targeted fix per round, max 3 rounds.** Fix the lowest-scoring, highest-weight criterion first; stop after 3 rounds if still `< 8.5`, report the blocking criterion honestly, and log every pass or fail to the project JSONL ledger.

## Workflow

1. **Choose mode and pre-flight.** For judgment calls, pick Quick/Standard/Full council tier, frame the question neutrally, and lock criteria. For asset/system grading, read the matching rubric and first-pass recipes (plus project ledger history if present) and write a 3–6 line pre-flight plan before generating or editing.
2. **Gather objective Studio evidence.** Inspect scripts with `script_read`, run numeric hard-gate probes (instance/tri/light budgets, raycast grounding, overlap/phone checks, remote validation, compile/test checks) via `execute_luau`, and capture real visual/motion evidence at game camera distance using `start_stop_play`, `screen_capture`, and `video_capture`.
3. **Run blind evaluation.** Send only the neutral prompt, rubric, calibration anchors, and real evidence (never the maker's rationale) to blind reviewer(s). Recompute `score = 10 * sum(w * pts/2) / sum(w)` to `0.1` precision (capped at `5.0` on any hard-gate failure) and show the criterion table.
4. **Apply targeted fixes (max 3 rounds).** Address only the lowest-scoring, highest-weight criterion using `multi_edit`, `execute_luau`, or asset regeneration (`generate_mesh`, `generate_texture`, `generate_material`, `upload_image`, `search_asset`, `insert_asset`), re-capture evidence, and re-score. Stop early when a Quick check agrees with solid evidence or two fix rounds yield zero delta.
5. **Log and distill.** Append one compact JSON line (first score, final score, rounds, gates failed, fixes, deltas, params) to `.quality/ledger.jsonl`, report `Score X.X/10 (first draft Y.Y, N fix rounds). Gates: pass/fail. Lowest: <criterion>. Logged.`, and distill recurring defaults/pre-empts every ~10 entries per type.

## References

- Quick/Standard/Full blind council tiers, neutral framing, five reviewer lenses, and anonymization rules: notes title="Roblox Quality and Council reference" section="Blind Multi-Agent Council Review Protocol"
- 8.5/10 scoring loop, weighted formula, 3-reviewer median noise control, JSONL ledger schema, and distillation: notes title="Roblox Quality and Council reference" section="Quality Scoring Loop Ledger and Distillation"
- Hard gates and weighted criteria for 3D models, PBR materials, skyboxes, and worlds/levels: notes title="Roblox Quality and Council reference" section="Asset Rubrics - Models Materials Skyboxes and Worlds"
- Hard gates and weighted criteria for R15 animations, VFX, UI/HUD, game systems, and tutorials/FTUE: notes title="Roblox Quality and Council reference" section="Craft Rubrics - Animations VFX UI Systems and Tutorials"
- Measured first-pass defaults, pre-empt lists, and proven fixes for models, animations, and VFX: notes title="Roblox Quality and Council reference" section="First-Pass Recipes and Proven Fixes for Models Animations and VFX"
