---
title: Gameplay Cards and Puzzles reference
---

<!-- tldr:start -->
Roblox card-game and board-puzzle engineering reference: single-zone card ownership, seeded Fisher-Yates shuffle, draw/reshuffle/deck-out handling, fixed turn phase machines, data-driven effect ops with LIFO stack vs FIFO queue trigger resolution, atomic targeting, headless 2D puzzle boards, match-3 cascade/gravity/refill loops, sokoban push validation, deadlock detection, snapshot vs command undo, and solvable puzzle generation.
<!-- tldr:end -->

## Card Zones Turn Phases and Shuffling

A card instance (`uid` + `cardId`) belongs to **exactly one** zone (`deck`, `hand`, `board`, `discard`, `exile`) at any instant. Never copy references between zones—move atomically by removing from source and appending to destination.

### Seeded Fisher-Yates Shuffle and Auto-Reshuffle Draw

Never use `table.sort(cards, function() return math.random() < 0.5 end)`—it violates strict weak ordering (can crash in Luau) and produces biased shuffles. Always use Fisher-Yates with a seeded `Random`:

```lua
--!strict
local function shuffle<T>(list: { T }, rng: Random)
	for i = #list, 2, -1 do
		local j = rng:NextInteger(1, i)
		list[i], list[j] = list[j], list[i]
	end
end

local function drawCards<T>(deck: { T }, hand: { T }, discard: { T }, count: number, rng: Random, onDeckOut: () -> ())
	for _ = 1, count do
		if #deck == 0 then
			if #discard == 0 then
				onDeckOut() -- fatigue damage or deck-out loss
				return
			end
			for i = #discard, 1, -1 do
				table.insert(deck, discard[i])
				discard[i] = nil
			end
			shuffle(deck, rng)
		end
		table.insert(hand, table.remove(deck) :: T)
	end
end
```

### Fixed Turn Phase Machine and Curves

Drive turns through explicit phases (`untap/refill -> draw -> main -> combat -> end`) so trigger timing windows and hand-size discards are unambiguous. Balance resource/mana curves so cheap cards enable early plays while expensive cards deliver higher impact, and ensure answers/removal exist for every threat archetype. In roguelike deckbuilders, keep in-run deck state separate from persistent meta-collections (`gameplay-procgen-and-roguelike`).

## Data-Driven Card Effects and Stacks

Model each card as a data table containing an ordered array of primitive operations (`damage`, `heal`, `draw`, `gainResource`, `summon`, `buff`, `destroy`) plus reusable keyword tags (`Taunt`, `Lifesteal`, `Shield`, `Poison`) implemented once—never write one bespoke handler function per card.

### Resolution Order (LIFO Stack vs FIFO Queue)

When effects trigger nested effects (e.g. *"On death: draw 1"*), push triggered entries onto a single explicit structure and loop until empty:
- **FIFO Queue:** Effects resolve in enqueue order (best for streamlined deckbuilders).
- **LIFO Stack:** Most recently added response resolves first (classic TCG counterspell model).
- **Simultaneity rule:** When multiple triggers fire from one event, sort deterministically (active player first, then play timestamp).

```lua
--!strict
export type EffectItem = { op: string, amount: number?, targetId: string?, ownerId: string }

local function resolveStack(stack: { EffectItem }, dispatch: (EffectItem, (EffectItem) -> ()) -> ())
	local function push(item: EffectItem)
		table.insert(stack, item)
	end
	while #stack > 0 do
		local nextItem = table.remove(stack) :: EffectItem -- LIFO; use table.remove(stack, 1) for FIFO
		dispatch(nextItem, push)
	end
end
```

**Atomic play & targeting:** Validate resource cost AND all legal targets before paying cost or moving the card out of `hand`. Re-validate targets when each effect pops—if a target already died or changed zone, define clean "fizzle" behavior.

## Grid Puzzle Resolution and Cascades

Keep the 2D grid (`board[y][x]`, 1-indexed in Luau) strictly headless. Resolve a move completely in pure Luau while recording animation events (`Swap`, `MatchClear`, `Drop`, `Spawn`), then lock player input while the client plays out those events.

### Match-3 Cascade Loop (`detect -> score -> clear -> gravity -> refill`)

```lua
--!strict
local function applyGravityAndRefill(board: { { number } }, w: number, h: number, rng: Random, pieceTypes: number)
	for x = 1, w do
		local writeY = h
		for y = h, 1, -1 do
			if board[y][x] ~= 0 then
				board[writeY][x] = board[y][x]
				if writeY ~= y then board[y][x] = 0 end
				writeY -= 1
			end
		end
		for y = writeY, 1, -1 do
			board[y][x] = rng:NextInteger(1, pieceTypes)
		end
	end
end
```

- Loop `findMatches` (horizontal + vertical runs `>= 3`) until empty, incrementing `chain` each pass (`score = #matched * 10 * chain` or exponential `2 ^ (chain - 1)`). Reward 4-in-a-row / 5-in-a-row matches with special line-clear or color-bomb pieces.
- Generate starting boards with **zero pre-existing matches** and **at least one legal move**.
- **Sokoban / Push puzzles:** Check `ahead = pos + dir` and `beyond = pos + dir * 2`. Block if `ahead` is wall, or if `ahead` is a crate and `beyond` is a wall or another crate. Flag corner dead-states (crate pushed into a non-target corner) so players know to undo/restart.

## Deadlocks Undo and Solvable Generation

- **Match-3 deadlock check:** After stabilization, test every adjacent horizontal/vertical swap (`(x,y)` with `(x+1,y)` and `(x,y+1)`), check if `findMatches` is non-empty, and swap back. If zero legal moves exist, reshuffle existing piece counts (preserving board economy) until a valid move exists without creating immediate matches.
- **Undo strategies:**
  - **Full snapshot:** Deep-copy `board`, `score`, `movesLeft`, and RNG step counter onto a `history` stack before each move (simplest and exact for typical 6×6–12×12 boards).
  - **Command inverse:** Store move + undo delta for very large boards.
  - **Verification rule:** Serialize/hash complete state before a move and after `makeMove -> undo`—they must match identically.
- **Solvable level generation:** Never ship unverified random puzzles. Either **generate-and-verify** (run BFS/A* solver within a move budget and accept only solvable seeds) or **reverse-generate** (start from a solved board and apply `N` legal inverse moves; great for sliding and sokoban puzzles).
