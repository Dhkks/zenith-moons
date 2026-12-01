---
name: roblox-qol-controls-and-feel
description: Implement Roblox player QoL controls and game-feel systems including Input Action System key/gamepad rebinding with conflict swaps, draggable mobile button layout editors stored in safe-area scale, controller support QoL (selection containment, live PreferredInput glyphs, haptics, stick deadzones), hold-vs-toggle sustained actions, server-authoritative auto-sprint/auto-equip/quick slots, server-timestamped cooldowns with client prediction, input buffering, coyote time, input-scaled aim assist with bounded generous hitboxes, quick respawn with abuse-proof spawn protection, and server-side AFK detection and reward caps. Use when building control rebinding, mobile touch editors, controller QoL, sprint/quick slots, responsive combat feel, respawn/spawn protection, or AFK rules.
---

# Roblox QoL Controls and Feel

Make movement, combat, menus, and death feel effortless across keyboard/mouse, gamepad, and touch while keeping speed, cooldowns, hits, respawns, and AFK rewards strictly server-authoritative.

## When to use

- Building a PC and controller rebinding screen with `InputContext`, `InputAction`, and `InputBinding`, including capture flow, conflict swaps, and live glyphs.
- Creating a draggable, resizable mobile touch button layout editor saved as safe-area scale with overlap checks and left-handed mirror.
- Fixing console/gamepad UX (auto-select on menu open, B to close, `SelectionGroup`, live `PreferredInput` glyphs, motor-safe haptics, deadzones) and adding hold/toggle, auto-sprint, auto-equip, and quick-use slots.
- Wiring server-authoritative `GetServerTimeNow` cooldowns with instant client prediction, one-slot input buffering, Humanoid coyote time, input-scaled aim assist, and bounded generous hitboxes.
- Implementing server-controlled quick respawn (`CharacterAutoLoads = false`, `LoadCharacterAsync`), death recaps, abuse-proof spawn protection, and server-side AFK detection / reward caps.

## Rules

- **Disable gameplay input during capture/editing and never rename action save keys.** In IAS rebinding, use stable `InputAction` names (`Sprint`, `Dash`) and family-named `InputBinding`s (`KBM`, `Gamepad`, `Touch`), reject reserved keys (`Escape`, `ButtonStart`, `F9`), offer conflict swaps within the same context, save diffs only, apply saved binds before enabling Gameplay, and resolve glyphs live via `GetStringForKeyCode` / `GetImageForKeyCode`.
- **Store mobile layouts as safe-area scale, never pixels.** Save `{ x, y, size }` (`size` `0.75–1.5`, min target `44–48 px`) inside a safe-area container per device bucket, validate on the server, run an overlap check and nudge on load, and respond only to touches that began on the button.
- **Contain controller selection and clear sustained states.** Set `GuiService.SelectedObject` on every menu open, bind B to close, use `SelectionGroup = true` (not deprecated `AddSelectionParent`), check `ViewportDisplaySize` (not deprecated `IsTenFootInterface`), stop haptic motors on menu/death/focus loss, and force-off all hold/toggle states on death, stun, menu open, and `WindowFocusReleased`.
- **Server owns state, client owns feel.** Validate `WalkSpeed`, quick-slot ownership, cooldowns (`workspace:GetServerTimeNow()` + `0.1 s` grace), melee/projectile reach (`BASE_REACH + TOLERANCE`), and respawn dead checks on the server. Keep outgoing hit checks generous and incoming player hurtboxes accurate; scale aim assist by live `UserInputService.PreferredInput` (off for KBM) with mandatory line-of-sight raycasts.
- **End spawn protection on attack and model AFK on the server.** Check both `ForceField` and `SpawnProtectedUntil` in custom damage code and clear them on the player's first offensive action or leaving spawn. Drive AFK kicks and rewards from a server activity tracker (movement + accepted remotes + menu activity), warn at `T-3 min`, exempt private/reserved servers, cap AFK/offline earnings via server `os.time()`, and never fake input to dodge Roblox's `20 min` idle kick.

## Workflow

1. **Audit input, combat, and respawn paths.** Use `script_read` and `execute_luau` to inspect existing `InputContext`/`InputAction` trees, touch `ScreenGui`s, `GuiService.SelectedObject` handlers, damage functions, and `Players.CharacterAutoLoads`.
2. **Implement control customization and device ergonomics.** Use `multi_edit` to build the IAS rebind controller, safe-area `makeDraggable` touch layout editor, `PreferredInput` glyph listener, motor-token haptic wrapper, and `holdOrToggle` / auto-equip / quick-slot modules.
3. **Wire responsiveness, assist, respawn, and AFK.** Use `multi_edit` to add `GetServerTimeNow` cooldown replication, one-slot input buffering, coyote time, line-of-sight `findAssistTarget` friction, server `RespawnService` + `canDamage`/`onAttack`, and server `Activity` tracking.
4. **Test across devices and latency.** Run `start_stop_play` with keyboard/mouse, gamepad, and touch emulator; verify conflict swaps, touch drag clamping, menu B-close, respawn dead-checks, spawn protection cancellation on attack, and `video_capture` / `screen_capture` checks for glyphs and HUD alignment.

## References

- Input Action System rebinding structure, capture flow, conflict swaps, server-validated diff saves, and live glyphs: notes title="Roblox QoL Controls and Feel reference" section="Rebinding Controls with the Input Action System"
- Safe-area draggable touch button editor, scale persistence, overlap checks, opacity, and left-handed mirror: notes title="Roblox QoL Controls and Feel reference" section="Mobile Button Layout Editor and Touch Ergonomics"
- Controller ten-minute fixes, PreferredInput glyphs, motor-safe haptics, deadzones, hold/toggle, auto-sprint, auto-equip, and quick slots: notes title="Roblox QoL Controls and Feel reference" section="Controller Support QoL and Sustained Input Options"
- Server-timestamped cooldowns with client prediction, 0.15 s input buffer, 0.12 s coyote time, input-scaled aim assist, and asymmetric hitboxes: notes title="Roblox QoL Controls and Feel reference" section="Cooldowns Input Buffering Coyote Time and Aim Assist"
- Genre respawn delays, LoadCharacterAsync RespawnService, abuse-proof spawn protection, server Activity model, and AFK reward caps: notes title="Roblox QoL Controls and Feel reference" section="Quick Respawn Spawn Protection and AFK Rules"
