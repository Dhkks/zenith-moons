---
name: roblox-cutscene-production
description: Plan, direct, block, animate, light, wire, and review Roblox story cutscenes and awakening sequences across Blender and Roblox Studio for R15 and R6 characters. Covers narrative blocking, shot grammar and vertical FOV ranges, 180-degree geography, performance editing and A/B animatics, Blender 5 slotted-action filmset export, Studio cutscene runtimes, awakenings, manga 2D screen effects, catalog costumes, held props, Studio MCP testing traps, and blind-review rubrics. Use for cutscenes, boss intros, awakenings, camera blocking, cutscene directors, cinematics, or Studio cutscene debugging.
---

# Roblox Cutscene Production

Direct, author, wire, and verify readable Roblox story cutscenes and combat awakenings that hold up on both R15 and R6 rigs and return players cleanly to live gameplay.

## When to use

- Planning or revising a Roblox story cutscene, join intro, quest beat, boss reveal, or combat awakening sequence.
- Setting up shot coverage, camera FOV, blocking, reaction timing, or performance cuts before polishing curves in Blender or Studio.
- Wiring a Roblox cutscene runtime, triggers, replay persistence, NPC hiding, catalog costumes, held props, awakening aura/particle caps, or manga 2D screen effects.
- Debugging Studio MCP camera lockouts, unfocused 0-fps captures, `require()` isolation, or running a blind visual review.

## Rules

- **Direct dramatic change before placing cameras.** Name the audience and character knowledge delta, use playable action verbs instead of emotion labels, block characters in shared space first, and keep coverage to the minimum shots that deliver new information.
- **Author one camera idea per shot with mobile-safe framing.** Match Blender vertical `24 mm` sensor fit to Roblox vertical `FieldOfView`, keep `>= 10%` headroom, place faces inside the middle `60%` horizontally and `0.11–0.89` letterbox band vertically, keep camera `>= 0.3` studs off surfaces, and never point arms straight down the lens axis.
- **Re-author R6 independently and own root travel on one joint.** Key root translation on `LowerTorso` (R15) or `Torso` (R6), never `HumanoidRootPart`. R6 lacks elbows, knees, and waist bend—adapt meaning-bearing beats for straight-limb silhouettes and verify R6 framing and contacts separately.
- **Enforce runtime safety, budgets, and clean handback.** Cap scene IDs at `43` chars and `30 s` (`4–10 s` awakenings), key `60 fps` clips inclusively at frames `0` and `FRAMES`, drive markers from timestamps, never let clients choose awakening anchors, ease camera return over `0.55 s`, and test normal end, skip, and death recovery on both R15 and R6.
- **Separate authoring, presentation, and Studio MCP probe calls.** Keep Blender presentation lighting in a separate script/file from exportable scene builds, trigger runtime play/forget via `BindableFunction` instead of `require()`, never leave an `execute_luau` call open across scene start/skip (camera-reset trap), and certify timing from continuous moving playback rather than static stills.

## Workflow

1. **Write brief, knowledge delta, and blocking.** Define scene intention, shot list, sound/subtitle timing, and reaction exit conditions; inspect target map geometry, anchors, and existing cutscene modules with `script_read` and `execute_luau`.
2. **Block in Blender or Studio and test A/B cuts.** Match Roblox vertical FOV (`24 mm` vertical sensor), block whole-scene motion at `60 fps` (inclusive `0..FRAMES`), verify contacts and R6 body-only silhouettes, and compare held vs cut animatics before polishing curves.
3. **Wire runtime, costumes, lighting, and FX in Studio.** Install or edit scene modules via `multi_edit` (chunked `<= 60 KB` if staging via `execute_luau`), insert or build catalog outfits (`HumanoidDescription`), held props (`GripAttachment`), and 3-point set lights (`insert_asset` / `search_asset` / `upload_image` / `generate_texture` as needed).
4. **Verify live playback on R15 and R6.** Click and focus the Play viewport via `start_stop_play`, trigger playback through `BindableFunction` in `execute_luau` (forgetting `saved` DataStore state between runs), inspect framing and motion with `screen_capture` and `video_capture`, and check normal end, skip, death recovery, and `ReducedMotionEnabled`.
5. **Run blind review and ship.** Score continuous R15 and R6 playback against hard gates and weighted criteria (`>= 8.5` median, max `3` fix rounds), fixing timing/weight and readability issues before publishing uploaded animation asset IDs.

## References

- Narrative blocking, shot grammar, vertical FOV ranges, safe framing, and 180-degree geography: notes title="Roblox Cutscene Production reference" section="Narrative Direction Blocking Coverage and Geography"
- Performance editing, 60 fps acting/reaction pacing, A/B animatics, reference PTS timing, and handback: notes title="Roblox Cutscene Production reference" section="Performance Editing Pacing Acting and Gameplay Handback"
- Blender 5 cutscene filmset contract, 24 mm vertical FOV, presentation split, and R15/R6 rig bridge: notes title="Roblox Cutscene Production reference" section="Blender Cutscene Filmset Export and Rig Bridge"
- Cutscene runtime schema, triggers, awakenings, manga 2D FX, costumes, held props, and limits: notes title="Roblox Cutscene Production reference" section="Roblox Cutscene Runtime Awakenings and Manga 2D FX"
- Studio MCP capture/camera traps, GateGuard 3-point lights and postmortem, and blind-review rubric: notes title="Roblox Cutscene Production reference" section="Studio MCP Cutscene Testing Capture and Blind Review"

- Automated Blender frame/floating audit and Rec.709 look-drift gate: notes title="Roblox Cutscene Production reference" section="Automated Frame Audit and Look-Drift Gate"
