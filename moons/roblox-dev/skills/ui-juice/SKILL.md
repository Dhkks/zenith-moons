---
name: ui-juice
description: Build juicy Roblox buttons and shop UI with native instances and one Juice LocalScript, no plugin. Use for button hover/press feel, 3D lip buttons, gleam, burst, ripple, squish, magnet, pop, cascade, pulse, jelly, wiggle, rays, shake, glow, spin, animated gradient fill or outline (flow, stroke), falling pictures, jump, drop, swing, shop window polish, or "make the UI feel alive".
---

# Roblox UI Juice

Add shop-style button and window effects with one `LocalScript` named `Juice` that reads attributes on UI elements. Built on `UIScale`, `UIGradient`, `UIStroke` and `TweenService`. No plugin needed. Client only.

## When to use

- Building a shop button, reward button, or premium card.
- Adding hover, press, click, entrance or idle-attention effects to existing UI.

## Rules

- **Effects are attributes.** Copy the Juice runtime once into the `ScreenGui`, set `DesignH` (design frame height) on the `ScreenGui` or screen plane, then set `Smooth = true`, `Gleam = true` and so on. Never write a separate script per effect when the runtime has it.
- **Stacking is fine.** Scale effects multiply on one `UIScale`, rotation effects add. Only one `Position` effect (Up, Magnet, Shake) per element. In a list or grid, wrap the element in a cell `Frame` for `Position` or `Size` effects.
- **Hand recipes** for jump, drop, reveal, swing, pixels and spring: write them from the note maths in their own `LocalScript`.
- **Client only.** Run effects in a `LocalScript`.
- **Text always has a black `UIStroke`** (thickness 3).
- **Clip `Frame` needs `ClipsDescendants = true`** so texture and highlight stay inside the box; it ignores `UICorner`, so a rounded clip around a moving child (`Spin`, `Fall`) is a `CanvasGroup` with a `UICorner`; check it clips in Play, else inset a `ClipsDescendants` frame by 0.3 x the radius. Icons that hop (jump) sit outside the clipped frame.
- **No Overlay or additive blend, no layer blur in Roblox UI.** Fake with transparency and `UIGradient`. Gleam on an image needs a white `Sheen` child.
- **Effects run only in Play.** Stop play before editing.

## Workflow

1. Build the layers with `execute_luau` or `multi_edit` under `StarterGui` (see the button table).
2. Add the `Juice` `LocalScript` once, then the effect attributes and tunables.
3. Start Play with `start_stop_play`.
4. Check layout with `screen_capture`, motion with `video_capture` or sampled values via `execute_luau` (Client). Look for `[Juice]` warnings in the output.
5. Compare to the defaults, fix, repeat. Stop after 3 rounds per effect.
6. Stop Play before editing again.

## References

- Button layers (300 x 100) and build rules: notes title="Ui-juice reference" section="Button construction"
- Juice runtime setup, stacking and limits: notes title="Ui-juice reference" section="Juice runtime"
- Juice runtime code, 5 parts pasted in order into one LocalScript: notes title="Ui-juice reference" section="Juice code 1" (then "Juice code 2" to "Juice code 5")
- Every effect attribute with trigger, tunables and defaults: notes title="Ui-juice reference" section="Effect attributes"
- Jump, drop, reveal, swing, pixels, spring: notes title="Ui-juice reference" section="Entrance and item effects"
- Shop window layout and the Studio check loop: notes title="Ui-juice reference" section="Shop layout and check loop"
