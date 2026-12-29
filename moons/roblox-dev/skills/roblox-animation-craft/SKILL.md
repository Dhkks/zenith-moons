---
name: roblox-animation-craft
description: Author, review, polish, and publish high-craft Roblox character, combat, locomotion, and creature animations in Studio Clip Editor, Curve Editor, Moon Animator, mocap, or Luau code. Covers game animation principles, silhouettes, timing/spacing charts, R15 run/walk/sprint/jump/idle poses and blind-panel lessons, human swing biomechanics, 60-degree blade grip and wrist limits, arm twist/pre-pronation, spec-driven move authoring, creature weight, Mixamo/CMU licensing, and numeric quality gates. Use for authoring combat swings, locomotion cycles, idles, spins, mocap cleanup, Animation Editor workflows, or animation QA reviews.
---

# Roblox Animation Craft

Author readable, biomechanically grounded Roblox locomotion, combat, creature, and code-driven animations that pass strict 60 Hz technical QA and 3-view visual review before publishing.

## When to use

- Creating or polishing R15 walks, runs, sprints, jumps, idles, sword/weapon combos, spins, or creature attacks in Studio Clip Editor, Curve Editor, Moon Animator, or Luau scripts.
- Fixing robotic timing, wrist pops, forearm twist reversals, arm-in-body or blade-through-body clipping, foot sliding, or unreadable silhouettes from behind the gameplay camera.
- Cleaning up Studio Live Animation Creator / mocap / Mixamo clips, authoring spec-driven moves in code, or running a pre-ship animation quality review and publish pass.

## Rules

- **Author for the gameplay camera (`10–20` studs behind/above) and verify from 3 views.** Always inspect behind/3/4-front (finishing side), side, and front silhouettes at `~100 px` height. Keep weapon and off-hand outside the torso silhouette, tilt cut planes diagonally, and show the flat of the blade at `Hit` even if it costs `15–30 deg` of geometric edge-lead.
- **Obey R15 biomechanical limits and the kinetic chain.** Hips lead chest (`+1` frame at `30 fps`), arm (`+2` frames; `2–4` frames hips->hand). Keep elbow as a pure `Rx` hinge (`3–146 deg`), wrist within bake limits (`70 deg` flex / `30 deg` dev / `85 deg` twist; QA `75 / 40 / 95`), limb translations `<= 0.05` studs, one forearm roll direction per cut (`<= 25 deg/frame` outside contact), and arm-aimed blades (never force a `90 deg` wrist deviation).
- **Use `CubicV2` easing (never legacy `Cubic`) and mix spacing.** Easing shapes the segment *leaving* a key (`CubicV2 In` leaving wind-up, `CubicV2 Out` leaving strike, `Linear` on `0.035–0.045 s` strikes). Never use `InOut` everywhere, never leave `>= 3` Linear arm spans `> 0.12 s` turning `> 20 deg`, and keep all segments `< 120 deg` (no exact `180 deg` turns).
- **Respect locomotion and combat timing invariants.** `WalkSpeed = 16` is a run on scale-1 R15 (`~8` frames/step); lean with the **chest** (pelvis pitch `<= 8 deg`), roll chest *toward* swing side on walks, keep entry within `90 deg` and exit within `75 deg` of idle (rest end pose), and give enemy telegraphs `>= 0.45 s` (`>= 0.5 s` bosses).
- **Pass numeric QA (`>= 80` score, `0` criticals in real `Animator`) and publish cleanly.** Never ship `RegisterKeyframeSequence` IDs; publish under the owning group, preload via `ContentProvider:PreloadAsync`, and record Mixamo/CMU provenance (games OK; never redistribute raw packs or Creator Store free models).

## Workflow

1. **Plan timing, rig, and conventions.** Verify target rig scale (`1.0x` vs `1.6x`), joint type (`Motor6D`/`AnimationConstraint`), `SwordMotor` grip (`Tool.Grip`), and reserved move names via `execute_luau` and `script_read`.
2. **Author or generate clip keyframes.** Build poses in Studio Clip/Curve Editor, clean up mocap/Mixamo, or author code/spec-driven `KeyframeSequence`s via `execute_luau` (with `CubicV2`, `KeyframeMarker`s on existing frames, `Weight = 0` top-level `HumanoidRootPart`, and `<Clip>Upper` copies).
3. **Run 60 Hz QA and 3-view visual review.** Use `execute_luau` (`Animator:StepAnimations(1/60)`) to score joint limits, pops (`> 50 deg/f` arm critical), rest flashes, arm/blade clearance, and foot slide (`<= 0.02` studs), then inspect 3/4, side, and front filmstrips with `screen_capture` and `0.25x`/`1x` playback via `start_stop_play` + `video_capture`.
4. **Publish and wire runtime data.** Publish clips under the owning group (final keyframe named `End` for default-anim replacements), export marker times to server modules via `multi_edit`, and verify live `track.Length > 0` and zero `RegisterKeyframeSequence` calls.

## References

- Clip Editor, Curve Editor, Editor IK, Moon Animator interop, and publishing/Open Cloud: notes title="Roblox Animation Craft reference" section="Clip Editor Curves Moon Animator and Publishing"
- Game animation principles, silhouettes, R15 box workarounds, and timing/spacing frame charts: notes title="Roblox Animation Craft reference" section="Principles Posing Silhouettes and Timing Charts"
- Locomotion reference numbers, blind-panel lessons, Jump/Sprint/Idle, and R15 Run key poses: notes title="Roblox Animation Craft reference" section="Locomotion Run Cycles Idles and Blind Panels"
- Combat craft, swing biomechanics, 60-deg grip/wrist limits, arm twist/pre-pronation, and spins: notes title="Roblox Animation Craft reference" section="Combat Craft Biomechanics Grip and Swings"
- Code-authored clips, spec-driven moves, creature authoring, mocap cleanup, and Mixamo licensing: notes title="Roblox Animation Craft reference" section="Code Authoring Spec Moves Creatures and Mocap"
- Animation quality standard thresholds, weighted scoring formula, and 6-gate review checklist: notes title="Roblox Animation Craft reference" section="Animation Quality Standard and Review Gates"
- 60 FPS Combat Frame Data and Snappy-Weighty Knob: notes title="Roblox Animation Craft reference" section="60 FPS Combat Frame Data and Snappy-Weighty Knob"
- R6 Combat Move Craft Weapon Grips and Reference QA: notes title="Roblox Animation Craft reference" section="R6 Combat Move Craft Weapon Grips and Reference QA"
- Frame budgets, beats of a big move, and gait phase tables for creatures: notes title="Roblox Motion Repair reference" section="Timing Budgets and Gaits"
- Human joint limits and poses that break often: notes title="Roblox Motion Repair reference" section="Human Joint Limits"

- Weapon self-stab, shake, edge-lead, saved action readback, and continuity QA scripts: notes title="Roblox Animation Polish and Combat Toolkit reference" section="Weapon Self-Stab Shake Edge-Lead and Action Readback"
