"""Mesh helpers: panels cut from a field, sweeps, lathes, boxes. Every part is a dict(name,mat,v,n,f)."""

import numpy as np
from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely import contains_xy
from scipy.spatial import Delaunay
from field import crv, solve_ray

U = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
PARTS = []
x2 = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def add(name, mat, v, f, n=None, **k):
    v = np.asarray(v, float)
    f = np.asarray(f, int).reshape(-1, 3)
    if n is None:
        v, n, f = autonormal(v, f, k.pop("ang", 38))
    d = dict(name=name, mat=mat, v=v, n=U(np.asarray(n, float)), f=f, **k)
    PARTS.append(d)
    return d


def autonormal(v, f, ang=38):
    """Split vertices where the crease is sharper than ang, area-weighted normals otherwise."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    fn = np.cross(b - a, c - a)
    fu = U(fn)
    F = len(f)
    key = np.round(v / 1e-6).astype(np.int64)
    _, w = np.unique(key, axis=0, return_inverse=True)
    w = w.ravel()
    corner = w[f].ravel()
    face = np.repeat(np.arange(F), 3)
    o = np.argsort(corner, kind="stable")
    st = np.searchsorted(corner[o], np.arange(w.max() + 2))
    cos = np.cos(np.radians(ang))
    N = np.zeros((F * 3, 3))
    val = np.diff(st)
    for q in np.unique(val):
        if q == 0:
            continue
        vs = np.where(val == q)[0]
        idx = o[st[vs][:, None] + np.arange(q)]  # (m,q) corners
        U_ = fu[face[idx]]
        W = fn[face[idx]]
        M = np.einsum("mik,mjk->mij", U_, U_) >= cos
        N[idx.ravel()] = np.einsum("mij,mjk->mik", M, W).reshape(-1, 3)
    N = U(N)
    V = v[f.ravel()]
    k = np.round(np.c_[V / 1e-6, N / 1e-3]).astype(np.int64)
    _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    return V[i], N[i], inv.reshape(-1, 3)


# ---- maps from 3D to a flat parameter plane and back along rays
class Map:
    def __init__(s, uv, ray, t):
        s.uv, s.ray, s.t = uv, ray, t


e0 = lambda n: np.zeros(n)
SIDE = Map(
    lambda P: P[:, [0, 2]],
    lambda q: (np.c_[q[:, 0], e0(len(q)), q[:, 1]], np.tile([0, 1.0, 0], (len(q), 1))),
    (0.25, 1.0),
)
TOP = Map(lambda P: P[:, [0, 1]], lambda q: (np.c_[q, e0(len(q))], np.tile([0, 0, 1.0], (len(q), 1))), (0.55, 1.5))


def FCYL(xc, R=1.0, z0=None):  # around a vertical axis; optional common source height
    s = np.sign(R)
    R = abs(R)

    def uv(P):
        d = (P[:, 0] - xc) * s
        ph = np.arctan2(P[:, 1], d)
        return (
            np.c_[ph * R, P[:, 2]] if z0 is None else np.c_[ph * R, np.arctan2(P[:, 2] - z0, np.hypot(d, P[:, 1])) * R]
        )

    def ray(q):
        ph = q[:, 0] / R
        n = len(q)
        if z0 is None:
            return np.c_[np.full(n, xc), e0(n), q[:, 1]], np.c_[s * np.cos(ph), np.sin(ph), e0(n)]
        e = q[:, 1] / R
        return (
            np.c_[np.full(n, xc), e0(n), np.full(n, z0)],
            np.c_[s * np.cos(ph) * np.cos(e), np.sin(ph) * np.cos(e), np.sin(e)],
        )

    return Map(uv, ray, (0.25, 1.35))


def RCYL(xc, zc, R=1.0, rng=(0.1, 1.1)):  # around a lateral axis, for lids that roll over from top to back
    def uv(P):
        return np.c_[P[:, 1], np.arctan2(P[:, 2] - zc, -(P[:, 0] - xc)) * R]

    def ray(q):
        a = q[:, 1] / R
        n = len(q)
        return np.c_[np.full(n, xc), q[:, 0], np.full(n, zc)], np.c_[-np.cos(a), e0(n), np.sin(a)]

    return Map(uv, ray, rng)


def XC(z0=0.80, R=0.85):  # around the car's long axis: safe from sill to cant rail
    def uv(P):
        return np.c_[P[:, 0], np.arctan2(P[:, 2] - z0, np.abs(P[:, 1])) * R]

    def ray(q):
        a = q[:, 1] / R
        n = len(q)
        return np.c_[q[:, 0], e0(n), np.full(n, z0)], np.c_[e0(n), np.cos(a), np.sin(a)]

    return Map(uv, ray, (0.25, 1.15))


class Cut:
    """Measured view curves -> 3D curves on one body."""

    def __init__(s, b):
        s.b = b

    def _c(s, p, sm=0.012, h=0.01, yc=None):
        """Centripetal spline, then a light Gaussian; ends stay put, ends on the center line stay symmetric (yc = y column)."""
        from scipy.interpolate import CubicSpline
        from scipy.ndimage import gaussian_filter1d

        p = np.array(p, float)
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-7]] if len(p) > 2 else p
        if len(p) < 3:
            L = np.linalg.norm(p[-1] - p[0])
            return np.linspace(p[0], p[-1], max(2, int(L / h)))
        k0 = yc is not None and abs(p[0, yc]) < 1e-9
        k1 = yc is not None and abs(p[-1, yc]) < 1e-9
        S = np.ones(p.shape[1])
        if yc is not None:
            S[yc] = -1
        q = np.vstack(([p[:0:-1] * S] if k0 else []) + [p] + ([p[-2::-1] * S] if k1 else []))
        i0 = len(p) - 1 if k0 else 0
        t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(q, axis=0), axis=1)))]
        cs = CubicSpline(t, q)
        u = np.linspace(t[i0], t[i0 + len(p) - 1], 1500)
        c = cs(u)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        n = max(5, int(l[-1] / 0.002))
        c = np.stack([np.interp(np.linspace(0, l[-1], n), l, c[:, i]) for i in range(c.shape[1])], 1)
        if sm > 0:
            w = min(int(4 * sm / 0.002), n - 1)
            lo = c[w:0:-1] * S if k0 else 2 * c[0] - c[w:0:-1]
            hi = c[-2 : -w - 2 : -1] * S if k1 else 2 * c[-1] - c[-2 : -w - 2 : -1]
            c = gaussian_filter1d(np.vstack([lo, c, hi]), sm / 0.002, axis=0)[w : w + n]
        m = max(3, int(l[-1] / h) + 1)
        return c[np.linspace(0, n - 1, m).round().astype(int)]

    def hit(s, O, D, t):
        P, ok = solve_ray(s.b, O, D, *t)
        return P

    def S(s, p, **k):
        q = s._c(p, **k)
        O, D = SIDE.ray(q)
        return s.hit(O, D, SIDE.t)

    def T(s, p, **k):
        q = s._c(p, yc=1, **k)
        O, D = TOP.ray(q)
        return s.hit(O, D, TOP.t)

    def F(s, p, **k):
        q = s._c(p, yc=0, **k)
        n = len(q)
        return s.hit(np.c_[np.full(n, 1.3), q], np.tile([1.0, 0, 0], (n, 1)), (0.2, 1.1))

    def R(s, p, **k):
        q = s._c(p, yc=0, **k)
        n = len(q)
        return s.hit(np.c_[np.full(n, -1.35), q], np.tile([-1.0, 0, 0], (n, 1)), (0.03, 1.15))


def ring(*cs):
    """Join 3D curves end to end, flipping each to fit."""
    cs = [np.asarray(c) for c in cs]
    out = [cs[0]]
    if len(cs) > 1:
        a, b = cs[0], cs[1]
        if min(np.linalg.norm(a[0] - b[0]), np.linalg.norm(a[0] - b[-1])) < min(
            np.linalg.norm(a[-1] - b[0]), np.linalg.norm(a[-1] - b[-1])
        ):
            out[0] = a[::-1]
    for c in cs[1:]:
        e = out[-1][-1]
        out.append(c if np.linalg.norm(c[0] - e) <= np.linalg.norm(c[-1] - e) else c[::-1])
    P = np.vstack(out)
    d = np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=1)
    return P[d > 1e-4]


def polyof(m, R):
    p = Polygon(m.uv(R)).buffer(0)
    return max(p.geoms, key=lambda g: g.area) if isinstance(p, MultiPolygon) else p


def resample(c, h):
    c = np.asarray(c)
    ls = LineString(c)
    L = ls.length
    # keep corners: split where the direction turns hard
    d = np.diff(c, axis=0)
    a = np.arctan2(d[:, 1], d[:, 0])
    turn = np.abs((np.diff(np.r_[a[-1], a]) + np.pi) % (2 * np.pi) - np.pi)
    k = np.where(turn > 0.35)[0]
    k = np.r_[0, k[k > 0], len(c) - 1]
    out = []
    for i, j in zip(k[:-1], k[1:]):
        s = c[i : j + 1]
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]
        if l[-1] < 1e-6:
            continue
        n = max(1, int(round(l[-1] / h)))
        t = np.linspace(0, l[-1], n + 1)[:-1]
        out.append(np.c_[np.interp(t, l, s[:, 0]), np.interp(t, l, s[:, 1])])
    return np.vstack(out)


def panel(name, mat, b, m, poly, h=0.03, hb=0.016, off=0.0, gap=0.002, hem=0.014, feats=None, **k):
    """Trim the field to poly (parameter plane), add a rounded, folded edge."""
    if not isinstance(poly, Polygon):
        poly = polyof(m, poly)
    poly = poly.buffer(-gap)
    if isinstance(poly, MultiPolygon):
        poly = max(poly.geoms, key=lambda g: g.area)
    ed = 0.0022 if hem else 0
    inner = poly.buffer(-ed)
    if isinstance(inner, MultiPolygon):
        inner = max(inner.geoms, key=lambda g: g.area)
    rings = [resample(r.coords, hb) for r in [inner.exterior, *inner.interiors]]
    x0, y0, x1, y1 = inner.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1 + h, h), np.arange(y0, y1 + h, h * 0.866))
    gx = gx + (np.arange(len(gy)) % 2)[:, None] * h / 2
    I = np.c_[gx.ravel(), gy.ravel()]
    core = inner.buffer(-min(h * 0.5, 0.012))
    I = I[contains_xy(core, I[:, 0], I[:, 1])]
    if feats is not None:
        fp = feats[contains_xy(inner.buffer(-0.004), feats[:, 0], feats[:, 1])]
        if len(fp) and len(I):
            from scipy.spatial import cKDTree

            I = np.r_[I[cKDTree(fp).query(I)[0] > h * 0.45], fp]
    nb = [len(r) for r in rings]
    fld = (lambda P: b(P) - off) if off else b
    for k_ in range(3 if mat == "paint" else 1):
        Q = np.vstack(rings + [I])
        T = Delaunay(Q).simplices
        c = Q[T].mean(1)
        T = T[contains_xy(inner, c[:, 0], c[:, 1])]
        a = x2(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        T = T[np.abs(a) > 1e-8]
        O, D = m.ray(Q)
        P, ok = solve_ray(fld, O, D, *m.t)
        if mat != "paint" or k_ == 2:
            break
        # reflections step where one triangle turns more than a few degrees: halve those edges and mesh again
        N = b.grad(P)
        e = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], axis=1), axis=0)
        i, j = e.T
        w = ((N[i] * N[j]).sum(1) < np.cos(np.radians(4.5))) & (np.linalg.norm(P[i] - P[j], axis=1) > 0.011)
        q = (Q[i[w]] + Q[j[w]]) / 2
        q = q[contains_xy(inner.buffer(-0.005), q[:, 0], q[:, 1])]
        I = np.r_[I, q]
    if not ok.all():
        print("  !", name, "missed rays", int((~ok).sum()), "of", len(ok))
    N = b.grad(P)
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    fl = (fn * N[T].mean(1)).sum(1) < 0
    T[fl] = T[fl][:, ::-1]
    V = [P]
    NN = [N]
    FF = [T]
    base = len(P)
    s0 = 0
    if hem:
        for n in nb:
            i = np.arange(s0, s0 + n)
            p = P[i]
            nn = N[i]
            tg = U(np.roll(p, -1, 0) - np.roll(p, 1, 0))
            o = U(np.cross(tg, nn))
            # outward = away from the panel interior
            q = Q[i]
            mid = q + np.c_[*(np.roll(q, -1, 0) - np.roll(q, 1, 0)).T] * 0
            P2 = m.uv(p + o * 0.001)
            if contains_xy(inner, P2[:, 0], P2[:, 1]).mean() > 0.5:
                o = -o
            prof = [(ed * 0.72, -ed * 0.28, 0.72, 0.7), (ed, -ed, 1, 0.05), (ed, -hem, 1, 0)]
            last = i
            for a_, d_, wo, wn in prof:
                nv = p + o * a_ + nn * d_
                V.append(nv)
                NN.append(U(o * wo + nn * wn))
                cur = np.arange(base, base + n)
                base += n
                nx = np.roll(np.arange(n), -1)
                A = np.r_[np.c_[last, last[nx], cur], np.c_[last[nx], cur[nx], cur]]
                Vv = np.vstack(V)
                Nn = np.vstack(NN)
                fn = np.cross(Vv[A[:, 1]] - Vv[A[:, 0]], Vv[A[:, 2]] - Vv[A[:, 0]])
                fl = (fn * Nn[A].mean(1)).sum(1) < 0
                A[fl] = A[fl][:, ::-1]
                FF.append(A)
                last = cur
            s0 += n
    return add(name, mat, np.vstack(V), np.vstack(FF), np.vstack(NN), **k)


def frames(P, up, closed=False):
    P = np.asarray(P, float)
    t = U(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else U(np.gradient(P, axis=0))
    up = np.broadcast_to(np.asarray(up, float), P.shape)
    s = U(np.cross(t, up))
    return t, s, U(np.cross(s, t))


def sweep(name, mat, P, prof, up=(0, 0, 1), closed=False, cap=True, scale=None, ang=40, **k):
    """Sweep a closed profile [(side,up)] along P."""
    P = np.asarray(P, float)
    prof = np.asarray(prof, float)
    n, m = len(P), len(prof)
    _, s, u = frames(P, up, closed)
    sc = np.ones(n) if scale is None else np.asarray(scale)
    sc = sc.reshape(n, 1, -1) if sc.ndim > 1 else sc[:, None, None] * np.ones((1, 1, 2))
    V = (
        P[:, None] + s[:, None] * (prof[None, :, :1] * sc[..., :1]) + u[:, None] * (prof[None, :, 1:] * sc[..., 1:])
    ).reshape(-1, 3)
    F = []
    I = np.arange(n if closed else n - 1)[:, None]
    J = np.arange(m)[None]
    a = I * m + J
    b = I * m + (J + 1) % m
    c = ((I + 1) % n) * m + J
    d = ((I + 1) % n) * m + (J + 1) % m
    F = np.r_[np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[b.ravel(), d.ravel(), c.ravel()]]
    if cap and not closed:
        T = Delaunay(prof).simplices
        cen = prof[T].mean(1)
        T = T[contains_xy(Polygon(prof), cen[:, 0], cen[:, 1])]
        F = np.r_[F, T, T + (n - 1) * m]
    V = np.asarray(V)
    return add(name, mat, V, outward(V, F), ang=ang, **k)


def outward(V, F):
    """Orient a closed mesh outwards (consistent winding by flood fill is not needed for sweeps/lathes built here)."""
    import trimesh

    m = trimesh.Trimesh(V, F, process=False)
    m2 = trimesh.Trimesh(V, F, process=True)
    trimesh.repair.fix_normals(m2, multibody=True)
    from scipy.spatial import cKDTree

    F2 = m2.faces
    V2 = m2.vertices
    return cKDTree(V).query(V2)[1][F2]


def tube(name, mat, P, r, k=8, closed=False, **kw):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    P = np.asarray(P, float)
    t = U(np.gradient(P, axis=0))
    up = np.array([0, 0, 1.0]) if np.abs(t[:, 2]).max() < 0.93 else np.array([0.31, 0.95, 0.05])
    if np.abs((t * up).sum(1)).max() > 0.93:
        up = U(np.array([0.6, 0.35, 0.72]))
    return sweep(
        name,
        mat,
        P,
        np.c_[np.cos(a), np.sin(a)] * (r if np.isscalar(r) else 1),
        up,
        closed,
        scale=None if np.isscalar(r) else r,
        **kw,
    )


def lathe(name, mat, prof, c=(0, 0, 0), axis="y", k=32, ang=38, arc=(0, 2 * np.pi), **kw):
    """Revolve [(r,h)] about axis through c."""
    p = np.asarray(prof, float)
    full = abs(arc[1] - arc[0] - 2 * np.pi) < 1e-6
    a = np.linspace(*arc, k, endpoint=not full)
    m = len(p)
    n = len(a)
    X = np.stack(
        [p[None, :, 0] * np.cos(a)[:, None], p[None, :, 0] * np.sin(a)[:, None], np.tile(p[:, 1], (n, 1))], -1
    ).reshape(-1, 3)
    ax = (
        {
            "z": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "y": [[0, 0, 1], [1, 0, 0], [0, 1, 0]],
            "x": [[0, 1, 0], [0, 0, 1], [1, 0, 0]],
        }[axis]
        if isinstance(axis, str)
        else basis(axis)
    )
    V = X @ np.array(ax, float) + np.asarray(c)
    I = np.arange(n if full else n - 1)[:, None]
    J = np.arange(m - 1)[None]
    A = (I * m + J).ravel()
    B = (I * m + J + 1).ravel()
    C = (((I + 1) % n) * m + J).ravel()
    D = (((I + 1) % n) * m + J + 1).ravel()
    F = np.r_[np.c_[A, C, B], np.c_[B, C, D]]
    fa = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    return add(name, mat, V, F[fa > 1e-12], ang=ang, **kw)


def basis(z):
    z = U(np.asarray(z, float))
    x = U(np.cross([0, 0, 1.0] if abs(z[2]) < 0.9 else [1.0, 0, 0], z))
    return [x, np.cross(z, x), z]


def rbox(name, mat, c, s, r=0.01, seg=2, rot=None, taper=1.0, ang=50, **kw):
    """Rounded box centered at c, size s."""
    s = np.asarray(s, float) / 2
    r = min(r, *(s * 0.98))
    g = []
    for i in range(3):
        a = np.linspace(0, np.pi / 2, seg + 1)
        e = r * (1 - np.cos(a)) if r > 0 else np.array([0.0])
        g.append(
            np.unique(
                np.r_[
                    -s[i] + r - r * np.cos(np.linspace(0, np.pi / 2, seg + 1)),
                    s[i] - r + r * np.sin(np.linspace(0, np.pi / 2, seg + 1)),
                ].round(6)
            )
        )
    V = []
    F = []
    b = 0
    for i in range(3):
        j, k = [(1, 2), (2, 0), (0, 1)][i]
        for sg in (-1, 1):
            A, B = np.meshgrid(g[j], g[k], indexing="ij")
            q = np.zeros((A.size, 3))
            q[:, j] = A.ravel()
            q[:, k] = B.ravel()
            q[:, i] = sg * s[i]
            core = np.clip(q, -(s - r), s - r)
            d = q - core
            q = core + U(d) * r if r > 0 else q
            m, n = A.shape
            I, J = np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")
            a = (I * n + J).ravel()
            c1 = a + n
            f = np.r_[np.c_[a, c1, a + 1], np.c_[a + 1, c1, c1 + 1]]
            F.append((f if sg > 0 else f[:, ::-1]) + b)
            V.append(q)
            b += len(q)
    V = np.vstack(V)
    F = np.vstack(F)
    if taper != 1:
        V[:, :2] *= 1 + (taper - 1) * (V[:, 2:] + s[2]) / (2 * s[2])
    if rot is not None:
        V = V @ rotm(*rot).T
    fa = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    return add(name, mat, V + np.asarray(c), F[fa > 1e-12], ang=ang, **kw)


def rotm(rx=0, ry=0, rz=0):
    c, s = np.cos, np.sin
    rx, ry, rz = np.radians([rx, ry, rz])
    return (
        np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]])
        @ np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]])
        @ np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]])
    )


def extrude(name, mat, poly, h0, h1, axis="z", c=(0, 0, 0), hd=0.012, bev=0, **kw):
    """Prism from a shapely polygon (holes allowed)."""
    rs = [resample(r.coords, hd) for r in [poly.exterior, *poly.interiors]]
    Q = np.vstack(rs)
    T = Delaunay(Q).simplices
    cen = Q[T].mean(1)
    T = T[contains_xy(poly, cen[:, 0], cen[:, 1])]
    a = x2(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
    T = T[np.abs(a) > 1e-12]
    T = np.where((x2(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]) < 0)[:, None], T[:, ::-1], T)
    n = len(Q)
    V = np.r_[np.c_[Q, np.full(n, h0)], np.c_[Q, np.full(n, h1)]]
    F = [T[:, ::-1], T + n]
    s = 0
    for r in rs:
        m = len(r)
        i = np.arange(s, s + m)
        j = s + (np.arange(m) + 1) % m
        A = np.r_[np.c_[i, j, i + n], np.c_[j, j + n, i + n]]
        ar = np.dot(r[:, 0], np.roll(r[:, 1], -1)) - np.dot(r[:, 1], np.roll(r[:, 0], -1))
        hole = s > 0
        F.append(A if (ar > 0) != hole else A[:, ::-1])
        s += m
    P = {"z": [0, 1, 2], "y": [0, 2, 1], "x": [2, 0, 1]}[axis]
    V = V[:, P]
    F = np.vstack(F)
    if axis == "y":
        F = F[:, ::-1]
    return add(name, mat, V + np.asarray(c), F, **kw)


def pocket(name, mat, R, d, depth, shrink=0.9, lip=0.002, **k):
    """Recess behind a hole: walls plus a floor. R = 3D rim, d = inward direction."""
    R = np.asarray(R)
    c = R.mean(0)
    d = U(np.asarray(d, float))
    e = c + (R - c) * shrink
    fl = e - np.outer((e - c) @ d, d) * 0.8 + d * depth
    n = len(R)
    B = np.array(basis(d))
    q = (fl - c) @ B[:2].T
    T = Delaunay(q).simplices
    pg = Polygon(q).buffer(0)
    m = q[T].mean(1)
    T = T[contains_xy(pg, m[:, 0], m[:, 1])]
    V = np.vstack([R + d * lip, R + (fl - R) * 0.35 + d * depth * 0.35, fl])
    j = (np.arange(n) + 1) % n
    i = np.arange(n)
    F = []
    for r in (0, 1):
        F.append(
            np.r_[np.c_[i + r * n, j + r * n, i + (r + 1) * n], np.c_[j + r * n, j + (r + 1) * n, i + (r + 1) * n]]
        )
    fn = np.cross(V[T[:, 1] + 2 * n] - V[T[:, 0] + 2 * n], V[T[:, 2] + 2 * n] - V[T[:, 0] + 2 * n])
    T = np.where(((fn @ d) > 0)[:, None], T[:, ::-1], T) + 2 * n
    W = np.vstack(F)
    fn = np.cross(V[W[:, 1]] - V[W[:, 0]], V[W[:, 2]] - V[W[:, 0]])
    s = np.sign((fn * (c + d * depth * 0.5 - V[W[:, 0]])).sum())
    W = W if s > 0 else W[:, ::-1]
    return add(name, mat, V, np.r_[W, T], ang=30, **k)
