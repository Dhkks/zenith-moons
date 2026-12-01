---
name: gameplay-survival-and-crafting
description: Build Roblox survival, gathering, crafting, and base-building games with dt-scaled needs decay and graded attrition, atomic data-driven recipes and tech-tree DAGs, tool-tier gated harvest nodes with respawn timers, grid/socket base placement validation, day/night threat escalation, and incremental world persistence. Use for survival games, hunger/thirst/temperature, crafting systems, tech trees, resource gathering, or base building.
---

# Gameplay Survival, Crafting, and Base Building

Wire the core survival ladder—**gather -> refine/craft -> unlock tech/stations -> build base -> survive escalating threats**—with server-authoritative atomic crafting, graded need warnings, and sustainable resource respawn.

## When to use

- Designing survival meters (hunger, thirst, temperature, stamina, health) and environmental exposure.
- Implementing data-driven crafting recipes, multi-step refining chains, workstation gates, and tech-tree DAGs.
- Building tool-tier gated resource nodes (trees, ores, crates) with respawn timers and grid-snapped base building.

## Rules

- **Never instant-kill on zero needs.** Scale all decay by `dt`, show early HUD warnings, and apply graded HP attrition when hunger/thirst hit `0` or temperature leaves safe thresholds so players have time to recover.
- **Make crafting and building atomic on the server.** Validate tech unlock, workstation proximity, placement rules, and full ingredient counts *before* removing any materials; then consume all inputs and grant the output/structure in one server step.
- **Gate progression by tool tier and station tier.** Better tools must unlock higher-tier resource nodes, and intermediate refined items (`log -> plank`, `ore -> ingot`) create depth without bloating raw resource counts.
- **Cap inventory and respawn world nodes.** Slot or weight caps make base storage meaningful; timer or distance-based node respawns prevent players from permanently stripping a server bare.
- **Pace threats with the progression ladder.** Pair day (gathering) and night (defense) cycles with telegraphed escalating raids that arrive roughly when players unlock matching defenses.

## Workflow

1. **Inspect existing inventory, lighting, and building assets.** Use `search_game_tree` and `script_read` to inspect resource models, `CollectionService` node tags, `Lighting.ClockTime` cycles, and inventory modules.
2. **Author data tables for items, recipes, and tech DAG.** Use `multi_edit` in `ReplicatedStorage` to define items, multi-step recipes, tech prerequisites, and node drop tables.
3. **Implement server systems.** Build `dt`-scaled needs ticks, tool-tier harvest validation, atomic crafting, grid-snapped placement validation (overlap + ground + reach), and throttled incremental saving (`roblox-datastores`).
4. **Verify progression and edge cases.** Run `start_stop_play` and test partial-ingredient craft rejection, wrong-tier tool rejection, overlap placement rejection, starvation attrition/recovery, and respawn timers via `get_console_output`.

## References

- Survival needs model, dt-scaled decay, and graded attrition: notes title="Gameplay Survival and Crafting reference" section="Survival Needs and Graded Attrition"
- Tech-tree DAGs, atomic multi-step crafting, tool-tier gathering, base snapping, and threat escalation: notes title="Gameplay Survival and Crafting reference" section="Tech Trees Crafting Gathering and Base Building"
- Plot-Relative Gathering Crafting and Grid Placement: notes title="Gameplay Survival and Crafting reference" section="Plot-Relative Gathering Crafting and Grid Placement"
