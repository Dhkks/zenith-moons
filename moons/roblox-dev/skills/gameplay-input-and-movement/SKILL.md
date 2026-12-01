---
name: gameplay-input-and-movement
description: Architect cross-device Roblox input and responsive platformer/action movement using the Input Action System (InputContext/InputAction/InputBinding), ContextActionService, radial analog deadzones, input buffering, coyote time, kinematic jump height/time-to-apex math, asymmetric fall gravity, variable jump cut, apex hang, corner correction, moving/one-way platforms, and control accessibility. Use for controls, rebinding, gamepad/touch prompts, floaty jumps, or unresponsive platforming.
---

# Gameplay Input Systems and Movement Feel

Decouple gameplay from raw keys with named actions, filter analog sticks radially, and make jumping and traversal feel generous and crisp with buffering, coyote time, and outcome-driven jump math.

## When to use

- Designing cross-device input (keyboard/mouse, gamepad, touch) with rebinding, conflict checks, and live prompt swapping.
- Building or fixing obbies, 2D/3D platformers, or action traversal where jumps feel floaty, sticky, or unresponsive.
- Adding input buffering, coyote time, variable jump height, apex hang, ledge/ceiling corner nudges, or moving/one-way platforms.

## Rules

- **Bind named actions, never hardcoded keys in gameplay.** Use Roblox's Input Action System (`InputContext`/`InputAction`/`InputBinding`) or a thin action mapper over `UserInputService`/`ContextActionService` so keyboard, gamepad, and touch share one contract.
- **Separate edge triggers from held state.** Read press edges (`Began`/latch) for discrete actions (jump, dash, interact) and held state for continuous actions (move, variable jump hold, aim).
- **Use radial deadzones on analog sticks.** Per-axis deadzones carve square holes and snap movement to cardinal axes; always threshold vector magnitude and rescale smoothly from `0` at the deadzone edge.
- **Express all feel windows in seconds, not frames.** Consume both `bufferTimer` and `coyoteTimer` on jump execution so a lingering timer can never grant an accidental double jump.
- **Derive gravity and jump velocity from designer outcomes.** Pick `jumpHeight` (studs) and `timeToApex` (seconds), solve `g = 2h / t^2` and `v0 = 2h / t`, and use heavier fall gravity (`1.5–2.0×`) to cure floatiness.
- **Build accessible controls.** Support remapping with conflict checks and reset-to-default, toggle-vs-hold options for sprint/crouch/aim, independent X/Y look inversion, and last-device prompt swapping.

## Workflow

1. **Inspect existing controls.** Use `search_game_tree`, `script_grep`, and `script_read` to inspect `Workspace.PlayerScriptsUseInputActionSystem`, `InputContext`s, `ContextActionService` bindings, and `Humanoid` settings (`JumpHeight`, `WalkSpeed`, `Workspace.Gravity`).
2. **Author the action layer.** Use `execute_luau` / `multi_edit` to define named actions, radial stick deadzones, device-change tracking for UI glyphs, and conflict-checked rebinding persisted through `roblox-datastores`.
3. **Implement movement feel and traversal aids.** Wire seconds-based coyote time (`0.08–0.12 s`), jump buffering (`0.10–0.15 s`), asymmetric fall gravity, variable jump cut, apex hang, and moving-platform carry delta.
4. **Playtest across devices.** Run `start_stop_play` with keyboard, gamepad, and touch controls; verify edge jumps, short hops, moving platforms, and hot-swapped prompts via `video_capture` and `get_console_output`.

## References

- Named action mapping, rebinding with conflict checks, and radial analog deadzones: notes title="Gameplay Input and Movement reference" section="Action Mapping and Analog Filtering"
- Input buffering, coyote time, device prompt swapping, and accessibility checklist: notes title="Gameplay Input and Movement reference" section="Buffering Coyote Time and Accessibility"
- Outcome-driven jump kinematics, asymmetric gravity, variable height, and apex hang: notes title="Gameplay Input and Movement reference" section="Jump Kinematics and Asymmetric Gravity"
- Corner correction, one-way drop-through, and moving platform carry physics: notes title="Gameplay Input and Movement reference" section="Corner Correction and Platform Mechanics"
- RequiresLineOfSight Stamina UserInputService and VehicleSeat: notes title="Gameplay Input and Movement reference" section="RequiresLineOfSight Stamina UserInputService and VehicleSeat"
- Custom Controllers Parkour and Player Grabs: notes title="Gameplay Input and Movement reference" section="Custom Controllers Parkour and Player Grabs"
- Interactive Parts Zones and Gameplay Weather: notes title="Gameplay Input and Movement reference" section="Interactive Parts Zones and Gameplay Weather"
- Input Clashes Shift-Lock Prompts and Stuck Watchdog: notes title="Gameplay Input and Movement reference" section="Input Clashes Shift-Lock Prompts and Stuck Watchdog"
- Input Buffering Cancel Windows and Humanoid Coyote Time: notes title="Gameplay Input and Movement reference" section="Input Buffering Cancel Windows and Humanoid Coyote Time"
