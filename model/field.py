"""Smooth implicit body surface fitted to measured 3D points (meters; +x front, +y car's left, z up)."""

import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline, splprep, splev
from scipy.linalg import solve


class RBF:
    """Triharmonic (r^3) smoothing interpolant; the fairest surface through the points."""

    def __init__(s, P, v, lam):
        n = len(P)
        s.P = P
        r = np.linalg.norm(P[:, None] - P[None], axis=2)
        K = r**3 + np.diag(lam * np.ones(n) if np.ndim(lam) == 0 else lam)  # smoothing on the diagonal
        Q = np.c_[np.ones(n), P]
        A = np.block([[K, Q], [Q.T, np.zeros((4, 4))]])
        w = np.linalg.solve(A, np.r_[v, np.zeros(4)])
        s.w = w[:n]
        s.c = w[n:]

    def __call__(s, X, grad=False):
        X = np.atleast_2d(X)
        f = np.empty(len(X))
        g = np.empty((len(X), 3)) if grad else None
        for i in range(0, len(X), 4000):
            x = X[i : i + 4000]
            d2 = np.maximum((x**2).sum(1)[:, None] + (s.P**2).sum(1)[None] - 2 * x @ s.P.T, 1e-14)
            r = np.sqrt(d2)
            f[i : i + 4000] = (d2 * r) @ s.w + s.c[0] + x @ s.c[1:]
            if grad:
                rw = 3 * r * s.w
                g[i : i + 4000] = x * rw.sum(1)[:, None] - rw @ s.P + s.c[1:]
        return (f, g) if grad else f


def fit(pts, normals, lam=2e-6, d=0.05):
    """pts: on-surface (n,3) for y>=0; normals: (m,6) point+unit normal. Mirrored about y=0."""
    P = np.array(pts, float)
    N = np.array(normals, float).reshape(-1, 6)
    lam = np.broadcast_to(lam, len(P)).astype(float)

    def mir(a, c):
        m = a.copy()
        m[:, 1] *= -1
        return np.r_[a, m[c]]

    keep = np.abs(P[:, 1]) > 1e-4
    on = mir(P, keep)
    out = N[:, :3] + d * N[:, 3:]
    inn = N[:, :3] - d * N[:, 3:]
    k2 = np.abs(out[:, 1]) > 1e-4
    k3 = np.abs(inn[:, 1]) > 1e-4
    A = np.r_[on, mir(out, k2), mir(inn, k3)]
    v = np.r_[np.zeros(len(on)), d * np.ones(len(out) + k2.sum()), -d * np.ones(len(inn) + k3.sum())]
    # drop near-duplicate centers
    _, u = np.unique(np.round(A / 1.5e-3), axis=0, return_index=True)
    A, v = A[u], v[u]
    from scipy.spatial import cKDTree

    l = lam[cKDTree(P).query(np.c_[A[:, 0], np.abs(A[:, 1]), A[:, 2]])[1]]
    return RBF(A, v, np.where(v == 0, l, l * 30))


def crv(pts, n=60, s=0, closed=False, k=3):
    """Smooth curve through points, evenly spaced by arc length."""
    p = np.array(pts, float)
    if closed:
        p = np.r_[p, p[:1]]
    k = min(k, len(p) - 1)
    tck, _ = splprep(p.T, s=s, per=closed, k=k)
    u = np.linspace(0, 1, 2000)
    q = np.array(splev(u, tck)).T
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    t = np.interp(np.linspace(0, L[-1], n), L, u)
    return np.array(splev(t, tck)).T


def poly(*segs, h=0.012):
    """Join curve segments (each a point list; smooth inside, corner between) into one closed ring."""
    out = []
    for sg in segs:
        sg = np.array(sg, float)
        L = np.linalg.norm(np.diff(sg, axis=0), axis=1).sum()
        q = crv(sg, max(2, int(L / h) + 1)) if len(sg) > 2 else np.linspace(sg[0], sg[-1], max(2, int(L / h) + 1))
        out.append(q[:-1] if len(out) < len(segs) else q)
    r = np.vstack(out)
    d = np.linalg.norm(np.diff(np.r_[r, r[:1]], axis=0), axis=1)
    return r[d > 1e-5]


def solve_ray(f, O, D, t0, t1, n=28):
    """Outermost root of f along O+tD (searching from t1 inwards)."""
    t = np.linspace(t1, t0, n)
    N = len(O)
    V = np.stack([f(O + D * ti) for ti in t], 1)
    s = (V[:, :-1] > 0) & (V[:, 1:] <= 0)
    ok = s.any(1)
    i = np.where(ok, s.argmax(1), 0)
    a = t[i]
    b = t[i + 1]
    fa = V[np.arange(N), i]
    fb = V[np.arange(N), i + 1]
    for _ in range(7):
        m = np.where(np.abs(fb - fa) > 1e-15, a - fa * (b - a) / np.where(fb - fa == 0, 1, fb - fa), (a + b) / 2)
        m = np.clip(m, np.minimum(a, b), np.maximum(a, b))
        fm = f(O + D * m[:, None])
        l = fm > 0
        # Illinois regula falsi keeps the bracket and converges fast
        fb = np.where(l, fb * 0.5, fm)
        b = np.where(l, b, m)
        fa2 = np.where(l, fm, fa * 0.5)
        a = np.where(l, m, a)
        fa = fa2
    P = O + D * m[:, None]
    return P, ok
