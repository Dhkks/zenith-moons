---
name: gameplay-rpg-and-dialogue
description: Build Roblox RPG progression, stats, inventory/equipment, quests, and branching NPC dialogue with base-vs-derived modifier layers, subtractive and ratio damage formulas, XP leveling curves, event-driven quest state machines, and a safe data-driven dialogue graph runner with localization keys. Use for RPG stats, buffs/gear, XP curves, quests, inventories, or branching NPC conversations.
---

# Gameplay RPG Systems and Branching Dialogue

Design data-driven Roblox RPG loops where base attributes, items, quests, and branching conversations live in clean Luau data tables instead of tangled per-item or per-NPC scripts.

## When to use

- Designing character stats, reversible gear/buff modifiers, XP curves, damage formulas, inventories, or equipment slots.
- Implementing multi-objective quests (`available -> active -> complete -> turned_in`) driven by gameplay events.
- Building branching NPC conversations with conditional choices, flag mutations, and localization table keys.

## Rules

- **Never mutate base stats for buffs or equipment.** Keep base attributes separate from a reversible modifier list (`base -> flat adds -> percent multipliers -> clamp`) and recompute derived stats (`maxHp`, `attack`, `defense`, `crit`) on demand; never persist derived stats as source of truth.
- **Define items, quests, and dialogue as data.** Store catalog definitions in `ReplicatedStorage` `ModuleScript`s and persist only compact player progress (IDs, counts, quest progress, narrative flags) on the server via `roblox-datastores`.
- **Apply dialogue mutations on transitions, not revisited lines.** Writing `gold -= 50` on a revisitable line node drains currency repeatedly; mutate variables on the choice transition or guard with a `seen` flag.
- **Validate dialogue graphs before shipping.** Verify every `to`/`next` target exists, every node terminates (`choices`, `next`, or `end`), and no condition references an undeclared flag. Never execute untrusted strings via `loadstring`.
- **Localize from day one.** Author dialogue lines and item labels using string-table keys (`DLG_GUARD_01`) resolved via `LocalizationService` or a fallback lookup table rather than hardcoded prose.

## Workflow

1. **Inspect existing data and persistence.** Use `search_game_tree` and `script_read` to check existing item catalogs, inventory schemas, quest trackers, and DataStore profiles.
2. **Author data modules.** Use `multi_edit` to define base stat formulas, item/equipment tables, quest definitions, and branching dialogue graphs in `ReplicatedStorage` `ModuleScript`s.
3. **Wire server authority and client UI.** Resolve XP, damage, loot, quest turn-ins, and dialogue state changes (`set`/conditions) authoritatively on the server; replicate only the active dialogue node/eligible choices and UI state to `roblox-ui-systems`.
4. **Test full loops and edge cases.** Run `start_stop_play` and verify equip/unequip round-trips, multi-level XP overflow, mid-quest save/reload, and every dialogue branch via `get_console_output`.

## References

- Base attributes, reversible modifier stacking, and derived combat stats: notes title="Gameplay RPG and Dialogue reference" section="Base Derived Stats and Modifier Layers"
- Damage formulas, XP curves, inventory/equipment data, and quest state machines: notes title="Gameplay RPG and Dialogue reference" section="Damage Curves Inventory and Quest States"
- Data-driven branching dialogue graph, safe evaluator, runner, and validation: notes title="Gameplay RPG and Dialogue reference" section="Data-Driven Branching Dialogue Runner"
- Tools Saved Inventory and Owner-Only Replication: notes title="Gameplay RPG and Dialogue reference" section="Tools Saved Inventory and Owner-Only Replication"
- Server-Driven Quests Signal Bus and Chains: notes title="Gameplay RPG and Dialogue reference" section="Server-Driven Quests Signal Bus and Chains"
- Visual Novel Routes Save-Anywhere and Reading UX: notes title="Gameplay RPG and Dialogue reference" section="Visual Novel Routes Save-Anywhere and Reading UX"
