---
title: Ui-juice reference
---

<!-- tldr:start -->
Native Roblox UI juice with no plugin: one `LocalScript` named `Juice` in the `ScreenGui` reads boolean attributes on any `GuiObject` (Smooth, Up, Turn, Lean, Color, Squish, Ripple, Magnet, Burst, Gleam, Pop, Cascade, Pulse, Jelly, Wiggle, Rays, Shake, Glow, Spin, Flow, Stroke, Fall) and runs them. Effects stack: each owns one `UIScale` channel (scale = product) or one rotation key (rotation = sum). Tunables are attributes with design-px values scaled by `DesignH`. Buttons with no Smooth and no state layers get a default dim press. Entrance and item motions (jump, drop, reveal, swing, pixels, spring) are hand recipes with exact maths. Also the 300 x 100 layered button build and the shop check loop.
<!-- tldr:end -->

## Button construction

Build bottom to top inside one `ImageButton` (or `Frame`). Put a `UIScale` on the button root.

| Layer | Roblox build | Values |
|---|---|---|
| Outer outline | `Frame`, `UICorner`, `UIStroke` | 300 x 100, radius 15, stroke `000000` thickness 4, `ApplyStrokeMode.Border` |
| Edge (3D lip) | `Frame` under the face | `UIGradient` `D9D9D9` to `737373`, rotation 90. Face is 8 px shorter, so the lip shows at the bottom |
| Face | `Frame` | `UIGradient` `FF1414` to `FF9393`, rotation 90 (red at the top) |
| Texture | `ImageLabel`, `ScaleType.Tile` | `TileSize` 30 x 30 (10% of button width), `ImageTransparency` 0.8, `ImageColor3` (255,230,230). No Overlay blend in Roblox |
| Icon | `ImageLabel` behind the text | 190 x 190, `ImageTransparency` 0.5 |
| Text | `TextLabel` | `Enum.Font.Arcade`, size 48, white, `UIStroke` `000000` thickness 3 |
| Highlight | thin `Frame`, rotation 18 | 35 x 187, white, `UIGradient` transparency 1, 0.6, 1 across (fakes blur) |
| Inner glow | `UIStroke` on the face | white, thickness 2, transparency 0.6 |

Rules:
- Face gradient goes saturated to light. Edge gradient goes light grey to dark grey. That contrast gives the 3D look.
- Text always gets a black outline so it reads on every background.
- The clip `Frame` needs `ClipsDescendants = true`.
- Verified in Play: tile 30 px at transparency 0.8 reads as a fine pattern; highlight at 18 degrees looks like a glass streak.

## Juice runtime

How to use:
1. Put the Juice code (sections "Juice code 1" to "Juice code 5") as a `LocalScript` named `Juice` directly in the `ScreenGui` (once per `ScreenGui`).
2. Set `DesignH` (number, the Figma frame height in px) on the `ScreenGui` or on each screen plane. Every distance and size attribute is in design px and is multiplied by `AbsoluteSize.Y / DesignH` of the nearest ancestor that has it. No `DesignH`: 1 design px = 1 screen px.
3. Set effect attributes (`Smooth = true`, `Gleam = true`, ...) and optional tunables on the elements. Elements added later are wired too.

How stacking works:
- Scale: one `UIScale` per element (Roblox honours only one). Each effect owns a channel (`k_btn` Smooth, `k_press` dim, `k_pop` Pop and Cascade, `k_juice` idle loops). `Scale = original Scale x product of channels`. So Smooth + Pulse + Pop all work on one button.
- Rotation: `Rotation = rotation at first use + sum of keys` (`r_hover` Turn or Lean, `r_juice` idle loops).
- Smooth, Squish and the dim press move the `AnchorPoint` to the centre first (same look), so the element grows from its middle.
- `Position` effects (Up, Magnet, Shake) and Squish (`Size`) write the property itself. Use only one of them per element. Inside a `UIListLayout` or `UIGridLayout` the layout owns `Position`: wrap the element in a transparent cell `Frame` and put the effect on the inner element.
- Every effect is wired in a `pcall`. An error prints `[Juice] <effect> on <path>: <error>` and the other effects keep running.

Limits:
- Roblox has no additive blend. `ImageColor3` multiplies, so `Color` on a baked PNG only tints or darkens. Gleam on an image needs a white silhouette child named `Sheen` (figma-to-studio exports it).
- The idle loops run on one `RenderStepped`. Burst particles run on `Heartbeat` only while particles live (max 240 in total).
- Shortcut: burst particles are created and destroyed, not pooled. Pool them if a screen fires bursts many times per second.

Tested in Studio Play (Client datamodel, temporary `ScreenGui`): all 18 effects wired with no error. Sampled: Smooth channel 1.08 hover, 0.9 press, 1 rest while Pulse ran on the same `UIScale`; dim background x0.8 hover, x0.62 press, press scale 0.985; Squish 176 x 54 from 160 x 60 and back; ripple reached the farthest corner and faded; state layers switched; Burst made 12 particles and cleaned up after 0.8 s; Gleam made 2 copies; Lean -8 degrees on card hover; Jelly, Rays, Glow, Shake, Pop and Cascade moved and settled. Spin, Flow, Stroke and Fall (Studio Edit view, same functions on a test loop, Heartbeat): Spin 135 degrees after 1.5 s at 90; Stroke gradient 67.5 degrees at 45, stroke colour set to white; Flow `FlowBands` 3 gave 7 keypoints and `Offset` 0.25 at 1.5 s; Fall had 9 of 12 copies moving, clipped; Stroke without a `UIStroke` errored as designed. A `ClipsDescendants` frame clipped a rotated child to a square-cornered box; a `CanvasGroup` with `UICorner` did not clip in Edit view (not checked in Play).

The runtime is split into 5 sections, "Juice code 1" to "Juice code 5", to fit the notes reader. Paste the code blocks of all 5 in order, with nothing between them, into one `LocalScript` named `Juice`.

## Effect attributes

Set the effect attribute to `true`. Tunables are optional; the defaults are the tested feel. Sizes and distances are design px unless marked.

| Effect | Trigger and motion | Tunables (default) |
|---|---|---|
| (none, button) | Default press when the button has no `Smooth`, no `hover`/`clicked` state layers and no `NoDim`: darkens its image, background and child images, presses scale slightly | `HoverDim` 0.8, `PressDim` 0.62, `PressScale` 0.985. Child images with `NoDim` or `State` are not dimmed |
| `Smooth` | Button scale: hover up, press down, disabled back to 1. `Quad` Out, hover 0.15 s, press 0.08 s | `SmoothHover` 1.08, `SmoothPress` 0.9 |
| `Up` | Hover lifts the element | `UpDist` 6, `UpTime` 0.12 |
| `Turn` | Hover tilts the element, `Back` | `TurnAngle` -5, `TurnTime` 0.14 |
| `Lean` | Tilts when its nearest ancestor button is hovered (icon on a card), `Back` | `LeanAngle` -8, `LeanTime` 0.14 |
| `Color` | Hover colour on image, text or background (the card's hover when inside a button) | `HoverColor` (Color3, required), `ColorIn` 0.14, `ColorOut` 0.25 |
| `Squish` | Press flattens `Size` to (1 + amp) x (1 - amp), `Back`; press takes a third of the time | `SquishAmp` 10 (%), `SquishTime` 0.18 |
| `Ripple` | Circle grows from the click point to the farthest corner and fades. Clipped to the button and its `UICorner` | `RippleColor` white, `RippleOp` 0.4, `RippleTime` 0.45 |
| `Magnet` | Mouse only. Inside the zone the element follows the cursor (pull x distance, max radius) with a spring (K 260, C 14) | `MagnetPull` 0.35, `MagnetRadius` 60 |
| `Burst` | On `Activated` (or click on a non-button, or any change of the `BurstFire` attribute from code): particles fly out from the edge, pop in, shrink and fade. Child `ImageLabel` named `BurstImg` is the particle art (hide it); else round frames | `BurstCount` 12, `BurstTime` 0.6, `BurstDist` 0.6 (x min side), `BurstSize` 12, `BurstSizeMax` = size, `BurstColor`, `BurstAlpha` 0, `BurstShrink` true, `BurstSpin` false, `BurstSpinSpeed` 360, `BurstRandom` false (true: random edge points, staggered), `BurstW` (design width; sizes scale by real width / `BurstW`) |
| `Gleam` | A light band sweeps across, waits, repeats. Text copies itself in white (stroke too); an image uses its white `Sheen` child. Two copies: soft halo and sharp core. Tilted -14 degrees unless the element is a thin strip | `GleamWidth` 0.22, `GleamSpeed` 0.8 (sweep seconds), `GleamCooldown` 2 |
| `Pop` | Each time it becomes visible: scale from small to 1, `Back` | `PopFrom` 0.8, `PopTime` 0.3 |
| `Cascade` | Each time it becomes visible: its visible children pop in one by one (layout order, then top to bottom, left to right), 0.35 s `Back` each | `CascadeGap` 70 (ms) |
| `Pulse` | Idle breathing scale. Tiny elements get a bigger amp so the motion is visible (UI snaps to whole px) | `PulseSpeed` 1, `PulseAmp` 5 (%) |
| `Jelly` | Idle sway: rotation sin wave plus a small scale wobble | `JellySpeed` 1.2, `JellyAmp` 3 (degrees) |
| `Wiggle` | Every few seconds a 0.7 s decaying shake of the rotation | `WiggleEvery` 4, `WiggleAngle` 12 |
| `Rays` | Constant spin plus a soft scale pulse (rays behind an item) | `RaysSpeed` 25 (degrees/s), `RaysPulse` 6 (%) |
| `Shake` | Every few seconds a decaying position shake | `ShakeEvery` 3, `ShakeTime` 0.5, `ShakeAmp` 6 (screen px) |
| `Glow` | Breathing outline on its own ring frame (a designed `UIStroke` stays untouched) | `GlowColor` white, `GlowSpeed` 0.8, `GlowSize` 12, `GlowSW`/`GlowSH` 1 (ring size vs element), `GlowRot` 0 |
| `Spin` | Constant rotation about the centre (sunburst, gear, loader). Inside a rounded mask: `CanvasGroup` + `UICorner` (check it clips in Play), else a `ClipsDescendants` frame inset by 0.3 x the radius | `SpinSpeed` 90 (degrees/s, negative = counter-clockwise) |
| `Flow` | Moving gradient bands on the fill, the outline or both. Animates the element's own `UIGradient` if it has one, else adds bands (multiply: they only darken) | `FlowOn` Fill (Stroke, Both), `FlowMode` Move (Rotate), `FlowSpeed` 0.5 (cycles/s), `FlowSpin` 180, `FlowWidth` 1, `FlowBands` 1 (1 to 8), `FlowColor1` white, `FlowColor2` (0.65, 0.65, 0.65) |
| `Stroke` | Moving gradient inside an existing `UIStroke` (error without one); the stroke colour becomes the gradient | `StrokeMode` Rotate (Move), `StrokeSpin` 45, `StrokeSpeed` 0.35, `StrokeWidth` 1, `StrokeBands` 1, `StrokeColor1` stroke colour, `StrokeColor2` 1.6 x brighter |
| `Fall` | Copies of a hidden child `FallImg` (else of the element itself) fall through it on a loop; sets `ClipsDescendants` | `FallCount` 12, `FallTime` 6, `FallAlpha` 0.75, `FallMin` 30, `FallMax` 60, `FallTilt` 15, `FallSpin` 0 (degrees/s) |

Button states and sounds (no effect attribute needed):
- Child layers with attribute `State` = `default`, `hover`, `clicked` or `disabled` are shown only in that state. A button with `hover` or `clicked` layers gets no dim.
- `HoverSound` and `ClickSound` (asset id number or `rbxassetid://` string) play with `SoundService:PlayLocalSound`.
- `NoDim = true` on a button turns the default press off; on a child image it keeps that image undimmed.

Good stacks: `Smooth` + `Gleam` (shop button), `Smooth` + `Burst` (buy), `Smooth` on the card + `Lean` on its icon, `Pop` + `Pulse` (reward), `Rays` behind + `Jelly` on the item, `Cascade` on a grid's parent. Avoid two `Position` effects (Up, Magnet, Shake) on one element. Spin adds to the rotation like Jelly, so `Spin` + `Lean` work together.

## Entrance and item effects

Hand recipes. Write them in their own `LocalScript` next to the element. `p` is progress 0..1 (elapsed / T). Values in design px, multiplied by `px` like the runtime.

**jump (icon hop on hover)**
- Keyframes `{t, lift, squash, turn}`: `{0,0,0,0}`, `{.12,0,-amp,0}`, `{.44,1,amp*.15,1}`, `{.72,.12,amp*.5,.12}`, `{.84,0,-amp*.75,0}`, `{1,0,0,0}`. Smoothstep between keys.
- Defaults: time 0.6 s, squash amp 7%, height 8, turn 0 degrees.
- Each frame: `Position = base - (0, lift * height)`, `Size = base size x (1 - sq * 0.5, 1 + sq)`, `Rotation = base + turn * turnDeg`.
- Triggered by the parent button's `MouseEnter`. The icon must be able to leave its frame: place it outside the clipped frame or turn `ClipsDescendants` off on its parent.

**drop (falls in from above and bounces)**
- Defaults: height `H` 160, time `T` 0.6 s, bounce 12%, squash 10%.
- Fall for `Tf = 0.55 * T`: `y = -H * (1 - p²)` with `p = t / Tf`.
- Land: 0.08 s squash, `Size` x (1 + sq, 1 - sq) and back.
- Bounce: `y = -H * bounce * sin(π * min(1, r / Tb))` over the rest of the time.
- Settle the squash with back-out, `c = 3.2 / 2.2`.
- Skip `Pop` on an element that has drop.

**reveal (swings open into place)**
- Defaults: time 0.7 s, angle 35 degrees, direction 0, scale from 0.55.
- `Rotation = base + A * e^(-5p) * cos(5πp)`. Scale with back-out, `c = 2.2`, from 0.55 to 1.

**swing (hanging sign settles)**
- Defaults: time 1.2 s, angle 20 degrees, count 4, scale from 0.5.
- `Rotation = A * e^(-4p) * cos(p * 2π * count)`. Set `AnchorPoint` to (0.5, 0) so it hangs from the top.

**pixels (twinkling cells over a panel)**
- Defaults: white, alpha 0.35, cell 14, rate 8 per second.
- Each tick pick a random cell on the grid, fade a square `Frame` in 0.14 s, hold 0.16 to 0.64 s, fade out 0.35 to 0.8 s, then destroy. Parent: a clipped full-size `Frame` on top of the panel.

**spin (rays behind an item)**
- Rays `ImageLabel` 126 x 126 behind the item.
- `RunService.RenderStepped`: `Rotation = (Rotation + 40 * dt) % 360`. Verified smooth in Play at 40 degrees per second (30 to 45 works). The `Spin` attribute does this (`SpinSpeed` 40); `Rays` adds a pulse.

**spring (item follows the pointer)**
- Lucky block 163 x 164. Hover: `UIScale` 1.05 and `ImageColor3` (0.85, 0.85, 0.85). Leave: back to 1 and white.
- While hovered, each frame: target tilt = `clamp((mouseX - centreX) / width * 20, -10, 10)`. Damp with `current += (target - current) * 0.15`. Target is 0 on leave. Use `UserInputService:GetMouseLocation()`.
- The `Magnet` attribute is the position version with a real spring.

**fall (pictures falling inside a card)**
- Card 689 x 180, `ClipsDescendants = true`. Up to 4 source images, 12 copies in total, `ImageTransparency` 0.75.
- Each copy starts above the top at a random X (staggered start up to 6 s) and tweens linearly to below the bottom in about 6 s, speed times 0.87 to 1.13. On `Completed`, respawn at the top.
- Random size 30 to 60 px, random rotation -15 to 15. Verified in Play: 12 copies fall and stay clipped. The `Fall` attribute runs this recipe.

## Shop layout and check loop

Shop window notes:
- Item cards with a price pill under them (coin icon plus number).
- Multiplier badges (1x, 5x, 10x) and percent lock cards (5%, 15%, 20%).
- Big premium title with `Gleam`. Rainbow premium card with fall inside.
- Small gift button 40 x 40 with `Smooth`, and jump or `Lean` on the icon child.

Check loop with Studio MCP:
1. Build the UI under `StarterGui` in one temporary `ScreenGui` with `execute_luau` or `multi_edit`.
2. Start Play with `start_stop_play`. Effects run only in Play.
3. `screen_capture` for layout, `video_capture` for motion. For exact values, read properties from the Client datamodel with `execute_luau` (`datamodel_type = "Client"`, under `PlayerGui`). Watch the output for `[Juice]` warnings.
4. Compare with the values above, fix, repeat. Stop after 3 rounds per effect.
5. Stop Play before editing. Destroy the temporary `ScreenGui` when done and never call `save_place` on a test.

## Juice code 1

First part.

```lua
-- Juice runtime. LocalScript inside the ScreenGui. Effects are attributes on GuiObjects
-- (Smooth = true, Burst = true, ...); tunables are attributes too. Stacking: each effect owns
-- one scale channel (UIScale = product) or one rotation key (Rotation = base + sum).
local TS = game:GetService("TweenService")
local RS = game:GetService("RunService")
local UIS = game:GetService("UserInputService")
local GS = game:GetService("GuiService")
local SS = game:GetService("SoundService")
local gui = script:FindFirstAncestorWhichIsA("LayerCollector")
local Q, BACK, OUT, IN = Enum.EasingStyle.Quad, Enum.EasingStyle.Back, Enum.EasingDirection.Out, Enum.EasingDirection.In
local MB1, TOUCH = Enum.UserInputType.MouseButton1, Enum.UserInputType.Touch

local function A(el, n, d) local v = el:GetAttribute(n) if v == nil then return d end return v end
local function tw(o, t, p, s, dir)
	local x = TS:Create(o, TweenInfo.new(t, s or Q, dir or OUT), p) x:Play() return x
end
local function px(el) -- design px to screen px: nearest ancestor with DesignH (Figma frame height)
	local a = el
	while a and a ~= game do
		local h = a:GetAttribute("DesignH")
		if h and a:IsA("GuiBase2d") then return a.AbsoluteSize.Y / h end
		a = a.Parent
	end
	return 1
end
local function inset() return gui.IgnoreGuiInset and GS:GetGuiInset() or Vector2.zero end
local function shown(el)
	local a = el
	while a and a:IsA("GuiObject") do if not a.Visible then return false end a = a.Parent end
	return gui.Enabled
end
local function laidOut(el) return el.Parent and el.Parent:FindFirstChildWhichIsA("UIGridStyleLayout") ~= nil end
local function centre(el) -- UIScale grows about the AnchorPoint: move it to the middle, same look
	if laidOut(el) or el.AnchorPoint == Vector2.new(.5, .5) then return end
	local a, s = Vector2.new(.5, .5) - el.AnchorPoint, el.Size
	el.Position += UDim2.new(s.X.Scale * a.X, s.X.Offset * a.X, s.Y.Scale * a.Y, s.Y.Offset * a.Y)
	el.AnchorPoint = Vector2.new(.5, .5)
end

-- Scale channels: one UIScale per object (Roblox honours one), Scale = base * product of channels.
local chans = {}
local function channel(el, key)
	local c = chans[el]
	if not c then
		local s = el:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
		c = {s = s, base = s.Scale, v = {}}
		s.Parent = el
		chans[el] = c
	end
	if not c.v[key] then
		local nv = Instance.new("NumberValue")
		nv.Value = 1
		nv.Changed:Connect(function()
			local k = c.base
			for _, x in c.v do k *= x.Value end
			c.s.Scale = k
		end)
		c.v[key] = nv
	end
	return c.v[key]
end

-- Rotation keys: Rotation = rotation at first use + sum of every key.
local rots = {}
local function setRot(el, key, deg)
	local r = rots[el]
	if not r then r = {base = el.Rotation, parts = {}} rots[el] = r end
	r.parts[key] = deg
	local sum = r.base
	for _, d in r.parts do sum += d end
	el.Rotation = sum
end
local function rotKnob(el, key) -- tween .Value to tween one rotation key
	local v = Instance.new("NumberValue")
	v.Changed:Connect(function(x) setRot(el, key, x) end)
	return v
end

local function onHover(el, fn)
	el.MouseEnter:Connect(function() fn(true) end)
	el.MouseLeave:Connect(function() fn(false) end)
	el.SelectionGained:Connect(function() fn(true) end)
	el.SelectionLost:Connect(function() fn(false) end)
end
local function pressable(b, fn) -- fn(hover, held, enabled) on every change
	local hover, held = false, false
	local function r() fn(hover, held, b.Active and b.Interactable) end
	onHover(b, function(h) hover = h if not h then held = false end r() end)
	b.MouseButton1Down:Connect(function() held, hover = true, true r() end)
	b.MouseButton1Up:Connect(function() held = false r() end)
	UIS.InputEnded:Connect(function(i)
		if i.UserInputType == MB1 and held then held = false r()
		elseif i.UserInputType == TOUCH and (held or hover) then held, hover = false, false r() end
	end)
	b:GetPropertyChangedSignal("Active"):Connect(r)
	b:GetPropertyChangedSignal("Interactable"):Connect(r)
end

-- Idle loop: one RenderStepped, effects multiply scale (k_juice) and add rotation (r_juice).
local idle = {}
local function loop(el, step, st)
	st = st or {}
	st.el, st.step, st.t = el, step, st.t or math.random() * 7
	table.insert(idle, st)
end
RS.RenderStepped:Connect(function(dt)
	local sc, rt = {}, {}
	for i = #idle, 1, -1 do
		local e = idle[i]
		if not e.el.Parent then table.remove(idle, i) continue end
		e.t += dt
		local s, r = e.step(e, dt)
		if s then sc[e.el] = (sc[e.el] or 1) * s end
		if r then rt[e.el] = (rt[e.el] or 0) + r end
	end
	for el, s in sc do channel(el, "k_juice").Value = s end
	for el, r in rt do setRot(el, "r_juice", r) end
end)

local FX = {}

function FX.Smooth(b)
	if not b:IsA("GuiButton") then return end
	centre(b)
	b.AutoButtonColor = false
	local k, hk, pk = channel(b, "k_btn"), A(b, "SmoothHover", 1.08), A(b, "SmoothPress", .9)
	local t
	pressable(b, function(hover, held, on)
		if t then t:Cancel() end
		if not on then t = tw(k, .1, {Value = 1})
		elseif held then t = tw(k, .08, {Value = pk})
		else t = tw(k, .15, {Value = hover and hk or 1}) end
	end)
end

```

## Juice code 2

Part 2 of 5, pasted right after part 1.

```lua
local function dim(b) -- default feel for a button with no Smooth and no hover/clicked state layers
	local hd, pd, ps = A(b, "HoverDim", .8), A(b, "PressDim", .62), A(b, "PressScale", .985)
	local list = {}
	local function add(o, p) table.insert(list, {o, p, o[p]}) end
	if b:IsA("ImageButton") and b.Image ~= "" and b.ImageTransparency < 1 then add(b, "ImageColor3") end
	if b.BackgroundTransparency < 1 then add(b, "BackgroundColor3") end
	for _, d in b:GetDescendants() do
		if d:IsA("ImageLabel") and d.Visible and d.Image ~= "" and d.Name ~= "Sheen"
			and not d:GetAttribute("NoDim") and not d:GetAttribute("State") then add(d, "ImageColor3") end
	end
	if #list == 0 then b.AutoButtonColor = true return end
	centre(b)
	b.AutoButtonColor = false
	local k = channel(b, "k_press")
	pressable(b, function(hover, held, on)
		local m = (not on and 1) or (held and hover and pd) or (hover and hd) or 1
		for _, x in list do local c = x[3] tw(x[1], .08, {[x[2]] = Color3.new(c.R * m, c.G * m, c.B * m)}) end
		tw(k, .08, {Value = (on and held and hover) and ps or 1})
	end)
end

local function states(b) -- layers with State = hover | clicked | disabled | default
	local layers = {}
	for _, d in b:GetDescendants() do
		local s = d:GetAttribute("State")
		if s and d:IsA("GuiObject") and d:FindFirstAncestorWhichIsA("GuiButton") == b then
			layers[s] = layers[s] or {}
			table.insert(layers[s], d)
		end
	end
	if not next(layers) then return false end
	b.AutoButtonColor = false
	pressable(b, function(hover, held, on)
		local pick = (not on and (layers.disabled and "disabled" or "default"))
			or (held and hover and layers.clicked and "clicked") or (hover and layers.hover and "hover") or "default"
		for s, l in layers do for _, d in l do d.Visible = s == pick end end
	end)
	return layers.hover ~= nil or layers.clicked ~= nil
end

function FX.Up(el)
	local base, t = el.Position, nil
	onHover(el, function(h)
		if t then t:Cancel() end
		local goal = h and base + UDim2.fromOffset(0, -A(el, "UpDist", 6) * px(el)) or base
		t = tw(el, A(el, "UpTime", .12), {Position = goal})
	end)
end

function FX.Turn(el)
	local k = rotKnob(el, "r_hover")
	onHover(el, function(h) tw(k, A(el, "TurnTime", .14), {Value = h and A(el, "TurnAngle", -5) or 0}, BACK) end)
end

function FX.Lean(el) -- tilts when the card (nearest ancestor button) is hovered
	local card = el:FindFirstAncestorWhichIsA("GuiButton")
	if not card then return end
	local k = rotKnob(el, "r_hover")
	onHover(card, function(h) tw(k, A(el, "LeanTime", .14), {Value = h and A(el, "LeanAngle", -8) or 0}, BACK) end)
end

function FX.Color(el) -- HoverColor (Color3). ImageColor3 multiplies: on a baked PNG it can only tint or darken
	local to = el:GetAttribute("HoverColor")
	if typeof(to) ~= "Color3" then return end
	local p = (el:IsA("ImageLabel") or el:IsA("ImageButton")) and "ImageColor3"
		or ((el:IsA("TextLabel") or el:IsA("TextButton")) and el.Text ~= "" and "TextColor3") or "BackgroundColor3"
	local rest = el[p]
	local card = el:IsA("GuiButton") and el or el:FindFirstAncestorWhichIsA("GuiButton") or el
	onHover(card, function(h)
		tw(el, h and A(el, "ColorIn", .14) or A(el, "ColorOut", .25), {[p] = h and to or rest})
	end)
end

function FX.Squish(b)
	if not b:IsA("GuiButton") then return end
	centre(b)
	local s0, amp, t = b.Size, A(b, "SquishAmp", 10) / 100, A(b, "SquishTime", .18)
	local flat = UDim2.new(s0.X.Scale * (1 + amp), s0.X.Offset * (1 + amp), s0.Y.Scale * (1 - amp), s0.Y.Offset * (1 - amp))
	local down = false
	pressable(b, function(_, held, on)
		if (held and on) == down then return end
		down = held and on
		tw(b, down and t / 3 or t, {Size = down and flat or s0}, BACK)
	end)
end

function FX.Ripple(b)
	b.InputBegan:Connect(function(i)
		if i.UserInputType ~= MB1 and i.UserInputType ~= TOUCH then return end
		local t, op = A(b, "RippleTime", .45), A(b, "RippleOp", .4)
		local us = b:FindFirstChildOfClass("UIScale")
		local k = us and us.Scale or 1 -- children are drawn through the button's UIScale
		local sz = b.AbsoluteSize / k
		local p = (Vector2.new(i.Position.X, i.Position.Y) + inset() - b.AbsolutePosition) / k
		local far = math.max(p.Magnitude, (p - Vector2.new(sz.X, 0)).Magnitude, (p - Vector2.new(0, sz.Y)).Magnitude, (p - sz).Magnitude)
		local host = Instance.new("Frame")
		host.Name, host.BackgroundTransparency, host.Size, host.ClipsDescendants, host.ZIndex = "Ripple", 1, UDim2.fromScale(1, 1), true, 1000
		local cr = b:FindFirstChildOfClass("UICorner")
		if cr then cr:Clone().Parent = host end
		local dot = Instance.new("Frame")
		dot.AnchorPoint, dot.Position, dot.Size, dot.BorderSizePixel = Vector2.new(.5, .5), UDim2.fromOffset(p.X, p.Y), UDim2.new(), 0
		dot.BackgroundColor3, dot.BackgroundTransparency = A(b, "RippleColor", Color3.new(1, 1, 1)), 1 - op
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(.5, 0)
		round.Parent = dot
		dot.Parent = host
		host.Parent = b
		tw(dot, t, {Size = UDim2.fromOffset(far * 2, far * 2)})
		tw(dot, t * .85, {BackgroundTransparency = 1}, Q, IN)
		task.delay(t + .1, host.Destroy, host)
	end)
end

```

## Juice code 3

Part 3 of 5, pasted right after part 2.

```lua
function FX.Magnet(b) -- leans toward the cursor inside MagnetRadius (design px); spring K 260, C 14
	if not UIS.MouseEnabled then return end
	local base, ox, oy, vx, vy, ax, ay = b.Position, 0, 0, 0, 0, 0, 0
	loop(b, function(_, dt)
		dt = math.min(dt, 1 / 20)
		local r, pull = A(b, "MagnetRadius", 60) * px(b), A(b, "MagnetPull", .35)
		local m = UIS:GetMouseLocation() - (gui.IgnoreGuiInset and Vector2.zero or GS:GetGuiInset())
		local d = m - (b.AbsolutePosition + b.AbsoluteSize / 2 - Vector2.new(ax, ay))
		local tx, ty = 0, 0
		if math.max(math.abs(d.X) - b.AbsoluteSize.X / 2, math.abs(d.Y) - b.AbsoluteSize.Y / 2) < r then
			local g = d * pull
			if g.Magnitude > r then g = g.Unit * r end
			tx, ty = g.X, g.Y
		end
		vx += (-260 * (ox - tx) - 14 * vx) * dt
		vy += (-260 * (oy - ty) - 14 * vy) * dt
		ox += vx * dt
		oy += vy * dt
		local nx, ny = math.round(ox), math.round(oy)
		if nx ~= ax or ny ~= ay then
			ax, ay = nx, ny
			b.Position = base + UDim2.fromOffset(nx, ny)
		end
	end, {t = 0})
end

-- Burst: particles fly from the edge outward on press. Max 240 alive in total.
local live, beat = {}, nil
local function stepBurst(dt)
	for i = #live, 1, -1 do
		local q = live[i]
		q.t += dt
		local p = q.t / q.life
		if p >= 1 then q.o:Destroy() table.remove(live, i)
		elseif p >= 0 then
			local e = 1 - (1 - p) ^ 3 -- fast out, soft landing
			local pos = q.a:Lerp(q.b, e)
			local g = p < .12 and .35 + .65 * p / .12 or (q.shrink and math.max(0, 1 - ((p - .12) / .88) ^ 2) or 1)
			local f = p <= .4 and 0 or ((p - .4) / .6) ^ 1.5
			local tr = q.a0 + (1 - q.a0) * f
			q.o.Visible = true
			q.o.Position = UDim2.new(.5, pos.X, .5, pos.Y)
			q.o.Size = UDim2.fromOffset(q.s * g, q.s * g)
			q.o.Rotation = q.r0 + q.spin * q.t
			if q.o:IsA("ImageLabel") then q.o.ImageTransparency = tr else q.o.BackgroundTransparency = tr end
		end
	end
	if #live == 0 and beat then beat:Disconnect() beat = nil end
end
local layers = {}
local function burstLayer(b) -- under the button, same box; at the top of the gui when the parent has a layout
	local L = layers[b]
	if not L or not L.Parent then
		L = Instance.new("Frame")
		L.Name, L.BackgroundTransparency = b.Name .. "_Burst", 1
		layers[b] = L
	end
	if laidOut(b) then
		L.AnchorPoint, L.Rotation, L.ZIndex = Vector2.zero, 0, 1000
		L.Position = UDim2.fromOffset(b.AbsolutePosition.X - gui.AbsolutePosition.X, b.AbsolutePosition.Y - gui.AbsolutePosition.Y)
		L.Size = UDim2.fromOffset(b.AbsoluteSize.X, b.AbsoluteSize.Y)
		L.Parent = gui
	else
		L.AnchorPoint, L.Position, L.Size, L.Rotation, L.ZIndex = b.AnchorPoint, b.Position, b.Size, b.Rotation, b.ZIndex - 1
		L.Parent = b.Parent
	end
	return L
end
local function emit(b)
	if #live >= 240 or not shown(b) then return end
	local L = burstLayer(b)
	local W, H = b.AbsoluteSize.X, b.AbsoluteSize.Y
	local bw = b:GetAttribute("BurstW")
	local k = bw and W / bw or px(b) -- sizes are design px
	local n = math.clamp(math.floor(A(b, "BurstCount", 12) + .5), 1, 200)
	local life, reach = A(b, "BurstTime", .6), A(b, "BurstDist", .6) * math.min(W, H)
	local sMin = A(b, "BurstSize", 12)
	local sMax = math.max(sMin, A(b, "BurstSizeMax", sMin))
	local spin, scatter, img = A(b, "BurstSpin", false), A(b, "BurstRandom", false), b:FindFirstChild("BurstImg")
	local col = b:GetAttribute("BurstColor")
	local phase = math.random() * 2 * math.pi
	for i = 1, n do
		if #live >= 240 then break end
		local o
		if img then
			o = img:Clone()
			if col then o.ImageColor3 = col end
		else
			o = Instance.new("Frame")
			o.BorderSizePixel, o.BackgroundColor3 = 0, col or Color3.new(1, 1, 1)
			local c = Instance.new("UICorner")
			c.CornerRadius = UDim.new(.5, 0)
			c.Parent = o
		end
		o.Name, o.AnchorPoint, o.Visible = "BurstBit", Vector2.new(.5, .5), false
		local a, z, wait
		if scatter then -- random point on the edge, flies out along the edge normal +-0.7 rad
			local d = math.random() * 2 * (W + H)
			local x, y, nrm
			if d < W then x, y, nrm = d - W / 2, -H / 2, -math.pi / 2
			elseif d < W + H then x, y, nrm = W / 2, d - W - H / 2, 0
			elseif d < 2 * W + H then x, y, nrm = W / 2 - (d - W - H), H / 2, math.pi / 2
			else x, y, nrm = -W / 2, H / 2 - (d - 2 * W - H), math.pi end
			local th = nrm + (math.random() * 2 - 1) * .7
			a = Vector2.new(x, y)
			z = a + Vector2.new(math.cos(th), math.sin(th)) * reach * (.7 + math.random() * .6)
			wait = i <= math.ceil(n * .35) and 0 or math.random() * .25 * life
		else -- radial: born at 80% of the edge distance, lands past the edge
			local th = phase + (i - 1 + math.random() * .6) / n * 2 * math.pi
			local dir = Vector2.new(math.cos(th), math.sin(th))
			local edge = math.min(W / 2 / math.max(math.abs(dir.X), 1e-4), H / 2 / math.max(math.abs(dir.Y), 1e-4))
			a, z, wait = dir * edge * .8, dir * (edge + reach * (.7 + math.random() * .6)), 0
		end
		o.Parent = L
		table.insert(live, {
			o = o, t = -wait, life = life * (.85 + math.random() * .3), a = a, b = z,
			s = (sMin + (sMax - sMin) * math.random()) * k, a0 = A(b, "BurstAlpha", 0), shrink = A(b, "BurstShrink", true),
			spin = spin and A(b, "BurstSpinSpeed", 360) * (math.random() < .5 and -1 or 1) * (.7 + math.random() * .6) or 0,
			r0 = img and math.random() * 360 or 0,
		})
	end
	if not beat then beat = RS.Heartbeat:Connect(stepBurst) end
end
```

## Juice code 4

Part 4 of 5, pasted right after part 3.

```lua
function FX.Burst(el)
	local b = el:IsA("GuiButton") and el or el:FindFirstAncestorWhichIsA("GuiButton")
	if b then b.Activated:Connect(function() emit(el) end)
	else el.InputBegan:Connect(function(i) if i.UserInputType == MB1 or i.UserInputType == TOUCH then emit(el) end end) end
	el:GetAttributeChangedSignal("BurstFire"):Connect(function() emit(el) end) -- code can fire it
end

-- Gleam: two white copies (halo, core) with a moving transparency band. Text copies itself;
-- an image needs a white silhouette child named Sheen (baked from Figma with every fill white).
local function band(w, c0)
	local h = math.clamp(w * .5, .04, .46)
	local m = c0 + (1 - c0) * .45
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(.5 - h, 1),
		NumberSequenceKeypoint.new(.5 - h * .4, m), NumberSequenceKeypoint.new(.5, c0),
		NumberSequenceKeypoint.new(.5 + h * .4, m), NumberSequenceKeypoint.new(.5 + h, 1),
		NumberSequenceKeypoint.new(1, 1),
	})
end
local TEXT = {"Text", "FontFace", "TextSize", "TextScaled", "TextWrapped", "TextXAlignment", "TextYAlignment", "RichText", "LineHeight"}
function FX.Gleam(el)
	local w, dur, cool = A(el, "GleamWidth", .22), math.max(A(el, "GleamSpeed", .8), .02), A(el, "GleamCooldown", 2)
	local isText = el:IsA("TextLabel") or el:IsA("TextButton")
	local src = isText and el or el:FindFirstChild("Sheen")
	if not src then warn("[Juice] Gleam on " .. el:GetFullName() .. " needs a white Sheen child") return end
	if not isText then src.Visible = false end
	local tilt = el.AbsoluteSize.Y >= el.AbsoluteSize.X * .25 and -14 or 0
	local function copy(width, c0, z)
		local c
		if isText then
			c = Instance.new("TextLabel")
			for _, p in TEXT do c[p] = el[p] end
			c.TextColor3 = Color3.new(1, 1, 1)
			for _, k in el:GetChildren() do
				if k:IsA("UIStroke") then local s = k:Clone() s.Color = Color3.new(1, 1, 1) s:ClearAllChildren() s.Parent = c
				elseif k:IsA("UITextSizeConstraint") or k:IsA("UIPadding") then k:Clone().Parent = c end
			end
			el:GetPropertyChangedSignal("Text"):Connect(function() c.Text = el.Text end)
		else
			c = src:Clone()
			c.Visible = true
			for _, k in c:GetChildren() do if not k:IsA("UICorner") then k:Destroy() end end
		end
		c.Name, c.BackgroundTransparency, c.ZIndex = "GleamShine", 1, el.ZIndex + z
		c.AnchorPoint, c.Position, c.Size, c.Rotation = Vector2.new(.5, .5), UDim2.fromScale(.5, .5), UDim2.fromScale(1, 1), 0
		local g = Instance.new("UIGradient")
		g.Transparency, g.Rotation = band(width, c0), tilt
		g.Parent = c
		c.Visible = false
		c.Parent = el
		return c, g
	end
	local halo, hg = copy(w * 1.6, .6, 1)
	local core, cg = copy(w, 0, 2)
	loop(el, function(e)
		local tt = e.t % (dur + cool)
		local on = tt < dur -- no ghost copy at rest
		halo.Visible, core.Visible = on, on
		if on then
			local span = .5 + w
			local off = Vector2.new(-span + tt / dur * span * 2, 0)
			hg.Offset, cg.Offset = off, off
		end
	end, {t = 0})
end

-- Entrances: run when the element becomes visible (now, and each time it is shown again).
local function onShown(el, fn)
	local was = false
	local function check()
		local s = shown(el)
		if s and not was then fn() end
		was = s
	end
	local a = el
	while a and a:IsA("GuiObject") do a:GetPropertyChangedSignal("Visible"):Connect(check) a = a.Parent end
	gui:GetPropertyChangedSignal("Enabled"):Connect(check)
	check()
end
function FX.Pop(el)
	local k = channel(el, "k_pop")
	onShown(el, function()
		k.Value = A(el, "PopFrom", .8)
		tw(k, A(el, "PopTime", .3), {Value = 1}, BACK)
	end)
end
function FX.Cascade(el) -- direct children pop in one after another
	onShown(el, function()
		local kids = {}
		for _, c in el:GetChildren() do if c:IsA("GuiObject") and c.Visible then table.insert(kids, c) end end
		table.sort(kids, function(a, b)
			if a.LayoutOrder ~= b.LayoutOrder then return a.LayoutOrder < b.LayoutOrder end
			if a.AbsolutePosition.Y ~= b.AbsolutePosition.Y then return a.AbsolutePosition.Y < b.AbsolutePosition.Y end
			return a.AbsolutePosition.X < b.AbsolutePosition.X
		end)
		local gap = A(el, "CascadeGap", 70) / 1000
		for i, c in kids do
			local k = channel(c, "k_pop")
			k.Value = .001
			task.delay((i - 1) * gap, function() tw(k, .35, {Value = 1}, BACK) end)
		end
	end)
end

-- Idle loops
function FX.Pulse(el)
	loop(el, function(e)
		local sp, amp = A(el, "PulseSpeed", 1), A(el, "PulseAmp", 5) / 100
		local w = (1 - math.cos(e.t * math.pi * 2 * sp)) * .5
		local size = math.min(el.AbsoluteSize.X, el.AbsoluteSize.Y)
		if size > 1 and amp * size < 10 then amp = math.min(amp * 4, 10 / size) end -- UI snaps to whole px
		return 1 + amp * w
	end)
end
function FX.Jelly(el)
	loop(el, function(e)
		local sp, amp = A(el, "JellySpeed", 1.2), A(el, "JellyAmp", 3)
		return 1 + .01 * math.sin(e.t * math.pi * 4 * sp + 1), math.sin(e.t * math.pi * 2 * sp) * amp
	end)
end
function FX.Wiggle(el)
	loop(el, function(e)
		local tt = e.t % (A(el, "WiggleEvery", 4) + .7)
		if tt >= .7 then return nil, 0 end
		local p = tt / .7
		return nil, math.sin(p * math.pi * 6) * A(el, "WiggleAngle", 12) * (1 - p)
	end)
end
function FX.Rays(el)
	loop(el, function(e, dt)
		e.ang = ((e.ang or 0) + A(el, "RaysSpeed", 25) * dt) % 360
		return 1 + A(el, "RaysPulse", 6) / 100 * (.5 + .5 * math.sin(e.t * 2)), e.ang
	end)
end
```

## Juice code 5

Part 5 of 5, pasted right after part 4.

```lua
function FX.Shake(el)
	local base = el.Position
	loop(el, function(e)
		local time = A(el, "ShakeTime", .5)
		local tt = e.t % A(el, "ShakeEvery", 3)
		if tt < time then
			local a = A(el, "ShakeAmp", 6) * (1 - tt / time)
			el.Position = base + UDim2.fromOffset(math.sin(e.t * 53) * a, math.cos(e.t * 47) * a)
			e.moved = true
		elseif e.moved then
			el.Position, e.moved = base, false
		end
	end)
end
function FX.Glow(el) -- breathing stroke on its own ring, so a designed UIStroke stays untouched
	local ring = Instance.new("Frame")
	ring.Name, ring.BackgroundTransparency, ring.AnchorPoint = "GlowRing", 1, Vector2.new(.5, .5)
	ring.Position, ring.Size = UDim2.fromScale(.5, .5), UDim2.fromScale(A(el, "GlowSW", 1), A(el, "GlowSH", 1))
	ring.Rotation = A(el, "GlowRot", 0)
	local cr = el:FindFirstChildOfClass("UICorner")
	if cr then cr:Clone().Parent = ring end
	local st = Instance.new("UIStroke")
	st.ApplyStrokeMode, st.Color, st.Transparency = Enum.ApplyStrokeMode.Border, A(el, "GlowColor", Color3.new(1, 1, 1)), .15
	st.Parent = ring
	ring.Parent = el
	loop(el, function(e)
		local breathe = .5 + .5 * math.sin(e.t * math.pi * 2 * A(el, "GlowSpeed", .8))
		st.Thickness = math.max(A(el, "GlowSize", 12) * px(el) * .5 * breathe, 1.5)
	end)
end

function FX.Spin(el)
	loop(el, function(e, dt)
		e.ang = ((e.ang or 0) + A(el, "SpinSpeed", 90) * dt) % 360
		return nil, e.ang
	end)
end
local function bands(c0, c1, n) -- c0 c1 c0 ... so the mirrored move has no seam
	local k = {}
	for i = 0, n * 2 do table.insert(k, ColorSequenceKeypoint.new(i / (n * 2), i % 2 == 0 and c0 or c1)) end
	return ColorSequence.new(k)
end
local function animGrad(el, host, pre, mode, rot, move, c0, c1)
	local g = host:FindFirstChildOfClass("UIGradient")
	if not g then
		g = Instance.new("UIGradient")
		g.Color = bands(A(el, pre .. "Color1", c0), A(el, pre .. "Color2", c1), math.clamp(A(el, pre .. "Bands", 1), 1, 8))
		g.Parent = host
	end
	local r0 = g.Rotation
	mode = A(el, pre .. "Mode", mode)
	loop(el, function(e)
		if mode == "Rotate" then g.Rotation = (r0 + e.t * A(el, pre .. "Spin", rot)) % 360 return end
		local p = (e.t * A(el, pre .. "Speed", move)) % 2
		g.Offset = Vector2.new(((p < 1 and p or 2 - p) - .5) * A(el, pre .. "Width", 1), 0)
	end)
end
local WHITE, GREY = Color3.new(1, 1, 1), Color3.new(.65, .65, .65)
function FX.Flow(el) -- moving gradient on the fill, the outline or both (FlowOn)
	local on = A(el, "FlowOn", "Fill")
	if on ~= "Stroke" then animGrad(el, el, "Flow", "Move", 180, .5, WHITE, GREY) end
	if on ~= "Fill" then
		local s = el:FindFirstChildOfClass("UIStroke")
		assert(s, "FlowOn " .. on .. " needs a UIStroke")
		animGrad(el, s, "Flow", "Move", 180, .5, WHITE, GREY)
	end
end
function FX.Stroke(el) -- moving gradient inside an existing outline
	local s = el:FindFirstChildOfClass("UIStroke")
	assert(s, "needs a UIStroke")
	local c = s.Color
	s.Color = WHITE
	animGrad(el, s, "Stroke", "Rotate", 45, .35, c, Color3.new(math.min(c.R * 1.6, 1), math.min(c.G * 1.6, 1), math.min(c.B * 1.6, 1)))
end
function FX.Fall(el) -- copies of FallImg (or of the element) fall inside it
	local src = el:FindFirstChild("FallImg") or el
	assert(src:IsA("ImageLabel") or src:IsA("ImageButton"), "needs an image or a FallImg child")
	if src ~= el then src.Visible = false end
	el.ClipsDescendants = true
	local T, k, lo, hi = A(el, "FallTime", 6), px(el), A(el, "FallMin", 30), A(el, "FallMax", 60)
	local tilt, spin = A(el, "FallTilt", 15), A(el, "FallSpin", 0)
	local function drop(c, first)
		local s, x, t = (lo + (hi - lo) * math.random()) * k, math.random(), T * (.87 + math.random() * .26)
		c.Size, c.Position, c.Rotation = UDim2.fromOffset(s, s), UDim2.new(x, 0, 0, -s), (math.random() * 2 - 1) * tilt
		local m = TS:Create(c, TweenInfo.new(t, Enum.EasingStyle.Linear), {Position = UDim2.new(x, 0, 1, 0), Rotation = c.Rotation + spin * t})
		m.Completed:Once(function() if c.Parent then drop(c) end end)
		task.delay(first and math.random() * T or 0, function() if c.Parent then m:Play() end end)
	end
	for _ = 1, A(el, "FallCount", 12) do
		local c = Instance.new("ImageLabel")
		c.Name, c.BackgroundTransparency, c.Image, c.ScaleType = "FallBit", 1, src.Image, Enum.ScaleType.Fit
		c.ImageRectOffset, c.ImageRectSize = src.ImageRectOffset, src.ImageRectSize
		c.ImageTransparency, c.ZIndex = A(el, "FallAlpha", .75), src.ZIndex
		c.Parent = el
		drop(c, true)
	end
end

local sounds = {}
local function play(id)
	if id == 0 or id == "" then return end
	id = type(id) == "number" and ("rbxassetid://%.0f"):format(id) or id
	local s = sounds[id]
	if not s then s = Instance.new("Sound") s.SoundId = id s.Parent = script sounds[id] = s end
	SS:PlayLocalSound(s)
end

local NAMES = {"Smooth", "Squish", "Up", "Turn", "Lean", "Color", "Ripple", "Magnet", "Burst", "Gleam", "Pop", "Cascade", "Pulse", "Jelly", "Wiggle", "Rays", "Shake", "Glow", "Spin", "Flow", "Stroke", "Fall"}
local SKIP = {GleamShine = true, BurstBit = true, GlowRing = true, Ripple = true, FallBit = true}
local done = setmetatable({}, {__mode = "k"})
local function wire(el)
	if done[el] or not el:IsA("GuiObject") or SKIP[el.Name] then return end
	done[el] = true
	if el:IsA("GuiButton") then
		local stateful = states(el)
		if not el:GetAttribute("Smooth") and not stateful and not el:GetAttribute("NoDim") then dim(el) end
		local hs, cs = el:GetAttribute("HoverSound"), el:GetAttribute("ClickSound")
		if hs then el.MouseEnter:Connect(function() play(hs) end) end
		if cs then el.MouseButton1Down:Connect(function() play(cs) end) end
	end
	for _, n in NAMES do
		if el:GetAttribute(n) then
			local ok, err = pcall(FX[n], el)
			if not ok then warn("[Juice] " .. n .. " on " .. el:GetFullName() .. ": " .. tostring(err)) end
		end
	end
end
for _, d in gui:GetDescendants() do wire(d) end
gui.DescendantAdded:Connect(function(d) task.defer(wire, d) end)
```
