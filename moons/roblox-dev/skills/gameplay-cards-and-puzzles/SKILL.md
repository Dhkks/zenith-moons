---
name: gameplay-cards-and-puzzles
description: Build Roblox card games, deckbuilders, and grid/board puzzles with strict single-zone card ownership, Fisher-Yates seeded shuffles, phased turn machines, data-driven effect interpreters with FIFO/LIFO resolution stacks, headless grid board models, match-3 cascade loops, deadlock detection, sokoban push rules, full-state undo, and solvable level generation. Use for card games, TCGs, deckbuilders, match-3, sokoban, or tile puzzles.
---

# Gameplay Card Games and Board Puzzles

Keep card and board-puzzle logic headless, deterministic, and server-authoritative so animations never desync from state, triggers resolve unambiguously, and every puzzle remains fair and undoable.

## When to use

- Building a deckbuilder, TCG/CCG, or card battler (zones, draw/reshuffle, mana curves, triggers, targeting).
- Building a grid/board puzzle (match-3 cascades, sokoban pushing, sliding tiles, logic grids).
- Fixing duplicated cards across zones, ambiguous trigger orders, mid-animation double-moves, match-3 deadlocks, or broken undo stacks.

## Rules

- **Separate headless state from UI/3D visuals.** The deck/zone model or 2D grid table is the single source of truth; resolution computes the full sequence of steps deterministically, locks player input during playback, and drives Roblox UI/tweens from the emitted event log.
- **A card exists in exactly one zone.** Move cards atomically (remove from source, append to destination) and assert uniqueness; validate cost and legal targets *before* committing a play so cancelled plays leave state untouched.
- **Encode card effects as data, not bespoke scripts.** Interpret a compact op vocabulary (`damage`, `heal`, `draw`, `buff`, `summon`) through an explicit **FIFO queue** or **LIFO stack** with a fixed simultaneous-trigger tie-breaker (active player, then timestamp).
- **Use seeded Fisher-Yates shuffles.** Never shuffle by `table.sort` with random comparators (biased and can error in Luau). Use `Random.new(seed)` for reproducible runs, daily puzzles, and deterministic undo.
- **Guarantee solvability and deadlock recovery.** Loop match-3 resolution (`match -> clear -> gravity -> refill`) until stable, detect zero-move deadlocks and reshuffle, and generate puzzles via reverse legal moves or solver verification.

## Workflow

1. **Inspect existing UI/state modules.** Use `search_game_tree` and `script_read` to inspect board/hand GUI templates and remote contracts.
2. **Build the pure Luau rules engine.** Use `multi_edit` to implement zone transfers, Fisher-Yates shuffle, phase machine + effect stack (cards) or grid resolution + cascade + deadlock + undo (puzzles) with zero `Instance` dependencies so rules can be unit-tested directly.
3. **Wire server authority and presentation queue.** In multiplayer, validate plays/moves server-side, emit an ordered list of presentation events (`Clear`, `Fall`, `Draw`, `Trigger`) to clients, lock client input until playback finishes, and render via `roblox-ui-systems` / `gameplay-camera-and-feel`.
4. **Verify invariants in Studio.** Run `start_stop_play` or `execute_luau` to test deck-out reshuffles, simultaneous triggers, cascade chains, deadlock detection, and state-hash equality after `makeMove -> undo`.

## References

- Single-zone cards, automatic reshuffle, Fisher-Yates, and turn phases: notes title="Gameplay Cards and Puzzles reference" section="Card Zones Turn Phases and Shuffling"
- Data-driven effect ops, LIFO/FIFO resolution stacks, triggers, and targeting: notes title="Gameplay Cards and Puzzles reference" section="Data-Driven Card Effects and Stacks"
- Headless grid model, match-3 cascades, gravity, refill, and sokoban rules: notes title="Gameplay Cards and Puzzles reference" section="Grid Puzzle Resolution and Cascades"
- Deadlock detection, full-state vs command undo, and solvable board generation: notes title="Gameplay Cards and Puzzles reference" section="Deadlocks Undo and Solvable Generation"
