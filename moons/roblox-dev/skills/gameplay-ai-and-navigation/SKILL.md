---
name: gameplay-ai-and-navigation
description: Design Roblox NPC and enemy AI with finite state machines, stateful behavior trees and blackboards, utility scoring, steering behaviors (seek, arrive, waypoint follow), A-Star grid/graph pathfinding, and Roblox PathfindingService with PathfindingModifiers and off-mesh links. Use for enemy patrol/chase AI, stuck NPCs, behavior trees, A-Star, or PathfindingService throttling.
---

# Gameplay AI and Navigation

Separate NPC intelligence into three clean layers—**decide** (FSM, behavior tree, or utility), **path** (`PathfindingService` or A*), and **steer/execute** (`Humanoid:MoveTo` or steering forces)—so behaviors stay modular, debuggable, and cheap at scale.

## When to use

- Building enemy/NPC patrol, alert, chase, attack, flee, escort, or companion behaviors.
- Choosing between an FSM, a behavior tree with a blackboard, and utility scoring.
- Routing NPCs around 3D obstacles with `PathfindingService` or grid/waypoint graphs with A*.
- Fixing NPCs that stutter, hug corners, oscillate between states, get stuck on walls, or tank server CPU.

## Rules

- **Decouple decision from motion.** Decisions output intent (target position, target entity, ability ID); pathfinding turns intent into waypoints; movement/steering follows the next waypoint.
- **Never recompute paths every frame.** Recompute `PathfindingService:ComputeAsync` or A* on a timer (`0.25–0.6 s`) or when the target moves beyond a threshold, and time-slice searches across frames when many NPCs are active.
- **Stateful behavior trees must resume `RUNNING` children.** Multi-frame leaves (walking, winding up an attack) must return `RUNNING` until finished, and composites must remember which child index was `RUNNING` rather than restarting from child 1 every tick.
- **Use admissible A* heuristics.** Match heuristic to allowed grid moves (Manhattan for 4-way, Octile for 8-way, Euclidean for free space) scaled by minimum step cost; test goal reached on **pop**, never on push.
- **Always include stuck detection.** Track progress toward the current waypoint; if an NPC fails to move for `~1–1.5 s`, trigger a jump, repath, or fallback state instead of grinding into a wall forever.

## Workflow

1. **Inspect existing NPCs and map geometry.** Use `search_game_tree` and `inspect_instance` to check NPC rig dimensions (`AgentRadius`, `AgentHeight`, `AgentCanJump`), `PathfindingModifier` / `PathfindingLink` placements, and existing AI scripts.
2. **Choose decision architecture.** Use an FSM for 2–5 states, a Behavior Tree + Blackboard for layered priority/interruption behaviors, or an FSM top-level with a BT inside Combat.
3. **Implement AI and navigation modules.** Use `multi_edit` in `ServerScriptService` to build throttled `PathfindingService` (or grid A*) routing, stuck recovery, and clean teardown on NPC death/removal.
4. **Visualize and stress-test in Studio.** Run `start_stop_play` with debug waypoint beams/markers (removed before shipping) and verify corners, dynamic obstacles, multi-agent crowds, and `get_console_output` / MicroProfiler CPU budget.

## References

- Choosing FSM vs BT vs Utility and seek/arrive steering forces: notes title="Gameplay AI and Navigation reference" section="Decision Models and Steering"
- Stateful Behavior Tree composites, leaves, blackboards, and Utility AI: notes title="Gameplay AI and Navigation reference" section="Behavior Trees Blackboards and Utility AI"
- Complete A* in Luau, heuristics, flow fields, and Roblox PathfindingService: notes title="Gameplay AI and Navigation reference" section="A-Star Pathfinding and Roblox Navigation"
- Production NPC Brains and Luau BT Utility Runtime: notes title="Gameplay AI and Navigation reference" section="Production NPC Brains and Luau BT Utility Runtime"
- PathfindingService Edge Cases and Stuck Fallbacks: notes title="Gameplay AI and Navigation reference" section="PathfindingService Edge Cases and Stuck Fallbacks"
- Difficulty Tuning Archetypes and Tactical Cover: notes title="Gameplay AI and Navigation reference" section="Difficulty Tuning Archetypes and Tactical Cover"
- Squad Tokens Spawn Director and Wildlife Boids: notes title="Gameplay AI and Navigation reference" section="Squad Tokens Spawn Director and Wildlife Boids"
- Visual AI Debugging Gizmos and Snapshots: notes title="Gameplay AI and Navigation reference" section="Visual AI Debugging Gizmos and Snapshots"
