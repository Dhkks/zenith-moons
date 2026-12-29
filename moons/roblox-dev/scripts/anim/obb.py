"""Body pieces against obstacles as boxes: the separating-axis test (Dec 1).

Every piece of these blocky R15 and R6 bodies is a box at rest, lined up with the world, and in a pose it turns
with its bone. Testing only whether a piece's corners are inside an obstacle missed the ledge's lip cutting
through the chest, where no corner of the chest is inside the ledge (Gemini's timing check, Dec 1). Two boxes
overlap unless one of 15 axes separates them; the axis they overlap least on is the shortest way out.
"""
import bpy
from mathutils import Vector

WORLD = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
# A blocky shin's lowest 0.2 studs sits over the foot, and a forearm's lowest 0.15 over the hand: they are left out of
# the boxes, as part of the foot or hand below them. In a squat the shin's corner dips 0.05-0.17 studs beside the
# planted foot (R15's blocks do this); pushing the body up can't clear it while the foot stays planted, and it only
# lifted the feet off the floor (Dec 1).
TRIM = {"LowerLeg": 0.2, "LowerArm": 0.15}


def piece_boxes(rig, objs, shift=Vector()):
    """(piece name, centre, three unit axes, three half sizes) for each body piece, as posed now. shift: how far
    this rig stands off R15's place (R6 is shown beside R15)."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for o in objs:
        bone = o.vertex_groups[0].name
        turn = (rig.matrix_world.to_3x3() @ rig.pose.bones[bone].matrix.to_3x3()
                @ rig.data.bones[bone].matrix_local.to_3x3().inverted())
        axes = [turn.col[i].normalized() for i in range(3)]
        e = o.evaluated_get(dg)
        mesh = e.to_mesh()
        ws = [e.matrix_world @ v.co - shift for v in mesh.vertices]
        e.to_mesh_clear()
        lo = [min(w.dot(a) for w in ws) for a in axes]
        hi = [max(w.dot(a) for w in ws) for a in axes]
        centre = sum((a * ((lo[i] + hi[i]) / 2) for i, a in enumerate(axes)), Vector((0, 0, 0)))
        half = [(hi[i] - lo[i]) / 2 for i in range(3)]
        name = o.name.split("_", 1)[1]
        trim = TRIM.get(name[-8:], 0.0)
        if trim:      # the end over the foot or the hand counts as the foot or the hand (rest Z runs up the limb)
            half[2] -= trim / 2
            centre = centre + axes[2] * (trim / 2)
        out.append((name, centre, axes, half))
    return out


def prop_box(p):
    return Vector(p.location), WORLD, [s / 2 for s in p.scale]


def sat(a, b, tol=0.02):
    """How deep box a is in box b, and the way to move a out: (depth, unit direction), or None when they overlap
    by no more than tol (touching). Boxes are (centre, three unit axes, three half sizes)."""
    ca, A, ea = a
    cb, B, eb = b
    d = cb - ca
    best = None
    for L in A + B + [x.cross(y) for x in A for y in B]:
        if L.length < 1e-6:
            continue
        L = L.normalized()
        over = (sum(ea[i] * abs(A[i].dot(L)) for i in range(3)) + sum(eb[i] * abs(B[i].dot(L)) for i in range(3))
                - abs(d.dot(L)))
        if over <= tol:
            return None
        if best is None or over < best[0]:
            best = (over, -L if d.dot(L) > 0 else L)
    return best


def way_name(v):
    """Blender's axes on these rigs: +X the body's left, -Y forward, +Z up."""
    i = max(range(3), key=lambda k: abs(v[k]))
    return (("left", "right"), ("back", "forward"), ("up", "down"))[i][v[i] < 0]
