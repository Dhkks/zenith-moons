---
name: gameplay-rounds-and-genres
description: Build complete Roblox round-based games and genre systems including SpawnLocation and Teams, round state machines, map voting and rotation, minigame loops, multi-arena team matches with Elo and spectating, tycoon plots and droppers, obby checkpoints and stage saves, tower defense waves and placement, racing laps and swept gates, horror monster chase AI, roleplay jobs/paychecks, and police wanted levels. Use for rounds, voting, lobbies, tycoons, obbies, tower defense, racing, horror, or roleplay systems.
---

# Gameplay Rounds and Genres

Build leak-free round controllers and end-to-end Roblox genre loops using server-authoritative state machines, round-ID guarded timers, client-rendered bulk visuals, and streaming-safe teleports.

## When to use

- Building lobby/intermission/voting/playing/results round loops, map rotation, team balancing, or spectating.
- Implementing a full core genre loop: tycoon plots/droppers, obby checkpoints/skips, tower defense waves/placement, racing laps/gates, horror monster chase/hiding, roleplay jobs/housing, or police wanted/arrest systems.
- Fixing stale round timers, map-unload memory leaks, touch-volume tunneling at high speed, dropper physics lag, or AFK paycheck farming.

## Rules

- **Guard every delayed callback with a monotonic `RoundId`.** Capture `local id = state.RoundId` before `task.delay` and abort if changed; disconnect every round/plot connection on cleanup so stale timers or dead-character handlers never fire in the next round.
- **Replicate phase endpoints, not countdown ticks.** Publish `RoundPhase` and `PhaseEndsAt = workspace:GetServerTimeNow() + duration` via attributes so clients render smooth local timers with zero per-second remotes.
- **Call `RequestStreamAroundAsync` before teleporting.** Store maps in `ServerStorage`, load during intermission, and stream around spawn/checkpoint positions before `PivotTo` (and back to lobby before destroying maps).
- **Avoid server physics traps at scale.** Simulate tycoon income and tower defense enemies as pure server data structs with pooled client visuals; use swept segment-plane math (not `Touched`) for high-speed racing gates; enforce zone gates and locked doors with server spatial checks rather than collision walls alone.
- **Validate in cheap-first order and log instead of auto-banning.** Check types, NaN/ranges, state, ownership, cost, and geometry in order; reset suspicious racers/obby runs cleanly and log telemetry rather than kicking on one lag spike.

## Workflow

1. **Inspect arena, map, and profile layout.** Use `search_game_tree` and `script_read` to verify maps/templates live in `ServerStorage`, tags (`Checkpoint`, `Placeable`, `HideSpot`) are set, and `PlayerData` exposes `OnLoaded` / `BeforeRelease` hooks.
2. **Author shared config and startup assertions.** Use `multi_edit` to define catalog/wave/stage/gate data in `ReplicatedStorage` and assert unique IDs, valid prerequisites, and gate orientations at require time.
3. **Implement the server loop and thin client renderer.** Use `multi_edit` to build the server state machine, rate-limited remotes, and `PreRender` client visuals (spectator camera, pooled drops/enemies, local kill bricks, countdown UI).
4. **Playtest full loops and multi-round cleanup.** Use `start_stop_play`, `execute_luau`, and `get_console_output` to run multiple rounds, test late-joins/leaves/resets, verify flat memory across map rotations, and confirm streaming spawns.

## References

- SpawnLocation, Teams, round state machine, map voting, and minigame contracts: notes title="Gameplay Rounds and Genres reference" section="Spawning Teams Round Loops and Map Voting"
- Per-arena runners, RoundId guards, Elo snake-draft, AFK sweeps, and spectating: notes title="Gameplay Rounds and Genres reference" section="Arena Teams Elo and Spectating"
- No-physics tycoon droppers, plot templates, obby checkpoints, and stage skips: notes title="Gameplay Rounds and Genres reference" section="Tycoon Plots Droppers and Obby Checkpoints"
- Data-driven tower defense simulation, 8-step placement, and swept racing gates: notes title="Gameplay Rounds and Genres reference" section="Tower Defense Waves and Racing Laps"
- Horror monster chase/hiding, roleplay jobs/paychecks, and police wanted/arrest loops: notes title="Gameplay Rounds and Genres reference" section="Horror Chase AI Roleplay Jobs and Wanted Levels"
- Tower Defense Balancing Targeting and Pacing: notes title="Gameplay Rounds and Genres reference" section="Tower Defense Balancing Targeting and Pacing"
