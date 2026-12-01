---
name: studio-mcp-agents
description: Configure and operate Roblox Studio's built-in MCP server, MCP clients, Studio Assistant, multi-agent coordination, safety guardrails, Blender MCP handoffs, and MCP scripting or world-building workflows. Use for setting up Roblox_Studio MCP, migrating from community MCP servers, safe execute_luau loops, clone-require verification, multi-agent locking, and AI-ready Rojo repo layouts.
---

# Roblox Studio MCP and Agent Workflows

Operate Roblox Studio's built-in MCP server safely for scripting, debugging, world building, multi-agent sessions, and Blender asset handoffs.

## When to use

- Connecting an AI client (Claude Code, Cursor, VS Code, Codex CLI, Gemini CLI, Antigravity) to Studio's built-in MCP server or migrating off archived community MCP servers.
- Running live Studio edits, script patches, terrain writes, or world placement via `execute_luau` and `multi_edit`.
- Coordinating multiple AI sessions in one Studio place, setting up safety guardrails, or structuring an AI-ready Rojo repository and handoff notes.
- Pairing Blender MCP asset work with Studio MCP image uploads and instance wiring.

## Rules

- **Pick the studio by PlaceId every session.** Call `list_roblox_studios` first and never cache `studio_id` across restarts. Verify the target is the TEST place, not Live.
- **Edit mode only in shared places.** Check `get_studio_state` first; never call `start_stop_play` without explicit user permission. Always label Edit-only work `"Edit-verified, not play-tested"`.
- **Keep `execute_luau` under 1.5s and one call at a time.** Slice bulk work with a `1.2s` budget and resume cursor so Studio never freezes.
- **Never call Undo in a shared place.** Undo rolls back collaborators' work and new `execute_luau` calls clear redo. Snapshot first (`Terrain:CopyRegion`, disk script backup, `Pre*` attributes, or one WIP copy) and never store backup folders inside the place.
- **Read fresh, gate before write, clone-require to test.** Always call `script_read` before `multi_edit`, enforce `< 200,000` chars and `loadstring` compile checks, and test edited `ModuleScript`s by cloning them beside the original before `require`.
- **Restore every preview and camera change.** Reset `workspace.CurrentCamera.CameraType` to `Enum.CameraType.Custom` with a short delay after positioned `screen_capture`, and turn off lighting/Atmosphere previews.
- **Never route around permission denials or invent asset IDs.** Stop and report denied tools; use `rbxassetid://0000000000` placeholders until real uploads return IDs.

## Workflow

1. **Discover and verify Studio state.** Call `list_roblox_studios` and `get_studio_state` to confirm the target place ID and that Studio is in `Edit` mode. In multi-agent projects, read `PROJECT_STATE.md` and the latest handoff note first.
2. **Inspect narrowly before editing.** Use `script_search`, `script_grep`, `script_read` (line ranges), `search_game_tree` (filtered/depth-limited), and `inspect_instance` instead of dumping whole trees.
3. **Plan changes outside Studio.** For world builds or bulk passes, generate placement tables or plans on disk first, snapshot terrain (`Terrain:CopyRegion`) or scripts, and dry-run before writing.
4. **Apply edits cleanly.** Use `multi_edit` for scripts in Studio-first places (or edit disk files in Rojo-managed trees so sync never conflicts). Use sliced `execute_luau` calls (`< 1.5s`) for instance/world transforms, `upload_image` for local PNGs served over loopback HTTP, and `search_asset` / `insert_asset` with mandatory script audits.
5. **Verify on the evidence ladder.** Run `execute_luau` save gates (`loadstring`, use-before-definition scan, `< 200,000` chars, clone-require) and numeric probes (grounding raycasts, overlap checks, instance budgets). Capture `screen_capture` / `video_capture` only with Studio focused, then restore camera and lighting.
6. **Test in Play only when authorized.** In solo test places, run `start_stop_play`, `execute_luau` (`Server`/`Client`), `get_console_output`, and stop cleanly. Record state, risks, and revert steps in a handoff note.

## References

- Built-in Studio MCP setup, client configs, migration, and Assistant comparison: notes title="Studio MCP Agents reference" section="Built-In Studio MCP Server and Client Setup"
- Safety guardrails, SaveGate checks, verification ladder, and incident rules: notes title="Studio MCP Agents reference" section="Safety Guardrails and Review Loops"
- Scripting, debugging, clone-require, Luau gates, and Windows tooling traps: notes title="Studio MCP Agents reference" section="MCP Scripting and Debugging Workflows"
- World building, terrain snapshots, Blender MCP handoff, and local HTTP bridges: notes title="Studio MCP Agents reference" section="MCP World Building and Blender Bridge"
- Multi-agent coordination, optimistic concurrency, AI-ready repo layout, and handoffs: notes title="Studio MCP Agents reference" section="Multi-Agent Coordination and Project Memory"
- Batch Claim Files Backtracking Safety and AutoRecovery Guards: notes title="Studio MCP Agents reference" section="Batch Claim Files Backtracking Safety and AutoRecovery Guards"
- Rojo Lune and Prompt Playtest Gotchas: notes title="Studio MCP Agents reference" section="Rojo Lune and Prompt Playtest Gotchas"
- AI-Driven Core-Game Loop DevHooks and Studio Troubleshooting: notes title="Studio MCP Agents reference" section="AI-Driven Core-Game Loop DevHooks and Studio Troubleshooting"
