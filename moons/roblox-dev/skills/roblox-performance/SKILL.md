---
name: roblox-performance
description: Diagnose and fix Roblox game performance bottlenecks methodically using MicroProfiler and Script Performance metrics, frame-time budgets (16.67 ms at 60 FPS), CPU-vs-GPU triage, Luau object pooling, draw-call/part instancing and collision/castShadow reduction, allocation control, time-slicing, and mobile thermal/asset budgets. Use for low FPS, lag spikes, stutter, memory leaks, or optimization.
---

# Roblox Performance Optimization and Budgets

Fix FPS drops and hitches with measurement discipline: reproduce worst-case load, profile to isolate CPU vs GPU, fix the single largest bottleneck algorithmically, and re-measure.

## When to use

- Diagnosing low FPS, periodic stutters/GC hitches, or high server/client frame time.
- Optimizing entity-heavy scenes (projectiles, VFX bursts, crowds, UI updates, procedural generation).
- Setting concrete frame-time, draw-call, triangle, texture, and mobile thermal budgets.

## Rules

- **Measure before changing code.** Never guess at bottlenecks. Capture baseline timings in a repeatable worst-case scene first, and measure on target hardware (especially mobile) because Studio editor overhead skews frame times.
- **Split CPU vs GPU before optimizing.** GPU-bound scenes (draw calls, overdraw, dynamic lights/shadows, high-poly meshes) will not speed up from micro-optimizing Luau scripts; CPU-bound scenes (scripts, physics, pathfinding, allocations) will not speed up from lower texture sizes.
- **Attack algorithmic cost before micro-tuning.** Do less work (spatial partitioning, time-slicing, caching, event-driven updates) before tweaking inner-loop syntax.
- **Pool short-lived hot-loop instances.** Never `Instance.new()`/`Clone()` and `Destroy()` projectiles, damage numbers, particles, or sounds every frame—pre-warm and recycle them.
- **Report before/after numbers.** Always record exact baseline vs post-fix frame time (ms) or memory deltas; never claim "should be faster."

## Workflow

1. **Reproduce and profile.** Start a test via `start_stop_play` in the worst-case scenario; inspect Roblox MicroProfiler (`Ctrl+F6` / `debug.profilebegin` + `debug.profileend` markers), Developer Console (`F9`) Memory/Script Performance, and `Stats` metrics via `execute_luau`.
2. **Isolate the top cost.** Identify whether the frame exceeds `16.67 ms` (60 FPS) or `33.3 ms` (30 FPS) due to CPU scripts, physics, replication, or GPU rendering/draw calls.
3. **Apply the highest-leverage fix.** Use `script_read` and `multi_edit` to introduce pooling, event-driven updates, time-sliced AI/generation, cached queries, or reduced shadow casters/transparent overdraw/unique materials.
4. **Re-measure and lock budgets.** Re-run the exact same scene with `start_stop_play` and `execute_luau` instrumentation, confirm the drop in frame ms or memory, and remove temporary debug markers before shipping.

## References

- Profiling workflow, frame-time sub-budgets, and CPU-vs-GPU triage: notes title="Roblox Performance reference" section="Profiling Loop and Frame Budgets"
- Object pooling in Luau, draw-call/overdraw cuts, allocations, time-slicing, and asset limits: notes title="Roblox Performance reference" section="Pooling Batching Memory and Asset Ceilings"
- Frame Budgets MicroProfiler Labels and Stats API: notes title="Roblox Performance reference" section="Frame Budgets MicroProfiler Labels and Stats API"
- Memory Budgets DeveloperMemoryTag and Leak Patterns: notes title="Roblox Performance reference" section="Memory Budgets DeveloperMemoryTag and Leak Patterns"
- Step-by-Step Memory Leak Hunting and Worked Cases: notes title="Roblox Performance reference" section="Step-by-Step Memory Leak Hunting and Worked Cases"
- Script Performance Scheduling and Time-Slicing: notes title="Roblox Performance reference" section="Script Performance Scheduling and Time-Slicing"
- Physics Performance Collision Humanoids and BulkMoveTo: notes title="Roblox Performance reference" section="Physics Performance Collision Humanoids and BulkMoveTo"
- Rendering Instancing LOD Highlights and Zone Culling: notes title="Roblox Performance reference" section="Rendering Instancing LOD Highlights and Zone Culling"
- Network Performance Bandwidth Budgets and Packing: notes title="Roblox Performance reference" section="Network Performance Bandwidth Budgets and Packing"
- Mobile Optimization Touch Checks and Weather Tiers: notes title="Roblox Performance reference" section="Mobile Optimization Touch Checks and Weather Tiers"
- Performance Audit Playbook and Reference Budgets: notes title="Roblox Performance reference" section="Performance Audit Playbook and Reference Budgets"
