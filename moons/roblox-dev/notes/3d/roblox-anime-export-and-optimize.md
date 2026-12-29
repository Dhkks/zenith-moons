---
title: Roblox Anime Export and Optimization
---

<!-- tldr:start -->
Zero-dependency Blender 5.3 + NumPy toolkit to hit Roblox character triangle budgets without ruining UVs or custom split normals: multi-pose visibility culling, QEM edge collapse protecting seams and hair tips, double-sided tip vertex splitting for FBX import, FBX/GLB/manifest/attach_to_rig.luau export, and matte cel glTF 2.0 post-processing.
<!-- tldr:end -->

## Overview and How to Run

1. Load `refkit.py` and `animekit.py` (from `Roblox Anime Characters reference`).
2. Append Parts `1, 1b, 2, 3, 3b, 4, 4b, 4c` below, in order, as `exportkit.py`.
3. Call `exec(compile(open("exportkit.py").read(), "exportkit.py", "exec"), globals())`. Requires only Blender 5.3 bundled `numpy` and Python stdlib.

| Call | Gives |
| --- | --- |
| `lighten_objects(objs, budget, z0=3.0)` | multi-pose visibility cull + UV/normal-preserving QEM reduction in place |
| `own_backs(me)` | splits shared vertices on double-sided tips so Roblox FBX importer keeps backfaces |
| `export_character(objs, out_dir, name, budget, z0=3.0, attach_luau=None)` | optional lighten + `own_backs` + `.fbx` + `.glb` + `manifest.json` + optional filled `attach_to_rig.luau` |
| `matte_glb(src_path, dst_path)` | writes a matte cel-shaded glTF 2.0 binary (`roughness=1`, `metallic=0`, `specular=0`, `ior=1`) |

`RIGS` uses `soles = -3.0`; `animekit.py` uses `soles = 0.0` (`Z0 = 3.0`). Both `lighten_objects` and `export_character` shift Z by `-z0` automatically so poses and `attach_to_rig.luau` centers align with Roblox rigs.

## Optimizer Part 1 Rig and Poses

```python
import heapq, json, os, re, struct
from pathlib import Path

def _both(rows):
    out = []
    for name, up, joint, at, mid, size in rows:
        out.append((name, up, joint, at, mid, size))
        if name.startswith("Left"):
            r = lambda s: s and s.replace("Left", "Right")
            out.append((r(name), r(up), r(joint), (-at[0], *at[1:]), (-mid[0], *mid[1:]), size))
    return out

RIGS = {
    "R15": _both([
        ("LowerTorso", None, "Root", (0, 0, -1.0), (0, 0, -0.80), (1.991, 1.004, 0.401)),
        ("UpperTorso", "LowerTorso", "Waist", (0, 0, -0.60), (0, 0, 0.20), (1.943, 1.004, 1.698)),
        ("Head", "UpperTorso", "Neck", (0, 0, 1.049), (0, 0, 1.586), (1.159, 1.161, 1.182)),
        ("LeftUpperArm", "UpperTorso", "LeftShoulder", (1.0, 0, 0.79), (1.5, 0, 0.369), (1.001, 1.002, 1.242)),
        ("LeftLowerArm", "LeftUpperArm", "LeftElbow", (1.5, 0, 0.014), (1.5, 0, -0.224), (1.001, 1.002, 1.118)),
        ("LeftHand", "LeftLowerArm", "LeftWrist", (1.5, 0, -0.756), (1.5, 0, -0.85), (0.984, 1.028, 0.316)),
        ("LeftUpperLeg", "LowerTorso", "LeftHip", (0.5, 0, -1.0), (0.5, 0, -1.421), (0.993, 0.973, 1.363)),
        ("LeftLowerLeg", "LeftUpperLeg", "LeftKnee", (0.5, 0, -1.87), (0.5, 0, -2.201), (0.993, 0.973, 1.301)),
        ("LeftFoot", "LeftLowerLeg", "LeftAnkle", (0.5, 0, -2.797), (0.5, 0, -2.85), (1.009, 1.001, 0.312))]),
    "R6": _both([
        ("Torso", None, "RootJoint", (0, 0, 0), (0, 0, 0), (2, 1, 2)),
        ("Head", "Torso", "Neck", (0, 0, 1.0), (0, 0, 1.586), (1.159, 1.161, 1.182)),
        ("Left Arm", "Torso", "Left Shoulder", (1.0, 0, 0.5), (1.5, 0, 0), (1, 1, 2)),
        ("Left Leg", "Torso", "Left Hip", (1.0, 0, -1.0), (0.5, 0, -2), (1, 1, 2))]),
}
STAND = {"arm": 9, "leg": 3.5}

POSES = {
    "run": {"LowerTorso": (-8, 12, 0), "UpperTorso": (-8, -26, 0), "Head": (6, 14, 0), "RightUpperArm": (52, 0, 8), "RightLowerArm": (88, 0, 0), "LeftUpperArm": (-50, 0, -10), "LeftLowerArm": (80, 0, 0),
            "RightUpperLeg": (-32, 0, 0), "RightLowerLeg": (-62, 0, 0), "RightFoot": (-20, 0, 0), "LeftUpperLeg": (74, 0, 0), "LeftLowerLeg": (-78, 0, 0), "LeftFoot": (8, 0, 0)},
    "guard": {"LowerTorso": (0, 24, 0), "UpperTorso": (-6, 14, 0), "Head": (2, -34, 0), "RightUpperArm": (34, 0, 24), "RightLowerArm": (122, 0, 0), "RightHand": (-10, 0, 0), "LeftUpperArm": (62, 0, -14),
              "LeftLowerArm": (74, 0, 0), "RightUpperLeg": (-16, 0, 14), "RightLowerLeg": (-24, 0, 0), "RightFoot": (22, 0, -8), "LeftUpperLeg": (40, 0, -10), "LeftLowerLeg": (-46, 0, 0), "LeftFoot": (6, 0, 6)},
    "twist": {"LowerTorso": (-4, -30, 0), "UpperTorso": (-10, -38, 4), "Head": (8, 48, 0), "RightUpperArm": (-44, 0, 40), "RightLowerArm": (125, 0, 0), "LeftUpperArm": (92, 0, 16), "LeftLowerArm": (20, 0, 0),
              "RightUpperLeg": (-26, 0, 12), "RightLowerLeg": (-34, 0, 0), "RightFoot": (18, 0, 0), "LeftUpperLeg": (48, 0, -8), "LeftLowerLeg": (-52, 0, 0), "LeftFoot": (4, 0, 0)},
    "reach": {"UpperTorso": (12, 0, 0), "Head": (18, 0, 0), "RightUpperArm": (18.9, 58.1, 168.6), "Right Arm": (5, 0, 158), "RightLowerArm": (14, 0, 0), "LeftUpperArm": (0, 0, -100), "LeftLowerArm": (30, 0, 0),
              "RightUpperLeg": (-10, 0, 20), "RightLowerLeg": (-10, 0, 0), "LeftUpperLeg": (8, 0, -20), "LeftLowerLeg": (-14, 0, 0)},
    "kick": {"LowerTorso": (12, 0, 0), "UpperTorso": (10, -20, 0), "Head": (-14, 10, 0), "RightUpperArm": (-30, 0, 34), "RightLowerArm": (70, 0, 0), "LeftUpperArm": (50, 0, -40), "LeftLowerArm": (96, 0, 0),
             "RightUpperLeg": (104, 0, 0), "RightLowerLeg": (-12, 0, 0), "RightFoot": (26, 0, 0), "LeftUpperLeg": (-14, 0, 0), "LeftLowerLeg": (-10, 0, 0)},
    "crouch": {"LowerTorso": (-24, 0, 0), "UpperTorso": (-18, 0, 0), "Head": (30, 0, 0), "RightUpperArm": (30, 0, 30), "RightLowerArm": (60, 0, 0), "LeftUpperArm": (30, 0, -30), "LeftLowerArm": (60, 0, 0),
               "RightUpperLeg": (118, 0, 16), "RightLowerLeg": (-110, 0, 0), "RightFoot": (12, 0, 0), "LeftUpperLeg": (96, 0, -16), "LeftLowerLeg": (-110, 0, 0), "LeftFoot": (30, 0, 0)},
}

def rig_spec(name):
    if name not in RIGS:
        raise ValueError(f"no rig called {name}: use R15 or R6")
    parts = {n: {"joint": j, "parent": up, "centre": list(mid), "size": list(size)} for n, up, j, at, mid, size in RIGS[name]}
    return parts, {j: list(at) for _, _, j, at, _, _ in RIGS[name]}

def rig_of(names):
    return "R6" if any(n in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg") for n in names) else "R15"
```

## Optimizer Part 1b CPU Rasterizer

```python
def _turn_mat(swing=0, twist=0, side=0):
    a, b, c = np.radians([-swing, twist, side])
    X = _A([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Z = _A([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    Y = _A([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]])
    return Z @ X @ Y

def _posed(parts, joints, angles):
    up = {n: u for t in RIGS.values() for n, u, *_ in t}
    out = {}
    def place(n):
        if n not in out:
            M = np.eye(4)
            M[:3, :3] = _turn_mat(*angles.get(n, (0, 0, 0)))
            at = _A(joints[parts[n]["joint"]], float)
            M[:3, 3] = at - M[:3, :3] @ at
            above = parts[n].get("parent", up.get(n))
            out[n] = place(above) @ M if above in parts else M
        return out[n]
    for n in parts:
        place(n)
    return out

def _stand_pose(parts, joints):
    arm, leg = STAND["arm"], STAND["leg"]
    return _posed(parts, joints, {"RightUpperArm": (0, 0, arm), "LeftUpperArm": (0, 0, -arm), "RightUpperLeg": (0, 0, leg), "LeftUpperLeg": (0, 0, -leg), "RightFoot": (0, 0, -leg), "LeftFoot": (0, 0, leg),
                                  "Right Arm": (0, 0, arm), "Left Arm": (0, 0, -arm), "Right Leg": (0, 0, leg), "Left Leg": (0, 0, -leg)})

def _named_pose(parts, joints, name):
    turns = POSES[name]
    if "Torso" not in parts:
        return _posed(parts, joints, turns)
    g = lambda n: _A(turns.get(n, (0, 0, 0)), float)
    p = {"Torso": g("LowerTorso"), "Head": g("Head") + g("UpperTorso") * 0.5}
    for s in ("Left", "Right"):
        p[s + " Arm"] = g(s + " Arm") if s + " Arm" in turns else g(s + "UpperArm") + g(s + "LowerArm") * 0.33
        p[s + " Leg"] = g(s + "UpperLeg") + g(s + "LowerLeg") * 0.33
    return _posed(parts, joints, p)

def _eye(az, up=0.0):
    a, e = np.radians(az), np.radians(up)
    right, toward = _A([np.cos(a), np.sin(a), 0.0]), _A([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    return right, np.cross(toward, right), toward

def _scan(X, Y, Z, w, h, most=3_000_000):
    seen, near = np.full(w * h, -1, np.int32), np.full(w * h, -np.inf, np.float32)
    area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
    ids = np.nonzero(np.abs(area) > 1e-9)[0]
    o = np.argsort(Y[ids], axis=1)
    x, y, z = [np.take_along_axis(v[ids], o, 1) for v in (X, Y, Z)]
    d = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    dx = ((z[:, 1] - z[:, 0]) * (y[:, 2] - y[:, 0]) - (z[:, 2] - z[:, 0]) * (y[:, 1] - y[:, 0])) / d
    dy = ((z[:, 2] - z[:, 0]) * (x[:, 1] - x[:, 0]) - (z[:, 1] - z[:, 0]) * (x[:, 2] - x[:, 0])) / d
    r0, r1 = np.ceil(y[:, 0] - 0.5).clip(0, h).astype(np.int64), np.ceil(y[:, 2] - 0.5).clip(0, h).astype(np.int64)
    rows = (r1 - r0).clip(0)
    t = np.repeat(np.arange(len(ids)), rows)
    row = r0[t] + np.arange(len(t)) - np.repeat(np.cumsum(rows) - rows, rows)
    yc = row + 0.5
    safe = lambda v: np.maximum(v, 1e-9)
    long_ = x[t, 0] + (yc - y[t, 0]) / safe(y[t, 2] - y[t, 0]) * (x[t, 2] - x[t, 0])
    low_ = x[t, 0] + (yc - y[t, 0]) / safe(y[t, 1] - y[t, 0]) * (x[t, 1] - x[t, 0])
    high_ = x[t, 1] + (yc - y[t, 1]) / safe(y[t, 2] - y[t, 1]) * (x[t, 2] - x[t, 1])
    short_ = np.where(yc < y[t, 1], low_, high_)
    c0, c1 = np.ceil(np.minimum(long_, short_) - 0.5).clip(0, w).astype(np.int64), np.ceil(np.maximum(long_, short_) - 0.5).clip(0, w).astype(np.int64)
    n = (c1 - c0).clip(0)
    ends, lo, hi, i = np.cumsum(n), z.min(1), z.max(1), 0
    while i < len(t):
        j = max(int(np.searchsorted(ends, (ends[i - 1] if i else 0) + most, "right")), i + 1)
        m = n[i:j]
        s = np.repeat(np.arange(i, j), m)
        c = c0[s] + np.arange(len(s)) - np.repeat(np.cumsum(m) - m, m)
        q = t[s]
        v = (z[q, 0] + dx[q] * (c + 0.5 - x[q, 0]) + dy[q] * (row[s] + 0.5 - y[q, 0])).clip(lo[q], hi[q]).astype(np.float32)
        at, who = row[s] * w + c, ids[q].astype(np.int32)
        while len(at):
            k = v > near[at]
            at, v, who = at[k], v[k], who[k]
            near[at], seen[at] = v, who
        i = j
    return seen.reshape(h, w), near.reshape(h, w)
```

## Optimizer Part 2 Visibility and Seam Planes

```python
def directions(n):
    i = np.arange(n) + 0.5
    return np.stack([np.degrees(np.pi * (1 + 5 ** 0.5) * i) % 360, np.degrees(np.arcsin(1 - 1.75 * i / n))], 1)

def share_seen(P, part, rig, k=64, rest=40, posed=12):
    parts, joints = rig_spec(rig)
    got, could = np.zeros(len(P)), np.zeros(len(P))
    names = np.unique(part)
    for name in ["rest", *POSES]:
        M = _stand_pose(parts, joints) if name == "rest" else _named_pose(parts, joints, name)
        T = P.copy()
        for n in names:
            if n in M:
                T[part == n] = P[part == n] @ M[n][:3, :3].T + M[n][:3, 3]
        lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
        mid, size = (lo + hi) / 2, int(np.linalg.norm(hi - lo) * k) + 6
        for az, up in directions(rest if name == "rest" else posed):
            right, high, toward = _eye(az, up)
            X, Y, Z = size / 2 + (T - mid) @ right * k, size / 2 - (T - mid) @ high * k, (T - mid) @ toward
            area = (X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0]) - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0])
            ids = np.nonzero(area < 0)[0]
            seen, _ = _scan(X[ids], Y[ids], Z[ids], size, size)
            got[ids] += np.bincount(seen[seen >= 0], minlength=len(ids))
            could[ids] -= area[ids] / 2
    return np.where(got > 0, np.maximum(got / np.maximum(could, 1e-9), 1e-3), 0).clip(0, 1)

def near_seen(V, F, share, margin=0.05):
    keep = share > 0
    if keep.all() or not keep.any():
        return keep
    bv = BVHTree.FromPolygons(V.tolist(), F[keep].tolist())
    on = np.zeros(len(V), bool)
    on[F[keep]] = True
    for v in np.unique(F[~keep]):
        on[v] = on[v] or bv.find_nearest(V[v].tolist(), margin)[0] is not None
    return keep | on[F].any(1)

def spots(F, uv, N):
    C, U, M, known = np.empty(F.shape, np.int64), [], [], {}
    key = np.round(uv * 1e5).astype(np.int64)
    for f, (vs, ks, ns, us) in enumerate(zip(F.tolist(), key.tolist(), N.tolist(), uv.tolist())):
        for i in range(3):
            n, group = ns[i], known.setdefault((vs[i], *ks[i]), [])
            w = next((w for w, m in group if n[0] * m[0] + n[1] * m[1] + n[2] * m[2] > 0.94), None)
            if w is None:
                w = len(U)
                group.append((w, n))
                U.append(us[i])
                M.append(n)
            C[f, i] = w
    return C, _A(U, float), _A(M, float)

def planes(V, F, C, weight, real):
    P = V[F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    size = np.linalg.norm(n, axis=1)
    n /= np.maximum(size, 1e-12)[:, None]
    Q, S = np.zeros((len(V), 10)), np.zeros(len(V))
    def add(at, n, p, w):
        q = np.c_[n, -(n * p).sum(1)]
        i, j = np.triu_indices(4)
        m = q[:, i] * q[:, j] * w[:, None]
        for c in at:
            for x in range(10):
                Q[:, x] += np.bincount(c, m[:, x], len(V))
    add(F.T, n, P[:, 0], size / 2 * weight)
    for c in F.T:
        S += np.bincount(c, size / 2, len(V))
    a, b = F[:, [0, 1, 2]].ravel(), F[:, [1, 2, 0]].ravel()
    ca, cb, f = C[:, [0, 1, 2]].ravel(), C[:, [1, 2, 0]].ravel(), np.repeat(np.arange(len(F)), 3)
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    ca, cb = np.where(a < b, ca, cb), np.where(a < b, cb, ca)
    _, back, many = np.unique(lo * len(V) + hi, return_inverse=True, return_counts=True)
    first = np.full((len(many), 2), -1)
    first[back] = np.c_[ca, cb]
    differs = np.zeros(len(many), bool)
    np.logical_or.at(differs, back, (first[back] != np.c_[ca, cb]).any(1))
    open_, seam = many[back] == 1, differs[back] & (many[back] == 2)
    hard = np.where(open_, np.where(real[lo] & real[hi], 2.0, 0.06), np.where(seam, 0.5, 0))
    q = hard > 0
    e = V[hi[q]] - V[lo[q]]
    m = np.cross(e, n[f[q]])
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-12)
    add((lo[q], hi[q]), m, V[lo[q]], (e ** 2).sum(1) * hard[q] * weight[f[q]])
    return Q, S
```

## Optimizer Part 3 Edge Collapse

```python
def thin(V, F, C, U, M, weight, piece, real, budget, least=12, light=0.09):
  Q, S = planes(V, F, C, weight, real)
  P = V[F]
  T = np.bincount(F.ravel(), np.repeat(np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2 * weight, 3), len(V)).tolist()
  Q, S, X, U, M, F, C, piece = Q.tolist(), S.tolist(), V.tolist(), U.tolist(), M.tolist(), F.tolist(), C.tolist(), piece.tolist()
  left, count, lost = np.bincount(piece).tolist(), len(F), [0.0] * len(X)
  at, stamp = [set() for _ in X], [0] * len(X)
  for f, vs in enumerate(F):
    for v in vs: at[v].add(f)
  def price(u, v):
    p, q, (x, y, z), (a, b, c) = Q[u], Q[v], X[v], X[u]
    e = [i + j for i, j in zip(p, q)]
    d = e[0]*x*x + e[4]*y*y + e[7]*z*z + e[9] + 2*(e[1]*x*y + e[2]*x*z + e[3]*x + e[5]*y*z + e[6]*y + e[8]*z)
    return (max(d, 0) + lost[u] + lost[v] + dim(u, v)) / (S[u] + S[v] + 1e-9) ** 0.5 + 1e-8 * ((x-a)**2 + (y-b)**2 + (z-c)**2)
  def dim(u, v):
    o, x, worst = X[u], X[v], 0.0
    both = at[u] & at[v]
    for f in at[u] - both:
      a, c = F[f], C[f]; i = a.index(u); p, q = X[a[i - 2]], X[a[i - 1]]
      r, s, t = (p[0]-x[0], p[1]-x[1], p[2]-x[2]), (q[0]-x[0], q[1]-x[1], q[2]-x[2]), (o[0]-x[0], o[1]-x[1], o[2]-x[2])
      rr, ss, rs = r[0]*r[0]+r[1]*r[1]+r[2]*r[2], s[0]*s[0]+s[1]*s[1]+s[2]*s[2], r[0]*s[0]+r[1]*s[1]+r[2]*s[2]
      tr, ts, k = t[0]*r[0]+t[1]*r[1]+t[2]*r[2], t[0]*s[0]+t[1]*s[1]+t[2]*s[2], rr*ss - rs*rs
      if k < 1e-14: continue
      g, h = (tr*ss - ts*rs) / k, (ts*rr - tr*rs) / k
      if g < -0.01 or h < -0.01: continue
      w = c[i]
      e = next((C[n][F[n].index(v)] for n in both if C[n][F[n].index(u)] == w), None)
      if e is None: continue
      j, A1, A2, A3, l = max(1 - g - h, 0), M[e], M[c[i - 2]], M[c[i - 1]], M[w]
      n = [j*b + g*y + h*z for b, y, z in zip(A1, A2, A3)]
      m = (n[0]*l[0]+n[1]*l[1]+n[2]*l[2]) / max((n[0]*n[0]+n[1]*n[1]+n[2]*n[2]) ** 0.5, 1e-9)
      worst = max(worst, 2 - 2*m)
    return light * light * worst * T[u]
  def offer(u, v):
    a, b = price(u, v), price(v, u)
    heapq.heappush(heap, (a, u, v, stamp[u], stamp[v], b) if a <= b else (b, v, u, stamp[v], stamp[u], a))
  def around(v): return {n for f in at[v] for n in F[f]} - {v}
  def allowed(u, v):
    both, ring, mine, to = at[u] & at[v], {}, set(), {}
    if not 1 <= len(both) <= 2: return None
    for f in at[u]:
      a = F[f]; i = a.index(u); mine.add(C[f][i])
      for n in (a[i - 1], a[i - 2]): ring[n] = ring.get(n, 0) + 1
    rim = sum(n == 1 for n in ring.values())
    if max(ring.values()) > 2 or len(mine) > 2 or rim and (rim != 2 or len(both) != 1 or len(mine) != 1): return None
    for f in both:
      i, j = C[f][F[f].index(u)], C[f][F[f].index(v)]
      if to.setdefault(i, j) != j: return None
    if len(to) != len(mine) or len(ring.keys() & around(v)) != len(both): return None
    x = X[v]
    for f in at[u] - both:
      a, c = F[f], C[f]; i = a.index(u); p, q, o = X[a[i - 2]], X[a[i - 1]], X[u]
      d = (q[0]-p[0], q[1]-p[1], q[2]-p[2])
      r, s = (x[0]-p[0], x[1]-p[1], x[2]-p[2]), (o[0]-p[0], o[1]-p[1], o[2]-p[2])
      n = (d[1]*r[2]-d[2]*r[1], d[2]*r[0]-d[0]*r[2], d[0]*r[1]-d[1]*r[0])
      m = (d[1]*s[2]-d[2]*s[1], d[2]*s[0]-d[0]*s[2], d[0]*s[1]-d[1]*s[0])
      nn, mm, dot = n[0]*n[0]+n[1]*n[1]+n[2]*n[2], m[0]*m[0]+m[1]*m[1]+m[2]*m[2], n[0]*m[0]+n[1]*m[1]+n[2]*m[2]
      if nn < 1e-14 or dot <= 0 or dot*dot < 0.1*nn*mm: return None
      w = to[c[i]]; k = [M[w], M[c[i - 1]], M[c[i - 2]]]
      if sum(n[0]*g[0]+n[1]*g[1]+n[2]*g[2] for g in k) < 0.6 * nn**0.5: return None
      a, b, e, g = U[c[i - 2]], U[c[i - 1]], U[w], U[c[i]]
      old = (b[0]-a[0])*(g[1]-a[1]) - (b[1]-a[1])*(g[0]-a[0])
      new = (b[0]-a[0])*(e[1]-a[1]) - (b[1]-a[1])*(e[0]-a[0])
      if old * new <= 0 and abs(old) > 1e-12: return None
    return to
  going = True
  while count > budget and going:
    going, heap = False, []
    for u, v in {(min(a, b), max(a, b)) for f, vs in enumerate(F) if vs for a, b in ((vs[0], vs[1]), (vs[1], vs[2]), (vs[2], vs[0]))}:
      offer(u, v)
    while heap and count > budget:
      cost, u, v, su, sv, other = heapq.heappop(heap)
      if stamp[u] != su or stamp[v] != sv: continue
      to = allowed(u, v) if left[piece[next(iter(at[u]))]] - 2 >= least else None
      if to is None:
        if other is not None: heapq.heappush(heap, (other, v, u, sv, su, None))
        continue
      lost[v] += lost[u] + dim(u, v)
      for f in at[u] & at[v]:
        for n in F[f]: at[n].discard(f)
        F[f] = None; left[piece[f]] -= 1; count -= 1
      for f in at[u]:
        i = F[f].index(u); F[f][i], C[f][i] = v, to[C[f][i]]; at[v].add(f)
      at[u], stamp[u] = set(), -1
      Q[v], S[v], T[v] = [i + j for i, j in zip(Q[u], Q[v])], S[u] + S[v], T[u] + T[v]
      stamp[v] += 1; going = True
      for n in around(v): offer(v, n)
  ids = [f for f, vs in enumerate(F) if vs]
  return _A([F[f] for f in ids], int).reshape(-1, 3), _A([C[f] for f in ids], int).reshape(-1, 3), _A(ids, int)
```

## Optimizer Part 3b Lighten Pipeline

```python
def lighten(pieces, rig, budget, say=print):
    P = np.concatenate([p["V"][p["F"]] for p in pieces])
    part = np.concatenate([np.full(len(p["F"]), p["part"]) for p in pieces])
    share, i = share_seen(P, part, rig), 0
    Vs, Fs, Cs, Us, Ms, ws, ids, real = [], [], [], [], [], [], [], []
    nv = nc = 0
    for j, p in enumerate(pieces):
        V, F = p["V"], p["F"]
        s = share[i:i + len(F)]
        i += len(F)
        behind = p["part"] == "Head" and not re.search("hair|lock|strand|scalp|cap", p.get("name", ""), re.I)
        keep = np.ones(len(F), bool) if behind else near_seen(V, F, s)
        s = np.maximum(s, 0.25) if behind else s
        p["full"], p["seen"] = len(F), int(keep.sum())
        border = np.zeros(len(V), bool)
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        e, many = np.unique(e, axis=0, return_counts=True)
        border[e[many == 1]] = True
        F, s = F[keep], s[keep]
        C, U, M = spots(F, p["uv"][keep], p["N"][keep])
        Vs.append(V), Fs.append(F + nv), Cs.append(C + nc), Us.append(U.reshape(-1, 2)), Ms.append(M.reshape(-1, 3)), real.append(border)
        ws.append(0.04 + s), ids.append(np.full(len(F), j))
        nv, nc = nv + len(V), nc + len(U)
    V, U, M, piece = np.concatenate(Vs).astype(float), np.concatenate(Us), np.concatenate(Ms), np.concatenate(ids)
    F, C, was = thin(V, np.concatenate(Fs), np.concatenate(Cs), U, M, np.concatenate(ws), piece, np.concatenate(real), budget)
    for j, p in enumerate(pieces):
        q = piece[was] == j
        used, f = np.unique(F[q], return_inverse=True)
        p["V"], p["F"], p["uv"], p["N"] = V[used], f.reshape(-1, 3), U[C[q]], M[C[q]]
    return pieces
```

## Export Part 4 Own Backs and Lighten

```python
def _tri_count(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)

def own_backs(me):
    seen, backs = set(), []
    for p in me.polygons:
        key = tuple(sorted(p.vertices))
        if key in seen:
            backs.append(p.index)
        seen.add(key)
    if not backs:
        return
    N = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", N)
    loops = [i for b in backs for i in me.polygons[b].loop_indices]
    at = np.array([me.vertices[me.loops[i].vertex_index].co for i in loops])
    first = len(me.vertices)
    me.vertices.add(len(loops))
    for k, i in enumerate(loops):
        me.vertices[first + k].co = at[k]
        me.loops[i].vertex_index = first + k
    me.update(calc_edges=True)
    me.normals_split_custom_set(N.reshape(-1, 3).tolist())

def _guess_part(o):
    p = o.get("part")
    if p:
        return str(p)
    n = re.sub(r"\.\d{3}$", "", o.name).split("__")[0]
    if n in ("scalp", "scalp_back", "cap") or n.startswith("hair_"):
        return "Head"
    return n

def lighten_objects(objs, budget=5000, z0=3.0):
    built = sum(_tri_count(o.data) for o in objs)
    if built <= budget:
        return {"before": built, "after": built, "seen": built}
    rows = []
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if not n:
            continue
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        W = np.array(o.matrix_world, float)
        co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        co[:, 2] -= z0
        no = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", no)
        no = no.reshape(-1, 3) @ np.linalg.inv(W[:3, :3]).T
        no /= np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-9)
        uv = np.zeros(len(me.loops) * 2, np.float32)
        if me.uv_layers:
            me.uv_layers[0].data.foreach_get("uv", uv)
        fv = np.empty(n * 3, np.int32)
        fl = np.empty(n * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", fv)
        me.loop_triangles.foreach_get("loops", fl)
        V, back = np.unique(np.round(co, 5), axis=0, return_inverse=True)
        F, L = back.reshape(-1)[fv].reshape(-1, 3), fl.reshape(-1, 3)
        ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])
        rows.append({"obj": o, "name": o.name, "part": _guess_part(o), "V": V, "F": F[ok], "uv": uv.reshape(-1, 2)[L[ok]].astype(float), "N": no[L[ok]].astype(float)})
    lighten(rows, rig_of([r["part"] for r in rows]), budget)
    kept = seen = 0
    for r in rows:
        o, old_me = r["obj"], r["obj"].data
        seen += r["seen"]
        if not len(r["F"]):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        V = r["V"].copy()
        V[:, 2] += z0
        me = bpy.data.meshes.new(o.name + "_light")
        me.from_pydata(V.tolist(), [], r["F"].tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", r["uv"].reshape(-1).astype(np.float32))
        for m in old_me.materials:
            me.materials.append(m)
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.normals_split_custom_set(r["N"].reshape(-1, 3).tolist())
        me.update()
        o.matrix_world.identity()
        o.data = me
        if old_me.users == 0:
            bpy.data.meshes.remove(old_me)
        kept += len(r["F"])
    return {"before": built, "after": kept, "seen": seen}
```

## Export Part 4b FBX and GLB Export

```python
def export_character(objs, out_dir, name="character", budget=5000, z0=3.0, attach_luau=None):
    os.makedirs(out_dir, exist_ok=True)
    live = [o for o in objs if o.name in bpy.data.objects]
    stats = lighten_objects(live, budget, z0) if budget else None
    live = [o for o in live if o.name in bpy.data.objects]
    bpy.ops.object.select_all(action="DESELECT")
    pieces_meta = []
    for o in live:
        own_backs(o.data)
        o.select_set(True)
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        W = np.array(o.matrix_world, float)
        pts = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        pts[:, 2] -= z0
        lo, hi = pts.min(0), pts.max(0)
        mat = o.data.materials[0] if o.data.materials else None
        col = [int(round(min(max(c, 0), 1) ** (1 / 2.2) * 255)) for c in (mat.diffuse_color[:3] if mat else (0.7, 0.7, 0.7))]
        pic = 1 if (mat and mat.node_tree and any(n.type == "TEX_IMAGE" and n.image for n in mat.node_tree.nodes)) else 0
        part = _guess_part(o)
        exp_name = o.name if "__" in o.name or o.name == part else f"{part}__{o.name}"
        pieces_meta.append({"name": exp_name, "obj": o.name, "part": part, "triangles": _tri_count(o.data), "centre": [round(float(x), 4) for x in (lo + hi) / 2], "size": [round(float(x), 4) for x in (hi - lo)], "colour": col, "picture": pic})
    bpy.context.view_layer.objects.active = live[0]
    fbx = os.path.join(os.path.abspath(out_dir), name + ".fbx")
    glb = os.path.join(os.path.abspath(out_dir), name + ".glb")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={"MESH"}, axis_forward="-Z", axis_up="Y", global_scale=1.0, apply_scale_options="FBX_SCALE_UNITS", use_mesh_modifiers=False, mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True)
    man = {"name": name, "rig": rig_of([p["part"] for p in pieces_meta]), "triangles": sum(p["triangles"] for p in pieces_meta), "stats": stats, "pieces": pieces_meta}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as h:
        json.dump(man, h, indent=2)
    if attach_luau:
        table = ", ".join(f'["{q["name"]}"] = {{{-q["centre"][0]:.4f}, {q["centre"][2]:.4f}, {q["centre"][1]:.4f}, {", ".join(map(str, q["colour"]))}, {q["picture"]}}}' for q in pieces_meta)
        with open(os.path.join(out_dir, "attach_to_rig.luau"), "w", encoding="utf-8", newline="\n") as h:
            h.write(attach_luau.replace("local PIECES = {}", "local PIECES = {" + table + "}"))
    return {"fbx": fbx, "glb": glb, "manifest": man}
```

## Export Part 4c Matte GLB

```python
REMOVED_EXTENSIONS = {
    "KHR_materials_anisotropy", "KHR_materials_clearcoat", "KHR_materials_diffuse_transmission",
    "KHR_materials_dispersion", "KHR_materials_emissive_strength", "KHR_materials_iridescence",
    "KHR_materials_sheen", "KHR_materials_transmission", "KHR_materials_volume",
}

def extension_names(value):
    if isinstance(value, dict):
        yield from value.get("extensions", {})
        for child in value.values():
            yield from extension_names(child)
    elif isinstance(value, list):
        for child in value:
            yield from extension_names(child)

def matte_copy(data):
    if len(data) < 20:
        raise ValueError("Incomplete GLB header.")
    magic, version, size, json_size, tag = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected a complete binary glTF 2.0 with a JSON header.")
    offset = 20 + json_size
    if offset > size or json_size % 4:
        raise ValueError("Invalid GLB JSON chunk size.")
    doc = json.loads(data[20:offset].decode("utf-8"))
    remaining = data[offset:]
    while offset < size:
        if offset + 8 > size:
            raise ValueError("Truncated GLB chunk header.")
        length, = struct.unpack_from("<I", data, offset)
        if length % 4 or offset + 8 + length > size:
            raise ValueError("Invalid GLB chunk length.")
        offset += 8 + length
    if doc.get("asset", {}).get("version") != "2.0" or not doc.get("materials"):
        raise ValueError("Expected a painted glTF 2.0 asset with materials.")
    if any("uri" in item and not item["uri"].startswith("data:") for group in ("buffers", "images") for item in doc.get(group, [])):
        raise ValueError("Pack external buffers and images into the input GLB first.")
    for animation in doc.get("animations", []):
        for channel in animation.get("channels", []):
            target = channel.get("target", {}).get("extensions", {}).get("KHR_animation_pointer", {})
            if target.get("pointer", "").startswith("/materials/"):
                raise ValueError("This asset animates material parameters. Edit them in the source scene.")
    for material in doc["materials"]:
        extensions = material.setdefault("extensions", {})
        if "KHR_materials_pbrSpecularGlossiness" in extensions or "KHR_materials_unlit" in extensions:
            raise ValueError("Convert unlit or legacy specular/glossiness materials to painted metallic/roughness in the editor first.")
        pbr = material.setdefault("pbrMetallicRoughness", {})
        pbr.pop("metallicRoughnessTexture", None)
        pbr.update(roughnessFactor=1.0, metallicFactor=0.0)
        material.pop("emissiveTexture", None)
        material.pop("emissiveFactor", None)
        for ext in REMOVED_EXTENSIONS:
            extensions.pop(ext, None)
        extensions["KHR_materials_specular"] = {"specularFactor": 0.0}
        extensions["KHR_materials_ior"] = {"ior": 1.0}
    remaining_extensions = set(extension_names(doc))
    removed = REMOVED_EXTENSIONS - remaining_extensions
    doc["extensionsUsed"] = sorted((set(doc.get("extensionsUsed", [])) - removed) | {"KHR_materials_specular", "KHR_materials_ior"})
    required = [ext for ext in doc.get("extensionsRequired", []) if ext not in removed]
    if required:
        doc["extensionsRequired"] = required
    else:
        doc.pop("extensionsRequired", None)
    header = json.dumps(doc, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    header += b" " * (-len(header) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(header) + len(remaining), len(header), b"JSON") + header + remaining

def matte_glb(src_path, dst_path):
    updated = matte_copy(Path(src_path).read_bytes())
    Path(dst_path).write_bytes(updated)
    return str(dst_path)
```
