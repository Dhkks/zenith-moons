---
name: gameplay-level-and-prototyping
description: Design playable Roblox levels and rapid greybox prototypes using character movement metrics, blockout-before-art workflows, critical-path soft-lock validation, sawtooth pacing curves, introduce-develop-twist-test teaching loops, landmarks and sightlines, hard-timeboxed throwaway spikes with kill criteria, and deadline scope triage. Use for level design, blockout, greyboxing, pacing, prototyping a mechanic, MVP vertical slice, or game jam scoping.
---

# Gameplay Level Design and Rapid Prototyping

Validate core mechanics in fast greybox spikes before committing art, and build Roblox levels from hard character metrics, verified critical paths, and deliberate tension/rest pacing.

## When to use

- Blocking out an obby, dungeon, arena, or adventure map before detailing with meshes and textures.
- Fixing levels where jumps feel unfair, players get lost, pacing flatlines, or keys/abilities soft-lock progress.
- Testing "is this mechanic fun?" in a 30–90 minute greybox spike, or scoping a vertical slice / Roblox game jam build.

## Rules

- **Lock player metrics before placing geometry.** Measure exact Roblox character dimensions, `WalkSpeed`, max `JumpHeight`, horizontal jump reach, and camera clearance; size every required gap to `~70%` of max reach (`SAFE_GAP`) and reserve `~90–95%` (`HARD_GAP`) for optional rewards.
- **Greybox and playtest before dressing.** Build with plain anchored `Part`s first; art never rescues broken sightlines, unfair jumps, or confusing flow.
- **Prove the critical path has zero soft-locks.** Verify via ordered reachability checks that every key or ability needed for a gate can be acquired *before* that gate.
- **Alternate tension and rest, and teach safely.** Introduce every new hazard/mechanic in a zero-stakes room before combining or testing it under pressure; place a breather/checkpoint right before climaxes.
- **Write one question and kill criteria before prototyping.** Decide up front whether a spike is throwaway or load-bearing, keep throwaway spikes isolated in a scratch folder/place, and rewrite (never copy-paste) a winning spike into production.
- **Reserve ~20% of deadline time for shipping and cleanup.** Under jam or milestone pressure, cut anything the core loop works without before touching polish.

## Workflow

1. **Record metrics or prototype brief.** Measure current character speed/jump via `script_read` / `execute_luau`, or write the single binary question, timebox, and keep/kill signals for a prototype spike.
2. **Build the untextured blockout in Studio.** Use `execute_luau` to generate plain greybox `Part` geometry, landmark silhouettes, sightlines, and checkpoints in a dedicated `Workspace` folder (keeping spikes isolated from shipping scenes).
3. **Validate flow and pacing.** Verify critical-path key/ability order, add minimal debug HUD readouts (speed, distance, timing windows), and run `start_stop_play` to playtest every route.
4. **Capture evidence and decide.** Review playtest framing via `screen_capture` / `video_capture`, fix layout or make the keep/kill/refactor call, and dress geometry only after the blockout plays cleanly.

## References

- Character metrics, greybox workflow, and soft-lock graph validation: notes title="Gameplay Level and Prototyping reference" section="Player Metrics Blockout and Critical Path"
- Sawtooth pacing curves, 4-step teaching loops, and 3D sightline guidance: notes title="Gameplay Level and Prototyping reference" section="Pacing Curves Teaching Loops and Guidance"
- Timeboxed greybox spikes, observable kill criteria, and deadline scope triage: notes title="Gameplay Level and Prototyping reference" section="Rapid Prototyping and Kill Criteria"
- Greyboxing Landmarks and Playtesting Discipline: notes title="Gameplay Level and Prototyping reference" section="Greyboxing Landmarks and Playtesting Discipline"
- Sightlines and Portrait Viewport Parity: notes title="Gameplay Level and Prototyping reference" section="Sightlines and Portrait Viewport Parity"
