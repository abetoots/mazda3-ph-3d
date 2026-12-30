"""Finds pieces that face the wrong way, and prints them. usage: flip.py
A closed piece is inside out when its volume is negative. For an open one, rays from both sides tell which is the front.
"""

import bpy, numpy as np, sys, time
from export import groups, wheels, mesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def weld(v, f):
    """Faces by corner number, where corners in the same place share one."""
    return np.unique(np.round(v / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[f]


def islands(g):
    e = np.r_[g[:, [0, 1]], g[:, [1, 2]]]
    m = g.max() + 1
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), directed=False)[1][g[:, 0]]


def volume(v, f, g):
    """(is it closed, signed volume): in a closed piece every edge is used once in each direction."""
    g = g[(g != np.roll(g, 1, 1)).all(1)]
    a, b = g.ravel(), np.roll(g, -1, 1).ravel()
    m = g.max() + 1
    p, q, r = np.moveaxis(v[f] - v[f].mean((0, 1)), 1, 0)
    return np.array_equal(np.sort(a * m + b), np.sort(b * m + a)), (p * np.cross(q, r)).sum() / 6


q = np.random.default_rng(1).normal(size=(64, 3))
DIRS = q / np.linalg.norm(q, axis=1)[:, None]


def openness(bvh, c, n, dist, rng):
    o = 0
    k = 0
    for p, nn in zip(c, n):
        for d in DIRS[rng.integers(0, 64, 10)]:
            if d @ nn < 0:
                d = -d
            if d @ nn < 0.15:
                continue
            k += 1
            o += bvh.ray_cast(Vector(p + nn * 4e-4), Vector(d), dist)[0] is None
    return o / max(k, 1)


def wrong(parts, occ, dist=0.12):
    """list of (part index, face mask) to flip. Without occ, only closed pieces are judged."""
    if occ:
        v, _, f = mesh(occ)
        bvh = BVHTree.FromPolygons(v.tolist(), f.tolist())
    out = []
    for i, p in enumerate(parts):
        v, f = p["v"], np.asarray(p["f"])
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        ar = np.linalg.norm(fn, axis=1)
        g = weld(v, f)
        lab = islands(g)
        for l in np.unique(lab):
            s = np.where((lab == l) & (ar > 1e-10))[0]
            if len(s) < 4:
                continue
            closed, vol = volume(v, f[lab == l], g[lab == l])
            if closed:
                bad = vol < 0
            elif occ:
                rng = np.random.default_rng(1)  # each piece draws its own, so a change to one part never flips another
                t = rng.choice(s, min(40, len(s)), p=ar[s] / ar[s].sum())
                c = v[f[t]].mean(1)
                n = fn[t] / ar[t][:, None]
                a = openness(bvh, c, n, dist, rng)
                b = openness(bvh, c, -n, dist, rng)
                bad = a < 0.45 and b > a + (0.25 if vol < 0 else 0.5)
            else:
                continue
            if bad:
                out.append((i, lab == l))
    return out


SKIP = (
    "seal",
    "cowl",
    "grille_back",
    "plate_recess",
    "intake",
    "glass_rear_frit",
    "windshield_frit",
    "tail_bowl",
    "headlight_bowl",
    "subwoofer",
    "body_front",
    "chamber",
)  # these really do sit behind another surface
CLEAR = ("lens", "lensred", "glass", "glassdark", "airbag", "tank")
if __name__ == "__main__":
    import pickle

    t = time.time()
    G = groups(False)
    out = {}
    x = lambda *q: [("ext", k) for k in q]
    for ks, oc in (
        (x("wheel"), x("wheel")),
        (x("hood", "shared", "fb"), x("hood", "shared", "fb")),
        (x("sd"), x("hood", "shared", "sd")),
        ([k for k in G if k[0] == "mech"], [k for k in G if k[0] == "mech"]),
        ([k for k in G if k[0] == "cabin"], [k for k in G if k[0] == "cabin"]),
        ([k for k in G if k[0] in ("rig", "actors")], []),  # drawn at the origin, so rays would hit unrelated parts
    ):
        ix = [(k, i) for k in ks for i in range(len(G[k])) if not G[k][i]["name"].startswith(SKIP)]
        keep = [G[k][i] for k, i in ix]
        occ = [p for k in oc for p in G[k] if p["mat"] not in CLEAR]
        # short rays find caps and bolts, long rays find open shells such as the tyre
        for j, m in wrong(keep, occ) + (wrong(keep, occ, 0.6) if ks[0][0] == "ext" else []):
            k, i = ix[j]
            q = out.setdefault((k, i), np.zeros(len(m), bool))
            q |= m
        n = {}
        [n.__setitem__(G[k][i]["name"], n.get(G[k][i]["name"], 0) + 1) for k, i in out if k in ks]
        print(ks[0], n, f"{time.time()-t:.0f}s", flush=True)
    pickle.dump(out, open("flips.pkl", "wb"))
