---
name: roblox-characters
description: Build respawn-safe Roblox character systems around Players, CharacterAdded/CharacterRemoving, Humanoid, HumanoidRootPart, Animator, R6/R15 rigs, movement overrides, animation markers, tools, accessories, and custom characters. Use when character scripts break after respawn, fire duplicate callbacks, load AnimationTracks, handle death, equip Tools, or support custom rigs.
---

# Roblox Character Lifecycle and Animation

Treat `Player` as the durable session identity and each `Character` as a replaceable spawn scope with its own generation counter, connections, `AnimationTrack`s, and cleanup.

## When to use

- Binding scripts to `CharacterAdded`, `CharacterRemoving`, `Humanoid.Died`, or storing character references across respawns.
- Loading animations via `Animator`, handling `KeyframeMarker`s, or animating non-Humanoid rigs with `AnimationController`.
- Supporting R6, R15, or `StarterCharacter` custom rigs, tools moving between `Backpack` and `Character`, or avatar appearance edits.
- Fixing duplicate callbacks after reset, stale `Humanoid` references, or movement fighting the `Humanoid`.

## Rules

- **Separate player scope from character scope.** Account/session state lives per `Player` (cleared on `PlayerRemoving`); character references, connections, and tracks live inside one spawn scope cleared on `CharacterRemoving` or generation bump.
- **Bind existing AND future characters.** Connect `CharacterAdded` first, then bind `player.Character` if it already exists. Always guard against stale async spawns with a generation counter after every `WaitForChild` yield.
- **`Humanoid.Died` is not teardown.** Use `Died` for gameplay death presentation; clean up resources on `CharacterRemoving` or when replaced by a newer character.
- **Load animations through `Animator` only.** Use `Animator:LoadAnimation()` (or `AnimationController > Animator` for non-Humanoid rigs), never deprecated `Humanoid:LoadAnimation()`. Use animation markers for presentation timing only; validate hits on the server.
- **Never assume R15 limb names if R6 or custom rigs exist.** Prefer `Attachment`s, tags, or a small rig adapter rather than duplicating systems per `Humanoid.RigType`.
- **One movement controller per state.** Use `Humanoid:Move()` for normal locomotion and `InputContext`/`InputAction` (`Workspace.PlayerScriptsUseInputActionSystem`) for rebinding movement/sprint; use physical impulses or constraints only when explicitly taking over physics, then restore cleanly.

## Workflow

1. **Inspect character configuration.** Use `search_game_tree` and `inspect_instance` to check `StarterPlayer`, `StarterCharacter`, `StarterCharacterScripts`, `CharacterAutoLoads`, rig type, existing `Animate` scripts, collision groups, and tools.
2. **Audit existing bindings.** Use `script_grep` and `script_read` to find cached character/Humanoid references or leaked event connections.
3. **Implement generation-guarded spawn scopes.** Use `multi_edit` to wrap character setup in a replaceable scope with `CharacterRemoving` cleanup, `WaitForChild` timeouts, `Animator` track ownership, and tool ancestry listeners.
4. **Stress-test lifecycle in Studio.** Run `start_stop_play` and test initial spawn, normal death, Reset Character, rapid respawn, tool equip during death, and multi-rig parity; inspect `get_console_output` and `video_capture` for lingering tracks or duplicate callbacks.

## References

- Generation-guarded character scope and teardown pattern: notes title="Roblox Characters reference" section="Respawn-Safe Character Lifecycle"
- Animator ownership, KeyframeMarkers, and rig/tool contracts: notes title="Roblox Characters reference" section="Rigs Animation Checks and Stress Matrix"
- Character Teleport Speed Stack Collisions and Respawn: notes title="Roblox Characters reference" section="Character Teleport Speed Stack Collisions and Respawn"
- Avatar Description Cache and Load Ordering: notes title="Roblox Characters reference" section="Avatar Description Cache and Load Ordering"
- HumanoidDescription R15 R6 and Rig Compatibility: notes title="Roblox Characters reference" section="HumanoidDescription R15 R6 and Rig Compatibility"
- SetStateEnabled WalkSpeed and Tool Inventory Authority: notes title="Roblox Characters reference" section="SetStateEnabled WalkSpeed and Tool Inventory Authority"
- Humanoid States Unstuck Guards and Class Rigs: notes title="Roblox Characters reference" section="Humanoid States Unstuck Guards and Class Rigs"
