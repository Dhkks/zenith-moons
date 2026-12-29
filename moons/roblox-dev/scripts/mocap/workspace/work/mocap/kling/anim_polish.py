"""Clean a baked take before it is saved and rendered (main session, Dec 2; owner: "make sure there's no twitching etc
or weird jumps in the frames, smooth and all").

polish(arm, smooth_bones=(), sigma=1.5, spike_deg=10.0, spike_loc=0.06)
  - one-frame twitches: a key whose rotation sits more than spike_deg away from the midpoint of its two neighbours, while
    those neighbours are closer to each other than to it, is set to that midpoint; the same for a location key more than
    spike_loc (in the armature's units) off. Two passes, so two-frame twitches go too.
  - smooth_bones: their rotation keys get a light Gaussian in time (sigma in frames), quaternion signs kept continuous:
    for keys written frame by frame by our own passes (a weapon hand turned to the video, a grip, a reaching arm).
  - jumps: the largest frame-to-frame move of the root, reported.
Returns a report dict. Blender 5.x: curves are read through the action's channel bag.
"""
import math
import numpy as np
from bpy_extras import anim_utils


def _curves(arm):
    ad = arm.animation_data
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    out = {}
    for fc in cb.fcurves:
        if not fc.data_path.startswith('pose.bones["'):
            continue
        bone = fc.data_path.split('"')[1]
        prop = fc.data_path.rsplit(".", 1)[1]
        out.setdefault((bone, prop), {})[fc.array_index] = fc
    return out


def _read(fcs, n):
    """Values of n channels on the keys they share (frame -> vector)."""
    frames = sorted(set.intersection(*[set(int(round(k.co.x)) for k in fcs[i].keyframe_points) for i in range(n)]))
    if not frames:
        return [], None
    idx = [{int(round(k.co.x)): k for k in fcs[i].keyframe_points} for i in range(n)]
    vals = np.array([[idx[i][f].co.y for i in range(n)] for f in frames])
    return frames, (vals, idx)


def _write(fcs, n, frames, idx, vals):
    for j, f in enumerate(frames):
        for i in range(n):
            k = idx[i][f]
            d = vals[j, i] - k.co.y
            k.co.y += d
            k.handle_left.y += d
            k.handle_right.y += d
    for i in range(n):
        fcs[i].update()


def _qangle(a, b):
    return 2 * math.degrees(math.acos(min(1.0, abs(float(np.dot(a, b))))))


def plant_feet(arm, legs, fps=60, height=0.12, speed=0.6, min_frames=8, blend=4):
    """keyframe-coach's FOOT SLIDE, fixed: where a foot is down (its sole within `height` of its lowest point over the
    take) and nearly still (under `speed` units a second across the floor) for at least min_frames, it is held to its
    median spot over that span, easing in and out over `blend` frames.
    legs: (kind, bones, mesh) with kind "two" (upper, lower, foot: a two-bone reach of the ankle, R15) or "block"
    (leg: the rigid block turns about its top so its bottom stays, R6). Keys every frame it moves. Returns frames held."""
    import bpy
    from mathutils import Vector
    s = bpy.context.scene
    vl = bpy.context.view_layer
    frames = list(range(s.frame_start, s.frame_end + 1))
    held = 0
    for kind, bones, mesh in legs:
        ob = bpy.data.objects[mesh]
        dg = bpy.context.evaluated_depsgraph_get
        sole, low = [], []
        for f in frames:
            s.frame_set(f)
            ev = ob.evaluated_get(dg())
            pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
            zmin = min(p.z for p in pts)
            base = [p for p in pts if p.z < zmin + 0.05]
            c = sum(base, Vector()) / len(base)
            sole.append((c.x, c.y, zmin))
        sole = np.array(sole)
        floor = sole[:, 2].min()
        v = np.r_[0, np.linalg.norm(np.diff(sole[:, :2], axis=0), axis=1) * fps]
        down = (sole[:, 2] < floor + height) & (v < speed)
        spans, cur = [], []
        for i, d in enumerate(down):
            if d:
                cur.append(i)
            elif cur:
                spans.append(cur); cur = []
        if cur:
            spans.append(cur)
        spans = [sp for sp in spans if len(sp) >= min_frames]
        w = np.zeros(len(frames))
        tgt = np.zeros((len(frames), 2))
        for sp in spans:
            a, b = sp[0], sp[-1]
            t = np.median(sole[a:b + 1, :2], axis=0)
            for i in range(max(0, a - blend), min(len(frames), b + blend + 1)):
                x = 1.0 if a <= i <= b else 1 - (a - i if i < a else i - b) / (blend + 1)
                x = x * x * (3 - 2 * x)
                if x > w[i]:
                    w[i], tgt[i] = x, t
        for i, f in enumerate(frames):
            if w[i] <= 0:
                continue
            s.frame_set(f)
            dx, dy = (tgt[i] - sole[i, :2]) * w[i]
            if abs(dx) + abs(dy) < 1e-4:
                continue
            if kind == "two":
                up, lo, ft = bones
                pu, pl, pf = arm.pose.bones[up], arm.pose.bones[lo], arm.pose.bones[ft]
                S = (arm.matrix_world @ pu.matrix).translation
                E = (arm.matrix_world @ pl.matrix).translation
                A = (arm.matrix_world @ pf.matrix).translation
                T = A + Vector((dx, dy, 0))
                a_, b_ = (E - S).length, (A - E).length
                vv = T - S
                dist = min(max(vv.length, abs(a_ - b_) + 1e-3), a_ + b_ - 1e-3)
                u = vv.normalized()
                pole = (E - S) - u * (E - S).dot(u)
                pole = pole.normalized() if pole.length > 1e-5 else Vector((0, -1, 0))
                ca = (a_ * a_ + dist * dist - b_ * b_) / (2 * a_ * dist)
                al = math.acos(max(-1.0, min(1.0, ca)))
                E2 = S + a_ * (math.cos(al) * u + math.sin(al) * pole)
                foot_world = (arm.matrix_world @ pf.matrix).copy()
                for pb, frm, to, piv in ((pu, E - S, E2 - S, S),):
                    _turn(arm, pb, frm.rotation_difference(to), piv)
                vl.update()
                E3 = (arm.matrix_world @ pl.matrix).translation
                A3 = (arm.matrix_world @ pf.matrix).translation
                _turn(arm, pl, (A3 - E3).rotation_difference(S + u * dist - E3), E3)
                vl.update()
                # the foot keeps its own turn in the world
                cur = (arm.matrix_world @ pf.matrix).to_quaternion()
                _turn(arm, pf, cur.rotation_difference(foot_world.to_quaternion()), (arm.matrix_world @ pf.matrix).translation)
                vl.update()
            else:
                (leg,) = bones
                pb = arm.pose.bones[leg]
                M = arm.matrix_world @ pb.matrix
                top = M.translation
                bottom = Vector((sole[i, 0], sole[i, 1], sole[i, 2]))
                _turn(arm, pb, (bottom - top).rotation_difference(bottom + Vector((dx, dy, 0)) - top), top)
                vl.update()
            held += 1
    return held


def _turn(arm, pb, Q, pivot):
    from mathutils import Matrix
    loc = pb.location.copy()
    M = arm.matrix_world @ pb.matrix
    newM = Matrix.Translation(pivot) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ M
    pb.matrix = arm.matrix_world.inverted() @ newM
    if pb.parent is not None:
        pb.location = loc
    mode = pb.rotation_mode
    pb.keyframe_insert("rotation_quaternion" if mode == "QUATERNION" else
                       ("rotation_axis_angle" if mode == "AXIS_ANGLE" else "rotation_euler"))
    pb.keyframe_insert("location")


def adaptive_sigmas(speed, slow, fast, v0):
    """Per-key smoothing width: `slow` keys where the motion is still, `fast` where it moves at v0 and beyond."""
    return fast + (slow - fast) * np.exp(-(np.asarray(speed) / v0) ** 2)


def smooth_series(vals, sig, quat=False):
    """A Gaussian of its own width at every key (zero-phase); quaternions sign-continuous and renormalised."""
    vals = np.array(vals, float)
    if quat:
        for j in range(1, len(vals)):
            if np.dot(vals[j], vals[j - 1]) < 0:
                vals[j] = -vals[j]
    out = vals.copy()
    n = len(vals)
    for j in range(n):
        r = int(np.ceil(3 * sig[j]))
        if r < 1:
            continue
        k = np.arange(max(0, j - r), min(n, j + r + 1))
        w = np.exp(-0.5 * ((k - j) / max(sig[j], 1e-3)) ** 2)
        out[j] = (vals[k] * w[:, None]).sum(0) / w.sum()
    if quat:
        out /= np.linalg.norm(out, axis=1, keepdims=True)
    return out


def adaptive_smooth(arm, bones, slow=3.0, fast=0.6, v0_deg=4.0, v0_loc=0.08):
    """Steady the bones that carry a held weapon (owner, Dec 2: "make sure weapons dont shake"): their rotation and
    location keys get a wide smoothing where they move slowly and almost none in a fast move, so a held weapon stops
    wobbling and a swing keeps its speed. Widths in frames; v0 in degrees and units per frame. Returns keys changed."""
    changed = 0
    for (bone, prop), fcs in _curves(arm).items():
        if bone not in bones:
            continue
        if prop == "rotation_quaternion" and all(i in fcs for i in range(4)):
            frames, got = _read(fcs, 4)
            if len(frames) < 5:
                continue
            q, idx = got
            qq = q.copy()
            for j in range(1, len(qq)):
                if np.dot(qq[j], qq[j - 1]) < 0:
                    qq[j] = -qq[j]
            sp = np.zeros(len(qq))
            sp[1:-1] = [_qangle(qq[j - 1], qq[j + 1]) / 2 for j in range(1, len(qq) - 1)]
            new = smooth_series(qq, adaptive_sigmas(sp, slow, fast, v0_deg), quat=True)
            _write(fcs, 4, frames, idx, new)
            changed += len(frames)
        elif prop == "location" and all(i in fcs for i in range(3)):
            frames, got = _read(fcs, 3)
            if len(frames) < 5:
                continue
            p, idx = got
            sp = np.zeros(len(p))
            sp[1:-1] = np.linalg.norm(p[2:] - p[:-2], axis=1) / 2
            new = smooth_series(p, adaptive_sigmas(sp, slow, fast, v0_loc))
            _write(fcs, 3, frames, idx, new)
            changed += len(frames)
    return changed


def polish(arm, smooth_bones=(), sigma=1.5, spike_deg=10.0, spike_loc=0.06, roots=()):
    rep = dict(spikes_rot=0, spikes_loc=0, smoothed=0, worst_spike_deg=0.0, root_jump=0.0)
    curves = _curves(arm)
    for (bone, prop), fcs in curves.items():
        if prop == "rotation_quaternion" and all(i in fcs for i in range(4)):
            frames, got = _read(fcs, 4)
            if len(frames) < 3:
                continue
            q, idx = got
            for j in range(1, len(q)):  # continuous signs
                if np.dot(q[j], q[j - 1]) < 0:
                    q[j] = -q[j]
            for _ in range(2):
                for j in range(1, len(q) - 1):
                    if frames[j + 1] - frames[j - 1] > 4:
                        continue
                    mid = q[j - 1] + q[j + 1]
                    mid /= np.linalg.norm(mid)
                    off = _qangle(q[j], mid)
                    if off > spike_deg and _qangle(q[j - 1], q[j + 1]) < off:
                        rep["worst_spike_deg"] = max(rep["worst_spike_deg"], off)
                        q[j] = mid
                        rep["spikes_rot"] += 1
            if bone in smooth_bones:
                w = np.exp(-0.5 * (np.arange(-4, 5) / sigma) ** 2)
                pad = np.pad(q, ((4, 4), (0, 0)), mode="edge")
                sm = np.array([(pad[j:j + 9] * w[:, None]).sum(0) for j in range(len(q))])
                q = sm / np.linalg.norm(sm, axis=1, keepdims=True)
                rep["smoothed"] += 1
            _write(fcs, 4, frames, idx, q)
        elif prop == "location" and all(i in fcs for i in range(3)):
            frames, got = _read(fcs, 3)
            if len(frames) < 3:
                continue
            p, idx = got
            for _ in range(2):
                for j in range(1, len(p) - 1):
                    if frames[j + 1] - frames[j - 1] > 4:
                        continue
                    mid = 0.5 * (p[j - 1] + p[j + 1])
                    off = float(np.linalg.norm(p[j] - mid))
                    if off > spike_loc and np.linalg.norm(p[j - 1] - p[j + 1]) < off:
                        p[j] = mid
                        rep["spikes_loc"] += 1
            if bone in roots:
                rep["root_jump"] = max(rep["root_jump"], float(np.max(np.linalg.norm(np.diff(p, axis=0), axis=1))))
            _write(fcs, 3, frames, idx, p)
    return rep
