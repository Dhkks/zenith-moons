---
name: roblox-ui-menus-and-interactions
description: Build production Roblox menus (shop, settings, codes, daily/playtime rewards, quests, rebirth), virtualized scrolling grids for large inventories, drag-and-drop slots and sliders with UIDragDetector, multi-touch gestures (pinch, pan, swipe, long press), and declarative UI with React-Lua, Fusion 0.3, or Vide. Use when building game menus, virtualizing 300+ item inventories, implementing UIDragDetector drag-and-drop or sliders, handling touch gestures, or structuring React-Lua / Fusion UI.
---

# Roblox UI Menus, Virtualized Inventories, and Interactions

Implement responsive, server-authoritative game menus, high-count recycled inventory grids, `UIDragDetector` interactions, multi-touch gestures, and clean declarative UI bindings without frame hitches or stale client state.

## When to use

- Building standard Roblox menus: Shop, Settings, Codes, Daily/Playtime Rewards, Quests, or Rebirth panels.
- Fixing inventory lag on `300+` items by replacing `UIGridLayout` with a pooled virtualized grid and gamepad index navigation.
- Implementing drag-and-drop inventory slots, reorderable lists, or constrained sliders using `UIDragDetector`.
- Adding pinch-to-zoom, pan, swipe, or long-press touch gestures without breaking Roblox's default thumbstick or camera.
- Adopting or migrating to declarative UI (`React-Lua`, `Fusion 0.3`, or `Vide`) or hybrid Studio-template hydration.

## Rules

- **Keep every menu outcome server-authoritative.** Render `claim` / `claimed` / `locked` / `skip` / `pending` states on buttons (`Interactable = false` while `pending`), prompt purchases with `MarketplaceService` only (grant in `ProcessReceipt` / server ownership check), validate and rate-limit codes on the server (`~5/min`), reset dailies at fixed UTC midnight, and share one config module for displayed odds and server rolls.
- **Pick one Settings save model.** Either auto-save via a debounced client buffer (flush on idle/close, never per slider tick) or use explicit Apply/Reset with discard confirmation—never mix both. Set slider fill `Size` directly during drag (never tween while dragging).
- **Virtualize above ~300 items.** Keep `inventory -> view (sorted/filtered keys) -> pooled cells` separate, disable `AutomaticCanvasSize` and `UIGridLayout`, release leaving cells before acquiring new ones, use plain `string.find(..., 1, true)` for search, always end `table.sort` with a unique tiebreaker, and drive gamepad nav via data index + `scrollToIndex`.
- **Use `UIDragDetector` cleanly with layout containers.** Never drag a child inside `UIListLayout`/`UIGridLayout` directly: use `CustomOffset`, spawn a ghost in a top-level `DragLayer` matching `IgnoreGuiInset`, drop-test via `BasePlayerGui:GetGuiObjectsAtPosition`, and validate the move on the server.
- **Avoid cumulative touch-gesture traps.** `TouchPinch.scale` and `TouchPan.totalTranslation` are cumulative from `Begin`; apply ratios/deltas against the `Begin` baseline. Always provide a visible button alternative for every gesture.
- **Keep declarative UI reactive, not per-frame.** Never drive 60 Hz animations through React state (use `TweenService` or Fusion `Spring`), use stable item IDs as list keys, enforce one owner per property in hybrid Studio templates, and always clean up scopes/effects.

## Workflow

1. **Inspect existing UI data flow and counts.** Use `script_read` and `execute_luau` to check item counts, menu remotes, `ScreenGui` inset modes, and whether the project uses imperative Luau, React-Lua, Fusion 0.3, or Vide.
2. **Build menu, virtual grid, or interaction modules.** Use `multi_edit` to implement menu controllers (with `pending` lockouts and UTC timers), `createVGrid` (with weak-keyed `lastKey` signature cache), `UIDragDetector` sliders/slots, touch recognisers, or scoped Fusion/React-Lua views.
3. **Wire server validation and gamepad/touch fallbacks.** Ensure drag-drops, code redemptions, and reward claims send intents to server remotes, bind `ContextActionService` D-pad nav for virtual grids, and add tap-to-move / button alternatives for touch gestures.
4. **Stress-test in Play mode.** Run `start_stop_play`, test `1,000`-item scroll/search/sort, rapid double-taps under latency, drag-and-drop across scrolling containers, multi-touch gestures, and gamepad navigation; inspect via `screen_capture` and `video_capture`.

## References

- Shared menu anatomy, Shop/Settings/Codes/Rewards/Quests/Rebirth rules, and widget state matrices: notes title="Roblox UI Menus and Interactions reference" section="Menu Archetypes Shop Settings Codes and Rewards"
- Pooled virtualized grid, search/sort gotchas, weak-key bind cache, gamepad index nav, and snapshot+delta networking: notes title="Roblox UI Menus and Interactions reference" section="Virtualized Lists and Large Inventories"
- UIDragDetector sliders, ghost-layer slot drag-and-drop, list reordering, and touch hold thresholds: notes title="Roblox UI Menus and Interactions reference" section="Drag-and-Drop and Sliders with UIDragDetector"
- Built-in vs raw multi-touch gestures, cumulative scale trap, thumbstick coexistence, and gesture recipes: notes title="Roblox UI Menus and Interactions reference" section="Touch Gestures Pinch Pan Swipe and Long Press"
- React-Lua, Fusion 0.3, and Vide architecture, Studio template hydration, and migration pitfalls: notes title="Roblox UI Menus and Interactions reference" section="Declarative UI with React-Lua Fusion and Vide"
