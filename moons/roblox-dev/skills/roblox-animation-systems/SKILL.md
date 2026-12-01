---
name: roblox-animation-systems
description: Architect complete Roblox gameplay animation systems including custom locomotion controllers, melee combat combos, stance and charge moves, ability kits, hit reactions and catch-up hit-stop, equip flourishes and energy ignition, enemy and boss attribute protocols, first-person viewmodels, mounts, emotes, additive/scriptable cutscenes, cinematic ultimates, and marker-synced VFX/audio timing. Use for combat combos, locomotion controllers, ability kits, boss phases, FPS viewmodels, mounts, emotes, hit-stop, or cutscene/ultimate pipelines.
---

# Roblox Animation Systems

Design cohesive, server-authoritative, multiplayer-safe Roblox gameplay animation systems where locomotion, combat, abilities, enemies, mounts, viewmodels, cameras, and VFX coordinate cleanly without fighting over priorities, clocks, or camera control.

## When to use

- Building a custom locomotion controller (`sense -> decide -> apply`), melee combo chain, stance/charge move, or multi-weapon ability kit architecture.
- Wiring server-driven enemy/boss animation state protocols, directional flinches, catch-up hit-stop, guard/parry windows, equip flourishes, mounts, emotes, or first-person viewmodels.
- Coordinating additive camera FX, Scriptable caster-only cutscenes, ultimate anchor contracts, and marker-synced VFX/audio timing with `ReducedMotionEnabled` support.

## Rules

- **Enforce one priority and attribute contract across every system.** Keep default `Animate` alive at `Core`/`Idle` for rare states (`Climbing`/`Swimming`/`Seated`/`Ragdoll`/`PlatformStanding`), run custom locomotion at `Movement`, keep weapon Carry and basic swings/guard at `Action` (never `Action2`—flourishes cancel on `Action2+`), run flourishes and weapon-part clips at `Action2`, stances/reactions at `Action3`, and abilities at `Action4`. Arbitrate body ownership with explicit character attributes (`KitControl`, `FlourishLocal`, `GuardingLocal`, `Dashing`, `CutsceneLock`, `BladeUnheld`).
- **Keep server truth data-driven and clock-aligned.** Never load enemy clips on the server or trust client hit/charge durations. Replicate enemy state via Model attributes writing `AnimT = workspace:GetServerTimeNow()` **last**, schedule ability hits on server at `marker - 0.06 s` from exported tables, validate charge duration server-side, and use catch-up hit-stop (`0.12x` for `d`, then `1.88x` for `d`) so wall-clock VFX and body tracks never drift.
- **Prevent double-firing, camera drift, and stuck cutscenes.** Tag upper-body duplicate clips (`KitUpper = true`) so VFX/marker listeners skip them. Use an undo/redo camera binding (`Camera - 1` / `Camera + 1`) for additive FX, give FOV a single owner, never steal onlooker cameras, and wire mandatory exit hooks (`Died`, `CharacterRemoving`, watchdog) on every `Scriptable` cutscene.
- **Respect gameplay budgets and accessibility.** Keep weapon kit folders `<= 2,500` instances, avoid reserved flat-folder names (`Attack`, `Origin`, `FX`, `LocalCast`, `Moves`, `ItemRig`), honor `GuiService.ReducedMotionEnabled` across camera FX, hit-stop, and viewmodel bob, and enforce boss telegraph floors (`(Hit - Tele) / speed >= 0.5 s` in every phase).

## Workflow

1. **Audit priorities, attributes, and data tables.** Use `script_read` and `execute_luau` to inspect existing locomotion, combat, enemy, and camera scripts, verify `MoveTimes`/`MoveBeats` match clip markers, and confirm zero `RegisterKeyframeSequence` calls or reserved-name collisions.
2. **Implement system controllers cleanly.** Use `multi_edit` to build pure `sense -> decide -> apply` locomotion, token-guarded combo/stance/flourish state machines, `AnimT`-last enemy state clients, `Camera + 2` FPS viewmodels, or undo/redo camera FX stacks.
3. **Wire VFX, audio peak alignment, and guardrails.** Connect `Trail:Clear()` / slash crescents, `claim()` VFX deduplication, beat-minus-peak audio scheduling, `KitGuard` server validation, and `Scriptable` cutscene watchdogs.
4. **Verify multiplayer timing and edge cases.** Run `start_stop_play` with `video_capture` and `screen_capture` to verify gait phase preservation, upper-body attack blending, catch-up hit-stop sync, mount dismount cleanup, viewmodel wall avoidance, and cutscene abort recovery on death.

## References

- Custom locomotion controller, universal gait bands, phase preservation, and Carry/fidgets: notes title="Roblox Animation Systems reference" section="Locomotion Controller and Gait Architecture"
- Weapon hand conventions, combo chains, input buffering, server hit timing, and stance/charge moves: notes title="Roblox Animation Systems reference" section="Weapon Combat Combos and Stance Charge Moves"
- Ability kit registry, KitGuard, hit reaction ladder, catch-up hit-stop, guard/parry, and flourishes: notes title="Roblox Animation Systems reference" section="Ability Kits Hit Reactions and Equip Flourishes"
- Enemy attribute state protocol, late-join/death hold, ground-fit, and boss phase/telegraph rules: notes title="Roblox Animation Systems reference" section="Enemy NPC and Boss Animation Protocols"
- First-person viewmodels (sway/bob/ADS/wall-clip), mount architectures, and custom/synced emotes: notes title="Roblox Animation Systems reference" section="First-Person Viewmodels Mounts and Emotes"
- Additive camera FX, Scriptable cutscene watchdogs, cinematic ultimate anchors, and VFX/audio timing: notes title="Roblox Animation Systems reference" section="Cutscenes Camera FX Ultimates and VFX Timing"
- Animation Controller Module and Stand-Aside Flags: notes title="Roblox Animation Systems reference" section="Animation Controller Module and Stand-Aside Flags"
- Enemy Client Animator and Attribute Sync Module: notes title="Roblox Animation Systems reference" section="Enemy Client Animator and Attribute Sync Module"
- Camera Shake Envelopes Impact Flashes and Phone Letterbox: notes title="Roblox Animation Systems reference" section="Camera Shake Envelopes Impact Flashes and Phone Letterbox"
