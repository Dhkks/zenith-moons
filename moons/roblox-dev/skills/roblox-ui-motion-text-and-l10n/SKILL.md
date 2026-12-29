---
name: roblox-ui-motion-text-and-l10n
description: Implement disciplined Roblox UI motion language (named TweenInfo tokens, distance-scaled timing, interruption-safe retargeting, SmoothDamp, stagger caps, reduced motion), typography and RichText (FontFace, Gotham migration, MaxVisibleGraphemes typewriter, GetTextBoundsAsync, UIStroke glyph-counter ratio, carry-safe number formatting), and LocalizationService pipelines (AutoLocalize, FormatByKey, LocaleId change updates, +35% expansion, RichText stripping). Use for UI animations, tween glitches, fonts, RichText, text strokes, number formatting, or translating Roblox UI.
---

# Roblox UI Motion, Typography, and Localization

Give Roblox UI crisp, interruption-safe motion, legible multi-language typography without glyph-counter or RichText bugs, and reliable `LocalizationService` formatting that survives live language switches.

## When to use

- Centralizing UI animations into one tokenised `Motion` module with distance-scaled durations, interruption safety, stagger caps, and `ReducedMotionEnabled` fallbacks.
- Setting up a `FontFace` type scale, migrating removed `Enum.Font.Gotham*` fonts, writing `MaxVisibleGraphemes` typewriters, escaping untrusted `RichText`, tuning text `UIStroke` thickness, or formatting abbreviated numbers.
- Wiring `LocalizationService`, `AutoLocalize` flags, parameterised `FormatByKey` strings, RTL/expansion-safe layouts, and live `LocaleId` refreshes.

## Rules

- **Centralize motion tokens and obey exit/interruption laws.** Create `TweenInfo` in one `Motion` module only. Exits run faster than entrances (`0.6–0.75x`) with `In` easing and **never `Back In`**. Always check `state == Enum.PlaybackState.Completed and not wantOpen` before hiding, scale retarget durations by remaining progress fraction, accept input on the first visible frame, and cap list staggers at `<= 0.4 s`.
- **Animate cheap properties only.** Tween a dedicated child `UIScale` for pops—never tween `Size` (triggers `TextScaled` stepping and layout reflow) and **never tween `UIStroke.Thickness` on text** (re-rasterises glyph cache every frame). Pause `RepeatCount = -1` loops while hidden.
- **Use `FontFace` and protect glyph readability.** Replace removed `Enum.Font.Gotham*` with `Font.fromName("Montserrat", Enum.FontWeight.Heavy)` (or `BuilderSans`). Never pair `TextScaled` with `AutomaticSize`. Keep text `UIStroke` at `8–12%` of text size and **`<= 7%`** on heavy rounded fonts (`FredokaOne`) so counters (`0, 6, 8, 9, a, e`) stay open.
- **Escape and filter RichText, and measure with `GetTextBoundsAsync`.** Escape `& < > " '` on any dynamic/untrusted string before enabling `RichText`, and filter user text server-side via `TextService:FilterStringAsync`. Use `TextService:GetTextBoundsAsync(GetTextBoundsParams)` inside `pcall` instead of legacy `GetTextSize`.
- **Disable `AutoLocalize` on dynamic labels and re-render on `LocaleId`.** Turn `AutoLocalize = false` on numbers, player names, codes, and script-formatted labels so Automatic Text Capture does not burn translation quota. Pass `{Param}` keys from the server, format via `Translator:FormatByKey`, listen to `GetPropertyChangedSignal("LocaleId")`, and never rely on RichText tags surviving automatic translation.
- **Build reveals from the settled state.** The server saves the result first. One settle function serves the end, the skip and reduced motion. A tap during a reveal only skips; it never rolls, buys or equips.

## Workflow

1. **Audit existing tweens, fonts, and strings.** Use `script_read` and `execute_luau` to find scattered `TweenInfo.new`, `Enum.Font.Gotham*`, `TextScaled + AutomaticSize` conflicts, unescaped `RichText`, and dynamic labels left with `AutoLocalize = true`.
2. **Install shared Motion, Text, and Localization modules.** Use `multi_edit` to add `Motion` (tokens, `stagger`, `SmoothDamp` / reduced-motion strip), `TextUtil` (`typewrite`, `measureWidth`, `escapeRichText`, `short`), and `LocHelper` (`GetTranslatorForPlayerAsync` + `LocaleId` signal).
3. **Fix typography and layout expansion.** Apply `AutomaticSize`, `TextWrapped`, `LineHeight` (`1.15–1.3`), `UIStroke` ratios, and `AutoLocalize = false` on dynamic fields via `execute_luau` / `multi_edit`.
4. **Verify in Play mode.** Run `start_stop_play`, rapid-toggle panels (`10 taps/s`), toggle `ReducedMotionEnabled`, test pseudo-localized `+40%` strings and live locale switches, and inspect smoothness and legibility via `video_capture` and `screen_capture`.

## References

- Five motion verbs, perception bands, sqrt(px) distance scaling, interruption/retargeting, SmoothDamp, stagger caps, and reduced motion: notes title="Roblox UI Motion Text and L10n reference" section="UI Motion Language Timing and Interruption Math"
- FontFace & Gotham migration, MaxVisibleGraphemes typewriter, GetTextBoundsAsync, RichText tags/escaping, UIStroke counter ratio, and 3-sig-fig number formatting: notes title="Roblox UI Motion Text and L10n reference" section="Typography RichText Escaping and Text Strokes"
- Automatic Text Capture, AutoLocalize discipline, quota rules, FormatByKey parameters, +35% expansion, RichText stripping, and LocaleId updates: notes title="Roblox UI Motion Text and L10n reference" section="Localization AutoLocalize and Dynamic Formatting"
- Reward, egg and chest reveals: laws, rarity beats, skip safety and acceptance: notes title="Roblox UI Motion Text and L10n reference" section="Reveal Sequences Skip Safety and Beats"
- Reveal module code: notes title="Roblox UI Motion Text and L10n reference" section="Reveal Module"
- Egg reveal code with request id and tap to skip: notes title="Roblox UI Motion Text and L10n reference" section="Egg Reveal Example"

- Orthogonal panel choreographies (`Burst`, `Unroll` with blank-paper hold, `Orbit` split arcs): notes title="Roblox UI Motion Text and L10n reference" section="Orthogonal Panel Choreographies"
