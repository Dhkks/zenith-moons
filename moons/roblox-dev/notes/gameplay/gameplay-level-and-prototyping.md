---
title: Gameplay Level and Prototyping reference
---

<!-- tldr:start -->
Roblox level design and rapid prototyping reference: deriving level dimensions from character WalkSpeed/JumpHeight metrics (70% safe gap, 95% hard gap), ordered key/ability soft-lock flood-fill validation, sawtooth intensity pacing curves, introduce-develop-twist-test mechanic teaching, 3D visual guidance (light, landmarks, leading lines, color coding), timeboxed greybox spikes with observable keep/kill criteria, and jam/MVP feature triage.
<!-- tldr:end -->

## Player Metrics Blockout and Critical Path

Measure your character controller once and drive every platform, doorway, and corridor from those constants (re-derive geometry whenever movement stats change):

```lua
--!strict
-- Example default R15 Roblox avatar metrics (WalkSpeed = 16, JumpHeight = 7.2, Gravity = 196.2)
local Metrics = {
	WalkSpeed = 16, -- studs/s
	AvatarHeight = 5.5, -- studs
	CorridorMinWidth = 10, -- wide enough for 3rd-person camera clearance
	MaxJumpHeight = 7.2, -- studs
	MaxJumpDist = 12.0, -- measured running jump reach
}
Metrics.SafeGap = Metrics.MaxJumpDist * 0.70 -- required critical-path jumps (~8.4 studs)
Metrics.HardGap = Metrics.MaxJumpDist * 0.92 -- optional secret/bonus jumps (~11 studs)
```

### Blockout-First Workflow & Soft-Lock Validation

1. **Whitebox with primitives:** Place plain colored `Part`s (`SmoothPlastic`) using consistent color roles (neutral floor, bright goal/exit, distinct hazard color, interactive accent). Zero meshes or detailed textures until players finish the map without getting lost.
2. **Distinguish paths:**
   - **Critical path:** Minimal start-to-finish route; must never soft-lock.
   - **Golden path:** The route most players naturally take; tune pacing here.
   - **Optional branches:** Short detours with meaningful rewards that loop back cleanly without tedious backtracking.
3. **Validate gated progression order:** Model rooms, exits, required keys/abilities, and grants as a small graph and run an iterative reachability sweep—only unlock an exit once its required key/ability was granted in an already-reachable room:

```lua
--!strict
type Exit = { to: string, needs: string? }
type Room = { exits: { Exit }, grants: string? }

local function canReachGoal(rooms: { [string]: Room }, startId: string, goalId: string): boolean
	local visited: { [string]: boolean } = { [startId] = true }
	local owned: { [string]: boolean } = {}
	local changed = true
	while changed do
		changed = false
		for roomId in visited do
			local r = rooms[roomId]
			if r.grants and not owned[r.grants] then
				owned[r.grants] = true
				changed = true
			end
			for _, ex in r.exits do
				if not visited[ex.to] and (not ex.needs or owned[ex.needs]) then
					visited[ex.to] = true
					changed = true
				end
			end
		end
	end
	return visited[goalId] == true
end
```

## Pacing Curves Teaching Loops and Guidance

### Sawtooth Tension/Rest Curve

Continuous high-intensity combat numbs players; continuous calm bores them. Author levels as an explicit beat list whose intensity rises overall in a **sawtooth** (`introduce -> build -> peak -> release -> repeat higher`):
- Place a clear **breather** (safe room, vista, checkpoint, supply cache) immediately before every boss or major gauntlet so the calm sharpens the climax.
- Drive enemy spawn density and adaptive music tiers (`sfx-audio`) from the beat intensity table.

### 4-Step Mechanic Teaching Loop

Never introduce two new mechanics simultaneously or debut a lethal hazard far from a checkpoint:
1. **Introduce:** Safe, harmless space where failure costs nothing (e.g., jump over a visible pit with a floor underneath).
2. **Develop:** Combine the mechanic with basic traversal so players repeat it intentionally.
3. **Twist:** Change context (moving version, reversed timing) so players apply understanding rather than rote muscle memory.
4. **Test:** Combine under time or combat stakes.

### 3D Visual Guidance (Lead Without Invisible Walls)

When playtesters get lost, add visual guidance rather than invisible barriers:
- **Light & value contrast:** Brightly lit doorways pull attention; dark corners read as optional/dangerous.
- **Tall unique landmarks:** One unmistakable silhouette visible across the map keeps players oriented in 3D space.
- **Leading lines & framed vistas:** Rails, floor stripes, cables, and high-ground overlooks showing the next objective before descending.
- **Consistent interactive color coding:** Reserve one signature hue/material for climbable ledges, switches, or doors.
- **Signpost irreversible drops:** Clearly telegraph one-way ledges before players drop past a point of no return.

## Rapid Prototyping and Kill Criteria

A prototype produces a **decision** (`keep`, `kill`, or `refactor`), never shipping code.

### Prototype Brief (Write Before Coding)

- **One Question:** Single binary test (e.g., *"Does wall-running between vertical pillars feel exciting?"*). Two questions = two separate spikes.
- **Throwaway vs Load-Bearing:** Default to throwaway in an isolated folder/place (`Prototypes/<Idea>/`). A `keep` decision authorizes a clean **rewrite** in production, never copy-pasting prototype assumptions.
- **Hard Timebox:** `30–90 min` for a single mechanic; one sitting for a playable vertical slice. Use greybox `Part`s, built-in fonts, and on-screen debug numbers (speed, jump height, window ms)—zero art, inventory, or save plumbing.

### Observable Keep / Kill Criteria

- **KEEP:** An uncoached tester performs the core verb intentionally within `~30 s` and replays "one more time" unprompted with placeholder art.
- **KILL:** The mechanic only feels fun after explanation, demands massive extra systems to rescue it, or you catch yourself adding art/VFX to mask a flat loop.
- **REFACTOR:** Core verb sparks interest, but one clear knob (speed, window, camera distance) needs retuning.

### Deadline & Game-Jam Scope Triage

1. **One-sentence concept:** *"You [verb] to [goal] while [constraint]."* Lock 1 core mechanic + 1 twist.
2. **Playable 30-second vertical slice first:** `start -> play -> win/lose -> restart` running early in greybox before adding content.
3. **Brutal feature triage:** Ask (1) Does the core loop work without it? -> stretch goal; (2) Can a player tell it's missing? -> cut; (3) Takes `> 30 min`? -> defer past the ship buffer.
4. **Ship buffer (`~20%` of clock):** Freeze features early to fix crashes/soft-locks, display controls on-screen, audit asset licenses, and publish/test cleanly on a live server.

## Greyboxing Landmarks and Playtesting Discipline

### Greyboxing Before Art

- Build and playtest the full level as a grey `Part` blockout on **both PC and phone** before commissioning or modeling final art.
- Measure blockout dimensions in place beside a character proxy, record exact stud measurements, and give blockout `Part`s deliberate names and pivots that final `MeshPart`s can swap directly onto.

### Landmarks and Zone Identity

- **Competitive symmetry:** A landmark that grants one team or spawn side a longer sightline than the other is a balance bug—verify sightlines from every spawn.
- **Visibility and streaming:** If a landmark disappears or reads too small at play distance, raise it, move it closer, or add a distant stand-in. With `StreamingEnabled` on, mark key navigation landmarks persistent (`ModelStreamingMode = Persistent`).
- **Bevel scale for readability:** Bevels that look crisp close up in Blender vanish in game if they fall under **`2` pixels** wide at play distance—size chamfers from your camera-distance table and **double** bevel width on major landmarks.
- **Zero-reading zone brief:** Give every zone a one-page brief with an identity sentence, three visual reads, one landmark, and a "not this" exclusion list so players recognize where they are without reading text.

### Structured Playtesting Protocols

- **Protocol over ad-hoc runs:** An unstructured playtest only yields vague feedback ("it felt laggy", "the shop felt weird"). Run a checklist covering frame times, onboarding clarity, controls, and monetization flows across devices.
- **Section + sequence tests:** For obbies, obstacle courses, and multi-stage arenas, playtest every section **alone** (no impossible jumps) and **in sequence** (clean transitions and pacing).
- **Stranger 60-second gate:** Validate the core loop with a fresh player who has never seen the game; they should understand the goal and earn their first reward in under **`60` seconds**.

## Sightlines and Portrait Viewport Parity

Sightlines govern what a player actually sees from any playable spot—both guiding navigation and accidentally leaking locked zones, map boundaries, or unfinished off-map geometry.

- **Portrait-mode collapse:** If your experience supports phone portrait orientation, horizontal view collapses to roughly **one-third** of landscape width, breaking almost every lateral sightline—test framing explicitly in portrait or lock landscape when lateral awareness is core to gameplay.
- **Competitive sightline parity:** Every long sightline available to one spawn or team must have a fair counter-sightline or matching lane on the opposite side.
- **Match sightline length to the weapon roster:** Do not build `400`-stud open sightlines in a game with no long-range weapons (they create dead travel space and unreadable silhouettes).
- **Objective as primary landmark:** Light the main objective, tint it in team-neutral accents, and verify an unobstructed guiding sightline toward it from every spawn exit.
