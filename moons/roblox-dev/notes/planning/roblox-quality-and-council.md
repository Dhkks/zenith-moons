---
title: Roblox Quality and Council reference
---

<!-- tldr:start -->
Blind multi-agent council review and 0-10 Roblox quality scoring reference: Quick/Standard/Full blind council tiers and 5 lenses, LEARN->GENERATE->SCORE->FIX->LOG loop with 8.5/10 pass bar, hard-gate 5.0 cap, 3-reviewer per-criterion median control, JSONL ledger and distillation, complete hard gates and weighted criteria tables for all 9 rubrics (model, material, sky, world, animation, vfx, ui, system, tutorial), and measured first-pass recipes and proven fixes for models, animations, and VFX.
<!-- tldr:end -->

## Blind Multi-Agent Council Review Protocol

A single agent anchors on its first idea, agrees with the user, and grades its own work generously. Blind multi-agent review removes those biases structurally — always choose the smallest tier that fits and state which tier ran.

### Tier Selection
| Tier | When to use | Cost | Protocol |
|---|---|---|---|
| **Quick** (default) | Comparing 2–3 options, reviewing one asset/screenshot set, "is this good?" | `1` agent | Write your private answer first. Spawn 1 blind **Skeptic** reviewer with the framed question, rubric, and evidence (hidden from your answer). Reconcile: where they disagree, evidence wins. Report verdict, strongest objection, and whether it changed your answer. |
| **Standard** | Economy numbers, art direction, launch readiness, hard-to-undo architecture | `3` agents | Spawn 3 blind seats in parallel with distinct lenses. Shuffle/anonymize answers as `A, B, C`, score against the rubric on content (not length), and report score table, verdict, dissent, and confidence. |
| **Full** | User explicitly asks, or costly-to-reverse decision (live pricing, public release) | `5 + 2 + 1` | All 5 blind seats, plus 2 fresh blind reviewers scoring anonymized answers (each names the best point of its lowest-ranked answer and worst flaw of its highest), plus 1 chair to synthesize. |

Escalate one tier only when the lower tier returns split or low-confidence. Stop early if Quick agrees with solid evidence.

### Neutral Framing, Evidence Pack, and Five Lenses
- **Frame neutrally:** Strip user leanings and loaded wording (*"isn't X better?"* -> *"compare X and Y"*).
- **Lock rubric before answers:** Fix 3–5 criteria up front (e.g., player experience, correctness/security, performance, build cost, game fit).
- **Compact shared evidence pack:** Pass identical artifacts to every seat — real scripts via `script_read`, numeric probes via `execute_luau`, and viewport images via `screen_capture` / `video_capture`, plus only the 2–3 most relevant checklist excerpts (never whole folders). Built work is judged from real artifacts, never prose descriptions.
- **Five lenses:**
  1. **Player Advocate:** Fun, clarity, onboarding, a 12-year-old on a phone.
  2. **Systems Engineer:** Correctness, security, performance, data safety.
  3. **Art Director:** Visual quality, readability, cohesion (world, UI, models).
  4. **Producer:** Scope, cost, risk, what to cut.
  5. **Skeptic (always included):** Assumes the obvious answer is wrong.
- **Rules & limits:** Evidence backed by Roblox docs or measurements beats eloquence. Because seats share a model family, blind review reduces bias without eliminating it — real playtest data and Roblox docs always override.

## Quality Scoring Loop Ledger and Distillation

Bar: **`8.5 / 10` minimum**. Anything below `8.5` is a draft — never round up, never call `< 8.5` done.

### Five-Step Loop (`LEARN -> GENERATE -> SCORE -> FIX -> LOG`)
1. **Learn & Pre-Flight:** Read the asset type's shipped defaults/proven fixes and grep the project ledger (`.quality/ledger.jsonl`) for the same `type`: distilled recipes, 3 most recent entries scoring `>= 8.5`, and repeated first-draft misses. Write a mandatory **3–6 line pre-flight plan** naming starting defaults and avoided pitfalls.
2. **Score with Rubric:**
   - **Hard gates** (automated pass/fail): **any single gate failure caps the final score at `5.0`** regardless of criteria scores.
   - **Weighted criteria** (each scored `0`, `1`, or `2` with concrete evidence):
     `score = 10 * sum(weight * points / 2) / sum(weight)`, rounded to `0.1`. Always recompute arithmetic yourself from evidence lines (reviewers occasionally mis-sum).
   - **Bias & noise control:** Measured criteria use exact numbers. Judged criteria (look, feel, clarity) use blind reviewers who are not the maker. Use **1 blind reviewer** during fix rounds (cheap, directional) and **3 independent blind reviewers taking the per-criterion median** for final pass/fail (single reviewers swing `~1–2` points). Record any criterion where reviewers disagree by `>= 2` points and re-check against evidence. Supply 1–2 ledger calibration anchors (one passing, one failing) so `8.5` stays consistent.
3. **Fix Efficiently (Max 3 Rounds):** Fix only the **lowest-scoring, highest-weight** criterion per round using proven fixes; avoid full regeneration unless a hard gate makes the draft unsalvageable. If 2 consecutive rounds yield `0` delta on a criterion, change method instead of tweaking. After 3 rounds still `< 8.5`, stop, report blocking criterion and needed decision/asset, and log it.
4. **Log Every Run (Pass or Fail):** Append one compact JSON line to `.quality/ledger.jsonl`:
```json
{"date":"2026-10-28","type":"model","name":"Crate_Wood_A","first_score":7.8,"final_score":9.2,"rounds":2,"gates_failed_first":["A6"],"low_criteria_first":["V4 edge treatment"],"fixes":[{"criterion":"V4","fix":"bevel 0.08->0.15, 1 seg, harden normals","delta":0.9}],"params":{"style":"soft","bevel":0.15,"tris":44},"notes":"weighted normals fixed shading"}
```
5. **Distill (every ~10 entries per type):** Summarize into `.quality/recipes.md` (`< 60` lines/type): winning defaults (`>= 8.5`), pre-empt list (failed first try in `>= 30%` of runs), proven fixes (positive delta seen `>= 2` times), and average first score / rounds. Delete advice contradicted by newer data.
- **Exact reporting format:** `Score 9.2/10 (first draft 7.8, 2 fix rounds). Gates: pass. Lowest: V6 palette 1/2. Logged.`

## Asset Rubrics - Models Materials Skyboxes and Worlds

All criteria score `0 / 1 / 2`; pass bar `8.5 / 10`; any failed hard gate caps score at `5.0`.

### 3D Model (`type: model`, weights sum = 15)
- **Hard gates (A1–A18):** `A1` tris within class ceiling (hard max `20,000`); `A2` watertight (unless foliage card); `A3` outward consistent normals; `A4` zero n-gons; `A5` zero loose/degenerate geometry; `A6` transforms applied; `A7` sane stud size; `A8` single UV map inside `0–1`; `A10` 1 material/object; `A12` documented placement origin; `A15` design symmetry error `<= 1%` of size; `A16` centered features within `2%` and seated with no floating gap; `A17` zero self-intersections inside one shell; `A18` clean planar caps/shading.
- **Review order:** (1) Correctness (symmetry/centering/seating — visible fail caps `V1/V3/V5` at `1`), (2) Close-up surface artifacts (visible artifact caps `V5` at `1`), (3) Style.
- **Criteria:** `V1` Silhouette at 64px all angles (`W=3`), `V2` Big/medium/small hierarchy (`2`), `V3` Proportion fits style (`2`), `V4` Edge treatment (`2`), `V5` Clean shading (`2`), `V6` Palette 2–3 colors + value contrast (`1`), `V7` Geometry economy vs target (`1`), `V8` Matches kit (`1`), `V9` Studio-ready flags/collision/white color for vertex colors (`1`).
- **Evidence:** Gate report, 4 views (front, 3/4, top, silhouette) + feature close-ups via `screen_capture` or renders, tri count.

### PBR Material (`type: material`, weights sum = 12)
- **Hard gates (G1–G6):** `G1` Separate `1024x1024` PNGs (`Color`, `Color_Neutral`, `Normal`, `Roughness`, `Metalness`); `G2` Seamless tiling: wrap-diff ratio `<= 1.25` both axes AND UV `+(0.5, 0.5)` shift-proof mean abs diff `<= 0.004`; `G3` Tangent-space OpenGL (`+Y` up) normal: mean XY within `0.03` of `0.5`, mean Z `> 0.75`; `G4` No baked directional light in Color (`|corr(lum, normX/Y)| < 0.25`); `G5` Dielectric albedo `p1 >= 28` & `p99 <= 242` sRGB (`250` decals), binary metalness (`0.15–0.85` pixels `<= 6%`), metal albedo `>= 110`, roughness min `>= 0.02` in family range; `G6` Non-degenerate (Color lum std `> 3`, non-flat normal).
- **Criteria:** `M1` Readability at game distance (`W=3`), `M2` Palette discipline (`2`), `M3` Normal strength/shape (`2`), `M4` Tiling invisibility on 3x3 ground (`2`, visible seam caps at `0`, hot spot caps at `1`), `M5` Recolorable `Color_Neutral` mean `0.65–0.8` & p5–p95 `>= 0.15` (`1`, measured), `M6` Family variety (`1`), `M7` Accurate PBR behavior (`1`).

### Skybox + Lighting (`type: sky`, weights sum = 11)
- **Hard gates (S1–S5):** `S1` Six `1024x1024` RGB faces (`SkyBk/Dn/Ft/Lf/Rt/Up.png`, Roblox Y-up, `Ft=-Z`); `S2` All 12 cube seams ratio `<= 1.6` (with `+0.0015` floor); `S3` Pole-pinch ratio (`r=0.04..0.08` vs `0.2..0.3` on 2x-downsampled Up/Dn) `<= 2.5`; `S4` One sun (`CelestialBodiesShown = false` iff disc painted); `S5` Valid `lighting.json` (`Atmosphere.Density 0.2–0.7`, `Haze 0–3`, `Brightness 0–4`, non-black night ambient).
- **Criteria:** `K1` Mood readability (`W=3`), `K2` Color harmony (`2`), `K3` Horizon clarity (`2`), `K4` Stylized clouds/features (`2`), `K5` Lighting match (`Atmosphere.Color` within `25` RGB of horizon, `1`), `K6` Family variety (`1`).

### World / Zone / Level (`type: world`, weights sum = 12)
- **Hard gates:** Zero floating/buried props (raycast-checked via `execute_luau`), no unintended overlaps; walkable main path & safe spawn; static parts `Anchored = true`, decor `CanCollide = false`; within device part/tri/light budgets.
- **Criteria:** `W1` Composition & focal point from player view (`W=3`), `W2` Navigation readability (`3`), `W3` Style cohesion (`2`), `W4` Lighting/atmosphere mood (`2`), `W5` Balanced detail density (`1`), `W6` Scale vs R15 avatar (`1`). Evidence: spawn, main path, overview `screen_capture` + `execute_luau` counts.

## Craft Rubrics - Animations VFX UI Systems and Tutorials

All criteria score `0 / 1 / 2`; pass bar `8.5 / 10`; any failed hard gate caps score at `5.0`.

### R15 Animation Clip (`type: animation`, weights sum = 15)
- **Hard gates:** Planted foot slide `< 0.02` studs; `ik_unreachable_max_studs == 0`; `motor6d_fk_check_max_err_studs == 0`; body overlap `<= 0.05` studs; authored blade key error (`blade_err_max_deg`) `< 5` deg; loops have frame 0 == last frame & priority set; weapon arm twist `<= 25 deg/frame` outside `Hit-1..Hit+2` and `0` roll reversals inside `TrailOn-3..TrailOff`.
- **Criteria:** `P1` Key pose silhouettes in 3/4 + side (`W=3`), `P2` Timing & spacing eases/holds/snaps (`3`), `P3` Anticipation -> action -> follow-through (`2`), `P4` Weight/balance (`2`), `P5` Overlap & curved arcs (`2`), `P6` Contact/edge lead/hit sell (`2`), `P7` Gameplay fit/markers/camera distance (`1`). Evidence: QA metrics JSON + contact sheet + `video_capture`.

### VFX (`type: vfx`, weights sum = 13)
- **Hard gates:** Clean self-destruction (no instance/connection leaks); bursts use `:Emit()`, not left-enabled emitters; mobile particle/light counts within budget; zero invented asset IDs.
- **Criteria:** `X1` Readability at game distance (`W=3`), `X2` Timing layers flash -> main -> secondary -> fade (`3`), `X3` Color/value core-to-edge + dark contrast (`2`), `X4` Motion quality drag/non-linear curves (`2`), `X5` Gameplay/marker/audio sync (`1`), `X6` Frontal attack arc within `+-100 deg` of `LookVector`, forward-biased debris (`2`; radials/auras/dashes score `2` unless reading behind caster; recompute legacy 11-weight scores with `X6`).

### UI Screen / HUD (`type: ui`, weights sum = 12)
- **Hard gates:** Zero clipping/off-screen at phone (`~375px`), tablet, PC via `screen_capture`/`execute_luau`; respects safe areas/notch; every button reachable and `>= 44px` on phone; zero overlaps or text overflow; gamepad/keyboard nav works if supported.
- **Criteria:** `U1` 3-second clarity (`W=3`), `U2` Visual hierarchy (`2`), `U3` Design-system consistency (`2`), `U4` Motion & audio feedback (`2`), `U5` Contrast & phone readability (`2`), `U6` Performance/pooled lists (`1`).

### Game System / Luau Code (`type: system`, weights sum = 12)
- **Hard gates:** Zero Studio Output errors / tests pass; server-authoritative remotes (type/range/rate checked, never trust client for currency/damage/ownership); `pcall`+retry+session lock+`BindToClose` saves & idempotent `ProcessReceipt`; paid random items show odds and fail-closed `PolicyService`; zero deprecated `wait`/`spawn`/`delay` or unbounded loops.
- **Criteria:** `S1` Edge cases rejoin/leave/double-click/lag (`W=3`), `S2` Security beyond gates (`3`), `S3` Performance/cleanup/mobile (`2`), `S4` Clean typed modular structure (`2`), `S5` Complete player feedback (`1`), `S6` Testable without publishing (`1`).

### Tutorial / FTUE (`type: tutorial`, weights sum = 19)
- **Hard gates:** Zero errors on fresh account across phone (`~375px`), PC, gamepad; server decides progress/rewards (client reports UI-only non-paying steps); progress saved per step ID (rejoin resumes, failed load never restarts); Skip exists (immediate for returning players) leaving identical post-tutorial state with one-time rewards; no purchase prompt or `> 5s` unskippable cutscene; social play never blocked.
- **Criteria:** `T1` Time to first meaningful action (`< 20s = 2`, `20–45s = 1`, `> 45s = 0`, `W=3`), `T2` Teach by doing `<= 8` words/step (`3`), `T3` First reward `< 60s`, every step pays (`3`), `T4` One pointer/goal, adaptive hints (`2`), `T5` Progressive HUD + next goal (`2`), `T6` Device glyphs/safe areas/44px/Reduced Motion (`2`), `T7` Robust to death/rejoin/step renames (`2`), `T8` Versioned per-step funnel (`1`), `T9` Genre fit (`1`).

## First-Pass Recipes and Proven Fixes for Models Animations and VFX

### 3D Models (Measured Defaults & Fixes)
- **Defaults:** `1` Blender unit = `1` stud (R15 ~`5` studs, doors `3.6–4 x 7.5–8`, storey `10–12`, walls `1–1.4`). Block out big -> medium -> small and inspect silhouette before detail. Soft bevel = `1` segment at `2–5%` of smallest dimension (`<= 1/3` thinnest part) + harden normals + Weighted Normal + Triangulate (`min_vertices=5`, keep custom normals) to fix `A4` n-gons. Palette: `2–3` values of 1 hue + `1` accent + ink dark on clean edge-loop borders (`corner` paint for smooth gradients). Origins: `bottom` floor, `back` wall, `corner` modular. Export GLB with `export_apply=True`, active vertex colors (`MeshPart.Color = white`), single color attribute. Set Workbench `view_transform = "Standard"` (not AgX) when previewing vertex-color hexes.
- **Proven fixes:**
  - *Symmetry/seating (`A15/A16`):* Half + mirror (icospheres are asymmetric — use even-n rings); snap every mirror boundary vertex to `x = 0`; build accents from parent rim vertices offset `0.02` so cleanup does not weld shells; inset modular touching corners `6e-4` studs and split overlapping end planes to prevent z-fighting.
  - *Caps & sweeps (`A17/A18`):* Inset sharp outline *before* rounding; use ear-clip fill for concave caps; keep sweep profiles strictly ordered; end tips with a sqrt dome (no flat min-width clamp).
  - *Faceting (`V5`):* Hero curves & small round pommels need `20–24` radial steps (or intentionally design 6/8-sided chamfered shapes); mark `edge.smooth = False` by angle in bmesh before headless WeightedNormal.
  - *Creatures:* Avoid voxel-remesh + decimate for smooth stylized creatures (cavity shading exposes triangle facets even with exact normals, and Blender Decimate locks `0` weights — use `0.4..1.0` weights or design a fused quad cage + subsurf / QuadriFlow from a locked side+front sheet). Fade eye AO near lenses; splay fins past head silhouette.

### R15 Animations (Measured Defaults & Fixes)
- **Defaults:** Key windup/contact/follow-through silhouettes in 3/4 + side before in-betweens; mix eases (`launch`, `snap`, `flat` holds, `smooth` recovery — never linear/all-smooth); overlap head/off-arm `+2f`, forearm/hand `+1f` (locomotion shoulder `+1`, elbow `+2`, hand `+3`); plant feet with IK; author arm targets in **torso space**; rotate torso into swings so hands stay `>= 1.2` studs from own shoulder and never cross the chest.
- **Pre-empt & fixes:**
  - *Wrist/blade cone:* Blade sits `25–75` deg off shoulder-to-hand line on thumb side (`60` deg grip, ulnar `38` / radial `20`); rotate character-space blades with body lean pitch.
  - *Arm twist:* Plan forearm pronation & elbow swivel **per frame** (one roll direction per segment) with minimal keys inside 3–5f strikes; pre-pronate in windup to eliminate 1-frame wrist pops.
  - *Edge lead via grip roll:* Roll handle `+45` deg (`Tool.Grip = CFrame.fromEulerAnglesYXZ(math.rad(30), math.rad(-45), 0)`), restoring per-clip `GRIP_ROLL` after playback. Prioritize **blade readability** from the 3/4 game camera (showing flat beats an invisible edge-on cut).
  - *Locomotion & posture:* Pelvis forward pitch `<= 8` deg (lean with chest); head yaw `<= 36–40` deg vs chest; arm abduction `<= 100` deg; `WalkSpeed 16` = run (`8 f/step`), classic walk = `12 f/step` (contact f0 / down f2 / passing f6 / up f10, `5.5` studs/s scaled via `AdjustSpeed`), chest counter-yaw `+-20` deg opens side-view torso ~60%; idle needs 4–5s for 2 clear 3/4 silhouettes; spins/flips key `Root` every frame with `AutoRotate = false` and shift HRP by `end_offset_studs` after backflips.

### VFX (Measured Defaults & Fixes)
- **Defaults:** Slashes strictly frontal (`+-100` deg of `LookVector`, arcs `120–200` deg); no weapon `Trail` on spins/stabs; every frame has saturated dark ink (blue-black, never muddy grey), element body, thin white-hot core, and `<= 1` accent hue; flash is small (`~0.6x`), `1–2` frames, `1` frame after contact at blade head; release bursts bias forward away from caster; effect lights sit above/behind at low power (never tint shins/body).
- **Grandeur without clutter:** Silhouette fails long before the `900` PC / `360` mobile particle caps (`~150` particles already buried a spin silhouette). Escalate a few layers per repeat, cut/shrink one layer for each added, keep `<= 1` growing ground/vortex element, cross-fade hi-seg meshes instead of flipbook cards on big arcs, vary/fade smoke fast, and lower `Beam` brightness so bloom does not fatten hairline streaks.
- **Cast-to-explosion template:** Charge tight (`~45%` height, tight spiraling motes) -> whip throw (hips lead, planted foot flat) -> readable projectile (white core, faceted body, rim+glints, visible until contact) -> impact flash 1 frame later at `0.6x` + forward/camera-biased chunky clusters + crackled ground ring expanding with ease-out.
