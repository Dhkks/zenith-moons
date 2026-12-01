---
title: Gameplay Survival and Crafting reference
---

<!-- tldr:start -->
Roblox survival-crafting reference: dt-scaled hunger/thirst/temperature/stamina decay with graded HP attrition and fed-safe regen, DAG tech-tree unlocks, server-atomic multi-step crafting recipes (refine then assemble), tool-tier gated resource harvesting with weighted drops and respawn timers, grid/socket base placement validation, day/night threat escalation, and incremental world saving.
<!-- tldr:end -->

## Survival Needs and Graded Attrition

Model each need on `[0, 100]` decaying by real seconds (`dt`) so hardware frame rates never alter survival speed:

| Need | Decay Driver | Zero / Out-of-Bounds Consequence | Recovery |
|---|---|---|---|
| **Hunger** | Time + sprinting/cold multiplier | Graded HP attrition (`STARVE_DPS`) | Food items |
| **Thirst** | Time (drains faster than hunger, e.g. `1.6×`) | Graded HP attrition (`THIRST_DPS`) | Water / drinks |
| **Temperature** | Ambient biome + `Lighting.ClockTime` + wetness | Exposure DPS outside `[COLD_MIN, HEAT_MAX]` | Campfire, shelter, clothing |
| **Stamina** | Sprinting, swinging, harvesting | Prevents sprint/heavy swing until recovered | Resting |
| **Health** | Combat + need attrition | Character death at `0` | Safe + fed passive regen or medkits |

```lua
--!strict
export type Needs = { hunger: number, thirst: number, temp: number, hp: number, maxHp: number }

local HUNGER_PER_SEC = 0.08
local THIRST_PER_SEC = 0.13
local TEMP_RATE = 0.25
local ATTRITION_DPS = 2.0
local REGEN_DPS = 1.5

local function stepNeeds(n: Needs, ambientTemp: number, dt: number)
	n.hunger = math.max(0, n.hunger - HUNGER_PER_SEC * dt)
	n.thirst = math.max(0, n.thirst - THIRST_PER_SEC * dt)
	n.temp += (ambientTemp - n.temp) * math.min(1, TEMP_RATE * dt)

	local exposed = n.temp < 10 or n.temp > 42
	if n.hunger <= 0 or n.thirst <= 0 or exposed then
		n.hp = math.max(0, n.hp - ATTRITION_DPS * dt)
	elseif n.hunger > 30 and n.thirst > 30 then
		n.hp = math.min(n.maxHp, n.hp + REGEN_DPS * dt)
	end
end
```

Surface low-need warnings on the HUD (e.g. `< 25%`) well before attrition begins so the player can plan a trip back to camp.

## Tech Trees Crafting Gathering and Base Building

### Tech-Tree DAG and Multi-Step Atomic Crafting

Represent tech progression as a directed acyclic graph (`requires -> unlocks`) and gate recipes behind both researched tech and physical crafting stations (`Workbench`, `Furnace`, `Forge`). Use intermediate refined materials (`log -> plank`, `iron_ore -> iron_ingot -> nails`) before final assembly (`plank + nails -> wall`) to make crafting feel like real progression:

```lua
--!strict
export type Recipe = {
	id: string,
	inputs: { [string]: number },
	outputId: string,
	outputCount: number,
	station: string?,
	requiresTech: string?,
}

local function craftAtomic(
	recipe: Recipe,
	inv: { [string]: number },
	unlockedTech: { [string]: boolean },
	nearbyStation: string?
): boolean
	if recipe.requiresTech and not unlockedTech[recipe.requiresTech] then return false end
	if recipe.station and recipe.station ~= nearbyStation then return false end
	-- Validate ALL ingredients first so partial failures never consume items
	for itemId, need in recipe.inputs do
		if (inv[itemId] or 0) < need then return false end
	end
	for itemId, need in recipe.inputs do
		inv[itemId] -= need
		if inv[itemId] <= 0 then inv[itemId] = nil end
	end
	inv[recipe.outputId] = (inv[recipe.outputId] or 0) + recipe.outputCount
	return true
end
```

### Tool-Tier Gathering and Sustainable Respawn

- Tag harvestable models (`CollectionService` tag `"ResourceNode"`) with Attributes `RequiredTier`, `NodeHp`, `DropTableId`, and `RespawnSeconds`.
- Reject swings when `tool.tier < node.RequiredTier` with clear player feedback (`"Requires Stone Pickaxe"`).
- When `NodeHp <= 0`, roll a weighted drop table (`gameplay-procgen-and-roguelike`), hide/disable the node (`CanCollide = false`, `Transparency = 1`), and schedule regrowth after `RespawnSeconds` (or when no players are nearby). Keep starter resources near spawn and rare tiers farther out to reward exploration.

### Base Building, Threat Escalation, and Persistence

- **Placement validation (server-verified):** Snap candidate `CFrame` to a grid (`math.round(v / gridSize) * gridSize`) or neighbor attachment sockets. Before consuming materials, verify: (1) within build reach of the player's `HumanoidRootPart`, (2) valid ground support via downward `Workspace:Raycast`, (3) no overlapping structures/players via `Workspace:GetPartBoundsInBox`, and (4) player owns required materials.
- **Day/night threat escalation:** Pair `Lighting.ClockTime` cycles (day = gather/build, night = defend) with ramped enemy tiers based on elapsed days, distance from safe zone, or player tech tier. Telegraph major raid nights early so players can reinforce walls and craft ammo.
- **Large-world persistence:** Save player bases incrementally (dirty chunks/structures only), keep a monotonic schema `version` (`roblox-datastores`), and trigger autosaves at safe moments (sleeping, dawn rollover) rather than mid-raid.

## Plot-Relative Gathering Crafting and Grid Placement

### Plot-Relative Save Schema

Never store placed base structures in world coordinates—plots reassign across servers and map layouts evolve. Save a compact, versioned plot-relative table:

```lua
--!strict
export type PlacedPiece = { id: string, gx: number, gz: number, rot: number }
export type SurvivalSave = {
	v: number,
	inv: { [string]: number },
	pieces: { PlacedPiece },
}
```

### Server-Validated Gathering and Atomic Crafting

- **Resource nodes (`CollectionService` tag `"ResourceNode"`):** Author node attributes `Resource`, `Yield`, `MaxHealth`, `Health`, and `Depleted`. When a player swings/interacts, the server validates: tag present, `BasePart`, per-player swing interval `>= 0.45 s`, distance `<= GATHER_RANGE (12) + node.Size.Magnitude / 2`, and `not Depleted`. On depletion, toggle `Transparency` and `CanCollide = false` and schedule `task.delay(30, respawn)` rather than destroying and re-cloning the instance.
- **Atomic crafting:** Validate all required ingredient counts FIRST against `profile.Data.inv`, then deduct every ingredient and add the crafted output in **one synchronous non-yielding block** (prevents partial deductions or double-craft races).

### 4-Stud Grid Placement and Batched Rebuilds

Use a `4`-stud grid (`16 x 16` cells, `MAX_PIECES = 100`) with discrete quarter-turn rotation `rot = math.floor(rot) % 4`:

1. **Server validation:** Verify payload types and finite numbers (`x == x`), grid bounds (`0 <= gx, gz < 16`), piece cap (`< MAX_PIECES`), inventory count (`>= 1`), and cell occupancy before deducting and recording.
2. **World transform from plot origin:**

```lua
--!strict
local GRID = 4
local HALF = (16 * GRID) * 0.5
local cf = plot.CFrame
	* CFrame.new((gx + 0.5) * GRID - HALF, pieceHeight * 0.5, (gz + 0.5) * GRID - HALF)
	* CFrame.Angles(0, rot * math.pi * 0.5, 0)
```

3. **Hitch-free join rebuild:** When a player loads a full base, sort pieces nearest-first and instantiate in batches (`20` pieces per frame with `task.wait()`) so join frames stay smooth on mobile devices.
