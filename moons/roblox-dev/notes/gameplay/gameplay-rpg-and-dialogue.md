---
title: Gameplay RPG and Dialogue reference
---

<!-- tldr:start -->
Roblox RPG and branching dialogue reference: base vs derived stats with reversible flat/percent modifier layers, subtractive vs ratio damage mitigation formulas, linear/quadratic/exponential XP curves, data-driven inventory/equipment and event-driven quest state machines, and a safe Luau branching dialogue graph runner with predicate evaluation, transition-safe state writes, localization fallback, and static graph validation.
<!-- tldr:end -->

## Base Derived Stats and Modifier Layers

Store **base attributes** (`STR`, `AGI`, `INT`, `VIT`) as authoritative saved truth and **recompute derived combat stats** whenever equipment or buffs change. Equipping an item pushes a modifier record with a stable `sourceId`; unequipping removes all modifiers matching that `sourceId` so values never drift:

```lua
--!strict
export type Modifier = { sourceId: string, stat: string, kind: "flat" | "pct", value: number }
export type BaseStats = { STR: number, AGI: number, INT: number, VIT: number }

local function deriveCombatStats(base: BaseStats, mods: { Modifier })
	local flat: { [string]: number } = { STR = 0, AGI = 0, INT = 0, VIT = 0 }
	local pct: { [string]: number } = { STR = 0, AGI = 0, INT = 0, VIT = 0 }

	for _, m in mods do
		if m.kind == "flat" then
			flat[m.stat] = (flat[m.stat] or 0) + m.value
		else
			pct[m.stat] = (pct[m.stat] or 0) + m.value
		end
	end

	local function total(key: string, baseVal: number): number
		return math.max(1, (baseVal + (flat[key] or 0)) * (1 + (pct[key] or 0)))
	end

	local str = total("STR", base.STR)
	local agi = total("AGI", base.AGI)
	local vit = total("VIT", base.VIT)
	return {
		maxHp = math.floor(20 + vit * 8),
		attack = math.floor(str * 2),
		defense = math.floor(vit + agi * 0.5),
		critChance = math.min(0.05 + agi * 0.005, 0.50),
		speed = agi,
	}
end
```

Apply layers strictly in order: **base -> flat adds -> percent multipliers -> clamp**.

## Damage Curves Inventory and Quest States

### Damage Mitigation Formulas

Choose one family and stay consistent across the entire experience:

- **Subtractive** (tactical at small numbers; high defense can trivialize weak hits):
  `dmg = math.max(1, attack - defense)`
- **Ratio / diminishing returns** (scales cleanly from level 1 to endgame; tune `K`, e.g. `100`):
  `mitigation = defense / (defense + K); dmg = attack * (1 - mitigation)`
- **Final modifiers:** Multiply by variance (`rng:NextNumber(0.9, 1.1)`), crit (`1.5×`), and elemental type effectiveness (`0.5 / 1.0 / 2.0`).

### XP Leveling Curves

Keep early levels fast (first level-up within minutes) and stretch endgame levels; loop `while xp >= xpToNext(level)` so large XP grants handle multi-level jumps cleanly:
- **Linear:** `base * level` (gentle, flat pacing).
- **Quadratic (classic RPG):** `base * level * level` (fast early, steady late growth).
- **Exponential:** `math.floor(base * (growth ^ level))` with `growth ~ 1.2–1.5` (steep; requires level cap).

### Inventory, Equipment, and Quests as Data

- **Items:** Catalog table keyed by `itemId` (`slot`, `stackable`, `maxStack`, `modifiers`, `sellValue`). Save only `{ { id = "iron_sword", count = 1 } }` and `equipped = { weapon = "iron_sword" }` in the player profile.
- **Quest state machine:** `available -> active -> complete -> turned_in`. Persist active quest IDs and per-objective counts (not just completed IDs) so reloading mid-quest preserves progress. Advance objectives by subscribing to domain events (`"EnemyKilled"`, `"ItemCollected"`, `"NpcTalked"`):

```lua
--!strict
export type Objective = { id: string, event: string, targetId: string, count: number, needed: number }
export type QuestProgress = { id: string, state: "active" | "complete" | "turned_in", objectives: { Objective } }

local function notifyQuestEvent(activeQuests: { QuestProgress }, eventName: string, targetId: string, amount: number?)
	local inc = amount or 1
	for _, q in activeQuests do
		if q.state ~= "active" then continue end
		local allDone = true
		for _, obj in q.objectives do
			if obj.event == eventName and obj.targetId == targetId and obj.count < obj.needed then
				obj.count = math.min(obj.needed, obj.count + inc)
			end
			if obj.count < obj.needed then allDone = false end
		end
		if allDone then q.state = "complete" end
	end
end
```

## Data-Driven Branching Dialogue Runner

Represent NPC conversations as plain Luau node tables instead of inventing a custom scripting language. Use structured condition/effect records (whitelisted ops—zero string `eval`/`loadstring`), store narrative variables in a flat dictionary persisted in the player profile, and resolve text through localization keys:

```lua
--!strict
export type Cond = { var: string, op: "==" | "~=" | ">=" | "<=" | ">" | "<", value: any }
export type Mutation = { var: string, op: "set" | "add", value: any }
export type Choice = { textKey: string, to: string, cond: Cond?, effects: { Mutation }? }
export type DialogueNode = {
	speaker: string?,
	lineKey: string?,
	choices: { Choice }?,
	next: string?,
	isEnd: boolean?,
}

local function checkCond(cond: Cond?, vars: { [string]: any }): boolean
	if not cond then return true end
	local cur = vars[cond.var]
	if cond.op == "==" then return cur == cond.value
	elseif cond.op == "~=" then return cur ~= cond.value
	elseif cond.op == ">=" then return type(cur) == "number" and cur >= cond.value
	elseif cond.op == "<=" then return type(cur) == "number" and cur <= cond.value
	elseif cond.op == ">" then return type(cur) == "number" and cur > cond.value
	elseif cond.op == "<" then return type(cur) == "number" and cur < cond.value
	end
	return false
end

local function applyEffects(effects: { Mutation }?, vars: { [string]: any })
	if not effects then return end
	for _, m in effects do
		if m.op == "set" then
			vars[m.var] = m.value
		elseif m.op == "add" and type(vars[m.var]) == "number" and type(m.value) == "number" then
			vars[m.var] += m.value
		end
	end
end
```

### Runner & Validation Rules

1. **Present & branch:** On entering a node, localize `lineKey` (returning `"<MISSING:" .. key .. ">"` on missing keys so QA spots gaps immediately). Filter `choices` by `checkCond(c.cond, vars)`.
2. **Transition-side mutations:** Run `applyEffects(choice.effects, vars)` on choice selection (server-validated in multiplayer!) before moving to `choice.to` so revisiting a line never double-charges currency or double-grants items.
3. **Static graph check (run in Studio tests):** Assert every `to`/`next` exists in `graph.nodes`, every node specifies `choices`, `next`, or `isEnd = true`, all referenced `var` names are declared in `graph.defaultVars`, and flood-fill from `start` to flag orphan nodes.

## Tools Saved Inventory and Owner-Only Replication

### Roblox `Tool` Traps and Data-First Inventory

`Tool` instances are **views**, never the source of truth:
- `Player.Backpack` resets on every respawn (`LoadCharacterAsync` clears it), and equipping reparents the `Tool` from `Backpack` to `Character` (breaking cached paths). Always set `Tool.CanBeDropped = false`.
- `Tool.Activated` carries no aim point (send aim via validated remote). The default `RightGrip` `Weld` cannot be animated—destroy it on equip and replace with a `Motor6D` (`C0` at grip attachment, `C1 = Tool.Grip`). Disable the default hotbar with `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)`.

Store canonical inventory in the player's server profile:
- **`Stacks: { [ItemId]: number }`** (delete key to `nil` at `0`).
- **`Uniques: { [uid]: { ItemId, Stars, Forge, Level, Locked, Favorite, CreatedAt } }`** keyed by `HttpService:GenerateGUID(false)` (`MaxUniques = 200`, `~80–120 B` JSON each = `~25 KB`). Keep saved arrays dense (sparse numeric arrays serialize into string-keyed maps in DataStores).
- **`Equipped: string`** (UID or itemId). Clone the equipped `Tool` from `ServerStorage/ItemTools` (rebuilt via `task.defer` on `CharacterAdded`); never trust client tool stats.

### Atomic Actions, Quote-Token-Commit and Owner-Only Sync

- **Protection & zero-yield edits:** Bulk actions (sell, salvage, fuse, craft, trade) must NEVER touch equipped, favorited, locked, special, or `TradeBusy` items. Validate `isPositiveInteger`, string length `<= 64`, ownership, and `CanAdd` (all-or-nothing) with **zero yields** between checks and mutation.
- **Quote -> Token -> Commit (destructive/bulk ops):** Server computes preview quote and stores a one-time GUID token (`30 s` expiry); on commit, delete `quotes[token] = nil` FIRST, re-validate ownership/locks, and apply synchronously.
- **Owner-only replication:** Attributes on `Player` replicate to **every client** (`O(N^2)` bandwidth in full servers). Batch inventory updates per frame via `task.defer` (`queueSync`) and replicate large private snapshots over a targeted `RemoteEvent` or on a disabled `ScreenGui` (`ResetOnSpawn = false`) inside `PlayerGui` (replicates to owner only).
- **Save schema safety:** `DataTemplate.reconcile` fills missing default keys without recursing into empty player-content maps (`Stacks`, `Uniques`), and refuses `"newer"` or `"corrupt"` records instead of overwriting with defaults.

## Server-Driven Quests Signal Bus and Chains

### Golden Rule and Signal Bus

**Zero client progress remotes.** Quest progress enters exclusively via server-side `QuestService.Report(player, kind, target, amount)` called by server prompts, combat kills, crafting, or NPCs. The only client-to-server quest remote is `Claim` (rate-limited `3, 1`).

Decouple game systems from quests using a server `Signals` bus that invokes each listener inside `task.spawn` (so one quest bug never crashes combat or pickups).

### Resilient Chain State and UTC Daily/Weekly Resets

- **Save completed IDs, not numeric indices:** Store `Quests = { Completed = { [questId] = true }, Active = { Id = "", Count = 0 } }`. Derive the active chain quest as the first entry in `QuestConfig.Chain` not in `Completed` (supporting `Aliases[newId] = oldId` for renames). Appending, inserting, or reordering chain quests never corrupts saves. Assert unique IDs and `Amount >= 1` at require time, and clamp `math.min(goal, count + add)`.
- **UTC period keys (server `os.time()` only):**
  - Daily key: `os.date("!%Y-%m-%d", t)`
  - Monday weekly key (`1970-01-01` was Thursday): `"W" .. math.floor((math.floor(t / 86400) + 3) / 7)`
- **Dealing & atomic claims:** Deal `3` cards (Easy/Med/Hard) with no duplicate `kind` or `family`, filtering via `eligible(profile)`, and **freeze the reward amount at deal time** (fraction of next gate price + floor). Rerolls (`1` free/period, then gems) and weekly point chests (`1/2/4` pts -> chests at `4/10/18/28/38`) live in the same profile. On `Claim`, verify `Rewards.CanGrant`, mark `Completed[id] = true` (or `claimed = true`) BEFORE granting coins/items with zero yields, then `SaveNow`. When retiring a live mechanic/quest, pay finished-unclaimed quests on load and swap unfinished ones at the same difficulty.
- **World objectives & streaming:** Publish `QuestId`/`QuestCount` attributes; enforce per-player collectible cooldowns (`15 s`) and server distance (`<= 12 studs`) + alive root; credit kills via server-written `LastAttackerId`/`LastAttackedAt` (`10 s` window) or contributor lists; put `QuestMarkers` in a `ModelStreamingMode = Persistent` model (or replicate `Vector3`) and rebuild waypoint `Beam`s on `CharacterAdded`. Gate celebratory pop-ups (`>= 8 s` spacing; blocked during combat/cutscenes).

## Visual Novel Routes Save-Anywhere and Reading UX

Build story-first Roblox experiences (visual novels, branching mysteries, dating/relationship sims) on top of the data-driven graph runner in `Data-Driven Branching Dialogue Runner`, adding route discipline, save-anywhere state, and baseline reader conveniences.

### Content vs. Direction and Route Structures

Keep narrative data (`Line`, `Choice`, `Label`, and lightweight stage `Command` entries such as `showChar`, `hideChar`, `setBg`, `playMusic`, `sfx`) in `ReplicatedStorage` `ModuleScript` data tables, completely decoupled from `TweenService` and `ImageLabel` rendering code so writers never edit client UI scripts.

Choose a route structure that matches your writing and art budget:

| Structure | Shape | Content Cost | Best Fit |
| --- | --- | --- | --- |
| Linear | Single sequence, no splits | Low | Kinetic story chapters or intros |
| Branch-and-merge | Short branches that reconverge | Medium | Most Roblox story games; choices flavor dialogue and set flags without tree explosion |
| Distinct routes | Separate chapters per choice/character | High | Multi-ending character routes (reserve for major climaxes) |
| Flag-driven | Lines, choices, and endings gated on booleans and counters | Medium | Relationship/affinity sims and reactive worlds |

- **Avoid combinatorial explosion:** Prefer branch-and-merge with accumulated boolean flags (`helpedGuide`) and numeric counters (`trustAlex`) checked later to alter scenes, unlock gated choices, and select endings.
- **Make choices matter:** Branches that merge immediately without setting a later-checked flag feel fake. Decide explicitly per choice whether locked options appear greyed-out (teaches requirements) or stay hidden (protects spoilers).

### Save-Anywhere Persistence Schema

Checkpoints frustrate visual novel players—persist enough state on the server (via `roblox-datastores`) to resume on the **exact** line and visual stage:

```lua
--!strict
export type VnSaveSlot = {
	version: number,
	scriptNodeId: string, -- exact knot + line identifier from dialogue runner
	variables: { [string]: boolean | number | string },
	seenLines: { [string]: true }, -- powers skip-read-only and completion %
	history: { { speaker: string, textKey: string, voiceId: string? } }, -- capped ring (100-200)
	scene: {
		bgId: string,
		musicId: string?,
		chars: { [string]: { slot: "Left" | "Center" | "Right", expr: string } },
	},
}
```

Include a `version` integer and a migration table so adding or renaming script nodes in live updates never breaks existing save slots (fall back safely to the nearest valid knot label if a removed line ID is encountered). Store `seenLines` in player-wide metadata if you want "skip read text" to carry across replays and multiple save slots.

### Two-Step Typewriter Reveal and Reader Conveniences

Never lock readers inside an unskippable text animation. Use `TextLabel.MaxVisibleGraphemes` (preserves RichText tags and word-wrap stability) with a two-step advance contract: first tap/click reveals the full line immediately; second tap/click advances to the next node.

```lua
--!strict
local function revealLine(label: TextLabel, text: string, charsPerSec: number, isSkipPressed: () -> boolean)
	label.Text = text
	if charsPerSec <= 0 then
		label.MaxVisibleGraphemes = -1
		return
	end
	local total = utf8.len(text) or #text
	local shown = 0
	label.MaxVisibleGraphemes = 0
	while shown < total do
		if isSkipPressed() then
			label.MaxVisibleGraphemes = -1 -- first advance finishes line instantly
			return
		end
		local dt = task.wait()
		shown = math.min(total, shown + charsPerSec * dt)
		label.MaxVisibleGraphemes = math.floor(shown)
	end
	label.MaxVisibleGraphemes = -1
end
```

Treat these four conveniences as baseline requirements, not optional polish:

1. **Backlog / history:** Append each completed line (`speaker`, localized string key, optional voice asset ID) to a capped ring buffer (`100–200` entries) displayed in a scrollable `ScrollingFrame` with optional voice replay.
2. **Skip (read-only by default):** Fast-forward only nodes present in `seenLines`; always stop automatically at unseen text and at every `Choice` node. Offer "skip unread" only as an opt-in setting.
3. **Auto-advance:** Wait `baseDelay + charCount * perCharDelay` after a line finishes revealing, then advance automatically; pause at choices and cancel immediately on manual input.
4. **Readable settings:** Expose text speed (including instant), auto-advance delay, and hide-UI toggle so players can view scene art cleanly.

### Stage Presentation and Localization

- **Discrete character slots:** Place portraits in `Left`, `Center`, and `Right` containers with `TweenService` alpha/slide transitions. Swap an expression overlay or preloaded `ImageContent` (`ContentProvider:PreloadAsync`) instead of destroying and rebuilding UI frames per line.
- **Scene transitions:** Crossfade two stacked background `ImageLabel`s for dissolves, and use a brief fade-to-black overlay to signal time or location jumps.
- **Localization-first text:** Store every line and choice as a localization key resolved via `LocalizationService` rather than inline prose. Reserve extra vertical padding in text boxes and choice buttons for languages that expand 20–40% longer than English, and avoid baking dialogue text into images.
