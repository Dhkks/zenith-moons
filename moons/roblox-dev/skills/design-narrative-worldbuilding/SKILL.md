---
name: design-narrative-worldbuilding
description: Build server-authoritative Roblox narrative systems, NPC dialogue, ambient barks, localization-ready copy, item/zone naming linters, story state flags and chapter replay saves, quest writing hooks, secret-safe lore codices, puzzle dependency DAGs with 3-tier hints, and server-clock multiplayer cutscene sync. Use for dialogue UI, localization lint, story saves, quest text, codex collectibles, puzzle hints, or multiplayer cutscenes.
---

# Design Narrative, Dialogue, Localization, and Worldbuilding

Author compact, mobile-readable, localization-safe Roblox narrative systems backed by server-only content (`ServerStorage`), strict flag registries, and server-clock multiplayer synchronization.

## When to use

- Building an end-to-end server-authoritative NPC dialogue system (`ServerStorage` trees, replay tokens, `MaxVisibleGraphemes` typewriter, gamepad/mobile UI) or client-side `TextChatService:DisplayBubble` barks.
- Writing localization-ready strings, linting Roblox localization traps, or validating item/zone/ability IDs against reserved names and near-duplicates.
- Designing schema-versioned story flags, chapter replay snapshots, mid-quest beat triggers, or repeatable quest title pools.
- Shipping a server-only lore codex, a puzzle dependency DAG with frontier-based 3-tier hints, or late-join-safe multiplayer cutscenes with skip votes.

## Rules

- **Keep dialogue trees, codex bodies, and puzzle answers in `ServerStorage`.** Replicate only the active `LineView`, unlocked codex entries (locked entries get hints only), and current puzzle frontier so exploiters cannot dump spoilers or gated branches.
- **Write for Roblox reading budgets (`100–150` WPM, `~0.5 s/word`).** Limit screens to `12–18` words (`~90` English chars), sentences `< 12` words, max `3` consecutive Continue screens, and `2–4` choices (`2–6` words each). Never gate critical instructions solely in dialogue or barks.
- **Keep copy localization-ready from day one.** Never use `string.sub` typewriters (use `TextLabel.MaxVisibleGraphemes` + `utf8.graphemes`), rich-text tags inside localized strings, unnamed placeholders, `(s)` plural hacks, or em/en dashes. Filter any player-authored text interpolated into NPC lines with `TextService:FilterStringAsync`.
- **Save immutable ASCII IDs and string choice values.** Never key saves by display names, `Instance.Name`, or numeric choice indices; register every story flag in a typed registry and compute derived world states from raw facts.
- **Sync multiplayer cutscenes from `Workspace:GetServerTimeNow()`.** Store `Participants`, `Duration`, `StartAt` (`now + 0.75 s`), and write `Id` **last** on a replicated Folder; evaluate seekable keyframes at `t = now - startAt` instead of chained `TweenService` tweens or one-shot `RemoteEvent`s.

## Workflow

1. **Inspect existing dialogue, quest, and save modules.** Use `search_game_tree` and `script_read` to review `ServerStorage` content tables, `LocalizationTable` keys, and player profile schemas.
2. **Author server-only content and validators.** Use `multi_edit` to place dialogue trees, codex entries, puzzle DAGs, and flag registries in `ServerStorage`/`ServerScriptService`, and add client `DialogueController` (`MaxVisibleGraphemes`, `ReducedMotionEnabled`, `LocaleId` listener) and seekable cutscene runners.
3. **Run static linters in Studio.** Use `execute_luau` to run dialogue graph validation (targets, `give` + `setFlag` guard), `lintStrings` (length/placeholder/rich-text/idiom checks), `NameLint` (reserved names + Levenshtein distance), and puzzle DAG `reachable()` checks.
4. **Verify live multiplayer and localization.** Run `start_stop_play` and inspect dialogue wrapping, gamepad focus, walk-away session closing, late-join cutscene seeking, and skip votes via `screen_capture` and `get_console_output`.

## References

- Server-authoritative dialogue system, tokens, typewriter UI, and DisplayBubble barks: notes title="Design Narrative and Worldbuilding reference" section="Server-Authoritative Dialogue System and Barks"
- Localization writing rules, Luau string linter, and Levenshtein naming validator: notes title="Design Narrative and Worldbuilding reference" section="Localization-Ready Writing and Naming Systems"
- Typed story flag registry, chapter replay saves, quest copy budgets, and beat triggers: notes title="Design Narrative and Worldbuilding reference" section="Story Flags Chapter Saves and Quest Hooks"
- Server-only lore codex, puzzle dependency DAG hints, and server-clock cutscene sync: notes title="Design Narrative and Worldbuilding reference" section="Lore Codex Puzzle DAGs and Cutscene Sync"
