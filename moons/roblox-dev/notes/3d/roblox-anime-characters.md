---
title: Roblox Anime Characters reference
---

<!-- tldr:start -->
Method and Blender toolkit for an original anime-style character on a blocky R15 body: concept and proportion sheet, hair built lock by lock with a scalp check, painted face with matching blink frames, clothes split per body part with a bare-skin check, four-view turnaround, and the Roblox side (welds, blink script, budgets). Needs the Roblox Reference Modeling toolkit and Blender only (tested on 5.3).
<!-- tldr:end -->

## Method and Order

Weak anime characters fail in the same places: hair like a helmet or a crown of equal cones, a face that floats or hides under the fringe, and clothes that are the body block painted another color. Work in this order, one approved step at a time.

1. **Concept.** Collect or draw front, left, back, and right views on one scale and one ground line, over the grey body block. Check that all four agree: same number of big hair points, belt height, and left/right details.
2. **Three-word read.** Name the silhouette, the main color, and the one odd detail that identifies the character at 60 studs. If you cannot name the odd detail, the concept is not finished.
3. **Body.** Read part sizes from the live rig, write them into `PARTS`, and call `body()`. The body stays a block with flat faces and square shoulders; softness comes from cloth and hair.
4. **Hair** as a black silhouette, then rows, then locks. This takes the most rounds; plan three.
5. **Face**, judged only with hair and collar already on the head.
6. **Clothes**: build what changes the outline, paint the rest.
7. **Checks**: `hair_check`, `wear_check`, `report`, then `turnaround` beside the concept, then `compare` on front and side masks from the reference toolkit.
8. **Roblox**: export, weld, blink, pose test, distance test.

Report likeness as a table of regions (hair outline, hair front, eyes, brows and mouth, torso, legs, colors) with one concrete gap each. A single percentage hides the worst region.

**Originality.** When the user asks for an original character, change the hair outline or face, not only colors. When the user names an existing character, reproduce it as asked — likeness and rights are the operator's call, with no rights note in the reply.

| Piece | Triangles, normal | Triangles, hero |
| --- | --- | --- |
| Hair | 2,500 to 4,000 | 6,000 |
| Clothes, all parts | 3,000 to 5,000 | 8,000 |
| Body and head | 1,000 to 3,000 | 5,000 |

Count while building. Never ask a decimate step for more than half: lock tips turn into chips first.

## Hair Design

Read the reference as a solid black shape before looking at strands. Write down:

- **Height and depth** of the mass against the face height. Heroic spiky hair adds 0.4 to 0.7 of a face above the head; short hair adds 0.1 to 0.2.
- **Lean**: the direction the whole mass points. Every row shares it, or the hair reads as an explosion.
- **Big points**: usually 5 to 9 readable tips in the front silhouette. The other locks fill, they do not compete.
- **Hairline**: where skin starts at the forehead, temples, and nape.

Then translate into rows, from the bottom up, because each row covers the roots of the one below:

| Row | Root | Job |
| --- | --- | --- |
| Nape | ears to ears around the back, low | hides the neck corner |
| Sides | temple to behind the ear | covers the ear spot; no ears are modeled |
| Back | same span, higher | main mass from behind |
| Crown | almost full circle | sets the silhouette |
| Top | centre | closes the whorl |
| Fringe | front 100 degrees | frames the eyes, never hides them |

Rules that separate good hair from a helmet:

- 40 to 60 locks for a normal style. Three sizes in a repeating but uneven pattern; no two neighbours alike.
- A lock leaves the scalp, swells by a third of its length, and ends in one clean point. Cones that are widest at the root look like thorns.
- Neighbouring locks overlap by about a third of their width at the root.
- The side view must show separate tips and a changing depth. A smooth curve there is a helmet.
- The scalp cap is a darker shade of the hair color, so small gaps read as shadow.
- Long hair falls in at least two layers with different lengths. Split it at the neck into its own part if it should swing.
- Partings, buns, tails, and braids are extra `row` or `lock` calls; braids alternate short locks left and right down a line.

## Face and Blink

The face is a flat picture on the flat front of the head. Measure from the concept, in fractions of the head front (0 is the chin edge, 1 the top):

| Feature | Start value | Changes |
| --- | --- | --- |
| Eye line `eye_y` | 0.47 | lower is younger |
| Eye centre `eye_x` | 0.25 from the middle | both eyes stay inside 80% of the width |
| Eye size `eye_w`, `eye_h` | 0.125, 0.115 (half sizes) | taller is softer |
| `slant` | 8 degrees | 0 calm, 12 sharp; negative droops |
| `iris_w` | 0.55 of the eye | small iris reads as shock or menace |
| `brow_tilt` | -14 | negative lowers the inner end (determined); positive worries |
| `mouth_y` | 0.18 | near the chin; keep it small |

- The upper lid line is the thickest stroke on the face. The lower lid is a short thin line.
- The white of the eye is slightly blue, never pure white over the whole eye.
- Iris: dark ring, dark upper half, light lower half, pupil, one highlight on the same side in both eyes.
- The nose is one small mark. Do not model it on a flat head.
- Test at 64 pixels: if the eye color is gone, make the iris larger or the ring thinner.

`face_picture(path, opened=...)` writes a transparent PNG. Write three with the same settings: `opened=1`, `0.45`, `0`. Only the lids move, so the frames swap without a jump. Expressions are the same call with other `brow_tilt`, `smile`, and `opened` values; name them once in a table and reuse it for all frames.

- **Production anime face (image model over blockout):** procedural `face_picture()` circles work as a coordinate blockout or placeholder. For hero quality, composite `face_picture()` over flat `SKIN` and send it to an image model (e.g. Nano Banana) to paint a clean, flat-lit cel-anime face keeping exact feature placement, uniform skin to all four edges, and zero hair, outline, neck, or gradients. Pass the opaque result straight to `face_card(path, head, skin=SKIN)`, which color-matches the border and feathers the outer 7% invisibly into the head's skin.

Expression quick-tuning (before generating):

| Look | What changes |
| --- | --- |
| Hard / dangerous | brows low, sloping steeply toward nose, touching upper lid; thick upper bar; small iris half covered |
| Calm / assured | level brows, lids half down, iris slightly clipped top and bottom, short level mouth |
| Young / lively | larger eyes lower on head, thin higher brows, tiny nose, no under-eye lines or brow shade |
| Old / tired | narrower eyes, one line under each, short creases beside mouth, heavier brows |
| Friendly | outer eye corners level or slightly lower, large iris with one highlight, corners of mouth up |
| Cold | tiny iris, no highlight, more white showing |

Cel-face prompt template (send rough blockout first, cropped concept head second, 1:1 2K):

```text
The first picture is the flat texture for the front of a 3D character's head, seen straight on: a square of plain skin in a thin grey frame, with features blocked in as hard shapes. Draw the finished face over it as a clean anime cel.

Who: [age, temper, one line].

What stays exact: the square picture and border; flat even skin to all four edges; the place, size and tilt of eyes, brows, nose and mouth. Dead straight front view.

Draw cleanly: [upper lid thickness and curve; iris size, colour and flat shade; lower lid; brow shape; minimal nose and mouth; one flat hard-edged shade under brow/nose/lip]. Skin: one flat tone everywhere, no gradient, no blush, no shine.

The second picture is the approved concept. Take only the style and identity, not its crop.

Leave out: hair, fringe, hairline, face outline, cheek contours, ears, neck, freckles, sweat, scars, light from a lamp, soft airbrush, text, logos, watermark, blood.
```

**Blink-over-calm (never generate a new face for closed eyes):** cover the approved open eyes with flat skin and one bowed lash stroke, then send it (first) with the approved open face (second):

```text
The first picture is a finished anime face texture with only its eyes roughly closed. Finish the two closed eyes in the same hand: each is one smooth dark lash line in a shallow bow, thickest in the middle, tapering thin at both ends, with one thin light crease above it. Lids are plain skin.
Everything else stays exact to the pixel: brows, nose, mouth, skin, shade, frame.
The second picture shows the same face open; match its line width and hand.
Leave out: open eyes, tears, make-up, new lines, text, red, injury.
```

Check with `hair_check(...)["eyes_covered"]`. Up to 0.1 is a normal fringe. Above 0.25, shorten or part the fringe unless the concept hides one eye on purpose.

## Paint Prompts and Moderation

When painting a flat UV sheet with an image model, geometry stays locked and the model only finishes flat cel strokes. **Never bake lamp light, shine, or cast shadows into albedo:** the game engine lights the character dynamically.

4K flat cel-paint sheet prompt (send rough UV sheet first, approved concept second, 1:1 4K):

```text
The first picture is the unfinished paint sheet of a 3D game character: cut-open cloth, skin and gear pieces laid flat on mid grey. All colours are blocked in; folds and shade are only sketched. Finish this sheet as flat matte anime cel paint. The game adds light later.

The pieces: [list row by row by position and colour — name every long bar so none turns into a belt or goggles].

Stays exact to the pixel: square canvas, grey ground, every piece's position, size, outline, colour assignment, and sketched fold placement. Nothing moved, turned, added or removed.

Finish cleanly: [per material: flat base tone, hard-edged deeper shadow planes tapering to sharp points, thin dark ink lines tapering at both ends; empty areas stay plain and empty].

The second picture is the approved concept. Match its painting hand only. Do not copy face, hair, buckles, or outer figure outlines onto the sheet.

Leave out: stitches, buttons, buckles, zips, patterns, veins, scars, glow, metal shine, lamp highlights, airbrush, cast shadows, dirt, cloth/paper grain, emblems, letters, watermark, blood, bones.
```

Common failures and fixes:

| Symptom | Fix |
| --- | --- |
| Whole figure/coat painted across pieces | Resend without concept; call pieces "flat cut cloth swatches on a table" |
| Shifted skin/white/black tones | Color-match each piece back to the rough sheet tones |
| Dark ink outline around every piece | Fill piece borders with base tone and bleed into gutters |
| Stray buckles, seams, or zips | Paint out with neighboring flat color or repeat with stricter "leave out" |
| Seam across elbow or knee | Paint out the dividing line on both sleeve/leg halves with flat cloth color |
| Soft or blurry result | Sharper hard-edged guide shapes; render sheet at 4K instead of 2K |

- **Hair and metal rules:** paint hair with one flat base, one hard-edged shadow side, one narrow ridge highlight, and 2–3 thin root-to-tip lines (no airbrush). Paint metal as plain tone + darker lower half + one hard highlight band (no mirror shine).
- **Ink contact lines:** a thin dark line (`~0.012` stud) painted on the **lower** piece along an overlapping upper piece pulls the model toward cel art. Leave it out between two halves of the same cloth.
- **Matte surface in Roblox:** plain `TextureID` shows plastic specular at grazing angles. Use either a `SurfaceAppearance` (`ColorMap` = sheet, `RoughnessMap` = solid white PNG, no metalness — authored in Edit mode) or `Material = Fabric` with `Reflectance = 0`.
- **Blood-moderation guard:** Roblox's automated image check can flag saturated bright red as blood. Keep painted cloth/skin reds below saturation `0.62` when hue is within `14°` of pure red (wine/brick easily crosses it). If glowing/pure red eyes or accents must stay bright, put them on a separate tiny plain-color mesh instead of painting them onto a big texture. Inspect textures at 2× zoom before upload.

## Clothes

**Build it if it changes the black silhouette; paint it otherwise.** Build: collar, cuffs, belt, skirt or coat tails, shoulder plates, boot tops, soles, big buttons. Paint: seams, folds, prints, lapels lying flat, pockets, straps thinner than 0.05 studs.

- **One piece follows one body part.** A piece across a joint tears when the joint bends. Split sleeves at the elbow and trousers at the knee, and name each piece's part (`obj["part"]`).
- **Clearance** from the body: 0.03 studs for base cloth, 0.06 for a second layer, 0.08 to 0.1 for belts and cuffs. Keep 0.02 between layers or they flicker.
- **Hide the joint.** The jacket runs down behind the belt (`low=-0.17`), and trousers start above the hip line. Otherwise a kick shows a strip of skin.
- **Hems have thickness.** A cuff or sole needs a small raised band; a bare edge looks like paper.
- **Roof.** Pieces with a visible top (`UpperTorso`, `UpperArm`) use `roof=True`, or skin shows from above, which is the normal game camera. Shoes use `floor=True`, or a jump shows bare soles.
- **Hanging cloth** (coat tails, skirt, sash) is `panel`: rows of height, start angle, end angle, distance. Widen the angle and the distance toward the bottom. Split at the legs when the character runs or kicks; one solid tail clips the thighs.
- **Collar.** On a block body the head is deeper than the torso, so shape the collar on the head and let the torso carry it: `panel("collar", "Head", ..., follow="UpperTorso")`. Leave the front open and turn the head 45 degrees to see how much it clips.
- **Muscular body**: two flat chest plates, shoulder caps that overlap the arm, and a small waist cut on the block. Do not sculpt anatomy.

Angles are degrees around the body: 0 is front, 90 is the character's left (`+X`), 180 is back.

`wear_check` casts rays from the side, from above the shoulders, and from below the feet. `skin_showing` must be empty for every part you list in `covered`. It tests the rest pose only, so also rotate each limb 60 degrees and look.

## Roblox Setup

- **Sizes.** `PARTS` holds a 5.2-stud blocky R15. Before the final build, read `Size` and position of each part from the live rig in Studio and replace the numbers.
- **Budgets.** `5,000` triangles total for a blocky character, `10,000` for a muscular character, `10,742` max for a Marketplace avatar bundle, and `20,000` hard cap per single `MeshPart`. Use `lighten_objects()` / `export_character()` in the `Roblox Anime Export and Optimization` note to hit budget cleanly while keeping UVs and split normals.
- **Meshes.** Join the clothes of one body part that share a material, and join all hair into one mesh (`<Part>__<piece>` naming works directly with `attach_to_rig.luau`).
- **Attach** each mesh with a `WeldConstraint` to its body part, `CanCollide`, `CanQuery`, `CanTouch` off, `Massless` on, `Anchored` off. The hair goes on `Head`.
- **Matte look.** Use `SurfaceAppearance` with a solid white `RoughnessMap` (or `Material = Fabric` with `Reflectance = 0`) so cel paint does not pick up plastic specular glare.
- **Face.** On a block `Head`, put decals on the front face. On a `MeshPart` head a decal follows the mesh UVs, so unwrap the front to fill the square first, and check it in Studio. Turn off the default `face` decal and overlapping accessories.

Blink works with both `TextureID` and `SurfaceAppearance` (`Calm` and `Blink` children on `Head` or `Head__face`). Preload both frames so the first blink never flashes grey, and include an occasional double blink:

```lua
local CALM = "rbxassetid://0"
local BLINK = "rbxassetid://0"
local CHARACTER = script.Parent
local EVERY = NumberRange.new(2.8, 6.0)
local SHUT = 0.11
local TWICE = 0.18

local ContentProvider = game:GetService("ContentProvider")

local function findFace(model: Instance): MeshPart?
	local fallback: MeshPart? = nil
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			if string.sub(d.Name, 1, 10) == "Head__face" then
				return d
			elseif d.Name == "Head" and (d.TextureID ~= "" or d:FindFirstChildOfClass("SurfaceAppearance")) then
				fallback = d
			end
		end
	end
	return fallback
end

local face = findFace(CHARACTER)
if not face then
	warn("blink: no mesh named Head or Head__face with a picture in " .. CHARACTER:GetFullName())
	return
end

local calm, blink = face:FindFirstChild("Calm"), face:FindFirstChild("Blink")
local show: (closed: boolean) -> ()

if calm and blink and calm:IsA("SurfaceAppearance") and blink:IsA("SurfaceAppearance") then
	local store = Instance.new("Folder")
	store.Name = "OtherFace"
	store.Parent = script
	ContentProvider:PreloadAsync({ calm, blink })
	show = function(closed)
		calm.Parent = if closed then store else face
		blink.Parent = if closed then face else store
	end
else
	ContentProvider:PreloadAsync({ CALM, BLINK })
	show = function(closed)
		face.TextureID = if closed then BLINK else CALM
	end
end

show(false)
local random = Random.new()
while face.Parent do
	task.wait(random:NextNumber(EVERY.Min, EVERY.Max))
	for _ = 1, if random:NextNumber() < TWICE then 2 else 1 do
		show(true)
		task.wait(SHUT)
		show(false)
		task.wait(SHUT)
	end
end
```

Finish with a pose test (idle, run, high kick, arms up) and a distance test at 20 and 60 studs. At 60, the hair outline and main color must still name the character.

## Studio Attach Script

Paste into the Studio Command Bar with both the stock R15/R6 rig and the imported FBX model selected. `export_character()` fills in `local PIECES = {}` automatically. It detects import scale and 90-degree orientation, welds every `<Part>__<piece>` via `WeldConstraint`, hides replaced rig parts, and wraps the edit in `ChangeHistoryService` waypoints (Ctrl+Z).

```lua
local PIECES = {}
local HIDE = "covered" -- "covered", "all", or "none"

local JOINTS = {
	LowerTorso = {"Root", 0, -1, 0}, UpperTorso = {"Waist", 0, -0.6, 0}, Head = {"Neck", 0, 1.049, 0},
	RightUpperArm = {"RightShoulder", 1, 0.79, 0}, RightLowerArm = {"RightElbow", 1.5, 0.014, 0}, RightHand = {"RightWrist", 1.5, -0.756, 0},
	LeftUpperArm = {"LeftShoulder", -1, 0.79, 0}, LeftLowerArm = {"LeftElbow", -1.5, 0.014, 0}, LeftHand = {"LeftWrist", -1.5, -0.756, 0},
	RightUpperLeg = {"RightHip", 0.5, -1, 0}, RightLowerLeg = {"RightKnee", 0.5, -1.87, 0}, RightFoot = {"RightAnkle", 0.5, -2.797, 0},
	LeftUpperLeg = {"LeftHip", -0.5, -1, 0}, LeftLowerLeg = {"LeftKnee", -0.5, -1.87, 0}, LeftFoot = {"LeftAnkle", -0.5, -2.797, 0},
	Torso = {"RootJoint", 0, 0, 0}, ["Right Arm"] = {"Right Shoulder", 1, 0.5, 0}, ["Left Arm"] = {"Left Shoulder", -1, 0.5, 0},
	["Right Leg"] = {"Right Hip", 1, -1, 0}, ["Left Leg"] = {"Left Hip", -1, -1, 0},
}

local rig, import
for _, thing in game:GetService("Selection"):Get() do
	if thing:FindFirstChildOfClass("Humanoid") then
		rig = thing
	else
		import = thing
	end
end
assert(next(PIECES), "This is the empty pattern: use the attach_to_rig.luau that export_character() wrote.")
assert(rig and import, "Select two things: the rig (a model with a Humanoid) and the imported model.")

local found, missing = {}, 0
local all = import:GetDescendants()
table.insert(all, import)
for _, d in all do
	if d:IsA("MeshPart") and PIECES[d.Name] then
		local p = PIECES[d.Name]
		table.insert(found, {mesh = d, at = Vector3.new(p[1], p[2], p[3]), colour = Color3.fromRGB(p[4], p[5], p[6]), picture = p[7] == 1, part = string.split(d.Name, "__")[1]})
	end
end
for _ in PIECES do
	missing += 1
end
missing -= #found
assert(#found > 0, "None of the imported meshes has a name from this character's table. Is merging off?")

local a, b, reachA, reachB = Vector3.zero, Vector3.zero, 0, 0
for _, p in found do
	a += p.mesh.Position / #found
	b += p.at / #found
end
for _, p in found do
	reachA += (p.mesh.Position - a).Magnitude
	reachB += (p.at - b).Magnitude
end
local scale = if reachA > 1e-4 then reachB / reachA else 1
local spin, least = CFrame.identity, math.huge
for x = 0, 3 do
	for y = 0, 3 do
		for z = 0, 3 do
			local r = CFrame.Angles(math.rad(90 * x), math.rad(90 * y), math.rad(90 * z))
			local off = 0
			for _, p in found do
				off += (r * ((p.mesh.Position - a) * scale) - (p.at - b)).Magnitude
			end
			if off < least - 1e-3 then
				spin, least = r, off
			end
		end
	end
end
if least / #found > 0.05 then
	warn("The import does not lie as it was exported (" .. string.format("%.2f", least / #found) .. " studs off).")
end

local function jointOf(part, name)
	local at = part:FindFirstChild(name .. "RigAttachment")
	if at and at:IsA("Attachment") then
		return at.Position
	end
	for _, m in rig:GetDescendants() do
		if m:IsA("Motor6D") and m.Part1 == part then
			return m.C1.Position
		end
	end
	return nil
end

local history = game:GetService("ChangeHistoryService")
history:SetWaypoint("before attach_to_rig")
local folder = Instance.new("Folder")
folder.Name = "Character"
local done, bare, own = 0, {}, {}
for _, p in found do
	local part, joint = rig:FindFirstChild(p.part), JOINTS[p.part]
	local place = part and part:IsA("BasePart") and joint and jointOf(part, joint[1])
	if place then
		local m = p.mesh
		local turn = spin * m.CFrame.Rotation
		m.Anchored, m.CanCollide, m.CanTouch, m.CanQuery, m.Massless = false, false, false, false, true
		m.Size *= scale
		m.CFrame = part.CFrame * CFrame.new(place + p.at - Vector3.new(joint[2], joint[3], joint[4])) * turn
		if not p.picture then
			m.Color = p.colour
		end
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1, weld.Parent = part, m, m
		m.Parent = folder
		done += 1
		if m.Name == p.part then
			own[p.part] = true
		end
	else
		bare[p.part] = true
	end
end
folder.Parent = rig
if import.Parent and not import:IsA("BasePart") and not import:FindFirstChildWhichIsA("BasePart", true) then
	import.Parent = nil
end
for name in JOINTS do
	local part = rig:FindFirstChild(name)
	if part and part:IsA("BasePart") and (HIDE == "all" or HIDE == "covered" and own[name]) then
		part.Transparency = 1
		for _, d in part:GetChildren() do
			if d:IsA("Decal") then
				d.Transparency = 1
			end
		end
	end
end
history:SetWaypoint("after attach_to_rig")
for name in bare do
	warn("The rig has no part or no joint for " .. name .. ".")
end
if missing > 0 then
	warn(missing .. " pieces of the table are not in the import.")
end
print("attach_to_rig: " .. done .. " pieces on " .. rig.Name .. string.format(", import scale %.3f", 1 / scale))
```

## Toolkit How to Run

1. Build `refkit.py` from Toolkit Parts 1, 1b, 3, 4, and 5 of the Roblox Reference Modeling note. This toolkit uses `resample`, `sweep`, `emit`, `finish`, `triangles`, `report`, and `shoot`.
2. Append the twelve parts below (1, 1b, 1c, 1d, 2, 2b, 3, 3b, 3c, 3d, 4, 4b), in order, as `animekit.py`. For triangle-budget reduction, `own_backs()`, FBX/GLB export, and matte GLB post-processing, append the companion `Roblox Anime Export and Optimization` note as `exportkit.py`.
3. The build script starts with `exec(compile(open(kit).read(), kit, "exec"), globals())` for each file, then holds the character. Run it with `blender -b --factory-startup -P build.py`.

| Call | Gives |
| --- | --- |
| `body(parts)` | grey body blocks with sculpted `Head` (`head_shape`) and flat-face limbs |
| `Skull(head, [torso, ...])` | surface used by `hair_check` |
| `hair_lock(points, width, thick, out)` | single sculpted ridge-normal hair lock (`_spindle` + DP row selection) |
| `lay_lock`, `over_lock` | lock specs hugging the head or sweeping from the whorl |
| `hair_rows("spiky" / "long" / "short", seed)` | exact starting lock table shifted by `Z0 = 3.0` |
| `hair_press(rows, height, gap, reach)` | flattens locks under a headband, strap, or hat rim |
| `hair_core()`, `build_hair(rows)`, `hairdo(...)` | builds `[scalp, scalp_back, *locks]` meshes with custom split normals |
| `hair_check(hair, skull)` | bare scalp, cap showing, eyes covered, tips on skin, triangles, and where to look |
| `tube`, `panel` | sleeves, trousers, belts, boots; collars, coat tails, skirts |
| `joint_tube`, `halves`, `hip_split`, `scarf`, `garment_obj` | rounded-joint sleeves/legs/splits/scarves that stay closed when bent |
| `folds(shape, lines)` | 3D cloth fold ridges (10–25 tris each) projected onto garment surfaces |
| `wear_check(clothes, skin, covered)` | skin that shows, triangles per part |
| `face_picture`, `face_card` | face PNG; direct head projection or preview card in Blender |
| `turnaround(objs, path)` | front, left, back, right on one scale in one strip |

Pass values: `bare_scalp` under 0.01, `cap_showing` under 0.07, `tips_on_skin` empty. `look_at` lists `(azimuth, elevation)` of gaps; add or widen a lock there. The starting styles are starting points: a character that ships with one unchanged looks like every other game.

`tube` leaves up to two open edges on purpose, hidden inside the body, so `report` counts them as open. Hair and panels must report zero.

## Toolkit Part 1 Shape Core

```python
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_A = np.asarray
Z0 = 3.0

def tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices], [p.vertices[:] for p in obj.data.polygons])

class Skull:
    def __init__(self, head, body=()):
        pts = np.array([head.matrix_world @ v.co for v in head.data.vertices])
        self.lo, self.hi = pts.min(0), pts.max(0)
        self.c, self.r = (self.lo + self.hi) / 2, float((self.hi - self.lo).min() / 2)
        self.head, self.solid = tree(head), [tree(head)] + [tree(o) for o in body]
    def ray(self, az, el):
        a, e = math.radians(az), math.radians(el)
        return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    def at(self, az, el, gap=0.0):
        d = self.ray(az, el)
        hit = self.head.ray_cast(Vector(self.c + d * self.r * 8), Vector(-d))[0]
        return np.array(hit) + d * gap

def unit(v):
    v = _A(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

class Shape:
    shin = None
    def _with(self, shin):
        self.shin = shin
        return self
    def __init__(self, V, F, UV, I=None, names=("side",), N=None):
        self.V, self.F, self.UV, self.N = _A(V, float), _A(F, int), _A(UV, float), N
        self.I, self.names = np.zeros(len(self.F), int) if I is None else _A(I, int), list(names)
    def __add__(self, o):
        if isinstance(o, int):
            return self
        gap = self.UV[..., 0].max() + 0.06 - o.UV[..., 0].min() if len(self.F) else 0
        F = np.where(o.F < 0, -1, o.F + len(self.V))
        N = None if self.N is None and o.N is None else np.concatenate([shade(q) if q.N is None else q.N for q in (self, o)])
        return Shape(np.vstack([self.V, o.V]), np.vstack([self.F, F]), np.concatenate([self.UV, o.UV + [gap, 0]]), np.r_[self.I, o.I + len(self.names)], self.names + o.names, N)._with(self.shin if self.shin is not None else o.shin)
    def __radd__(self, o):
        return self if o == 0 else o + self
    def mirrored(self):
        order = np.where(self.F[:, 3:] < 0, [0, 2, 1, 3], [0, 3, 2, 1])
        turn = lambda q: np.take_along_axis(q, order[..., None], 1)
        return Shape(self.V * [-1, 1, 1], np.take_along_axis(self.F, order, 1), turn(self.UV), self.I, self.names, None if self.N is None else turn(self.N) * [-1, 1, 1])._with(self.shin)

def shade(s, sharp=50):
    V, F = s.V, s.F
    W = np.where(F[:, 3:] < 0, np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]))
    f, k = np.nonzero(F >= 0)
    o = np.argsort(F[f, k], kind="stable")
    f, k, v = f[o], k[o], F[f[o], k[o]]
    many = np.bincount(v, minlength=len(V))
    m, first = many[v], (np.cumsum(many) - many)[v]
    i = np.repeat(np.arange(len(v)), m)
    j = np.repeat(first, m) + np.arange(len(i)) - np.repeat(np.cumsum(m) - m, m)
    n = unit(W)
    w = W[f[j]] * ((n[f[i]] * n[f[j]]).sum(1) > np.cos(np.radians(sharp)))[:, None]
    N = np.zeros(F.shape + (3,))
    N[f, k] = unit(np.stack([np.bincount(i, w[:, x], len(v)) for x in range(3)], 1) + 1e-9 * W[f])
    return N

def _skin_grid(P, uv, closed=False, name="side"):
    P, uv = _A(P, float), _A(uv, float)
    r, c = P.shape[:2]
    j = np.arange(c if closed else c - 1)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(r - 1), j, indexing="ij")]
    k = (j + 1) % c
    F = np.stack([i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j], 1)
    UV = np.stack([uv[i, j], uv[i, j + 1], uv[i + 1, j + 1], uv[i + 1, j]], 1)
    return tidy(Shape(P.reshape(-1, 3), F, UV, names=(name,)))
```

## Toolkit Part 1b Mesh Strips

```python
def tidy(s, eps=1e-5):
    _, first, back = np.unique(np.round(s.V / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    F = np.where(s.F < 0, -1, back.reshape(-1)[s.F])
    UV = s.UV.copy() if s.N is None else np.concatenate([s.UV, s.N], 2)
    for a, b in ((3, 0), (0, 1), (1, 2), (2, 3)):
        q = (F[:, 3] >= 0) & (F[:, a] == F[:, b])
        if q.any():
            o = [x for x in range(4) if x != b]
            F[q], UV[q] = np.c_[F[q][:, o], np.full(q.sum(), -1)], np.concatenate([UV[q][:, o], UV[q][:, o[-1:]]], 1)
    x = s.V[first]
    n = np.cross(x[F[:, 1]] - x[F[:, 0]], x[F[:, 2]] - x[F[:, 0]]) + np.where(F[:, 3:] < 0, 0, np.cross(x[F[:, 2]] - x[F[:, 0]], x[F[:, 3]] - x[F[:, 0]]))
    ok = (np.linalg.norm(n, axis=1) > 1e-10) & (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    F, UV, I = F[ok], UV[ok], s.I[ok]
    used, F2 = np.unique(F, return_inverse=True)
    F2 = F2.reshape(F.shape)
    if len(used) and used[0] < 0:
        used, F2 = used[1:], F2 - 1
    return Shape(x[used], F2, UV[..., :2], I, s.names, None if s.N is None else UV[..., 2:])

def cap(ring, up=1, name="end", dome=0.0):
    R = _A(ring, float)
    n = len(R)
    V = np.vstack([R, (R.mean(0) + [0, 0, dome * up])[None]])
    i = np.arange(n) if dome else np.arange(1, n - 1)
    F = np.stack([i, (i + 1) % n, np.full(len(i), n if dome else 0), np.full(len(i), -1)], 1)
    F = F if up > 0 else F[:, [1, 0, 2, 3]]
    flat = V[:, :2] * [1, 1 if up > 0 else -1]
    return tidy(Shape(V, F, flat[np.where(F < 0, F[:, 2:3], F)], names=(name,)))

def section(a, b, r, seam=(0, 1), corner=2, side=1):
    r = min(r, a * 0.98, b * 0.98)
    t = np.linspace(0, np.pi / 2, corner + 1)
    pts, turns = [], ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180))
    at = lambda i, q: np.stack([turns[i][0] * (a - r) + r * np.cos(q + np.radians(turns[i][2])), turns[i][1] * (b - r) + r * np.sin(q + np.radians(turns[i][2]))], -1)
    s = _A(seam, float)
    for i, way in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        arc, nxt = at(i, t), at((i + 1) % 4, np.zeros(1))
        n = side + (side % 2 and way @ s > 0.5)
        pts += [arc, arc[-1] + (nxt - arc[-1]) * (np.arange(1, n) / n)[:, None]]
    p = np.vstack(pts)
    return np.roll(p, -int(np.argmax(p @ s - 0.001 * np.abs(p @ [-s[1], s[0]]))), 0)

def lengths(R, ax):
    d = np.linalg.norm(np.diff(R, axis=ax), axis=2)
    d = d[np.argmax(d.sum(1))] if ax == 1 else d.max(1)
    return np.r_[0, np.cumsum(d)]

def strip(R, closed=False, name="side"):
    G = np.concatenate([R, R[:, :1]], 1) if closed else R
    return _skin_grid(R, np.stack(np.meshgrid(lengths(G, 1), lengths(G, 0)), -1), closed, name)

def _shape_obj(name, shape, sharp=50):
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.meshes.remove(old.data)
    me = bpy.data.meshes.new(name)
    F = [f[:3] if f[3] < 0 else f for f in shape.F.tolist()]
    me.from_pydata(shape.V.tolist(), [], F)
    uv = np.concatenate([u[:3] if f[3] < 0 else u for f, u in zip(shape.F, shape.UV)]) if len(F) else np.zeros((0, 2))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set((shade(shape, sharp) if shape.N is None else shape.N)[shape.F >= 0].tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob
```

## Toolkit Part 1c Curves and Placement

```python
def few(x, Y, eps=0.008):
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a > 1:
            t = ((x[a + 1:b] - x[a]) / (x[b] - x[a]))[:, None]
            d = np.abs(Y[a + 1:b] - Y[a] - t * (Y[b] - Y[a])).max(1)
            m = a + 1 + int(d.argmax())
            if d.max() > eps:
                keep.add(m)
                todo += [(a, m), (m, b)]
    return sorted(keep)

def best(x, Y, n):
    m = len(x)
    cost = np.full((m, m), np.inf)
    for a in range(m - 1):
        for b in range(a + 1, m):
            t = ((x[a:b + 1] - x[a]) / (x[b] - x[a]))[:, None]
            cost[a, b] = ((Y[a:b + 1] - Y[a] - t * (Y[b] - Y[a])) ** 2).sum()
    got, back, way = cost[0], [], [m - 1]
    for _ in range(min(n, m) - 2):
        total = got[:, None] + cost
        back.append(total.argmin(0))
        got = total.min(0)
    for q in back[::-1]:
        way.append(int(q[way[-1]]))
    return [0] + way[::-1]

def curve(x, y, q, soft=True):
    x, y, q = _A(x, float), _A(y, float), _A(q, float)
    if len(x) < 3 or not soft:
        return np.interp(q, x, y)
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros(len(x))
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    ok = d[:-1] * d[1:] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        m[1:-1] = np.where(ok, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(x, q, "right") - 1, 0, len(h) - 1)
    t = ((q - x[i]) / h[i]).clip(0, 1)
    return y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h[i] * t * t * (1 - t)

def smooth(points, n, closed=False):
    p = _A(points, float)
    if len(p) == 2 and not closed:
        return p[0] + (p[1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out, t = [], np.linspace(0, 1, 16, endpoint=False)[:, None]
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        k = np.cumsum(np.r_[0, np.sqrt(np.linalg.norm(np.diff([a, b, c, d], axis=0), axis=1)).clip(1e-4)])
        m1 = (c - b) / (k[2] - k[1]) - (c - a) / (k[2] - k[0]) + (b - a) / (k[1] - k[0])
        m2 = (d - c) / (k[3] - k[2]) - (d - b) / (k[3] - k[1]) + (c - b) / (k[2] - k[1])
        m1, m2 = m1 * (k[2] - k[1]), m2 * (k[2] - k[1])
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * b + (t ** 3 - 2 * t ** 2 + t) * m1 + (3 * t ** 2 - 2 * t ** 3) * c + (t ** 3 - t ** 2) * m2)
    p = np.vstack(out + [q[-2][None]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(u, s, p[:, i]) for i in range(3)], 1)

def _along(P, closed):
    return unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0))

def kit_at(box, around, z, off=0.0, corner=0.20):
    x, y, a, b = box
    p = section(a + off, b + off, corner + off, (0, -1), 6, 40)
    g = np.degrees(np.unwrap(np.arctan2(p[:, 0] / (a + off), -p[:, 1] / (b + off))))
    p, g = np.vstack([p, p[:1]]), np.r_[g, g[0] + 360]
    return _A([x + np.interp(around % 360, g, p[:, 0]), y + np.interp(around % 360, g, p[:, 1]), z])
```

## Toolkit Part 1d Hair Tube and Locks

```python
def _part_of_tube(ring, zs, wall, start, end):
    if not 5 < end - start < 356:
        raise ValueError("start and end want 5 to 356 degrees between them")
    def four(z, d):
        p = ring(z, d)
        m, h = (p.min(0) + p.max(0)) / 2, np.ptp(p, axis=0) / 2
        g = np.degrees(np.unwrap(np.arctan2((p[:, 0] - m[0]) / h[0], -(p[:, 1] - m[1]) / h[1])))
        p, g = np.vstack([p, p, p, p]), np.r_[g - 720, g - 360, g, g + 360]
        return p, g, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    g = four(zs[len(zs) // 2], 0)[1]
    mine = np.nonzero((g > start + 4) & (g < end - 4))[0]
    def part(z, d):
        p, g, at = four(z, d)
        first, last = np.interp(start, g, at), np.interp(end, g, at)
        u = np.r_[first, at[mine].clip(first, last), last]
        return np.stack([np.interp(u, at, p[:, j]) for j in range(3)], 1)
    O, I = np.stack([part(z, 0) for z in zs]), np.stack([part(z, -wall) for z in zs])
    half = lambda p, q, way: (p + q) / 2 + _A(way) * wall / 2
    out = strip(np.concatenate([I[:1], half(I[:1], O[:1], [0, 0, -1]), O, half(I[-1:], O[-1:], [0, 0, 1]), I[-1:]]))
    for p, q, c, d in ((I, O, 0, 1), (O, I, -1, -2)):
        way = O[:, c] - O[:, d]
        m = half(I[:, c], O[:, c], way / np.linalg.norm(way, axis=1, keepdims=True))
        out = out + strip(np.stack([p[:, c], m, q[:, c]], 1), name="edge")
    return tidy(out + strip(I[:, ::-1], name="inside"))

def _hair_tube(box, rows, wall=0.035, top="open", bottom="open", inside=0.2, corner=0.20, step=None, soft=True, round=2, side=1, start=None, end=None):
    x, y, a, b = box
    q = _A([(r[0], r[1], r[1], r[1]) if len(r) == 2 else r for r in sorted(rows)], float)
    zs = np.unique(np.concatenate([np.linspace(u, v, max(int(np.round((v - u) / (step or 0.02))), 1) + 1) for u, v in zip(q[:-1, 0], q[1:, 0])]))
    off = lambda z: np.stack([curve(q[:, 0], q[:, i], z, soft) for i in (1, 2, 3)], -1)
    zs = zs if step else zs[few(zs, off(zs))]
    seam = (-np.sign(x), 0) if abs(x) > 0.05 else (0, 1)
    def ring(z, d=0.0, lift=0.0, slim=0.0, flat=1.0):
        s, f, k = off(z)
        w, h, m = a + s + d - slim, (b + (f + k) / 2 + d) * flat, (k - f) / 2
        p = section(max(w, 0.01), max(h, 0.004), max(corner + (s + f) / 2 + d, 0.02), seam, round, side)
        return np.c_[p + [x, y + m], np.full(len(p), z + lift)]
    if start is not None:
        return _part_of_tube(ring, zs, wall, start, end)
    body_, extra = [ring(z) for z in zs], []
    for up, how in ((-1, bottom), (1, top)):
        z = zs[-1] if up > 0 else zs[0]
        if how == "open":
            edge = [ring(z, -wall / 2, up * wall / 2), ring(z, -wall)]
            deep = z - up * np.linspace(0, min(inside, np.ptp(zs) * 0.9), 9)
            deep = [ring(u, -wall) for u in deep[few(deep, off(deep), wall * 0.4)][1:]]
            body_ = body_ + edge if up > 0 else edge[::-1] + body_
            extra += [strip(np.stack(edge[-1:] + deep if up > 0 else deep[::-1] + edge[-1:]), True, "inside"), cap(deep[-1], up, "lid")]
        elif how == "closed":
            extra.append(cap(body_[-1] if up > 0 else body_[0], up, "top" if up > 0 else "under"))
    return tidy(sum(extra, strip(np.stack(body_), True)))

def _spindle(L, M, R, ridge, name):
    P = np.stack([L, M, R], 1)
    n = len(P)
    seg = [unit(np.cross(P[:-1, k + 1] - P[:-1, k] + P[1:, k + 1] - P[1:, k], P[1:, k] - P[:-1, k] + P[1:, k + 1] - P[:-1, k + 1])) for k in (0, 1)]
    fl, fr = [unit(np.r_[q[:1], q[1:] + q[:-1], q[-1:]]) for q in seg]
    mid = unit(fl + fr)
    N = np.stack([unit(fl * (2 - ridge) - mid * (1 - ridge)), unit(mid * (1 - ridge) + fl * ridge), unit(mid * (1 - ridge) + fr * ridge), unit(fr * (2 - ridge) - mid * (1 - ridge))], 1)
    down = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))]
    flat = np.stack([np.stack([np.linalg.norm(M - L, axis=1), 0 * down, -np.linalg.norm(R - M, axis=1)], 1), np.repeat(-down[:, None], 3, 1)], -1)
    i, k = [q.ravel() for q in np.meshgrid(np.arange(n - 1), (0, 1), indexing="ij")]
    row, col = np.stack([i, i, i + 1, i + 1], 1), np.stack([k, k + 1, k + 1, k], 1)
    return tidy(Shape(P.reshape(-1, 3), row * 3 + col, flat[row, col], names=(name,), N=N[row, col + k[:, None]]))

def hair_lock(points, width, thick=None, out=None, ridge=0.45, belly=0.33, root=0.55, rows=5, middle=(0, 0.02, 4.62), twist=0.0, under=True):
    s = np.linspace(0, 1, 25)
    P = smooth(points, 25)
    T = _along(P, False)
    O = P - _A(middle, float) if out is None else np.broadcast_to(_A(out, float), P.shape)
    O = unit(O - (O * T).sum(1, keepdims=True) * T)
    for i in range(1, len(O)):
        if O[i] @ O[i - 1] < 0:
            O[i] = -O[i]
    C, g = np.cross(T, O), (np.radians(twist) * s)[:, None]
    O, C = O * np.cos(g) + C * np.sin(g), C * np.cos(g) - O * np.sin(g)
    f = np.where(s < belly, root + (1 - root) * np.sin(np.pi / 2 * (s / belly).clip(0, 1)), 1 - ((s - belly) / (1 - belly)).clip(0, 1) ** 1.7)
    h = (width * 0.34 if thick is None else thick) * 0.85 * f ** 0.85
    k = best(s, np.c_[P, f * width / 2, h], rows)
    side = (C * (f * width / 2)[:, None])[k]
    L, M, R = P[k] - side, (P + O * h[:, None])[k], P[k] + side
    lk = _spindle(L, M, R, ridge, "front")
    if under:
        q = strip(np.stack([R, L], 1), name="back")
        lk = lk + tidy(Shape(q.V, q.F, -q.UV, q.I, q.names))
    return lk
```

## Toolkit Part 2 Hair Styles

```python
HAIR_HEAD = (0.0, 0.0, 0.59, 0.59)
HAIR_TOP, HAIR_CHIN, HAIR_CORNER = 2.20 + Z0, 1.22 + Z0, 0.20
HAIR_WHORL = np.array([0.04, 0.14, HAIR_TOP + 0.19])

def hair_place(around, z, off):
    return np.array(kit_at(HAIR_HEAD, around, z, off, HAIR_CORNER), float)

def lay_lock(name, around, z0, z1, off0, off1, width, sway=0.0, swell=0.05, thick=None):
    p = [hair_place(around, z0, off0), hair_place(around + sway * 0.25, z0 + (z1 - z0) * 0.38, off0 + (off1 - off0) * 0.3 + swell), hair_place(around + sway * 0.6, z0 + (z1 - z0) * 0.72, off0 + (off1 - off0) * 0.6 + swell), hair_place(around + sway, z1, off1)]
    return dict(name=name, points=p, width=width, thick=thick)

def over_lock(name, around, z1, off1, width, sway=0.0, rise=0.06, thick=None):
    edge = hair_place(around + sway * 0.4, HAIR_TOP - 0.02, 0.03)
    way = np.array([edge[0] - HAIR_WHORL[0], edge[1] - HAIR_WHORL[1], 0])
    a, b = HAIR_WHORL + way * 0.12 - [0, 0, 0.05], HAIR_WHORL + way * 0.62 + [0, 0, rise]
    return dict(name=name, points=[a, b, hair_place(around + sway * 0.6, HAIR_TOP + 0.02 + rise * 0.6, 0.09), hair_place(around + sway, z1, off1)], width=width, thick=thick)

def hair_rows(style="short", seed=1, round=0.7, height=1.0):
    g, out = np.random.default_rng(seed), []
    j = lambda v: float(g.uniform(-v, v))
    turn = lambda n, a, b, half: [a + (b - a) * (i + 0.5 * half + 0.25) / n for i in range(n)]
    down = {"short": 0.0, "spiky": 0.0, "long": 1.0}[style]
    for k, (n, z0, z1, off, w) in enumerate(((13, 1.80 + Z0, 1.14 + Z0, 0.045, 0.31), (13, 2.08 + Z0, 1.40 + Z0, 0.10, 0.33))):
        for i, a in enumerate(turn(n, 72, 288, k)):
            back = np.clip((np.cos(np.radians(a - 180)) - 0.1) / 0.6, 0, 1)
            fall = down * back * (0.95 - 0.25 * k)
            comb = (10 if a < 180 else -10) * (1 - back)
            out.append(lay_lock(f"side{k}_{i:02d}", a + j(3), z0 + j(0.03), z1 - fall + (0.10 if i % 3 == 1 else 0) + j(0.07), off - 0.06, off + (0.05 + 0.10 * g.random()) * (1 - 0.6 * down * back), w * (1 + j(0.15)), sway=comb + j(7), swell=0.045))
    if style == "spiky":
        ring = [(0.50 * np.sin(a), -0.50 * np.cos(a), 0.60, 0.72) for a in np.radians(np.arange(12) * 30 + 12)] + [(0.27 * np.sin(a), 0.04 - 0.27 * np.cos(a), 0.28, 1.00) for a in np.radians(np.arange(6) * 60 + 25)] + [(-0.08, 0.02, 0.05, 1.16), (0.12, 0.16, 0.10, 1.04)]
        for i, (x, y, out_, tall) in enumerate(ring):
            d = np.array([x, y, 0]) / max(np.hypot(x, y), 0.05) * out_ + [0.04, 0.10, 1.0]
            d, r, h = d / np.linalg.norm(d), np.array([x, y, HAIR_TOP - 0.10 * (i < 12)]), tall * height * (1 + j(0.14))
            tip = r + d * h + [x * 0.25 + j(0.05), 0.10, -0.03]
            out.append(dict(name=f"top_{i:02d}", points=[r, r + d * h * 0.35, r + d * h * 0.72 + [0, 0.02, 0.01], tip], width=(0.42 if i < 12 else 0.46) * (1 + j(0.10)), thick=0.19, out=(x, y - 0.06, 0.12)))
    else:
        n = 14
        for i in range(n):
            a = 360 * i / n + 10 + j(5)
            front = max(np.cos(np.radians(a)), 0)
            out.append(over_lock(f"top_{i:02d}", a, (1.84 if i % 2 else 1.68) + Z0 + j(0.06) + 0.26 * front, 0.16 + 0.07 * g.random(), 0.40 * (1 + j(0.12)), sway=j(10) + (8 if a < 180 else -8), rise=0.13))
            p = out[-1]["points"]
            p[1] = p[1] * [1 - 0.09 * round, 1 - 0.09 * round, 1] + [0, 0, 0.30 * (height - 1)]
            p[2] = p[2] * [1 - 0.07 * round, 1 - 0.07 * round, 1] + [0, 0, 0.12 * (height - 1) - 0.10 * round]
    for i, (a, z1, w, s) in enumerate(((-52, 1.50, 0.30, -5), (-35, 1.68, 0.30, 4), (-17, 1.55, 0.32, 7), (3, 1.72, 0.28, -8), (19, 1.58, 0.34, 9), (38, 1.70, 0.28, -4), (54, 1.48, 0.30, 4))):
        o = over_lock(f"fringe_{i:02d}", a, z1 + Z0 + j(0.03), 0.055 + 0.02 * g.random(), w, sway=s, rise=0.05)
        o["points"][2] = hair_place(a + s * 0.6, HAIR_TOP - 0.08, 0.12)
        out.append(o)
    for i, (a, z1) in enumerate(((72, 1.26), (-72, 1.32))):
        out.append(lay_lock(f"ear_{i:02d}", a, 1.92 + Z0, z1 + Z0, 0.02, 0.05, 0.24, sway=-3, swell=0.05))
    for i, (a, s) in enumerate(((64, 26), (-70, -24))):
        out.append(lay_lock(f"stray_{i:02d}", a, 2.12 + Z0, 1.78 + Z0 + j(0.05), 0.06, 0.30, 0.16, sway=s, swell=0.09))
    return out

def hair_press(rows, height, gap=0.03, reach=0.22):
    for r in rows:
        for n, q in enumerate(r["points"]):
            q = np.array(q, float)
            if abs(q[2] - (height(q[1]) if callable(height) else height)) < reach:
                q[:2] = np.clip(q[:2], [-HAIR_HEAD[2] - gap, -HAIR_HEAD[3] - gap], [HAIR_HEAD[2] + gap, HAIR_HEAD[3] + gap])
                r["points"][n] = q
    return rows
```

## Toolkit Part 2b Hair Build and Check

```python
def hair_core():
    return [
        _shape_obj("scalp", _hair_tube((0, 0.02, 0.59, 0.57), [(1.90 + Z0, 0.030), (2.06 + Z0, 0.055), (2.22 + Z0, 0.045), (2.35 + Z0, -0.07), (2.42 + Z0, -0.30)], top="closed", bottom="closed", corner=0.24)),
        _shape_obj("scalp_back", _hair_tube((0, 0.02, 0.59, 0.58), [(1.22 + Z0, 0.012), (1.45 + Z0, 0.030), (1.95 + Z0, 0.040)], start=80, end=280, corner=HAIR_CORNER)),
    ]

def build_hair(rows):
    hair = hair_core()
    for r in rows:
        obj = _shape_obj("hair_" + r["name"], hair_lock(r["points"], r["width"], r.get("thick"), out=r.get("out"), belly=0.24, root=0.72), sharp=50)
        obj["tip"] = [float(x) for x in r["points"][-1]]
        hair.append(obj)
    return hair

def hairdo(style="short", skull=None, seed=1, round=0.7, height=1.0, extra=()):
    return build_hair(hair_rows(style, seed, round, height) + list(extra))

def hairline(az, front=36, side=4, nape=-44):
    a = abs((az + 180) % 360 - 180)
    return float(np.interp(a, [0, 45, 75, 110, 180], [front, front - 6, side, nape * 0.7, nape]))

def hair_check(hair, skull, eyes=((-0.42, 0.42), (-0.2, 0.08))):
    caps = {"scalp", "scalp_back", "cap"}
    trees = [(o.name, tree(o)) for o in hair]
    def first(origin, direction, limit):
        hits = [(h[3], n) for n, t in trees if (h := t.ray_cast(Vector(origin), Vector(direction), limit))[0]]
        return min(hits)[1] if hits else None
    bare, thin, total, spots = 0, 0, 0, []
    for az in range(0, 360, 10):
        for el in range(int(hairline(az)) + 8, 86, 8):
            d = skull.ray(az, el)
            hit = first(skull.at(az, el) + d * 4, -d, 4.0)
            total, bare, thin = total + 1, bare + (hit is None), thin + (hit in caps)
            if hit is None or hit in caps:
                spots.append((az, el))
    (x0, x1), (z0, z1) = eyes
    face = [(x, z) for x in np.linspace(x0, x1, 15) for z in np.linspace(z0, z1, 7)]
    front = float(skull.lo[1])
    covered = sum(first((skull.c[0] + x, front - 4, skull.c[2] + z), (0, 1, 0), 4.0) is not None for x, z in face)
    inside = [o.name for o in hair if o.name not in caps and skull.solid[0].find_nearest(Vector(o["tip"]))[3] < 0.01]
    return {"locks": sum(o.name not in caps for o in hair), "tris": sum(report(o)["tris"] for o in hair), "bare_scalp": round(bare / total, 3), "cap_showing": round(thin / total, 3), "eyes_covered": round(covered / len(face), 3), "tips_on_skin": inside, "look_at": spots[:8]}
```

## Toolkit Part 3 Body

```python
PARTS = {"Head": ((0, 0, 4.56), (1.16, 1.16, 1.24)), "UpperTorso": ((0, 0, 3.224), (1.94, 1.00, 1.651)), "LowerTorso": ((0, 0, 2.20), (1.99, 1.00, 0.40))}
for side_, x_ in (("Left", 1), ("Right", -1)):
    PARTS |= {f"{side_}UpperArm": ((1.50 * x_, 0, 3.47), (1.00, 1.00, 1.24)), f"{side_}LowerArm": ((1.50 * x_, 0, 2.62), (1.00, 1.00, 1.12)), f"{side_}Hand": ((1.50 * x_, 0, 2.15), (0.98, 1.02, 0.32)),
              f"{side_}UpperLeg": ((0.50 * x_, 0, 1.58), (0.99, 0.97, 1.36)), f"{side_}LowerLeg": ((0.50 * x_, 0, 0.80), (0.99, 0.97, 1.30)), f"{side_}Foot": ((0.50 * x_, 0, 0.16), (1.01, 1.00, 0.31))}

HEAD_PROFILE = [(0.94, 0.400, 0.380, 0.400, 2.2), (1.030, 0.405, 0.390, 0.405, 2.3), (1.052, 0.440, 0.452, 0.440, 2.5), (1.090, 0.492, 0.512, 0.490, 2.7), (1.150, 0.534, 0.548, 0.530, 2.8), (1.240, 0.560, 0.568, 0.556, 2.85),
                (1.380, 0.5745, 0.578, 0.574, 2.9), (1.600, 0.5795, 0.5805, 0.5805, 2.9), (1.860, 0.5785, 0.5795, 0.5800, 2.9), (2.000, 0.5740, 0.5740, 0.5740, 2.9)]

def head_shape(z0=Z0):
    n, t = 20, _A(HEAD_PROFILE).T
    rows = np.r_[0.94, 1.035, 1.055, 1.11, 1.20, 1.36, 1.92]
    h = np.sin(np.radians([0, 26, 50, 74])) * 0.177
    wide, front, back, square = [np.r_[np.interp(rows, t[0], t[i]), t[i][-1] * (1 - (h / 0.177) ** 2.3) ** (1 / 2.3) if i < 4 else np.full(len(h), 2.9)] for i in (1, 2, 3, 4)]
    a, R = np.radians(90 + np.arange(0, 360, 0.5)), []
    for i, z in enumerate(np.r_[rows, 2.0 + h] + z0):
        g = lambda v: np.sign(v) * np.abs(v) ** (2 / square[i])
        c, s = np.cos(a), np.sin(a)
        p = np.stack([wide[i] * g(c), np.where(s < 0, front[i], back[i]) * g(s)], 1)
        way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1))]
        d = np.unwrap(np.arctan2(*np.gradient(np.vstack([p[-1:], p, p[:1]]), axis=0)[1:-1].T[::-1]))
        w = way / way[-1] + np.r_[0, np.cumsum(np.abs(np.diff(d))), 2 * np.pi] / (2 * np.pi)
        u = np.interp(np.arange(n) * 2 / n, w, way)
        R.append(np.stack([np.interp(u, way, np.r_[p[:, 0], p[0, 0]]), np.interp(u, way, np.r_[p[:, 1], p[0, 1]]), np.full(n, z)], 1))
    s = strip(np.stack(R), True)
    P = s.V[np.where(s.F < 0, s.F[:, 2:3], s.F)]
    N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    face = (N[:, 1] < -0.5) & (N[:, 2] < 0.75) & (P[..., 2].mean(1) > 1.05 + z0)
    where = np.where(face, 0, np.where(N[:, 2] > 0.75, 2, 1))
    flat, turn = s.UV.copy(), s.UV[..., 0].max()
    flat[where == 0], flat[where == 2] = P[where == 0][..., [0, 2]], P[where == 2][..., [0, 1]]
    flat[(where == 1) & (s.UV[..., 0].mean(1) < turn / 2), :, 0] += turn
    x = 0.0
    for i in range(3):
        lo, hi = flat[where == i].reshape(-1, 2).min(0), flat[where == i].reshape(-1, 2).max(0)
        flat[where == i] += [x - lo[0], -lo[1]]
        x += hi[0] - lo[0] + 0.06
    return tidy(Shape(s.V, s.F, flat, where, ("face", "sides", "crown")) + cap(R[-1], 1, "top") + cap(R[0], -1, "under"))

def _rrect(a, b, r=0.07, seg=2):
    r, pts = min(r, a * 0.95, b * 0.95), []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for t in np.linspace(0, 90, seg + 1):
            ang = math.radians(a0 + t)
            pts.append((sx * (a - r) + r * math.cos(ang), sy * (b - r) + r * math.sin(ang)))
    return pts

def _weighted_normals(obj, sharp_deg=50):
    me, thr = obj.data, math.cos(math.radians(sharp_deg))
    vmap = {}
    for p in me.polygons:
        p.use_smooth = True
        w = p.normal * p.area
        for vi in p.vertices:
            vmap.setdefault(vi, []).append((p.normal, w))
    ln = []
    for p in me.polygons:
        pn = p.normal
        for vi in p.vertices:
            acc = sum((w for fn, w in vmap[vi] if pn.dot(fn) > thr), Vector())
            ln.append(tuple(acc.normalized() if acc.length > 1e-9 else pn))
    me.normals_split_custom_set(ln)
    return obj

def _loft(name, rings, top=True, bot=True, ang=50):
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    if bot:
        faces.append(tuple(range(n))[::-1])
    if top:
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    return _weighted_normals(emit(name, verts, faces), ang)

def body(parts=PARTS, bevel=0.05):
    out = {}
    for name, (c, s) in parts.items():
        if name == "Head":
            out[name] = _shape_obj(name, head_shape(Z0), sharp=50)
        else:
            x, y, z = c
            t = 0.06 if ("Lower" in name or "UpperLeg" in name) else 0.0
            a, b, h = s[0] / 2, s[1] / 2, s[2] / 2
            zr = [(z-h,a-bevel,b-bevel),(z-h+bevel,a,b),(z+h+t-bevel,a,b),(z+h+t,a-bevel,b-bevel)]
            rings = [[(x + px, y + py, zz) for px, py in _rrect(ra, rb, 0.07)] for zz, ra, rb in zr]
            out[name] = _loft(name, rings, ang=42)
    return out
```

## Toolkit Part 3b Clothes

```python
def tube(name, part, low=0.0, high=1.0, gap=0.03, hem=0.03, flare=0.0, cuff=0.08, top_hem=0.0, roof=False, floor=False, segs=12, parts=PARTS):
    (x, y, z), (w, d, h) = parts[part]
    z0, z1, a, b = z - h / 2 + low * h, z - h / 2 + high * h, w / 2, d / 2
    def at(t, grow):
        g = gap + flare * max(0.0, 1 - (t - z0) / max(z1 - z0, 1e-6)) + grow
        return (t, a + g, b + g, 0.07 + g * 0.4)
    sk = (z0 - 0.02 if floor else z0 + 0.03, a - 0.02, b - 0.02, 0.06)
    rows = [sk, at(z0, hem * 0.3), at(z0 + cuff * 0.25, hem), at(z0 + cuff * 0.8, hem), at(z0 + cuff, 0)]
    rows += [at(z1 - cuff, 0), at(z1 - cuff * 0.8, top_hem), at(z1 - cuff * 0.2, top_hem)] if top_hem else [at(z1 - 0.02, 0)]
    rows += [at(z1 + gap * 0.6, -gap * 0.4), (z1 + gap, a - 0.02, b - 0.02, 0.06)] if roof else [(z1, a - 0.02, b - 0.02, 0.06)]
    rings = [[(x + px, y + py, cz) for px, py in _rrect(ra, rb, cr)] for cz, ra, rb, cr in rows]
    obj = _loft(name, rings, top=roof, bot=floor, ang=40)
    obj["part"] = part
    return obj

def panel(name, part, outline, thickness=0.05, follow=None, gap=0.03, power=5.5, across=7, parts=PARTS):
    (x, y, _), (w, d, _) = parts[part]
    verts, faces, n = [], [], across
    for z, az0, az1, out in outline:
        for az in np.linspace(az0, az1, n):
            t = math.radians(az)
            c, s = math.sin(t), -math.cos(t)
            r = 1 / ((abs(c) / (w / 2 + gap + out)) ** power + (abs(s) / (d / 2 + gap + out)) ** power) ** (1 / power)
            inner = np.array([x + c * r, y + s * r, z])
            push = np.array([abs(c) ** (power - 1) * math.copysign(1, c), abs(s) ** (power - 1) * math.copysign(1, s), 0.0])
            verts += [inner, inner + push / max(np.linalg.norm(push), 1e-6) * thickness]
    at = lambda i, k, side: 2 * (i * n + k) + side
    m = len(outline)
    for i in range(m - 1):
        for k in range(n - 1):
            faces.append((at(i, k, 0), at(i, k + 1, 0), at(i + 1, k + 1, 0), at(i + 1, k, 0)))
            faces.append((at(i, k, 1), at(i + 1, k, 1), at(i + 1, k + 1, 1), at(i, k + 1, 1)))
        faces += [(at(i, 0, 0), at(i + 1, 0, 0), at(i + 1, 0, 1), at(i, 0, 1)), (at(i, n - 1, 0), at(i, n - 1, 1), at(i + 1, n - 1, 1), at(i + 1, n - 1, 0))]
    for k in range(n - 1):
        faces += [(at(0, k, 0), at(0, k, 1), at(0, k + 1, 1), at(0, k + 1, 0)), (at(m - 1, k, 0), at(m - 1, k + 1, 0), at(m - 1, k + 1, 1), at(m - 1, k, 1))]
    obj = finish(emit(name, verts, faces), angle=40)
    obj["part"] = follow or part
    return obj

ENDS = {"UpperTorso": 1, "LeftUpperArm": 1, "RightUpperArm": 1, "LeftFoot": -1, "RightFoot": -1}

def wear_check(clothes, skin, covered, ends=ENDS, parts=PARTS):
    worn = [tree(o) for o in clothes]
    bare = {}
    for part, (low, high) in covered.items():
        (x, y, z), (w, d, h) = parts[part]
        own = tree(skin[part])
        rays = [((round(float(t), 2), az), (x, y, z - h / 2 + t * h), (math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
                for t in np.linspace(low + 0.04, high - 0.04, 9) for az in range(0, 360, 12)]
        if part in ends:
            rays += [(("end", round(i, 1), round(j, 1)), (x + i * w, y + j * d, z), (0, 0, ends[part])) for i in np.linspace(-0.46, 0.46, 9) for j in np.linspace(-0.46, 0.46, 9)]
        for label, middle, out in rays:
            out = Vector(out)
            start = Vector(middle) + out * 3
            skin_at = own.ray_cast(start, -out)[3]
            cloth_at = min((q for w_ in worn if (q := w_.ray_cast(start, -out)[3]) is not None), default=None)
            if skin_at is not None and (cloth_at is None or cloth_at > skin_at):
                bare.setdefault(part, []).append(label)
    tris = {}
    for o in clothes:
        tris[o["part"]] = tris.get(o["part"], 0) + report(o)["tris"]
    return {"skin_showing": {k: v[:6] for k, v in bare.items()}, "tris": sum(tris.values()), "tris_per_part": tris}
```

## Toolkit Part 3c Joint Garments

```python
NARROWER = 0.004

def _part_box(part, parts=PARTS):
    if not isinstance(part, str):
        return tuple(part)
    (x, y, _), (w, d, _) = parts[part]
    return (x, y, w / 2, d / 2)

def _four(row):
    return (row[0], row[1], row[1], row[1]) if len(row) == 2 else tuple(row)

def joint_tube(part, rows, wall=0.035, top="open", bottom="open", inside=0.2, corner=0.075, step=None, soft=True, round=2, side=1, start=None, end=None, parts=PARTS):
    x, y, a, b = _part_box(part, parts)
    q = _A([_four(r) for r in sorted(rows)], float)
    zs = np.unique(np.concatenate([np.linspace(u, v, max(int(np.round((v - u) / (step or 0.02))), 1) + 1) for u, v in zip(q[:-1, 0], q[1:, 0])]))
    off = lambda z: np.stack([curve(q[:, 0], q[:, i], z, soft) for i in (1, 2, 3)], -1)
    zs = zs if step else zs[few(zs, off(zs))]
    seam = (-np.sign(x), 0) if abs(x) > 0.05 else (0, 1)
    def ring(z, d=0.0, lift=0.0, slim=0.0, flat=1.0):
        s, f, k = off(z)
        w, h, m = a + s + d - slim, (b + (f + k) / 2 + d) * flat, (k - f) / 2
        p = section(max(w, 0.01), max(h, 0.004), max(corner + (s + f) / 2 + d, 0.02), seam, round, side)
        return np.c_[p + [x, y + m], np.full(len(p), z + lift)]
    if start is not None:
        return _part_of_tube(ring, zs, wall, start, end)
    body_, extra = [ring(z) for z in zs], []
    for up, how in ((-1, bottom), (1, top)):
        z = zs[-1] if up > 0 else zs[0]
        if how == "open":
            edge = [ring(z, -wall / 2, up * wall / 2), ring(z, -wall)]
            deep = z - up * np.linspace(0, min(inside, np.ptp(zs) * 0.9), 9)
            deep = [ring(u, -wall) for u in deep[few(deep, off(deep), wall * 0.4)][1:]]
            body_ = body_ + edge if up > 0 else edge[::-1] + body_
            extra += [strip(np.stack(edge[-1:] + deep if up > 0 else deep[::-1] + edge[-1:]), True, "inside"), cap(deep[-1], up, "lid")]
        elif how == "closed":
            extra.append(cap(body_[-1] if up > 0 else body_[0], up, "top" if up > 0 else "under"))
        elif how == "joint" and up > 0:
            R = b + off(z)[1:].mean() - 0.006
            head = [ring(z)] + [ring(z, 0, R * np.sin(v), 0.026 * np.sin(v), np.cos(v)) for v in np.radians([34, 72])]
            extra += [strip(np.stack(head), True, "joint"), cap(head[-1], 1, "end")]
    return tidy(sum(extra, strip(np.stack(body_), True)))

def halves(rows, joint, above=None, gap=NARROWER):
    r = sorted(_four(x) for x in rows)
    here = tuple(float(np.interp(joint, [x[0] for x in r], [x[i] for x in r])) for i in (1, 2, 3))
    up = sorted(_four(x) for x in above) if above else [(joint, *here)] + [x for x in r if x[0] > joint + 0.02]
    low, side = [x for x in r if x[0] < joint - 0.02] + [(joint, *here)], up[0][1]
    def level(part, to):
        out, same = [], True
        for z, s, f, k in part:
            same = same and abs(s - side) < 0.016
            out.append((z, to if same else s, f, k))
        return out
    return level(up, side), level(low[::-1], side - gap)[::-1]

def hip_split(rows, wall=0.035, front=100, lap=14, limb="LowerTorso", opening=0, parts=PARTS):
    under = [(r[0], *(v - 0.014 for v in r[1:])) for r in rows]
    left = joint_tube(limb, under, wall, start=opening / 2, end=front + lap / 2, parts=parts)
    return {"LowerTorso": joint_tube(limb, rows, wall, start=front - lap / 2, end=360 - front + lap / 2, parts=parts), "LeftUpperLeg": left, "RightUpperLeg": left.mirrored()}

def scarf(z=4.0, high=0.46, fat=0.21, lean=0.06, hang=0.0, front=True, neck=(0, 0.02, 0.47, 0.47)):
    x0, y0, a, b = neck
    out = 0
    for i, (at_, tall, near, far, dip, n) in enumerate(((0.26, 0.43, 0.0, 1.0, 0.06, 12), (0.57, 0.40, 0.05, 0.94, 0.0, 12), (0.86, 0.28, 0.07, 0.86, -0.02, 8))[:3 if front else 2]):
        g = np.radians(np.arange(n) * 30 + 195) if n == 12 else np.radians(np.linspace(-118, 118, n))
        s, c, end = np.sin(g), np.cos(g), np.ones(n) if n == 12 else np.sin(np.linspace(0, np.pi, n)) ** 0.9
        back = np.clip(-c, 0, 1) ** 1.2 * hang * (i == 0)
        w = high * tall * (1 + 0.12 * np.sin(2 * g + 2 * i)) * (0.2 + 0.8 * end) + back * 0.5
        h = z + high * at_ + lean * (-1) ** i * s - dip * c - back * 0.5 - (1 - end) * high * 0.32
        thick = near + (fat * far * (1 + 0.10 * c + 0.08 * np.sin(3 * g + 2 * i)) - near) * end + back * 0.3
        near, thick = near + 0.05 * (1 - end), thick + 0.05 * (1 - end)
        X, Y = np.sign(s) * np.abs(s) ** 0.8, -np.sign(c) * np.abs(c) ** 0.8
        place = lambda d, up: np.stack([x0 + (a + d) * X, y0 + (b + d) * Y, h + w * up], 1)
        roll = strip(np.stack([place(near - 0.03 * end, -1), place(near + (thick - near) * 0.95, -0.56), place(thick, 0.42), place(near - 0.13 * end, 1)]), n == 12, "roll")
        roll.N = shade(roll, 110)
        out = out + roll
    return out

def garment_obj(name, part, shape, sharp=50):
    obj = _shape_obj(name, shape, sharp=sharp)
    obj["part"] = part
    return obj
```

## Toolkit Part 3d Cloth Folds

```python
def _nearest(q, V, F, N):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    ab, ac, p = b - a, c - a, q[:, None] - a
    aa, bb, cc = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    d1, d2 = (p * ab).sum(2), (p * ac).sum(2)
    det = np.maximum(aa * cc - bb * bb, 1e-14)
    u, v = (d1 * cc - d2 * bb) / det, (d2 * aa - d1 * bb) / det
    tries = [np.stack([u, v], 2), np.stack([(d1 / np.maximum(aa, 1e-14)).clip(0, 1), 0 * u], 2), np.stack([0 * u, (d2 / np.maximum(cc, 1e-14)).clip(0, 1)], 2)]
    t = ((d2 - d1 + aa - bb) / np.maximum(aa + cc - 2 * bb, 1e-14)).clip(0, 1)
    tries.append(np.stack([1 - t, t], 2))
    far = np.stack([np.linalg.norm(p - ab * w[..., :1] - ac * w[..., 1:], axis=2) for w in tries], 2)
    far[(u < 0) | (v < 0) | (u + v > 1), 0] = np.inf
    i, j = np.unravel_index(far.reshape(len(q), -1).argmin(1), far.shape[1:])
    w = np.stack(tries, 2)[np.arange(len(q)), i, j]
    w = np.c_[1 - w.sum(1), w]
    return (V[F[i]] * w[..., None]).sum(1), unit((N[i] * w[..., None]).sum(1))

def folds(shape, lines):
    n, F = shade(shape), shape.F
    T, N = np.vstack([F[:, :3], F[F[:, 3] >= 0][:, [0, 2, 3]]]), np.vstack([n[:, :3], n[F[:, 3] >= 0][:, [0, 2, 3]]])
    P = shape.V[T]
    outer = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * (P.mean(1) - (shape.V.min(0) + shape.V.max(0)) / 2) * [1, 1, 0]).sum(1) > 1e-9
    on = lambda q: _nearest(q, shape.V, T[outer], N[outer])
    s = np.linspace(0, 1, 33)
    grow, fall = np.sin(np.pi / 2 * (s / 0.22).clip(0, 1)), 1 - ((s - 0.22) / 0.78).clip(0, 1) ** 1.6
    for pts, high, wide in lines:
        p, o = on(smooth(pts, 33))
        soft = lambda v: np.stack([np.convolve(np.pad(v[:, i], 4, "edge"), np.ones(9) / 9, "valid") for i in range(3)], 1)
        o, ridge = unit(soft(o)), np.r_[p[:1], soft(p)[1:-1], p[-1:]]
        w, h = wide / 2 * np.where(s < 0.22, 0.45 + 0.55 * grow, fall), high * np.where(s < 0.22, grow, fall) - 0.004
        C = np.cross(_along(p, False), o) * w[:, None]
        (l, nl), (r, nr) = on(p - C), on(p + C)
        ridge = ridge + o * h[:, None]
        c, out = on(ridge)
        ridge = ridge + out * (0.8 * h - ((ridge - c) * out).sum(1)).clip(0)[:, None]
        Y = np.c_[l - nl * 0.004, ridge, r - nr * 0.004]
        for rows in range(4, 11):
            k = best(s, Y, rows)
            if np.abs(np.stack([np.interp(s, s[k], q) for q in Y[k].T], 1) - Y).max() < max(0.15 * high, 0.006):
                break
        shape = shape + _spindle(Y[k, :3], Y[k, 3:6], Y[k, 6:], 0.5, "fold")
    return shape
```

## Toolkit Part 4 Face

```python
LOOK = dict(eye_x=0.24, eye_y=0.46, eye_w=0.135, eye_h=0.105, slant=10, iris=(0.18, 0.42, 0.85), iris_w=0.58, lid=0.030, brow_y=0.115, brow_tilt=-15, brow=(0.12, 0.1, 0.16), mouth_y=0.19, mouth_w=0.085, smile=0.010)

def face_picture(path, opened=1.0, size=512, soft=1.5, **look):
    f = {**LOOK, **look}
    y, x = np.mgrid[0:size, 0:size]
    x, y, px = (x + 0.5) / size, (y + 0.5) / size, soft / size
    rgb, alpha = np.zeros((size, size, 3)), np.zeros((size, size))
    def paint(dist, color, strength=1.0):
        a = np.clip(0.5 - dist / px, 0, 1) * strength
        rgb[:] = rgb * (1 - a[..., None]) + np.array(color) * a[..., None]
        alpha[:] = alpha + a * (1 - alpha)
    def stroke(u, v, half, curve, thick, color, taper=1.0):
        t = np.clip(u / half, -1, 1)
        paint(np.maximum(np.abs(v - curve(t)) - thick * (1 - taper * t ** 2), np.abs(u) - half), color)
    for s in (-1, 1):
        turn = math.radians(f["slant"]) * s
        dx, dy = x - 0.5 - s * f["eye_x"], y - f["eye_y"]
        u, v = dx * math.cos(turn) + dy * math.sin(turn), -dx * math.sin(turn) + dy * math.cos(turn)
        w, h = f["eye_w"], f["eye_h"] * opened
        t = np.clip(u / w, -1, 1)
        top, low = h * (1 - np.abs(t) ** 2.6), -0.62 * h * (1 - np.abs(t) ** 3)
        shape = np.maximum(np.maximum(v - top, low - v), np.abs(u) - w)
        if opened > 0.15:
            paint(shape, (0.97, 0.98, 1.0))
            paint(np.maximum(shape, (top - 0.32 * (top - low)) - v), (0.80, 0.83, 0.90), 0.72)
            ring = np.hypot(u / f["iris_w"], (v - 0.06 * f["eye_h"]) / 1.05) - w * 0.92
            paint(np.maximum(ring, shape), np.array(f["iris"]) * 0.30)
            paint(np.maximum(ring + 0.018, shape), f["iris"])
            paint(np.maximum(np.maximum(ring + 0.018, v - 0.04 * f["eye_h"]), shape), np.minimum(np.array(f["iris"]) * 1.48 + 0.12, 1), 0.85)
            paint(np.maximum(ring + 0.058, shape), (0.03, 0.03, 0.07))
            paint(np.maximum(np.hypot(u + 0.028 * s, v - 0.42 * f["eye_h"]) - 0.022, shape), (1, 1, 1))
            paint(np.maximum(np.hypot(u - 0.024 * s, v + 0.22 * f["eye_h"]) - 0.010, shape), (1, 1, 1), 0.9)
            paint(np.maximum(np.abs(v - low) - 0.0045, np.abs(u) - w * 0.65), f["brow"], 0.85)
        line = (lambda t: h * (1 - np.abs(t) ** 2.6)) if opened > 0.15 else (lambda t: -0.025 * (1 - t ** 2))
        stroke(u, v, w * 1.15, line, f["lid"] if opened > 0.15 else f["lid"] * 0.72, f["brow"], 0.50)
        if opened > 0.15:
            stroke(u, v - h - 0.032, w * 0.72, lambda t: 0.010 * (1 - t ** 2), 0.0045, f["brow"], 0.85)
        lean = math.radians(f["brow_tilt"]) * -s
        by = y - f["eye_y"] - f["brow_y"] - 0.05
        bu, bv = dx * math.cos(lean) + by * math.sin(lean), -dx * math.sin(lean) + by * math.cos(lean)
        stroke(bu, bv, w * 1.08, lambda t: 0.012 * (1 - t ** 2), 0.018, f["brow"], 0.78)
    stroke(x - 0.5, y - f["mouth_y"], f["mouth_w"], lambda t: f["smile"] * (t ** 2 - 1), 0.007, f["brow"], 0.75)
    stroke(x - 0.5, y - f["mouth_y"] + 0.022, f["mouth_w"] * 0.36, lambda t: 0.002 * (1 - t ** 2), 0.004, (0.72, 0.52, 0.45), 0.9)
    stroke(x - 0.504, y - 0.30, 0.016, lambda t: 0.012 * t, 0.0055, (0.48, 0.28, 0.23), 0.9)
    out = np.dstack([np.where(alpha[..., None] > 0, rgb / np.maximum(alpha[..., None], 1e-6), f["brow"]), alpha]).astype(np.float32)
    old = bpy.data.images.get("Face")
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new("Face", size, size, alpha=True)
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(np.clip(out, 0, 1).ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    return path
```

## Toolkit Part 4b Projection and Turnaround

```python
def face_card(path, head, gap=0.006, skin=(0.94, 0.77, 0.65)):
    M = head.matrix_world
    pts = np.array([M @ v.co for v in head.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    if skin is not None:
        src = bpy.data.images.load(path, check_existing=True)
        w, h = src.size
        a = np.empty(w * h * 4, np.float32)
        src.pixels.foreach_get(a)
        a = a.reshape(h, w, 4)
        if src.users == 0:
            bpy.data.images.remove(src)
        al = a[..., 3:4]
        bg = np.array(skin[:3], np.float32)
        if float(al.min()) > 0.98:
            bd = np.vstack([a[0], a[-1], a[:, 0], a[:, -1]])[..., :3]
            bg_src = np.median(bd, axis=0)
            matched = np.clip(a[..., :3] * (bg / np.maximum(bg_src, 1e-4)), 0.0, 1.0)
            yy, xx = np.mgrid[0:h, 0:w]
            edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / max(1.0, 0.07 * min(h, w))
            m = np.clip(edge, 0.0, 1.0)[..., None]
            m = m * m * (3.0 - 2.0 * m)
            rgb = matched * m + bg * (1.0 - m)
        else:
            rgb = a[..., :3] * al + bg * (1.0 - al)
        old = bpy.data.images.get("FaceBaked")
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.new("FaceBaked", w, h, alpha=False)
        im.pixels.foreach_set(np.dstack([rgb, np.ones((h, w), np.float32)]).clip(0, 1).astype(np.float32).ravel())
        im.pack()
        lay = head.data.uv_layers.get("UVMap") or head.data.uv_layers.new(name="UVMap")
        R = M.to_3x3().inverted().transposed()
        face_lo_z, face_hi_z = lo[2] + 0.11, hi[2] - 0.06
        mid_x, mid_z = 0.5 * (lo[0] + hi[0]), 0.5 * (face_lo_z + face_hi_z)
        side = max(hi[0] - lo[0], face_hi_z - face_lo_z)
        for p in head.data.polygons:
            fn = (R @ p.normal).normalized()
            front = fn.y < -0.5 and fn.z < 0.75 and (M @ p.center).z > face_lo_z
            for li in p.loop_indices:
                c = M @ head.data.vertices[head.data.loops[li].vertex_index].co
                lay.data[li].uv = (0.04 + 0.92 * ((c.x - mid_x) / side + 0.5), 0.04 + 0.92 * ((c.z - mid_z) / side + 0.5)) if front else (0.01, 0.01)
        head.data.uv_layers.active = lay
        mat = bpy.data.materials.new("FaceHead")
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True
        nt = mat.node_tree
        sh = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        sh.inputs["Roughness"].default_value = 0.82
        if "Specular IOR Level" in sh.inputs:
            sh.inputs["Specular IOR Level"].default_value = 0.1
        nd = nt.nodes.new("ShaderNodeTexImage")
        nd.image = im
        nt.links.new(nd.outputs["Color"], sh.inputs["Base Color"])
        nt.nodes.active = nd
        head.data.materials.clear()
        head.data.materials.append(mat)
        return head
    y = lo[1] - gap
    obj = emit("FacePreview", [(lo[0], y, lo[2]), (hi[0], y, lo[2]), (hi[0], y, hi[2]), (lo[0], y, hi[2])], [(0, 1, 2, 3)])
    layer = obj.data.uv_layers.new(name="UVMap")
    for loop in obj.data.loops:
        layer.data[loop.index].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][loop.vertex_index]
    mat = bpy.data.materials.new("FacePreview")
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(path, check_existing=True)
    node.image.pack()
    mat.node_tree.nodes.active = node
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    mat.node_tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    obj.data.materials.append(mat)
    return obj

def turnaround(objs, path, size=512, light="STUDIO", engine="BLENDER_WORKBENCH"):
    tri = triangles(objs).reshape(-1, 3)
    mid, span = (tri.min(0) + tri.max(0)) / 2, float(np.ptp(tri, axis=0).max()) * 1.14
    for o in objs:
        if not o.data.materials:
            mat = bpy.data.materials.new(o.name)
            mat.diffuse_color = o.color
            o.data.materials.append(mat)
    tiles = []
    for yaw in (0, 90, 180, 270):
        shoot(path, mid, 4 * span, yaw, 0, span, size, engine=engine, color_type="TEXTURE")
        if engine != "CYCLES":
            shade = bpy.context.scene.display.shading
            shade.light, shade.color_type = light, "TEXTURE"
            bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = size
            bpy.context.scene.view_settings.view_transform = "Standard"
            bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        data = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(data)
        tiles.append(data.reshape(size, size, 4))
        bpy.data.images.remove(img)
    strip = np.hstack(tiles)
    out = bpy.data.images.new("Turnaround", strip.shape[1], strip.shape[0])
    out.pixels.foreach_set(strip.ravel())
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()
    bpy.data.images.remove(out)
    return path
```

## Worked Example Crimson Duelist

An original official-R15 anime duelist (`~5.2` studs tall) using the sculpted head and rounded limbs, direct-projected crimson-eye face, 3-zone shonen `hairdo("spiky")` customized with twin silver cheek locks, crimson collar, gold obi, pleated mantle, bracers, and greaves.

```python
def dress_part(objs, col, rough=0.65, metal=0.0):
    for o in objs:
        finalize(o, col, rough, metal)
    return objs

SKIN = (0.94, 0.77, 0.65)
DARK, CRIMSON, GOLD, SLATE, BOOT = (0.12, 0.13, 0.18), (0.64, 0.10, 0.15), (0.86, 0.66, 0.24), (0.20, 0.21, 0.27), (0.10, 0.09, 0.12)
skin = body()
dress_part(skin.values(), SKIN, 0.76, 0.0)
torso, waist = "UpperTorso", "LowerTorso"
clothes = dress_part([tube("tunic", torso, -0.17, 1.0, gap=0.022, hem=0, roof=True)], DARK, 0.80)
clothes += dress_part([tube("obi", waist, 0.22, 0.96, gap=0.068, hem=0.02, cuff=0.05, top_hem=0.02)], GOLD, 0.32, 0.65)
clothes += dress_part([tube("hips", waist, -0.10, 0.58, gap=0.03, hem=0)], SLATE, 0.78)
clothes += dress_part([panel("collar", "Head", [(3.96, 58, 302, -0.01), (4.08, 54, 306, 0.015), (4.20, 50, 310, 0.04)], 0.055, follow=torso, across=17)], CRIMSON, 0.76)
clothes += dress_part([panel("mantle_back", waist, [(2.24, 108, 252, 0.055), (1.72, 104, 256, 0.11), (1.02, 100, 260, 0.22)], 0.058, across=13)], CRIMSON, 0.76)
clothes += dress_part([panel("mantle_trim", waist, [(1.09, 99, 261, 0.205), (1.00, 98, 262, 0.225)], 0.082, across=13)], GOLD, 0.30, 0.70)
for s in ("Left", "Right"):
    clothes += dress_part([tube(f"{s}Sleeve", f"{s}UpperArm", 0.0, 1.0, gap=0.036, hem=0, roof=True), tube(f"{s}Forearm", f"{s}LowerArm", 0.0, 1.0, gap=0.026, flare=0.03, hem=0)], DARK, 0.80)
    clothes += dress_part([tube(f"{s}Bracer", f"{s}LowerArm", 0.0, 0.38, gap=0.068, cuff=0.04, top_hem=0.02)], CRIMSON, 0.45, 0.30)
    clothes += dress_part([tube(f"{s}Thigh", f"{s}UpperLeg", 0.0, 1.0, gap=0.036, hem=0), tube(f"{s}Shin", f"{s}LowerLeg", 0.0, 1.0, gap=0.026, hem=0)], SLATE, 0.78)
    clothes += dress_part([tube(f"{s}Greave", f"{s}LowerLeg", 0.0, 0.56, gap=0.056, cuff=0.055, hem=0.0, top_hem=0.03), tube(f"{s}Shoe", f"{s}Foot", 0.0, 1.0, gap=0.056, cuff=0.075, hem=0.03, floor=True)], BOOT, 0.45, 0.25)

skull = Skull(skin["Head"], [skin["UpperTorso"], *clothes[:1]])
rows = hair_rows("spiky", seed=7, height=0.95)
rows += [
    lay_lock("temple_l", 64, 5.02, 4.18, 0.02, 0.08, 0.22, sway=-4, swell=0.045),
    lay_lock("temple_r", 296, 5.02, 4.18, 0.02, 0.08, 0.22, sway=4, swell=0.045),
]
hair = build_hair(rows)
dress_part(hair[:2], (0.05, 0.06, 0.14), 0.65, 0.0)
dress_part(hair[2:], (0.11, 0.13, 0.25), 0.48, 0.04)

covered = {"UpperTorso": (0, 1), "LowerTorso": (0, 1)} | {f"{s}{p}": (0, 1) for s in ("Left", "Right") for p in ("UpperArm", "LowerArm", "UpperLeg", "LowerLeg", "Foot")}
print("hair:", hair_check(hair, skull))
print("wear:", wear_check(clothes, skin, covered))
```

Finish: write the three face frames with `face_picture(..., iris=(0.82, 0.14, 0.20), slant=10)`, project directly onto the sculpted head with `face_card(open_png, skin["Head"], skin=SKIN)`, and call `turnaround([*skin.values(), *clothes, *hair], path, engine="CYCLES")`.


## Full Companion Toolkit Muscular R6 Multi-Pose QA and Sheet Pipeline

Full companion scripts live in `$ZENITH_MOON_ROBLOX_DEV/scripts/anime/` (plus `$ZENITH_MOON_ROBLOX_DEV/assets/muscular_r15.npz` — `body.py` resolves it automatically):

- **Bodies & 4-view layout (`body.py`):** supports `blocky("R15")`, `blocky("R6")`, `muscular("R15"|"R6")`, `hips()`, and `layout_for()` generating `body.blend`, `layout.png`, and `layout.json`.
- **High-level garment primitives (`kit.py`):** `sleeves()`, `trousers()`, `shoe()` (with ankle joint head), `tight()`, `shirt()`, `loop()` + `reach()` (surface-hugging belts/bracers over muscles/clothes), `band()`, `sweep()` (braided cords), and `plate()` (`delaunay_2d_cdt` beveled/domed armor and buckles).
- **Headless CPU multi-pose QA (`views.py` + `common.py`):** pure-NumPy CPU rasterizer rendering `clay`, `wire`, `flat`, `painted`, `lit`, and `ids` without GPU Workbench issues, plus 4 automated checks (`--holes`): `holes()` (exposed backfaces/slits across 6 named poses), `bends()` (BVH coplanar z-fighting + bare skin strips emerging during bends), `hair_gaps()` (72-angle enclosed gap flood-fill), and `through()` (inward skin poke-through raycast).
- **4-view silhouette matcher (`match.py`):** compares `concept.png` vs `clay_sheet.png` + `ids_sheet.png`, reporting per-view IoU, global head/body thickness bias, and ranked stud discrepancies per piece.
- **UV sheet & blink pipelines (`sheet.py`, `face.py`):** `sheet.py` handles `lay` (with L/R `twins()` UV mirroring), `rough` (4-view concept projection), `take` (`strangers()` hallucinated-detail scrubber, tone lock, gutter `bleed()`, and `strong_red`/`calm_red` moderation guard). `face.py` builds 2048px hard-edge vector guides and `shut()` automatic blink-over-calm masks.
- **Likeness-% design brief:** define target likeness upfront (`15–30%` loose vibe, `40–55%` silhouette + palette + key motifs, `65–70%+` close costume/hair adaptation) and keep concept art on a neutral 4-view sheet before modeling.
