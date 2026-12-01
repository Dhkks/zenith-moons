---
name: roblox-ui-systems
description: Build responsive, accessible Roblox ScreenGui interfaces with UDim2 scale/offset layouts, UIListLayout/UIGridLayout/UIFlexItem, CoreUISafeInsets, GuiButton.Activated, gamepad GuiService.SelectedObject focus graphs, modal focus traps, screen state stacks, event-driven HUD updates, and ReducedMotionEnabled transitions. Use for Roblox HUDs, menus, inventories, shops, clipping UI, mobile touch overlap, or controller navigation.
---

# Roblox UI Systems and Cross-Device UX

Author readable, editable `ScreenGui` hierarchies that adapt across desktop, mobile portrait/landscape, tablet, and console with full mouse, touch, and gamepad support.

## When to use

- Building HUDs, inventories, shops, settings menus, ability bars, or modal overlays in `StarterGui`.
- Fixing UI that clips on phones, hides behind topbars/notches, overlaps touch thumbstick/jump controls, resets on respawn, or traps/loses gamepad focus.
- Refactoring a giant procedural `LocalScript` UI into an inspectable Explorer hierarchy with event-driven updates.

## Rules

- **Author shells in Explorer, repeat only data.** Keep headers, containers, sidebars, and footer frames as named Instances in `StarterGui`; generate only repeated list/grid entries from templates.
- **Choose `ResetOnSpawn` deliberately.** Persistent menus and HUDs usually set `ResetOnSpawn = false`; never hold stale references to destroyed `PlayerGui` clones.
- **Use `CoreUISafeInsets` for interactive UI.** Only decorative full-bleed backdrops should use `ScreenInsets = Enum.ScreenInsets.None`. Keep touch buttons clear of bottom-left movement and bottom-right jump regions.
- **Reflow by `AbsoluteSize`, never scale desktop blindly.** Combine `UDim2` scale/offset, `AnchorPoint`, `UIListLayout` (`HorizontalFlex`/`VerticalFlex`, `UIFlexItem`), `UIGridLayout`, `AutomaticSize`, `AutomaticCanvasSize`, and `UISizeConstraint`/`UITextSizeConstraint`. Reflow layouts at content-driven breakpoints.
- **Drive HUDs from events, not `RenderStepped` polling.** Subscribe to attribute changes, signals, or remotes and update only when state changes.
- **Support mouse, touch, and gamepad together.** Use `GuiButton.Activated`, set `GuiService.SelectedObject` on menu open (only after render and for non-touch nav), trap modal focus with `SelectionGroup = true` + `SelectionBehavior* = Enum.SelectionBehavior.Stop` (never deprecated `GuiService:AddSelectionParent()`), and honor `GuiService.ReducedMotionEnabled`.

## Workflow

1. **Inspect existing UI language.** Use `search_game_tree`, `inspect_instance`, and `screen_capture` to audit existing `StarterGui` screens, fonts, palette, spacing, corners, and reusable components.
2. **Author the Explorer shell.** Use `execute_luau` to create semantic `ScreenGui` hierarchies with `UIPadding`, layouts, constraints, `AutomaticCanvasSize`, and clean role-based names.
3. **Wire state stack, events, and input.** Use `multi_edit` to connect event-driven view updates, a push/pop screen stack, `GuiButton.Activated`, `ContextActionService` / `InputContext` modal actions, and cancelable `CanvasGroup` fade transitions.
4. **Verify across viewports and inputs.** Run `start_stop_play`, test desktop, mobile portrait/landscape, tablet, and gamepad navigation, test respawn and overflow text, and inspect `screen_capture` and `get_console_output`.

## References

- ScreenGui lifecycle, Explorer structure, and visual quality gates: notes title="Roblox UI Systems reference" section="ScreenGui Lifecycle and Authoring"
- UDim2, UIListLayout Flex, UIFlexItem, AutomaticSize, and responsive breakpoints: notes title="Roblox UI Systems reference" section="Responsive UDim2 and Flex Layouts"
- CoreUISafeInsets, Activated, gamepad focus graphs, and modal SelectionGroup: notes title="Roblox UI Systems reference" section="Safe Insets Input and Gamepad Focus"
- Screen stacks, event-driven HUDs, ReducedMotion, localization, and accessibility: notes title="Roblox UI Systems reference" section="Screen Stacks Event HUDs and Accessibility"
- UI and GUI Motion Patterns: notes title="Roblox UI Systems reference" section="UI and GUI Motion Patterns"
- UI Debounce Animation List and Scaler Recipes: notes title="Roblox UI Systems reference" section="UI Debounce Animation List and Scaler Recipes"
- AlwaysOnTop AutoLocalize BillboardGui and Color3: notes title="Roblox UI Systems reference" section="AlwaysOnTop AutoLocalize BillboardGui and Color3"
- GuiObject Input Signals and Viewport Preferences: notes title="Roblox UI Systems reference" section="GuiObject Input Signals and Viewport Preferences"
- ScrollingFrame SurfaceGui ViewportFrame and Display Sizing: notes title="Roblox UI Systems reference" section="ScrollingFrame SurfaceGui ViewportFrame and Display Sizing"
- TopbarInset UDim2 UIScale UIStroke ZIndex Reduced Motion and Tweens: notes title="Roblox UI Systems reference" section="TopbarInset UDim2 UIScale UIStroke ZIndex Reduced Motion and Tweens"
- WCAG Luminance Contrast and Dual-ScreenGui Safe Areas: notes title="Roblox UI Systems reference" section="WCAG Luminance Contrast and Dual-ScreenGui Safe Areas"
- Announcements Shared Close Headers and UIStroke Ratios: notes title="Roblox UI Systems reference" section="Announcements Shared Close Headers and UIStroke Ratios"
- ScreenGui Traps InputSink and Render Cache: notes title="Roblox UI Systems reference" section="ScreenGui Traps InputSink and Render Cache"
- Safe Insets TopbarInset and Two-Layer Architecture: notes title="Roblox UI Systems reference" section="Safe Insets TopbarInset and Two-Layer Architecture"
- Layout Engine Math Phone Reflow and Viewport Audits: notes title="Roblox UI Systems reference" section="Layout Engine Math Phone Reflow and Viewport Audits"
- Gamepad Selection Traps Console Rules and UI Input: notes title="Roblox UI Systems reference" section="Gamepad Selection Traps Console Rules and UI Input"
