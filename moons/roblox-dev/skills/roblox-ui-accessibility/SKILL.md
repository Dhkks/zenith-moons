---
name: roblox-ui-accessibility
description: Design and audit accessible, inclusive Roblox UI and gameplay controls covering GuiService PreferredTextSize, PreferredTransparency, ReducedMotionEnabled, WCAG contrast and Oklab colour-blind safe palettes, subtitles and directional sound captions, HapticEffect cues, camera comfort and photosensitivity FlashGate limits, server-validated difficulty assists and cognitive load, input remapping, one-handed presets, and cross-device onboarding prompts. Use when auditing accessibility, fixing small phone text, adding colour-blind modes, captions, reduced motion, camera shake limits, assist sliders, or key rebinding.
---

# Roblox UI Accessibility and Inclusive Design

Build Roblox experiences whose defaults pass readability, colour-vision, audio, motion-comfort, motor, and cognitive-load checks across phone, tablet, desktop, and TV without relying on players hunting through settings.

## When to use

- Supporting `GuiService.PreferredTextSize`, `PreferredTransparency`, and `ReducedMotionEnabled` live at runtime.
- Auditing palettes for protanopia, deuteranopia, tritanopia, and greyscale lightness separation, or adding colour-blind semantic themes.
- Building subtitles, directional sound captions, volume-group clarity presets, and `HapticEffect` tactile cues.
- Implementing camera comfort settings (FOV, shake, vignette, horizon lock) and a rolling `FlashGate` photosensitivity limiter.
- Adding server-authoritative difficulty assists, cognitive-load controls, key remapping, one-handed presets, movable touch buttons, or tokenised cross-device onboarding prompts.

## Rules

- **Honour all three `GuiService` preferences live.** Listen to `PreferredTextSize`, `PreferredTransparency`, and `ReducedMotionEnabled` via `GetPropertyChangedSignal`. Never set `TextScaled = true` everywhere (it ignores `PreferredTextSize`), and multiply authored `BackgroundTransparency` by `PreferredTransparency` on glass plates.
- **Meet rendered text and contrast floors.** Keep drawn text `>= 12 px` on phones (`>= 14 px` body, `>= 24 px` TV body), body contrast `>= 4.5:1` (`>= 3:1` large text and UI glyphs), and text `UIStroke` at `8–12%` of size (`<= 7%` on heavy rounded fonts so counters stay open).
- **Never convey gameplay meaning by hue alone.** Pair colour with lightness separation (`|dL| >= 0.15`), shapes, icons, patterns, or words. Ship semantic token palettes instead of `ColorCorrectionEffect` (which cannot daltonise).
- **Cap flashes and respect reduced motion.** Route all large flashes (including other players' ultimates) through a client `FlashGate` capping at `<= 2` flashes per rolling `1 s` window (WCAG ceiling is 3). Under `ReducedMotionEnabled`, snap spatial transforms and stop idle loops while keeping short fades and colour changes.
- **Keep gameplay assists and remaps server-validated.** Validate, reject `NaN`, snap, clamp, and rate-limit assist dials on the server, lock fairness-affecting dials in combat, and stamp `Assisted` onto scores at earn time. Save remap diffs only, render keyboard labels with `UserInputService:GetStringForKeyCode`, and reset toggle states on `Enum.UserInputState.Cancel`.
- **Tokenise prompts by live input device.** Resolve `{INTERACT}` tokens client-side from `UserInputService.PreferredInput` and `LastInputTypeChanged`, with separate touch verbs and gamepad-reachable tutorial buttons.

## Workflow

1. **Audit current UI and settings.** Use `script_read` and `execute_luau` to inspect existing `ScreenGui` text sizing, `TextScaled` usage, contrast pairs, flash triggers, camera scripts, and `ContextActionService` / `InputContext` bindings.
2. **Install core accessibility services.** Use `multi_edit` to add `UiScaleController` (fit-clamped `UIScale`), `Theme` semantic colour-blind palettes, `Comfort` + `FlashGate`, `Captions` + volume groups, and server-authoritative `Assists` / `InputSchema`.
3. **Run automated Edit-mode audits.** Execute `TextAudit` and `PaletteAudit` (Machado 2009 + Oklab distances) via `execute_luau` to catch clipped labels, `TextScaled` misuse, `< 12 px` rendered text, tight `MaxTextSize`, and collapsing colour pairs.
4. **Verify live across preferences and devices.** Launch `start_stop_play`, toggle `PreferredTextSize` (`Largest`), `PreferredTransparency`, `ReducedMotionEnabled`, colour-blind modes, and longest-language strings across phone (`667x375`, `844x390`), desktop, and TV viewports; inspect with `screen_capture` and `video_capture`.

## References

- GuiService preferences, WCAG contrast, device/player UI scale clamping, and TextAudit: notes title="Roblox UI Accessibility reference" section="GuiService Preferences Text Scale and Readability Audits"
- Colour-vision deficiency rules, semantic palettes, 3D telegraphs, and Machado/Oklab PaletteAudit: notes title="Roblox UI Accessibility reference" section="Colour-Blind Safe Palettes and Oklab Auditing"
- Subtitles, directional sound captions, volume categories, and HapticEffect waveforms: notes title="Roblox UI Accessibility reference" section="Captions Audio Accessibility and HapticEffect"
- Camera comfort, FOV/shake budgets, speed vignette, horizon lock, and FlashGate: notes title="Roblox UI Accessibility reference" section="Motion Sensitivity Camera Comfort and FlashGate"
- Independent assist dials, server sanitization, leaderboard fairness, and cognitive load: notes title="Roblox UI Accessibility reference" section="Difficulty Assists Cognitive Load and Server Authority"
- Key remapping, non-QWERTY labels, one-handed presets, movable touch controls, and cross-device onboarding prompts: notes title="Roblox UI Accessibility reference" section="Input Remapping One-Handed Play and Cross-Device Prompts"
