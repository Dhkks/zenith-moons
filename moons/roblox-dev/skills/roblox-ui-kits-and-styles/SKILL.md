---
name: roblox-ui-kits-and-styles
description: Build themed, style-consistent Roblox UI kits, HUDs, shops, inventories, settings panels, loading screens, main menus, toasts, reward popups, and damage numbers through the Roblox Studio MCP across six genre styles (Stud Simulator, Battlegrounds, Kinetic Comic, Cyber Holo, Manga Ink, Dark Fantasy) plus 25 visual style vocabularies. Use when the user asks to style or reskin Roblox UI, build a procedural zero-upload UI kit, match a genre aesthetic (simulator, battlegrounds, comic, cyberpunk, manga, dark fantasy), add procedural UI shapes (chamfers, slants, scanlines, screentone, speed lines), bake ScreenGuis into StarterGui, or run phone and visual critique audits.
---

# Roblox UI Kits and Styles

Author reusable, theme-driven Luau UI kits that bake inspectable `ScreenGui` hierarchies into `StarterGui` at edit time and wire themselves automatically at runtime, without requiring uploaded image assets up front.

## When to use

- Building a cohesive HUD, shop, inventory, settings menu, loading screen, main menu, or feedback layer (toasts, popups, level-up splashes, damage numbers) in a named genre style.
- Reskinning existing Roblox UI to match a target aesthetic (Stud Simulator, Battlegrounds, Kinetic Comic, Cyber Holo, Manga Ink, Dark Fantasy, or any of 25 genre visual directions).
- Creating procedural zero-upload UI geometry and surface treatments (`Path2D` chamfered frames, slanted parallelograms, halftone screentone, scanlines, gloss streaks, corner brackets, ornate borders).
- Setting up a single attribute-driven `Motion` runtime and automated edit-time/play-mode/phone UI audits via Studio MCP.

## Rules

- **Drive every visual token from a theme table.** Keep colors, `FontFace` roles, stroke weights, corner radii, shape flags, motion timings, and surface decorators inside theme modules. Never hard-code theme colors or fonts inside component builders.
- **Keep builders pure and bake real instances.** Component builders take `(theme, props)` and return plain Instances without yielding or player dependencies, so the same code bakes editable `ScreenGui` trees into `StarterGui` and runs at runtime.
- **Preserve stable contract names and rebuild guards.** Name panel anatomy consistently (`ScreenGui > Main` with `TitleTab`, `Close`, `List`/`Grid`/`Body`, hidden `Template`, child `Label` on gradient buttons, `Fill` on bars, `Amount` on currency readouts, `Cooldown` on slots). Mark baked GUIs with `UIKitBuilt = true` and never overwrite hand-authored `ScreenGui` instances without explicit approval.
- **Work with zero uploads first.** Default themes must look complete with `assets = {}` using procedural primitives, `UIShadow`, `Path2D`, `UIGradient`, and built-in `rbxasset://textures/whiteCircle.png` fallbacks. Treat uploaded textures and icon packs as an optional polish pass.
- **Respect Studio rendering and layout limits.** Do not rely on `UIBlur` (it does not blur GUI in edit or play); use translucency, scanlines, or camera `BlurEffect`. Convert `UIGridLayout` scale cells inside auto-sizing `ScrollingFrame` containers to pixel sizes on `AbsoluteSize` changes. Never rotate a scrolling container (`Rotation ~= 0` disables `ClipsDescendants`).
- **Protect phone usability and accessibility.** Enforce `>= 44 px` touch targets via `UISizeConstraint`, rescale `UIStroke`/`Path2D` thickness from a `BaseThickness` attribute against viewport height, cap `TextScaled` labels with `UITextSizeConstraint`, keep the top bar (`CoreUISafeInsets`) and bottom-left thumbstick zone clear, guard hover scale with `UserInputService.MouseEnabled`, and honor `GuiService.ReducedMotionEnabled`.

## Workflow

1. **Select target place and style.** Confirm the active Studio place, inspect existing `StarterGui` screens with `script_read` or `execute_luau`, and pick one of the six kit themes (or define a custom theme from the 25-style vocabulary).
2. **Install the pure kit modules and runtime.** Create folders with `execute_luau` and install `ReplicatedStorage.UIKit` (`Util`, `Decor`, `Controls`, `Containers`, `Readouts`, `Feedback`, `Screens`, `Motion`, `Themes/<Style>`) plus `StarterPlayer.StarterPlayerScripts.UIRuntime` via `multi_edit`.
3. **Run structural verification in Edit mode.** Execute a self-test script via `execute_luau` using a cloned kit (`require(kit:Clone())` to bypass edit-time module caching) asserting non-nil theme tokens, contract child names, `BaseThickness`, `UITextSizeConstraint`, `MinSize >= 44`, and number abbreviation edge cases.
4. **Bake screens one call at a time.** Run one `execute_luau` per `ScreenGui` (yielding with `task.wait()` between batch screens), tagging built GUIs with `UIKitBuilt = true` and applying initial viewport stroke scaling.
5. **Visual critique loop.** Bring the Studio window to the foreground, capture each screen with `screen_capture`, compare layout density, stroke weight, and palette against the style checklist (and 2–3 style references if available), fix issues, and re-capture.
6. **Playtest runtime behavior and motion.** Launch play mode via `start_stop_play`, verify one-panel-at-a-time modal switching, 60-item grid scrolling to the final row, press/hover/toggle/slider/tab/toast/count-up behavior via `execute_luau` (and `video_capture` for motion review), and confirm clean output.
7. **Run phone viewport audit.** Emulate an `844x390` landscape phone, rebuild responsive strokes/grids, run an `execute_luau` scan checking visible `GuiButton.AbsoluteSize >= 44` and `TextLabel.TextFits == true`, capture via `screen_capture`, and fix every finding before returning to desktop.
8. **Optional texture and icon polish.** Generate or prepare tileable textures (`generate_texture`) and style-matched icons, upload via `upload_image` (or source verified assets with `search_asset` / `insert_asset`), wire returned `rbxassetid://` IDs into `theme.assets`, wait for moderation, and re-capture.

## References

- Studio rendering capabilities, spike findings, and procedural zero-upload decorators: notes title="Roblox UI Kits and Styles reference" section="Studio UI Rendering Capabilities and Procedural Decor"
- Six complete genre themes (palettes, fonts, shapes, motion, checklists) and 25-style visual vocabulary: notes title="Roblox UI Kits and Styles reference" section="Six Roblox Genre UI Themes and Visual Vocabulary"
- Pure component builders, contract naming, 35-piece catalog, pixel-grid fix, stroke scaling, and abbreviation: notes title="Roblox UI Kits and Styles reference" section="Pure Component Kit Architecture and Contract Naming"
- Attribute-driven Motion runtime, zero-code wiring, screen zones, touch limits, and accessibility: notes title="Roblox UI Kits and Styles reference" section="Attribute-Driven Motion Runtime and UX Rules"
- Studio MCP installation, visual critique, playtest/phone audits, asset uploads, and licensing rules: notes title="Roblox UI Kits and Styles reference" section="Studio MCP Build Verify and Asset Pipeline"
- StyleSheet Design Systems and Visual Audits: notes title="Roblox UI Kits and Styles reference" section="StyleSheet Design Systems and Visual Audits"
- Ink-and-Candy Kit Tokens and Glossy Icon Craft: notes title="Roblox UI Kits and Styles reference" section="Ink-and-Candy Kit Tokens and Glossy Icon Craft"

- Additional archetypes (`Paper pixel`, `Minimal fantasy`, `Futuristic ticket-cut`) and Look-Motion split: notes title="Roblox UI Kits and Styles reference" section="Additional Art-Direction Archetypes and Look-Motion Split"
