"""Shorthand on top of mk for mechanical parts. A part's name is the component id used for picking."""

from mk import *
import mk
from shapely.geometry import box, Point, Polygon as Pg
from shapely.ops import unary_union
from scipy.interpolate import CubicSpline

V3 = lambda *a: np.array(a, float)


def spl(P, h=0.02, closed=False):
    P = np.asarray(P, float)
    q = np.vstack([P, P[:1]]) if closed else P
    t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(q, axis=0), axis=1)))]
    cs = CubicSpline(t, q, bc_type="periodic" if closed else "natural") if len(q) > 2 else None
    u = np.linspace(0, t[-1], 600)
    c = cs(u) if cs else q[0] + (q[1] - q[0]) * u[:, None] / t[-1]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    n = max(3, int(l[-1] / h) + 1)
    s = np.linspace(0, l[-1], n + closed)[: n + closed - (1 if closed else 0)]
    return np.stack([np.interp(s, l, c[:, i]) for i in range(3)], 1)


def T(n, m, P, r, k=8, h=0.022, **kw):
    c = spl(P, h)
    if not np.isscalar(r):
        r = np.interp(np.arange(len(c)), [np.linalg.norm(c - np.asarray(q, float), axis=1).argmin() for q in P], r)
    return tube(n, m, c, r, k, **kw)


AX = {"x": V3(1, 0, 0), "y": V3(0, 1, 0), "z": V3(0, 0, 1)}


def C(n, m, c, ax, r, h, k=20, b=0.0015, r0=0.0, **kw):
    """Cylinder (or ring) centred on c, axis ax, height h, bevelled."""
    b = min(b, h * 0.4, r * 0.4)
    p = [(r0, -h / 2), (r - b, -h / 2), (r, -h / 2 + b), (r, h / 2 - b), (r - b, h / 2), (r0, h / 2)]
    p = p + [(r0, -h / 2)] if r0 else p
    return lathe(n, m, p, c, ax, k, **kw)


def B(n, m, c, s, r=0.006, seg=1, **kw):
    return rbox(n, m, c, s, r, seg, **kw)


def bolt(n, c, ax="y", r=0.0065, h=0.006, m="steel", sg=1):
    # lathe() faces outward when its outline runs up the axis
    q = [(r, 0), (r, sg * h * 0.75), (r * 0.86, sg * h), (0, sg * h)]
    return lathe(n, m, q[::sg], c, ax, 6, ang=20)


def orient(p, pt=None, d=None):
    """Turn an open shell towards a point or a direction."""
    v, f = p["v"], p["f"]
    c = v[f].mean(1)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    w = (np.asarray(pt, float) - c) if pt is not None else np.asarray(d, float)
    if (fn * w).sum() < 0:
        p["f"] = f[:, ::-1]
        p["n"] = -p["n"]
    elif (p["n"][f].mean(1) * fn).sum() < 0:
        p["n"] = -p["n"]
    return p


def shell(n, m, pts, y0, y1, caps=True, pt=None, k=2, ang=30, close=None, **kw):
    """Open wall along (x,z) points from y0 to y1, end caps optional."""
    p = np.asarray(pts, float)
    m_ = len(p)
    ys = np.linspace(y0, y1, k)
    V = np.vstack([np.c_[p[:, 0], np.full(m_, y), p[:, 1]] for y in ys])
    F = []
    for j in range(k - 1):
        for i in range(m_ - 1):
            a = j * m_ + i
            F += [(a, a + 1, a + m_), (a + 1, a + m_ + 1, a + m_)]
    if caps:
        if close is not None:  # open profile whose end wall needs an extra corner
            q = add(n, m, V, np.array(F), ang=ang, **kw)
            orient(q, pt)
            for y, d in ((y0, -1.0), (y1, 1.0)):
                extrude(
                    n, m, Pg(list(map(tuple, p)) + list(close)), -0.0004, 0.0004, "y", (0, y, 0), hd=0.06, ang=20, **kw
                )
            return q
        tri = Delaunay(p).simplices
        c = p[tri].mean(1)
        tri = tri[contains_xy(Pg(p).buffer(1e-9), c[:, 0], c[:, 1])]
        o = (k - 1) * m_
        q = add(n, m, V, np.array(F), ang=ang, **kw)
        orient(q, *([None, None] if False else [pt])) if pt is not None else None
        for off, dy in ((0, -1.0), (o, 1.0)):
            orient(add(n, m, V, tri + off, ang=ang, **kw), d=V3(0, dy if y1 > y0 else -dy, 0))
        return q
    q = add(n, m, V, np.array(F), ang=ang, **kw)
    return orient(q, pt) if pt is not None else q


def belt(n, m, pul, y, w=0.021, t=0.0045, **kw):
    """Closed belt round pulleys [(x,z,r,side)], side +1 = inside the loop, -1 = running on its back."""
    out = []
    N = len(pul)
    pts = []

    def tang(a, b):
        d = V3(b[0] - a[0], b[1] - a[1])
        L = np.hypot(*d)
        u = d / L
        ra, rb = a[2] * a[3], b[2] * b[3]
        s = (ra - rb) / L
        c = np.sqrt(max(0, 1 - s * s))
        nrm = np.array([u[0] * s + u[1] * c, u[1] * s - u[0] * c])
        return np.array(a[:2]) + nrm * ra, np.array(b[:2]) + nrm * rb

    seg = [tang(pul[i], pul[(i + 1) % N]) for i in range(N)]
    for i in range(N):
        p0 = seg[i - 1][1]
        p1 = seg[i][0]
        c = np.array(pul[i][:2])
        a0 = np.arctan2(*(p0 - c)[::-1])
        a1 = np.arctan2(*(p1 - c)[::-1])
        sd = pul[i][3]
        da = (a1 - a0) % (2 * np.pi) if sd > 0 else -((a0 - a1) % (2 * np.pi))
        k = max(2, int(abs(da) / 0.16))
        for a in np.linspace(a0, a0 + da, k + 1):
            pts.append(c + pul[i][2] * np.array([np.cos(a), np.sin(a)]))
        q = seg[i][1]
        L = np.linalg.norm(q - p1)
        for s in np.linspace(0, 1, max(2, int(L / 0.04)))[1:-1]:
            pts.append(p1 + (q - p1) * s)
    P = np.array(pts)
    P = np.c_[P[:, 0], np.full(len(P), y), P[:, 1]]
    return sweep(n, m, P, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], (0, 1, 0), True, **kw)


V3 = lambda *a: np.array(a, float)


def pulley(n, c, r, w, m="steel", grooves=5, k=36, hub=0.35):
    p = [(r * hub, -w * 0.25), (r * 0.80, -w * 0.20), (r * 0.84, -w / 2), (r - 0.001, -w / 2)]
    e = w / grooves
    for i in range(grooves):
        y = -w / 2 + e * (i + 0.5)
        p += [(r, y - e * 0.32), (r - 0.0022, y), (r, y + e * 0.32)]
    p += [
        (r - 0.001, w / 2),
        (r * 0.84, w / 2),
        (r * 0.80, w * 0.05),
        (r * hub, w * 0.10),
        (r * hub * 0.9, w * 0.4),
        (0, w * 0.4),
    ]
    lathe(n, m, p[::1], c, "y", k, ang=30)


def spring(n, m, c0, c1, r, wire, turns, k=6, seg=16, r1=None, **kw):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    b = basis(c1 - c0)
    L = np.linalg.norm(c1 - c0)
    a = np.linspace(0, 2 * np.pi * turns, int(turns * seg) + 1)
    s = np.clip(np.linspace(-0.04, 1.04, len(a)), 0, 1)
    R = r if r1 is None else r + (r1 - r) * np.sin(np.pi * s)
    P = c0 + np.outer(R * np.cos(a), b[0]) + np.outer(R * np.sin(a), b[1]) + np.outer(s * L, b[2])
    up = U(P - (c0 + np.outer(s * L, b[2])))
    q = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return sweep(n, m, P, np.c_[np.cos(q), np.sin(q)] * wire, up, **kw)


def bellows(n, m, P, r, ridges, k=16, amp=0.12, **kw):
    c = spl(P, 0.004)
    s = np.linspace(0, 1, len(c))
    R = (r if np.isscalar(r) else np.interp(s, np.linspace(0, 1, len(r)), r)) * (
        1 + amp * np.cos(2 * np.pi * ridges * s)
    )
    idx = np.unique(np.r_[np.round(np.linspace(0, len(c) - 1, ridges * 4 + 1)).astype(int)])
    return tube(n, m, c[idx], R[idx], k, ang=70, **kw)


def tris(ps=None):
    return sum(len(p["f"]) * (2 if p.get("side") else 1) for p in (mk.PARTS if ps is None else ps))


def extrude(n, m, g, *a, **kw):
    for q in getattr(g, "geoms", [g]):
        p = mk.extrude(n, m, q, *a, **kw)
    return p
