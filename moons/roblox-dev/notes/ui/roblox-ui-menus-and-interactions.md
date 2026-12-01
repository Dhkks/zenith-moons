---
title: Roblox UI Menus and Interactions reference
---

<!-- tldr:start -->
Production reference for Roblox game menus and rich UI interactions: shared menu anatomy and server rules for Shop, Settings, Codes, Daily/Playtime Rewards, Quests, and Rebirth, pooled virtualized scrolling grids (`createVGrid`, weak-key bind cache, plain `string.find`, strict-weak-order sort, gamepad index nav, snapshot+delta sync), `UIDragDetector` constrained sliders and ghost-layer inventory drag-and-drop, built-in and raw multi-touch gestures (cumulative scale trap, thumbstick coexistence), and declarative UI with React-Lua, Fusion 0.3, and Vide.
<!-- tldr:end -->

## Menu Archetypes Shop Settings Codes and Rewards

### Shared Anatomy and Button State Machine

Keep every modal menu structurally identical: `60 px` design header (icon, signature menu colour, title, `72 design px` top-right close button + gamepad `ButtonB`), divider, optional tabs, scrolling body, optional footer, managed by one single-panel presenter. Allow at most **one** primary bright-green CTA per card/screen.

Implement five explicit button states on claim/buy actions: `claim` (`Interactable = true`), `claimed` (desaturated + checkmark, `false`), `locked` (muted + lock + reason, `false`), `skip`/`premium`, and **`pending`** (dimmed/spinner, `Interactable = false` while awaiting server reply—prevents double-taps across `50–500 ms` latency). The server re-validates, rate-limits, and marks claims **before** paying out.

### Per-Archetype Rules

| Menu | Layout & UX Rules | Server & Safety Rules |
| --- | --- | --- |
| **Shop** | Square art (`ScaleType.Fit`), one live `ViewportFrame` preview for featured cosmetic, phone cards `1.37x` larger, price `UIStroke` `<= 3 px` so digit counters stay open, explicit scope ("this server"). | Prompt only (`PromptProductPurchase` / `PromptGamePassPurchase`); grant exclusively in `ProcessReceipt` / server ownership check—never trust client `PromptGamePassPurchaseFinished`. Share one config module for displayed odds and server rolls. |
| **Settings** | 3 zones: fixed Category rail (`<= 5`: Audio, Graphics, Controls, Accessibility, Account; collapses to icons on short phones `< 350 pt`), scrollable Page (`1` right-aligned control/row, subheaders past `~6` rows, `>= 44 pt` hit height incl. thin sliders, segmented choices over 3–4 option dropdowns), fixed Footer. | Pick **one** save model—never mix: (a) Auto-save with live preview + debounced client buffer flushed on idle/close (never DataStore write per tick), or (b) Explicit Apply/Reset with discard confirm. Set slider fill `Size` directly during drag (never tween while dragging); D-pad L/R steps sliders, shoulders switch tabs. |
| **Codes** | Submit on `button.Activated` and `TextBox.FocusLost(enterPressed)`, lock button while in flight, inline status line. | Server owns code table, trims/case-folds, checks expiry/one-time redemption, rate-limits `~5/min/player`. |
| **Daily & Playtime** | 7-day grid (days 1–6 equal, day 7 hero); playtime milestones (e.g. `5m x9`, `15m x4`, `60m x1`, 1 banked interval). | Reset at fixed **UTC midnight** (never rolling 24 h drift). |
| **Quests & Rebirth** | Daily/Weekly tabs + badges + Claim All (1 celebration); tap reward tooltip auto-hides `2.5 s`; avoid interrupting completion popups. Rebirth shows side-by-side numeric loss/gain + confirm step. | Server validates progress and rebirth costs; progressive disclosure hides non-tutorial buttons and shows lock veil + condition on locked tiles. |

```lua
--!strict
-- Claim button with pending lockout + Codes submit (both Activated and FocusLost)
local function bindClaim(button: GuiButton, remote: RemoteFunction, rewardId: string, getState: () -> string)
	local function paint(state: string)
		button.Interactable = state == "claim"
		button:SetAttribute("State", state)
	end
	paint(getState())
	button.Activated:Connect(function()
		if getState() ~= "claim" then return end
		paint("pending")
		local ok, granted = pcall(remote.InvokeServer, remote, rewardId)
		paint(if ok and granted == true then "claimed" else getState())
	end)
end
```

## Virtualized Lists and Large Inventories

### When to Virtualize and Data Separation

At `~15` instances per card: `50` items (`750` instances) are fine, `300` (`4,500`) hitch, `1,000` (`15,000`) stall and spike RAM, and `3,000` (`45,000`) break mobile. Use plain layouts below `~100` items, pool/reuse `100–500`, and **virtualize above `~300`** (stack duplicates and split by tabs first; paginate rather than virtualizing variable-height rows).

Keep three layers strictly separate: `inventory` (server truth) -> `view` (filtered/sorted array of item keys) -> `cells` (recycled frames). Store selection, equipped, and `isNew` flags by item key—never on a cell instance.

### Pooling, Search/Sort, and Gamepad Navigation

- **Release before acquire:** Collect indices leaving `[first, last]` and release them into `free` **before** acquiring cells for newly entering indices to avoid a `2x` pool spike on fast flings. Compute the full visible range from scratch on every scroll; remember `AbsoluteWindowSize` is `0` while hidden.
- **Zero-churn binding:** Connect `Activated` **once** at clone time reading `cell:GetAttribute("ItemKey")`. Guard `bindCard` with a weak-keyed `lastKey` signature cache (`setmetatable({}, { __mode = "k" })`). Cancel in-flight tweens on rebind and animate an inner `Face` child, never cell `Position`.
- **Search & sort pitfalls:** Always pass `plain = true` to `string.find(def.searchName, q, 1, true)` (otherwise `%` or `[` throws a malformed-pattern error); precompute lowercase `searchName`; debounce search `0.15–0.25 s`. Always end `table.sort` comparators with a unique tiebreaker (`return a < b`)—`table.sort` is unstable and non-strict-weak orderings error. Reset scroll to top on filter/sort; preserve scroll on item count updates.
- **Gamepad & networking:** Track `selectedIndex` in data space; bind `DPad*` with `ContextActionService:BindActionAtPriority(..., High)` -> `grid.scrollToIndex(i)` -> `GuiService.SelectedObject = grid.cellFor(i)` (thumbstick repeat `~0.35 s` initial, `0.08–0.12 s` repeat). Sync via **snapshot-then-deltas** (client requests snapshot when ready, never push on `PlayerAdded`; sequenced idempotent deltas re-request snapshot on gap; use compact `defId + count` or `buffer`). Enforce a visible unique-item cap (e.g. `480 / 500`) against the `4 MB/key` DataStore limit. Use pre-rendered icons / sprite atlases (`ImageRectOffset`/`ImageRectSize`) and at most one `ViewportFrame` in the detail pane.

```lua
--!strict
-- Core pooled virtual grid (ScrollingFrame.AutomaticCanvasSize = None, no UIGridLayout)
local BUFFER_ROWS = 2
local function createVGrid(scroller: ScrollingFrame, template: GuiObject, cellSize: Vector2, gap: number, bind: (GuiObject, number) -> ())
	scroller.AutomaticCanvasSize = Enum.AutomaticSize.None
	scroller.ScrollingDirection = Enum.ScrollingDirection.Y
	local count, cols = 0, 1
	local active: { [number]: GuiObject }, free: { GuiObject } = {}, {}
	local sx, sy = cellSize.X + gap, cellSize.Y + gap

	local function place(cell: GuiObject, i: number)
		local z = i - 1
		cell.Position = UDim2.fromOffset((z % cols) * sx, (z // cols) * sy)
	end
	local function update(rebindAll: boolean)
		local top, vh = scroller.CanvasPosition.Y, scroller.AbsoluteWindowSize.Y
		local first = math.max(0, math.floor(top / sy) - BUFFER_ROWS) * cols + 1
		local last = math.min(count, (math.floor((top + vh) / sy) + BUFFER_ROWS + 1) * cols)
		local leaving = {}
		for i in active do if i < first or i > last then table.insert(leaving, i) end end
		for _, i in leaving do local c = active[i]; active[i] = nil; c.Visible = false; table.insert(free, c) end
		for i = first, last do
			local c = active[i]
			if not c then
				c = table.remove(free) or (function()
					local n = template:Clone(); n.Size = UDim2.fromOffset(cellSize.X, cellSize.Y); n.Parent = scroller; return n
				end)()
				c.Visible = true; active[i] = c; place(c, i); bind(c, i)
			elseif rebindAll then place(c, i); bind(c, i) end
		end
	end
	local function metrics()
		cols = math.max(1, math.floor((scroller.AbsoluteWindowSize.X + gap) / sx))
		scroller.CanvasSize = UDim2.fromOffset(0, math.max(0, math.ceil(count / cols) * sy - gap))
	end
	scroller:GetPropertyChangedSignal("CanvasPosition"):Connect(function() update(false) end)
	scroller:GetPropertyChangedSignal("AbsoluteWindowSize"):Connect(function() metrics(); update(true) end)
	return {
		setCount = function(n: number) count = n; metrics(); update(true) end,
		cellFor = function(i: number) return active[i] end,
		scrollToIndex = function(i: number)
			local y = ((i - 1) // cols) * sy
			if y < scroller.CanvasPosition.Y then scroller.CanvasPosition = Vector2.new(0, y)
			elseif y + cellSize.Y > scroller.CanvasPosition.Y + scroller.AbsoluteWindowSize.Y then
				scroller.CanvasPosition = Vector2.new(0, y + cellSize.Y - scroller.AbsoluteWindowSize.Y)
			end
			update(false)
		end,
	}
end
```

## Drag-and-Drop and Sliders with UIDragDetector

### Core Properties and Sliders

`UIDragDetector` replaces hand-rolled `InputBegan`/`InputChanged` drag code with `DragStyle` (`TranslatePlane`, `TranslateLine`, `Rotate`, `Scriptable`), `ResponseStyle` (`Offset`, `Scale`, `CustomOffset`, `CustomScale`), `BoundingUI`, `DragAxis`, `DragUDim2`, `DragRotation`, `DragStart`/`DragContinue`/`DragEnd`, `AddConstraintFunction(priority, fn)`, `SetDragStyleFunction(fn)`, and `Enabled`.

- **Sliders:** Parent `UIDragDetector` to the knob with `DragStyle = TranslateLine`, `DragAxis = Vector2.new(1, 0)`, `ResponseStyle = Scale` (survives viewport resizes), and `BoundingUI = track`. Snap stepped values inside `AddConstraintFunction` during drag so the knob never jumps on release. Also support clicking anywhere on the track and keyboard/gamepad Left/Right stepping.

### Ghost-Layer Inventory Drag-and-Drop and Gotchas

- **Never drag a layout child directly:** Dragging a frame inside `UIGridLayout` or `UIListLayout` fights the layout and snaps back. Put `UIDragDetector` on the slot with `ResponseStyle = CustomOffset`, spawn a cloned ghost `ImageLabel` inside a top-level high-`DisplayOrder` `DragLayer` `ScreenGui` on `DragStart`, and dim the source icon (`ImageTransparency = 0.6`).
- **Inset & clipping gotchas:** `DragLayer` **must match the inventory `ScreenGui`'s `IgnoreGuiInset` / `ScreenInsets`** or the ghost offsets from the pointer by the topbar height. Spawning the ghost inside a `ClipsDescendants` panel clips it at panel edges.
- **Drop testing & server authority:** On `DragEnd`, destroy the ghost, scan `playerGui:GetGuiObjectsAtPosition(pos.X, pos.Y)` for a target `SlotId` attribute, and send `MoveItem(fromSlot, toSlot)` to the server (validate slot IDs, ownership, slot type compatibility, trade locks, and rate limits; swap/merge server-side). Disable `detector.Enabled = false` on locked items.
- **List reorder & touch UX:** Reorder lists by comparing pointer Y against sibling `AbsolutePosition` to place a spacer `LayoutOrder` with edge auto-scroll. On touch inside `ScrollingFrame`, require a `150–250 ms` hold (or dedicated drag handle) so dragging never breaks scrolling, scale the ghost `1.1x` slightly above the finger, fire haptics/SFX, and always offer a tap-to-move or context-menu fallback.

```lua
--!strict
-- Constrained horizontal slider + ghost-layer inventory slot drag
local function makeSlider(track: Frame, knob: GuiButton, onChanged: (number) -> ()): UIDragDetector
	local det = Instance.new("UIDragDetector")
	det.DragStyle = Enum.UIDragDetectorDragStyle.TranslateLine
	det.DragAxis = Vector2.new(1, 0)
	det.ResponseStyle = Enum.UIDragDetectorResponseStyle.Scale
	det.BoundingUI = track
	det.Parent = knob
	local function val(): number
		local w = track.AbsoluteSize.X - knob.AbsoluteSize.X
		return if w <= 0 then 0 else math.clamp((knob.AbsolutePosition.X - track.AbsolutePosition.X) / w, 0, 1)
	end
	det.DragContinue:Connect(function() onChanged(val()) end)
	det.DragEnd:Connect(function() onChanged(val()) end)
	return det
end

local function makeDraggableSlot(playerGui: PlayerGui, dragLayer: ScreenGui, slot: GuiObject, icon: ImageLabel, onDrop: (string, string) -> ())
	local det = Instance.new("UIDragDetector")
	det.ResponseStyle = Enum.UIDragDetectorResponseStyle.CustomOffset
	det.Parent = slot
	local ghost: ImageLabel? = nil
	det.DragStart:Connect(function(pos: Vector2)
		local g = icon:Clone()
		g.AnchorPoint = Vector2.new(0.5, 0.5)
		g.Size = UDim2.fromOffset(icon.AbsoluteSize.X, icon.AbsoluteSize.Y)
		g.Position = UDim2.fromOffset(pos.X, pos.Y)
		g.Parent = dragLayer
		ghost = g; icon.ImageTransparency = 0.6
	end)
	det.DragContinue:Connect(function(pos: Vector2) if ghost then ghost.Position = UDim2.fromOffset(pos.X, pos.Y) end end)
	det.DragEnd:Connect(function(pos: Vector2)
		if ghost then ghost:Destroy(); ghost = nil end
		icon.ImageTransparency = 0
		local from = slot:GetAttribute("SlotId")
		for _, obj in playerGui:GetGuiObjectsAtPosition(pos.X, pos.Y) do
			local target = obj:GetAttribute("SlotId")
			if typeof(target) == "string" and typeof(from) == "string" and target ~= from then onDrop(from, target); return end
		end
	end)
end
```

## Touch Gestures Pinch Pan Swipe and Long Press

### Built-In Events vs Raw Multi-Touch and the Cumulative Trap

- **Scoping:** `GuiObject` gesture events (`TouchTap`, `TouchLongPress`, `TouchPan`, `TouchPinch`, `TouchRotate`, `TouchSwipe`) fire only for touches beginning on that object (no leak to the 3D world). `UserInputService` gesture events fire globally and must guard on `gameProcessedEvent`.
- **Cumulative trap:** `TouchPinch.scale` and `TouchPan.totalTranslation` are **cumulative since `Enum.UserInputState.Begin`**, not per-frame deltas! Snapshot the starting zoom/offset on `Begin` and apply `startZoom * scale` (or diff against last value)—multiplying every `Change` explodes exponentially.
- **Raw touch tracking:** Every finger's `InputObject` keeps object identity from `InputBegan` through `InputChanged` to `InputEnded`; store per-finger state keyed by `InputObject`. Scale thresholds with viewport size (e.g. `TAP_SLOP = 0.02 * minSide`): baseline `TAP_SLOP = 8–16 px` (`12`), `LONG_PRESS = 0.4–0.6 s` (`0.45`), `SWIPE_MIN = 60–100 px` (`80`) within `<= 0.3 s`.

### Coexistence, Recipes, and Accessibility

- **Thumbstick & camera coexistence:** Confine GUI gestures to `GuiObject` events or `Active = true` containers. For full-screen world gestures (top-down strategy camera, placement build mode), set `Camera.CameraType = Enum.CameraType.Scriptable` and disable default movement or bind high-priority `ContextActionService` sinks.
- **Proven interaction recipes:**
  - *World map:* 1-finger pan, 2-finger pinch adjusting offset around pinch centre, double-tap recentre.
  - *Top-down camera:* 1-finger pan with velocity inertia decay, pinch zoom, 2-finger yaw rotate.
  - *Inventory:* tap select, long-press details (mobile hover replacement), drag move.
  - *Build mode:* 1-finger ghost drag, 2-finger rotate, **explicit Confirm button** (never tap-to-place).
  - *Paged menus:* horizontal swipe paired with visible Left/Right arrows.
- **Accessibility:** Provide a visible button alternative for every gesture, show a one-time animated hand hint, support left-handed mirroring, and never treat `UserInputService.TouchEnabled` as "is phone".

```lua
--!strict
-- Raw multi-touch recogniser (tap, long press, 1-finger pan, 2-finger pinch, swipe)
local UIS = game:GetService("UserInputService")
local LONG_PRESS, TAP_SLOP, SWIPE_MIN, SWIPE_TIME = 0.45, 12, 80, 0.3

local function bindGestures(inZone: (Vector2) -> boolean, h: { [string]: any })
	local fingers: { [InputObject]: { start: Vector2, pos: Vector2, t0: number } } = {}
	local lastDist: number?, firedLong: { [InputObject]: boolean } = nil, {}
	local function count() local n = 0; for _ in fingers do n += 1 end; return n end

	UIS.InputBegan:Connect(function(inp, proc)
		if inp.UserInputType ~= Enum.UserInputType.Touch or proc then return end
		local p = Vector2.new(inp.Position.X, inp.Position.Y)
		if not inZone(p) then return end
		fingers[inp] = { start = p, pos = p, t0 = os.clock() }; lastDist = nil
		task.delay(LONG_PRESS, function()
			local f = fingers[inp]
			if f and count() == 1 and (f.pos - f.start).Magnitude < TAP_SLOP then
				firedLong[inp] = true; h.onLongPress(f.pos)
			end
		end)
	end)
	UIS.InputChanged:Connect(function(inp)
		local f = fingers[inp]; if not f then return end
		local p = Vector2.new(inp.Position.X, inp.Position.Y); local d = p - f.pos; f.pos = p
		if count() == 1 then
			if (f.pos - f.start).Magnitude >= TAP_SLOP then h.onPan(d) end
		else
			local a, b; for _, v in fingers do if not a then a = v elseif not b then b = v end end
			if a and b then
				local dist = (a.pos - b.pos).Magnitude
				if lastDist and lastDist > 0 then h.onPinch(dist / lastDist, (a.pos + b.pos) / 2) end
				lastDist = dist
			end
		end
	end)
	UIS.InputEnded:Connect(function(inp)
		local f = fingers[inp]; if not f then return end
		fingers[inp] = nil; lastDist = nil
		if firedLong[inp] then firedLong[inp] = nil; return end
		local mv, dt = f.pos - f.start, os.clock() - f.t0
		if mv.Magnitude < TAP_SLOP and dt < LONG_PRESS then h.onTap(f.pos)
		elseif mv.Magnitude >= SWIPE_MIN and dt <= SWIPE_TIME then h.onSwipe(mv.Unit) end
	end)
end
```

## Declarative UI with React-Lua Fusion and Vide

### Current Libraries and Superseded Versions

Pin versions via Wally/packages:
- **React-Lua** (`jsdotlua/react-lua`, `17.2.1` — **supersedes legacy Roact**): `React.createElement`, `useState`/`useEffect`/`useMemo`/`useRef`/`useContext`, `React.Event.<Event>`, `React.Change.<Prop>`, `ReactRoblox.createRoot(Instance.new("Folder"))`, `ReactRoblox.createPortal(el, playerGui)`.
- **Fusion 0.3** (`dphfox/Fusion` — **supersedes Fusion 0.2**; do not mix 0.2/0.3 syntax): explicit `Fusion.scoped(Fusion)` lifetimes, `scope:Value`, `scope:Computed`, `scope:New`, `[Fusion.Children]`, `[Fusion.OnEvent "Activated"]`, `scope:Hydrate` (binds authored Studio templates), `ForValues`/`ForPairs`, built-in `Tween`/`Spring`, `table.insert(scope, conn)`, `scope:doCleanup()`.
- **Vide** (`centau/vide`, `0.4.1`): Solid-style fine-grained reactive signals and effects with minimal overhead.

### Hybrid Studio Templates, Architecture, and Common Traps

- **One owner per property:** Artists author shells/templates in Studio and code clones and binds dynamic properties (`scope:Hydrate` in Fusion or ref+effect in React-Lua). Never let both the template and reactive code mutate the same property.
- **Migration & state flow:** Keep server authoritative -> single client store -> screens registered with `DisplayOrder` bands -> device profile and `GuiService` accessibility prefs exposed as reactive state. Migrate the worst stale-state screen first in its own `ScreenGui` while preserving `TutHook` attributes.
- **Avoid these traps:**
  - Driving 60 Hz animations through React state re-renders the entire component subtree every frame—use `TweenService` or Fusion `Spring`.
  - Declarative rendering does not bypass instance cost: `600` reactive cards are still `600` GUI trees—virtualize large lists.
  - Using array indices as React keys destroys/recreates instances on reorder—use stable item IDs.
  - Uncleaned `useEffect` hooks or un-destroyed Fusion scopes leak connections and instances; avoid heavy `Computed` loops scanning an entire inventory on single-item edits.

```lua
--!strict
-- Fusion 0.3 scoped HUD button bound to a server-replicated player attribute
local Players = game:GetService("Players")
local Fusion = require(game:GetService("ReplicatedStorage").Packages.Fusion)

local scope = Fusion.scoped(Fusion)
local gems = scope:Value(0)
local canAfford = scope:Computed(function(use) return use(gems) >= 100 end)

local player = Players.LocalPlayer
local function read() gems:set(player:GetAttribute("Gems") or 0) end
read()
table.insert(scope, player:GetAttributeChangedSignal("Gems"):Connect(read))

scope:New "ScreenGui" {
	Name = "FusionHud", ResetOnSpawn = false, Parent = player:WaitForChild("PlayerGui"),
	[Fusion.Children] = {
		scope:New "TextButton" {
			Position = UDim2.fromOffset(16, 64), Size = UDim2.fromOffset(160, 44),
			Text = "Buy (100)", Interactable = canAfford,
			[Fusion.OnEvent "Activated"] = function() end,
		},
	},
}
-- Tear down cleanly when unmounting: scope:doCleanup()
```
