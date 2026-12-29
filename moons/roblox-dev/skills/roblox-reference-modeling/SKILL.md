---
name: roblox-reference-modeling
description: Model any detailed or unusual object for Roblox from reference images or a description, with a tested Blender toolkit that measures the result. Covers firearms, gadgets, machines, relics, furniture, vehicles, creatures, dragons, armor, and whole scenes matched to a picture. Use when an object has no dedicated generator, has many parts or an irregular shape, must match a reference, or when a model came out boxy, flat, generic, or with floating parts.
---

# Roblox Reference Modeling

Build an object nobody wrote a generator for, and prove that it matches: brief, part sheet, one construction per part, numeric checks, then a look at the sheet.

## When to use

- The user sends one or more pictures, or names an object with irregular or mechanical detail (fantasy/anime swords, greatswords, rapiers, pistols, crossbows, cameras, thrones, engines, mechs, dragons, relics).
- A model came out as stacked boxes, a flat cut-out, a generic version, or with parts that hover.
- A scene, room, or building must match a picture.
- Not for traditional Japanese katanas: use the katana generator in `roblox-procedural-blender-assets`.

## Rules

- **No geometry before the brief and the six-face part sheet.** List every must-part, what holds it, and how deep it sits. Search for an exploded view when you cannot name the parts.
- **Choose the construction by cross-section.** Round is `lathe`, changing bar is `sweep`, flat is `plate`, hand-shaped is `molded`, grown is `blob`. An outline extruded to a constant thickness is a failed part.
- **Use the toolkit code from the notes as written.** Copy Toolkit Parts 1, 1b, 2, 3, 3b, 4, 5, and 6 into `refkit.py`; do not write new versions of these functions.
- **Keep one script and re-run it whole.** Numbers are measured from the reference or marked inferred.
- **Numbers and eyes are both required.** Pass `compare` (outer + interior cutouts), `form_flags`, `contacts`, `report`, and `compare_look`, then inspect `overlay_sheet` (`Ref | Mesh | Overlay`) and the review sheet; name gaps as region, direction, amount.
- **Measure contours, do not guess them.** Isolate multi-view sheets with `crop=(x0, y0, x1, y1)`, build masks with `world_mask` (never aspect-stretching), and extract outer + hole loops via `trace_contour`.
- **Bake modifiers and assign real materials.** Run `finalize(obj, color, roughness, metallic)` so exports have zero n-gons and real `Principled BSDF` values (viewport `obj.color` turns white on glTF/Studio import).
- **Sink parts into each other.** Touching is not attached. `contacts` must be empty or the gap explained.
- **Paint what is smaller than the grid.** Checkering, scales, and engraving under 0.03 studs belong in the texture.
- **Be honest about likeness.** Without a reference picture, the checks prove the plan, not the resemblance. Tell the user what was inferred.

## Workflow

1. **Collect.** Save the references, record which axis each one shows, and set the stud size from a known object.
2. **Write the brief and the part sheet** in the project notes.
3. **Load the toolkit** and build the main mass first. Check sizes and silhouette before adding parts.
4. **Add must-parts, then form breaks, then story detail**, one tier over the whole object at a time.
5. **Measure, look, fix the largest gap, repeat.** Two to four passes are normal. Change the construction of a part that fails three times.
6. **Finish for Roblox.** Call `finalize` on every part, join by material, keep each mesh under 20,000 triangles, keep moving parts separate with the origin on the hinge, then follow the UV, texture, and import skills.
7. **Check in Studio** beside an R15 avatar at gameplay distance, and show the user the sheet with the list of inferred parts.

## References

- The loop, stop condition, and the two ways this fails: notes title="Roblox Reference Modeling reference" section="Method Loop and Failure Modes"
- Brief fields and the six-face part table: notes title="Roblox Reference Modeling reference" section="Object Brief and Anatomy Sheet"
- Which function builds which part, with starting numbers: notes title="Roblox Reference Modeling reference" section="Construction Choice Per Part"
- Detail order, seating, bevels, thickness, budgets: notes title="Roblox Reference Modeling reference" section="Detail Tiers and Finish"
- Gates, how to read each check, fresh look: notes title="Roblox Reference Modeling reference" section="Measure Compare and Critique"
- Cars, creatures, characters, furniture, buildings: notes title="Roblox Reference Modeling reference" section="Vehicles Creatures and Architecture"
- Rooms, streets, and kits matched to a picture: notes title="Roblox Reference Modeling reference" section="Scenes and Kits From a Reference"
- How to load and run the toolkit: notes title="Roblox Reference Modeling reference" section="Toolkit How to Load"
- Loft, lathe, coordinate lift: notes title="Roblox Reference Modeling reference" section="Toolkit Part 1 Forms"
- Hole-capable plate, radial copy, finish, and finalize: notes title="Roblox Reference Modeling reference" section="Toolkit Part 1b Plate and Finish"
- Hand-shaped solids with grooves: notes title="Roblox Reference Modeling reference" section="Toolkit Part 2 Molded Solids"
- World-aligned silhouette masks: notes title="Roblox Reference Modeling reference" section="Toolkit Part 3 Silhouette"
- Contour tracing and cutout-aware compare: notes title="Roblox Reference Modeling reference" section="Toolkit Part 3b Contour and Compare"
- Section, floating-part, and mesh checks: notes title="Roblox Reference Modeling reference" section="Toolkit Part 4 Sections and Contacts"
- Six views and close-ups in one PNG: notes title="Roblox Reference Modeling reference" section="Toolkit Part 5 Review Sheet"
- Creatures, roots, rocks, melted shapes: notes title="Roblox Reference Modeling reference" section="Toolkit Part 6 Organic Blend"
- Hard weapon with molded grip, pierced crossguard, and PBR materials: notes title="Roblox Reference Modeling reference" section="Worked Example Runic Broadsword"
- Stylized multi-tail spirit creature with blended body, sweeps, and crest: notes title="Roblox Reference Modeling reference" section="Worked Example Spirit Kitsune"

- Flat-cap SDF `round_mask`, `fix_selftouch`, `silhouette_symmetry`, `landmark_delta`, turnaround calibrator, `proportions_lib.py`, and object gotchas: notes title="Roblox Reference Modeling reference" section="Surgical Precision Helpers Turnaround Calibrator and Object Gotchas"
