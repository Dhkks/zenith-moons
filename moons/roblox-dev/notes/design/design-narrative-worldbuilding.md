---
title: Design Narrative and Worldbuilding reference
---

<!-- tldr:start -->
Roblox narrative and worldbuilding reference: ServerStorage-backed dialogue architecture with monotonic screen tokens, ProximityPrompt distance watchdogs, MaxVisibleGraphemes typewriter, ReducedMotionEnabled, and client TextChatService:DisplayBubble barks; Roblox localization limits and Luau string/Levenshtein naming linters; typed StorySave flag registries with chapter replay snapshots and mid-quest crossedBeats hooks; server-only Codex unlocks, DAG puzzle reachability and 3-tier frontier hints, and Workspace:GetServerTimeNow() multiplayer cutscene sync with late-join seeking and skip votes.
<!-- tldr:end -->

## Server-Authoritative Dialogue System and Barks

### Roblox Reading Budgets and Safety

- Target **`100–150` WPM** (`~0.5 s/word`): `12–18` words (`~90` chars) per screen, `< 12` words/sentence, max `3` Continue screens before action, `30–50` words total for a first NPC chat, `2–4` choices (`2–6` words).
- Authored text is not auto-filtered; developer owns Content Maturity compliance (no romance/flirting toward players, no disguised Robux pressure). Filter any interpolated player-authored text (pet/guild names) via `TextService:FilterStringAsync`. Never lock movement in shared servers; always survive a 100% skip path via tracker/waypoints.
- Avoid full binary trees (depth `6` = `63` screens written for `6` read); use hub-and-spokes, branch-and-merge, or state flags.

### End-to-End Server-Authoritative Architecture

Keep trees in **`ServerStorage/DialogueTrees/*`** (supersedes putting trees in `ReplicatedStorage` when hiding spoilers or gated branches). Replicate only `DialogueShared` types and a single active `LineView { token, speaker, line, args?, portrait?, choices, final }`:
- **Server (`DialogueService`):** Tag NPCs `"DialogueNpc"` (`TreeId`, `DisplayName` attributes) via `CollectionService`, attach `ProximityPrompt` (`MaxActivationDistance = 10`, `RequiresLineOfSight = false`). Increment a monotonic `nextToken` per screen; validate `Input(token, index)` (`typeof`, token match, NaN/integer check, `MIN_INPUT_GAP = 0.15 s`, `MAX_DISTANCE = 16` studs, alive check, re-verify choice conditions before applying effects). Run a `0.5 s` watchdog closing sessions on walk-away/death. Validate every tree at boot: valid targets, `<= 4` choices, non-empty keys/defaults, no duplicate keys with mismatched English defaults, and every `give` paired with `setFlag` on the choice (never put non-idempotent grants on revisitable node entries). Unknown conditions fail closed (`false`).
- **Client (`DialogueController`):** Fetch `LocalizationService:GetTranslatorForPlayerAsync(player)` in `pcall` and re-render active `LineView` on `LocaleId` change; set `ScreenGui` `ResetOnSpawn = false`, `AutoLocalize = false`, `UISizeConstraint MaxSize = (760, inf)`, `18–20 px` `BuilderSans`. Animate via `TextLabel.MaxVisibleGraphemes` + `utf8.graphemes(bodyLabel.ContentText)` at `45 chars/s` (never `string.sub`, which breaks UTF-8/wrapping); show instantly when `GuiService.ReducedMotionEnabled` is true. First press finishes typing; second submits. Support `1–4`/`Space`/`Return` and gamepad (`GuiService.SelectedObject = buttons[1]`). Guard `ProximityPromptService.Enabled` with a shared counter if shops/cutscenes also toggle it.

### Client-Side Ambient Barks (`TextChatService:DisplayBubble`)

`TextChatService:DisplayBubble` is client-side only. Use `3–8` words, `3–5` variants/trigger, and `20–40 s` cooldown:

```lua
--!strict
local TextChatService = game:GetService("TextChatService")
local COOLDOWN = 30
local rng = Random.new()
local lastAt: { [string]: number } = {}
local lastPick: { [string]: number } = {}

local function bark(npcHead: BasePart, npcId: string, trigger: string, variants: { string })
	if #variants == 0 then return end
	local key = npcId .. "/" .. trigger
	local now = os.clock()
	if lastAt[key] and now - lastAt[key] < COOLDOWN then return end
	lastAt[key] = now
	local idx = rng:NextInteger(1, #variants)
	if #variants > 1 and idx == lastPick[key] then idx = (idx % #variants) + 1 end
	lastPick[key] = idx
	TextChatService:DisplayBubble(npcHead, variants[idx])
end
```

## Localization-Ready Writing and Naming Systems

### Roblox Localization Constraints and String Linter

Roblox automatic translation runs for players who enable it regardless of developer settings, strips rich-text tags during translation, and supports `{Count:int}` / `translate` parameters — but has **no plural selector or grammatical gender support**:
- **Plural avoidance (preferred order):** Label + count (`"Enemies defeated: {Count:int}"`), heading + `3/5`, count-neutral (`"({Count:int} left)"`), fixed number, and only as last resort `one`/`other` keys.
- **Grammar & case:** Never concatenate translated fragments (`..`), never apply post-translation upper/lowercase, add `Context` column entries for homonyms (`Roll`, `Spin`, `Free`, `Claim`, `Boost`, `Back`, `Rebirth`, `Level`), and set `AutoLocalize = false` on untranslated brand/proper nouns.
- **Length budgets (allow `+20%–35%` European expansion):** `button.` `14`, `tracker.` `40`, `dialogue.`/`npc.` `90`, `item.` `100` chars; UI sentences `< 12` words; max `1` `!`, zero in errors; no em/en dashes.

```lua
--!strict
local BUDGET = { button = 14, tracker = 40, dialogue = 90, npc = 90, item = 100 }
local IDIOMS = { "piece of cake", "break a leg", "hit the road", "on fire", "no brainer", "a breeze" }

local function lintStrings(source: { [string]: string }): { string }
	local issues, byText = {}, {}
	for key, text in source do
		if text:match("^%s") or text:match("%s$") then table.insert(issues, key .. ": edge whitespace") end
		if text:match("{%d") or text:match("{}") then table.insert(issues, key .. ": unnamed placeholder") end
		if text:find("(s)", 1, true) then table.insert(issues, key .. ": (s) plural hack") end
		if text:match("<%a+[^>]*>") then table.insert(issues, key .. ": rich text tag") end
		if text:find("\u{2014}", 1, true) or text:find("\u{2013}", 1, true) then table.insert(issues, key .. ": em/en dash") end
		if text:match("%f[%a]%u%u%u%u+%f[%A]") then table.insert(issues, key .. ": 4+ all-caps") end
		local low = text:lower()
		for _, idiom in IDIOMS do
			if low:find(idiom, 1, true) then table.insert(issues, key .. ": idiom " .. idiom) end
		end
		local prefix = key:match("^([^.]+)")
		local cap = prefix and BUDGET[prefix]
		if cap and (utf8.len(text) or #text) > cap then table.insert(issues, key .. ": over budget " .. cap) end
		if byText[text] then table.insert(issues, key .. ": duplicate text with " .. byText[text]) else byText[text] = key end
	end
	return issues
end
```

### Naming Items, Zones, and Abilities

Separate **immutable lowercase ASCII `id`** (`^[a-z0-9_]+$`, used in saves; retired IDs stay retired forever), **localized display name**, and **`Instance.Name`** (a move clip named `"Origin"` once shadowed a sibling `Origin` `RemoteEvent` and silently broke all kit damage).
- **Budgets:** Item card `6–18` chars (`< 20` trade/chat), zone `6–16`, ability `4–12` (`1–2` words), rarity `4–12`, NPC `3–10`, quest title `2–4` words.
- **Validation:** Test names in live chat (substrings/numbers can hash). Run a Studio test checking `^[a-z0-9_]+$` global ID uniqueness, reserved system names (`attack`, `origin`, `fx`, `localcast`, `moves`), normalized duplicates, and pairwise Levenshtein `editDistance < minDistance` (`3` for weapons, `2` for abilities; 500 names = ~125k pairs, `< 1 s` in Studio).

## Story Flags Chapter Saves and Quest Hooks

### Typed Flag Registry and Chapter Replay Saves

Upgrade flat untyped dictionaries into a registered schema stored inside the player's session-locked DataStore profile (immediate save on chapter end; dirty-mark + autosave/`BindToClose` on flag writes):

```lua
--!strict
export type FlagDef = {
	chapter: number,
	kind: "bool" | "count" | "choice",
	choices: { string }?,
	persistent: boolean,
	description: string,
}

export type StorySave = {
	version: number,
	chapter: number,
	checkpoint: string,
	flags: { [string]: boolean | number | string },
	completed: { [number]: { ending: string, at: number } },
	snapshots: { [number]: { [string]: boolean | number | string } },
}
```

- **Invariants:** Reject unregistered flags in `setFlag`/`getFlag` (error in Studio, warn live). Store choices as **strings** (`"Spared"`), never numeric indices. Store raw **facts** and compute derived world state in one shared module (`isVillageHostile(flags)`). Never rename/delete shipped flags; migrate via versioned idempotent functions on load.
- **Checkpoints & replays:** Checkpoints declare required flags; fall back to previous checkpoint if missing. Chapter replay clones `snapshots[chapter]`, overlays current `persistent = true` flags (codex/collectibles), and runs isolated from live flags so future knowledge never leaks. Prefer instanced chapters over per-player world state in shared servers. Build an admin debug panel (inspect/toggle flags, jump checkpoints, export save).

### Quest Writing Budgets, Beats, and Repeatable Pools

- **7 text slots:** Title (`2–4` words), Hook (`1–3` screens), Objective (`< 40` chars: Verb + Count + Target + Place), Progress (`3/5`), Location hint (`3–6` words + waypoint), Turn-in (`1` screen, never delays reward), Tease (`1` line).
- **Exact matching:** Enemy nameplates, signs, and tracker targets must match verbatim; verbs must match server counting (`Defeat` = last hit, `Damage` = any hit, `Collect` = any pickup).
- **Pacing:** Chains of `3` (hook/complication/payoff) or `5–7` (midpoint reveal + boss); split `10+` into acts of `3–5`. Fire milestone toasts at `25% / 50% / 75% / 100%` (not per kill) and gate pop-ups outside combat/cutscenes. Store repeatable quest title key + frozen reward at deal time; use server UTC for resets.

```lua
--!strict
export type Beat = { at: number, key: string, default: string }

local function crossedBeats(beats: { Beat }, before: number, after: number): { Beat }
	local hit: { Beat } = {}
	for _, b in beats do
		if before < b.at and after >= b.at then table.insert(hit, b) end
	end
	return hit
end

local function pickTitle(pool: { string }, lastKey: string?): string?
	if #pool == 0 then return nil end
	local idx = Random.new():NextInteger(1, #pool)
	if #pool > 1 and pool[idx] == lastKey then idx = (idx % #pool) + 1 end
	return pool[idx]
end
```

## Lore Codex Puzzle DAGs and Cutscene Sync

### Server-Only Lore Codex

Structure lore across 3 opt-in layers: Surface (`0–1` line/zone; title card `2–3 s` non-blocking; signs `3–8` words via `SurfaceGui`, never baked textures), Curious (`60–100` char item cards, optional NPC lines), and Obsessed (`30–60` word codex sets, `1-in-100` to `1-in-1000` rare events, `10–20` dated timeline events).
- Store `CodexEntries` in **`ServerStorage`** (split large config modules well below ~`200,000` chars). On `snapshot(player)`, send full `title`/`body` `TextRef`s **only for unlocked IDs** and send only `hint` `TextRef`s for locked IDs. Bind `"CodexPiece"` parts via `CollectionService` + `ProximityPrompt` (`MaxActivationDistance = 8`, server check `<= 14` studs), deduplicate, persist IDs, and reward **sets** (titles/badges/cosmetics) rather than per-piece currency.

### Puzzle Dependency DAG and Frontier Hints

Keep `2–3` parallel open branches for co-op lobbies, keep answers + tier-3 hint text in `ServerStorage`, randomize codes per run, rate-limit guesses + distance-check, and replicate solved set + frontier via attributes for late joiners. Offer **3 hint tiers** (`2–4 min` free nudge timer pausing while idle -> soft currency direction -> paid/voted answer, private-first in public lobbies). Always select hints from the **current graph frontier** (unmet nodes whose `requires` are satisfied), and validate reachability in Studio:

```lua
--!strict
export type Node = { id: string, requires: { string }, mode: "All" | "Any", hints: { string } }

local function reachable(nodes: { Node }): { [string]: boolean }
	local solved: { [string]: boolean } = {}
	local changed = true
	while changed do
		changed = false
		for _, n in nodes do
			if solved[n.id] then continue end
			local ok = if #n.requires == 0 then true
				elseif n.mode == "All" then true
				else false
			for _, req in n.requires do
				if n.mode == "All" and not solved[req] then ok = false break
				elseif n.mode == "Any" and solved[req] then ok = true break end
			end
			if ok then solved[n.id] = true changed = true end
		end
	end
	return solved
end
```

### Multiplayer Cutscene Sync (`Workspace:GetServerTimeNow()`)

Never start cutscenes with a one-shot `RemoteEvent` (late joiners/respawners miss it) or chained `TweenService` tweens (unseekable). Server owns gameplay freeze/unfreeze on `[startAt, startAt + duration]`:
- **Server start:** On `ReplicatedStorage/CutsceneState`, set `Participants` (comma-joined `UserId`s), `Duration`, `StartAt = Workspace:GetServerTimeNow() + 0.75`, and **`Id` last** (triggers client listeners). Clear `Id = ""` via `task.delay(duration + 0.75)` if still matching.
- **Client sync:** Call `sync()` on `GetAttributeChangedSignal("Id")`, immediately at startup (late joiners), and on `CharacterAdded`. Compute `t = Workspace:GetServerTimeNow() - startAt`; skip camera hijack if `t >= duration - 0.5` (or `< 1–2 s` remaining -> show card), wait if `t < 0`, sample seekable camera keyframes/`AnimationTrack.TimePosition`/`AudioPlayer.TimePosition` at `t` (re-seek if drift `> 0.15 s`), and arm a restore watchdog at `startAt + duration + 2 s`.
- **Skip votes:** Cap unskippable scenes at `< ~5 s`, ignore votes in the first `2 s`, remove disconnected players from denominator, require unanimous for `<= 2` players or `min(n, ceil(n / 2) + 1)` for `> 2`, and shorten `Duration` to `now - startAt + 0.5` for a smooth fade.
