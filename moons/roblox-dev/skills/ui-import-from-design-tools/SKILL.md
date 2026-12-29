---
name: ui-import-from-design-tools
description: Import a UI mockup made in Photoshop, Photopea, Affinity or any image tool (or Figma exported by hand) into Roblox Studio so it matches the design on every screen. Use for "import this UI", PSD to Roblox, UI importing, exporting layers as PNG, glows, rebuilding a mockup as a ScreenGui, converting Offset to Scale ("ultra scale", scale every descendant), fixing ZIndex order, UIAspectRatioConstraint placement, UI that stretches or breaks on phone or tablet, or polishing an imported UI. For a Figma file with a link, use figma-to-studio.
---

# UI import from design tools

Export each static piece of a mockup as its own PNG, upload it, and rebuild the screen in Studio with scale-only layout, fixed ZIndex bands and one aspect constraint per container, aligned against a semi-transparent reference image of the mockup.

## When to use

- The mockup is a PSD, Photopea, Affinity or other image file, or a folder of exported PNGs.
- A Figma design without a link or without the Figma MCP (exported by hand). With a Figma link, use `figma-to-studio`; its build still follows the Studio rules here.
- An imported UI that stretches, overflows or breaks on phone, tablet or 4:3: run the Ultra Scale pass and the device check.

## Rules

- **Export differs per tool, import is the same.** Give the user the export steps for their tool (notes section "Export per tool"). Ask for a full render of the screen to use as the reference.
- **Names first.** Every layer is named before export; the PNG and the Studio instance keep that name.
- **Export only static art.** Hide text layers, simple solid shapes and changing parts before export, and rebuild them live. Glows are separate PNGs exported in white, recoloured with `ImageColor3`.
- **Text is live** when Roblox has the font: `TextLabel`, `TextScaled` + `UITextSizeConstraint`, child `UIStroke` (never `TextStroke`). A missing font or a styled text (gradient, texture) is baked only after the user's yes.
- **Scale only.** Final layout has no Offset in `Position`, `Size`, `UIPadding`, layout padding, grid cells or `UICorner`. Run the Ultra Scale code after placing. `UIStroke` keeps pixels and scales from `BaseThickness`.
- **Anchors before positions.** Containers and anything that animates use `AnchorPoint = (0.5, 0.5)`.
- **ZIndex bands.** Glow -1, background 0, content 1, header 2, text 3, close button 4, reference 50. `ZIndexBehavior = Sibling`.
- **One aspect constraint per main container.** Never on every child.
- **Images:** `ScaleType.Fit` (never `Stretch`), 9-slice for stretching panels, `ResampleMode.Default`, `ImageButton` with `AutoButtonColor = false` for buttons.
- **Upload.** Say up front: images go to the signed-in Studio user's inventory, moderation can hold art, rate limits apply.
- **Done means it matches** at 1920 x 1080 and holds on phone, tablet and VGA emulation.

## Workflow

1. Ask for the source (file or PNG folder), the full reference render and the font names. If there are no PNGs yet, give the export steps for the user's tool and wait.
2. List every piece: PNG, live text, native shape, 9-slice or glow, with its ZIndex band. Show the list before building.
3. Upload with `upload_image` (Studio MCP): serve the PNGs from a local `http://127.0.0.1:<port>/` server and pass all URLs in one batched call. It returns URL -> `rbxassetid://<id>`. A URL with no id failed: report it, never invent an id. Last: the user uploads in Asset Manager and gives the ids.
4. Check each live font with `execute_luau`. Ask before any substitute.
5. Build with `execute_luau`: `ScreenGui`, centred container, `Reference` image at 50% transparency, then pieces anchored and placed against it, glows under their piece, repeated items in layouts.
6. Run the Ultra Scale code on the container. Read its printed count and any skipped grid.
7. Device check: delete `Reference`, `screen_capture` at 1920 x 1080, then phone, tablet and VGA. Fix and repeat, max 3 rounds. Then tell the user what still differs.

## References

- Export steps per tool: notes title="UI import reference" section="Export per tool"
- PNG vs live vs native, image and text settings: notes title="UI import reference" section="What to export and what to rebuild"
- Container, reference image, anchors, naming: notes title="UI import reference" section="Studio build order"
- ZIndex bands, glows, strokes, clipping: notes title="UI import reference" section="ZIndex layers"
- Aspect constraints, scroll frames, grids: notes title="UI import reference" section="Constraints and screens"
- Offset to Scale pass (Luau): notes title="UI import reference" section="Ultra Scale code"
- Device check loop: notes title="UI import reference" section="Check on devices"
- Stroke scaling and pixel grid fix: notes title="Roblox UI Kits and Styles reference" section="Pure Component Kit Architecture and Contract Naming"
- Bar fill with a gradient cut: notes title="Figma-to-studio reference" section="Bake or live"
- Hover, press and glow effects: notes title="Ui-juice reference" section="Effect attributes"

- AI concept to layered RGBA decomposition, trimmed-sprite pivot math, offline lab, and world-off proof: notes title="UI import reference" section="AI Concept to Layered GUI Decomposition and Pivot Math"
