"""Exterior panels of both bodies, cut along the measured shut lines."""

import sys, pickle
from body_def import *
import mk
from mk import *

SY = lambda P: np.r_[P, (P * [1, -1, 1])[::-1]]  # half outline (centre to centre) -> full


def onto(b, m, pts, **k):  # measured 3D points pushed onto the surface
    q = Cut(b)._c(m.uv(np.array(pts, float)), **k)
    O, D = m.ray(q)
    return solve_ray(b, O, D, *m.t)[0]


def arc(cx, r, a0, a1, n=40):
    a = np.radians(np.linspace(a0, a1, n))
    return np.c_[cx + r * np.cos(a), 0.325 + r * np.sin(a)]


NM = FCYL(1.25)
RM = FCYL(-1.2, -1.0)
RS = FCYL(-1.2, -1.0, 0.45)
LU = [
    (2.2, 0.50, 0.668),
    (2.1, 0.565, 0.69),
    (2.0, 0.68, 0.72),
    (1.9, 0.76, 0.74),
    (1.8, 0.805, 0.75),
    (1.72, 0.83, 0.756),
    (1.668, 0.845, 0.757),
]
LL = [
    (1.668, 0.845, 0.757),
    (1.70, 0.862, 0.735),
    (1.8, 0.86, 0.69),
    (1.9, 0.845, 0.66),
    (2.0, 0.80, 0.635),
    (2.1, 0.67, 0.605),
    (2.17, 0.545, 0.59),
]
WO = [
    (0.40, 0.705),
    (0.47, 0.67),
    (0.515, 0.625),
    (0.53, 0.588),
    (0.50, 0.53),
    (0.45, 0.452),
    (0.40, 0.408),
    (0.3, 0.385),
    (0.15, 0.366),
    (0, 0.352),
]
WI = [
    (0.345, 0.700),
    (0.39, 0.692),
    (0.45, 0.657),
    (0.49, 0.62),
    (0.502, 0.59),
    (0.487, 0.548),
    (0.448, 0.478),
    (0.41, 0.43),
    (0.36, 0.410),
    (0.2, 0.390),
    (0, 0.372),
]
FENDER_DOOR = [(0.80, 0.95), (0.835, 0.88), (0.845, 0.77), (0.845, 0.65), (0.835, 0.5), (0.825, 0.4), (0.805, 0.28)]


def seal(b, m, poly, name="seal", d=-0.013, w=0.011):
    r = poly.buffer(w).difference(poly.buffer(-w))
    panel(
        name,
        "under",
        b,
        m,
        r if isinstance(r, Polygon) else max(r.geoms, key=lambda g: g.area),
        h=0.05,
        hb=0.03,
        off=d,
        gap=0,
        hem=0,
    )


def P_(name, mat, b, m, R, holes=(), **k):
    p = R if isinstance(R, Polygon) else polyof(m, R)
    for h in holes:
        p = p.difference(h if isinstance(h, Polygon) else polyof(m, h))
    if not isinstance(p, Polygon):
        p = max(p.geoms, key=lambda g: g.area)
    if mat == "paint":
        seal(b, m, p)
    return panel(name, mat, b, m, p, **k), p


def near(c, p):
    return int(np.argmin(np.linalg.norm(c - np.asarray(p), axis=1)))


def seat(b, p, n, ax, R, clear=0.010):
    """Depth below p at which a ring of radius R about ax is covered by at least clear everywhere."""
    a = np.linspace(0, 2 * np.pi, 25)
    c = np.array(basis(ax))
    r = (np.c_[np.cos(a), np.sin(a)] * R) @ c[:2]
    for d in np.arange(0.01, 0.12, 0.002):
        if (-b(p - n * d + r)).min() >= clear:
            return p - n * d
    raise ValueError("no seat")


def front(b):
    c = Cut(b)
    hs = c.T(
        [
            (1.822, 0.762),
            (1.7, 0.78),
            (1.5, 0.793),
            (1.3, 0.797),
            (1.1, 0.79),
            (1.03, 0.772),
            (0.95, 0.742),
            (0.915, 0.733),
        ]
    )
    hf = c.T(
        [
            (1.822, 0.762),
            (1.86, 0.745),
            (1.95, 0.66),
            (2.03, 0.565),
            (2.085, 0.48),
            (2.112, 0.39),
            (2.13, 0.29),
            (2.147, 0.15),
            (2.152, 0),
        ]
    )
    hr = c.T([(0.915, 0.733), (0.985, 0.675), (1.03, 0.55), (1.062, 0.3), (1.074, 0)])
    P_("hood", "paint", b, TOP, SY(ring(hf[::-1], hs, hr)), h=0.032)
    lu, ll = onto(b, NM, LU), onto(b, NM, LL)
    door = c.S(FENDER_DOOR)
    i = near(lu, (1.80, 0.805, 0.75))
    j = near(ll, (1.785, 0.862, 0.695))
    seam = c.S([(1.785, 0.693), (1.755, 0.63), (1.72, 0.595), (1.64, 0.578)])
    A = c.S(arc(1.3625, 0.38, 41.5, 184))
    P_(
        "fender",
        "paint",
        b,
        SIDE,
        ring(
            hs[::-1],
            np.array([hs[0], lu[i]]),
            lu[i:],
            ll[:j],
            seam,
            A,
            c.S([(0.984, 0.298), (0.805, 0.285)]),
            door[::-1],
            np.array([door[0], hs[-1]]),
        ),
        h=0.03,
        side=1,
    )
    # lamp: lens, bowl, projector, light ring
    lamp = polyof(NM, ring(lu, ll))
    panel("headlight_lens", "lens", b, NM, lamp, h=0.03, off=-0.001, gap=0.003, hem=0.004, side=1)
    panel("headlight_bowl", "lampdark", b, NM, lamp, h=0.03, off=-0.105, gap=0.004, hem=-0.102, side=1)

    def at(y, z, d=0, x=None):
        p = c.F([(y, z), (y + 1e-4, z)])[0]
        n = b.grad(p[None])[0]
        return p + n * d, n

    p, n = at(0.700, 0.676)
    ax = U(np.array([1.0, 0, 0]) + n * [1, 1, 0] * 0.9)
    p = seat(b, p, n, ax, 0.051) - ax * 0.012
    print("lamp ring depth", round(float(-b(p[None])[0]), 3))
    lathe(
        "headlight_projector",
        "chrome",
        [(0.034, -0.030), (0.036, 0.004), (0.0325, 0.010), (0.031, 0.002)],
        p,
        ax,
        32,
        side=1,
    )
    lathe(
        "headlight_eye",
        "glassball",
        [(0, 0.016), (0.010, 0.0152), (0.020, 0.012), (0.028, 0.005), (0.031, -0.004)],
        p,
        ax,
        28,
        side=1,
    )
    a = np.radians(np.linspace(-165, 165, 44))
    B = np.array(basis(ax))
    tube("drl_ring", "drl", p + (np.c_[np.cos(a), np.sin(a)] * 0.0465) @ B[:2] + ax * 0.012, 0.0046, 8, side=1)
    lathe(
        "drl_seat",
        "chromedark",
        [(0.036, -0.004), (0.041, 0.002), (0.0415, 0.007), (0.052, 0.007), (0.0535, 0.001), (0.0535, -0.03)],
        p,
        ax,
        40,
        side=1,
    )
    p2, n2 = at(0.605, 0.655)
    p2 = seat(b, p2, n2, ax, 0.024) - ax * 0.006
    lathe("headlight_inner", "chrome", [(0.020, -0.02), (0.022, 0.004), (0.019, 0.007), (0.018, 0)], p2, ax, 24, side=1)
    lathe("headlight_eye2", "glassball", [(0, 0.009), (0.010, 0.007), (0.018, -0.002)], p2, ax, 20, side=1)
    bl = onto(b, NM, [(x, y, z + 0.014) for x, y, z in LL[1:]])
    bl = bl - b.grad(bl) * 0.012
    w = np.linspace(0.35, 1, len(bl))
    sweep(
        "headlight_blade",
        "wing",
        bl,
        [(-0.010, -0.004), (0.010, -0.0025), (0.010, 0.0025), (-0.010, 0.004)],
        up=(0, 0, 1),
        scale=np.c_[w, w],
        side=1,
    )
    return dict(hf=hf, hs=hs, lu=lu, ll=ll, i=i, j=j, seam=seam, door=door, lamp=lamp, at=at, c=c)


def nose(b, F, kind):
    c, lu, ll = F["c"], F["lu"], F["ll"]
    W = c.F(WO)
    top = c.F([(0, 0.7035), (0.2, 0.703), (0.34, 0.702), (0.40, 0.705)])
    grille = ring(top, W)
    lo = c.F([(0, 0.236), (0.3, 0.236), (0.6, 0.238), (0.72, 0.242)])
    low = onto(
        b,
        NM,
        [
            (2.246, 0, 0.238),
            (2.21, 0.35, 0.238),
            (2.13, 0.58, 0.238),
            (2.0, 0.73, 0.240),
            (1.86, 0.81, 0.244),
            (1.738, 0.845, 0.250),
        ],
    )
    out = ring(
        F["hf"][::-1],
        np.array([F["hf"][0], lu[F["i"]]]),
        lu[: F["i"]][::-1],
        np.array([lu[0], ll[-1]]),
        ll[F["j"] :][::-1],
        F["seam"],
        c.S(arc(1.3625, 0.38, 41, -11.3)),
        low[::-1],
    )
    holes = [SY(grille)]
    if kind == "fb":
        sl = c.F(
            [
                (0, 0.334),
                (0.30, 0.334),
                (0.42, 0.341),
                (0.475, 0.339),
                (0.462, 0.318),
                (0.42, 0.304),
                (0.30, 0.300),
                (0, 0.300),
            ]
        )
        holes.append(SY(sl))
        recess = [SY(sl)]
    else:
        sl = c.F([(0, 0.338), (0.34, 0.338), (0.40, 0.330), (0.41, 0.312), (0.38, 0.294), (0, 0.290)])
        v = onto(
            b,
            NM,
            [(2.205, 0.49, 0.383), (2.13, 0.65, 0.374), (2.04, 0.75, 0.360), (1.96, 0.80, 0.335), (1.93, 0.815, 0.300)],
        )
        v2 = onto(
            b,
            NM,
            [
                (1.93, 0.815, 0.300),
                (2.00, 0.775, 0.285),
                (2.12, 0.62, 0.286),
                (2.18, 0.52, 0.296),
                (2.205, 0.49, 0.383),
            ],
        )
        vent = ring(v, v2)
        recess = [SY(sl), vent, vent * [1, -1, 1]]
        holes += recess
    bp, _ = P_("bumper_front", "paint", b, NM, SY(out), holes, h=0.026, hb=0.013)
    for q in recess:
        pocket(
            "intake",
            "trim",
            q[::2],
            (-1, -0.55 * np.sign(q[:, 1].mean()) if abs(q[:, 1].mean()) > 0.2 else 0, 0),
            0.06,
            0.92,
        )
    if kind == "sd":
        for s in (1, -1):
            ln = onto(
                b, NM, [(1.955, 0.80, 0.302), (2.00, 0.775, 0.291), (2.12, 0.62, 0.291), (2.18, 0.525, 0.300)]
            ) * [1, s, 1]
            tube("bumper_chrome", "chrome", ln + b.grad(ln) * 0.002, 0.0048, 8)
    # wing (chrome blade round the grille) lofted between its two measured edges
    o = c.F(WO)
    i = c.F(WI)
    n = 70
    rs = lambda q: np.array([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(q)), q[:, k]) for k in range(3)]).T
    arcp = lambda q: q[
        np.searchsorted(
            (L := np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]), np.linspace(0, L[-1], n)
        ).clip(0, len(q) - 1)
    ]
    o, i = arcp(o), arcp(i)
    N = b.grad(o)
    tp = ss(0, 0.12, np.linspace(0, 1, n))[:, None]
    rows = [
        o - N * 0.012,
        o + N * 0.0015,
        o * 0.62 + i * 0.38 + N * (0.004 + 0.007 * tp),
        o * 0.42 + i * 0.58 + N * (0.002 + 0.006 * tp),
        i - N * 0.014,
        i - N * 0.045,
    ]
    G = np.stack(rows, 1)
    G = np.r_[G, (G * [1, -1, 1])[::-1][1:]]
    m, k = G.shape[:2]
    V = G.reshape(-1, 3)
    I, J = np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing="ij")
    a = (I * k + J).ravel()
    f = np.r_[np.c_[a, a + k, a + 1], np.c_[a + 1, a + k, a + k + 1]]
    fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    s = np.sign((fn[len(f) // 4] * N[n // 2]).sum())
    add("wing", "wing", V, f if s > 0 else f[:, ::-1], ang=50)
    # grille: dark back plate and an offset pattern of small tapered bars
    gp = polyof(NM, SY(ring(c.F([(0, 0.7035), (0.2, 0.703), (0.345, 0.70)]), c.F(WI))))
    panel("grille_back", "under", b, NM, gp.buffer(0.012), h=0.06, off=-0.075, gap=0, hem=0)
    dy, dz, wd, ht = (0.0385, 0.0205, 0.030, 0.0105) if kind == "fb" else (0.078, 0.0215, 0.068, 0.0085)
    V = []
    FF = []
    cnt = 0
    g2 = gp.buffer(-0.009)
    for r, z in enumerate(np.arange(0.380, 0.70, dz)):
        for y in np.arange(-0.52, 0.53, dy) + (r % 2) * dy / 2:
            for w, h_ in ((wd, ht), (0.0045, dz)):
                y0 = y if w == wd else y + dy / 2 - dy / 2
                z0 = z if w == wd else z + dz / 2
                qs = np.array(
                    [
                        (y0 - w / 2, z0),
                        (y0 - w * 0.32, z0 + h_ / 2),
                        (y0 + w * 0.32, z0 + h_ / 2),
                        (y0 + w / 2, z0),
                        (y0 + w * 0.32, z0 - h_ / 2),
                        (y0 - w * 0.32, z0 - h_ / 2),
                    ]
                )
                x = c_x(b, np.abs(y0), z0)
                uv = NM.uv(np.c_[np.full(6, x), qs])
                if not contains_xy(g2, uv[:, 0], uv[:, 1]).all():
                    continue
                fr = np.c_[np.full(6, x - 0.036), y0 + (qs[:, 0] - y0) * 0.8, z0 + (qs[:, 1] - z0) * 0.55]
                bk = np.c_[np.full(6, x - 0.062), qs]
                if w != wd:
                    fr[:, 0] -= 0.010
                V += [fr, bk]
                e = np.arange(6)
                nx = (e + 1) % 6
                FF.append(
                    np.r_[[(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 5, 4)], np.c_[e, nx, e + 6], np.c_[nx, nx + 6, e + 6]]
                    + cnt
                )
                cnt += 12
    V = np.vstack(V)
    FF = np.vstack(FF)
    fn = np.cross(V[FF[:, 1]] - V[FF[:, 0]], V[FF[:, 2]] - V[FF[:, 0]])
    m0 = fn[0, 0]
    add("grille", "grille", V, FF if m0 > 0 else FF[:, ::-1], ang=20)
    x = c_x(b, 0, 0.61)
    [
        (
            lathe(
                "badge_front",
                mt,
                [(r * 1.24, h + (0 if h > -0.01 else -0.03)) for r, h in q],
                (x - 0.006, 0, 0.608),
                (1, 0, 0.02),
                56,
                ang=60,
            ),
            scale_last((1, 1, 0.80), (x, 0, 0.608)),
        )
        for mt, q in BADGE
    ]
    plate("front", c_x(b, 0, 0.46) + 0.012, 0.465, 1)
    # lower lip
    lip = onto(
        b,
        NM,
        [
            (2.246, 0, 0.238),
            (2.21, 0.35, 0.238),
            (2.13, 0.58, 0.238),
            (2.0, 0.73, 0.240),
            (1.86, 0.81, 0.244),
            (1.738, 0.845, 0.250),
        ],
    )
    lip = np.r_[lip, (lip * [1, -1, 1])[::-1][1:]]
    sweep(
        "lip_front",
        "trim",
        lip - b.grad(lip) * [1, 1, 0] * 0.02,
        [(-0.03, 0.006), (0.012, 0.004), (0.016, -0.006), (0.008, -0.022), (-0.05, -0.030)] if 1 else 0,
        up=(0, 0, 1),
        ang=30,
    )


def c_x(b, y, z):
    return solve_ray(b, np.array([[1.3, y, z]]), np.array([[1.0, 0, 0]]), 0.2, 1.1)[0][0, 0]


def r_x(b, y, z):
    return solve_ray(b, np.array([[-1.35, y, z]]), np.array([[-1.0, 0, 0]]), 0.03, 1.15)[0][0, 0]


def scale_last(s, c):
    d = mk.PARTS[-1]
    c = np.array(c)
    d["v"] = (d["v"] - c) * s + c
    d["n"] = U(d["n"] / np.array(s))


# plain oval: satin dish in a bright ring, no emblem
BADGE = (
    ("badge", [(0, 0.0050), (0.020, 0.0047), (0.036, 0.0036), (0.047, 0.0018), (0.0515, 0.0008)]),
    (
        "chrome",
        [
            (0.0505, 0.0006),
            (0.0515, 0.0052),
            (0.0535, 0.0082),
            (0.0560, 0.0092),
            (0.0585, 0.0082),
            (0.0602, 0.0052),
            (0.0608, 0.0010),
            (0.0608, -0.012),
        ],
    ),
)


def plate(nm, x, z, s):
    rbox(f"plate_{nm}", "plate", (x, 0, z), (0.008, 0.33, 0.14), 0.004, 1)
    rbox(f"plate_{nm}_face", "plateface", (x + 0.0045 * s, 0, z), (0.001, 0.318, 0.128), 0, 1)


UPg = dict(
    fb=[
        (0.69, 0.967),
        (0.6, 1.025),
        (0.5, 1.09),
        (0.4, 1.145),
        (0.3, 1.19),
        (0.2, 1.235),
        (0.1, 1.265),
        (0, 1.29),
        (-0.1, 1.305),
        (-0.2, 1.317),
        (-0.35, 1.318),
        (-0.5, 1.31),
        (-0.7, 1.29),
        (-0.9, 1.262),
        (-1.0, 1.245),
        (-1.08, 1.22),
        (-1.135, 1.185),
    ],
    sd=[
        (0.69, 0.975),
        (0.6, 1.03),
        (0.5, 1.095),
        (0.4, 1.15),
        (0.3, 1.20),
        (0.2, 1.24),
        (0.1, 1.275),
        (0, 1.302),
        (-0.1, 1.322),
        (-0.2, 1.334),
        (-0.4, 1.342),
        (-0.6, 1.339),
        (-0.8, 1.319),
        (-1.0, 1.288),
        (-1.15, 1.247),
        (-1.28, 1.192),
        (-1.318, 1.165),
    ],
)
U_ = dict(
    fb=[
        (0.79, 0.95),
        (0.7, 1.01),
        (0.6, 1.07),
        (0.5, 1.125),
        (0.4, 1.175),
        (0.3, 1.215),
        (0.2, 1.255),
        (0.1, 1.285),
        (0, 1.312),
        (-0.1, 1.33),
        (-0.2, 1.34),
        (-0.35, 1.341),
        (-0.5, 1.333),
        (-0.7, 1.312),
        (-0.9, 1.284),
        (-1.0, 1.266),
        (-1.08, 1.244),
        (-1.14, 1.220),
        (-1.18, 1.195),
    ],
    sd=[
        (0.79, 0.955),
        (0.7, 1.018),
        (0.6, 1.075),
        (0.5, 1.13),
        (0.4, 1.18),
        (0.3, 1.225),
        (0.2, 1.265),
        (0.1, 1.298),
        (0, 1.325),
        (-0.1, 1.345),
        (-0.2, 1.357),
        (-0.4, 1.365),
        (-0.6, 1.363),
        (-0.8, 1.342),
        (-1.0, 1.311),
        (-1.2, 1.255),
        (-1.33, 1.205),
        (-1.358, 1.170),
    ],
)
L_ = dict(
    fb=[
        (0.79, 0.95),
        (0.7, 0.965),
        (0.55, 0.973),
        (0.4, 0.978),
        (0.2, 0.985),
        (0, 0.992),
        (-0.2, 0.999),
        (-0.4, 1.007),
        (-0.6, 1.019),
        (-0.8, 1.035),
        (-0.9, 1.050),
        (-1.0, 1.080),
        (-1.1, 1.137),
        (-1.18, 1.195),
    ],
    sd=[
        (0.79, 0.955),
        (0.6, 0.965),
        (0.3, 0.98),
        (0, 0.997),
        (-0.3, 1.01),
        (-0.6, 1.03),
        (-0.9, 1.045),
        (-1.0, 1.052),
        (-1.15, 1.068),
        (-1.28, 1.090),
        (-1.335, 1.120),
        (-1.358, 1.170),
    ],
)
BCUT = [(-0.30, 1.008), (-0.27, 0.9), (-0.245, 0.77), (-0.235, 0.6), (-0.21, 0.45), (-0.192, 0.38), (-0.205, 0.309)]
BOT = [(0.805, 0.282), (0.4, 0.286), (0, 0.296), (-0.2, 0.303)]
RDR = dict(
    fb=[
        (-1.18, 1.195),
        (-1.25, 1.125),
        (-1.283, 1.07),
        (-1.286, 1.02),
        (-1.265, 0.965),
        (-1.20, 0.86),
        (-1.1, 0.70),
        (-0.99, 0.52),
        (-0.86, 0.312),
    ],
    sd=[
        (-1.358, 1.170),
        (-1.335, 1.115),
        (-1.305, 1.06),
        (-1.275, 0.99),
        (-1.2, 0.86),
        (-1.1, 0.70),
        (-1.0, 0.535),
        (-0.865, 0.315),
    ],
)
cup = lambda x, z: np.stack(
    np.meshgrid(np.linspace(x - 0.125, x + 0.125, 26), np.linspace(z - 0.042, z + 0.042, 11)), -1
).reshape(-1, 2)


def body_side(b, kind, F):
    c = F["c"] = Cut(b)
    up, lo = c.S(U_[kind]), c.S(L_[kind])
    door = c.S(FENDER_DOOR)
    bc = c.S(BCUT)
    bot = c.S(BOT)
    rd = c.S(RDR[kind])
    botr = c.S([(-0.205, 0.303), (-0.5, 0.309), (-0.86, 0.313)])
    k = near(lo, c.S([(-0.30, 1.005), (-0.301, 1.005)])[0])
    dr = -1.0
    P_(
        "door_front",
        "paint",
        b,
        SIDE,
        ring(np.array([door[0], lo[0]]), lo[:k], bc, bot[::-1], door[::-1]),
        h=0.032,
        side=1,
        feats=cup(-0.10, 0.845),
    )
    P_("door_rear", "paint", b, SIDE, ring(lo[k:], rd, botr[::-1], bc[::-1]), h=0.032, side=1, feats=cup(-1.0, 0.875))
    P_(
        "sill",
        "paint",
        b,
        SIDE,
        ring(
            c.S(
                [
                    (0.805, 0.278),
                    (0.4, 0.282),
                    (0, 0.292),
                    (-0.2, 0.299),
                    (-0.5, 0.305),
                    (-0.86, 0.309),
                    (-0.982, 0.309),
                ]
            ),
            c.S(arc(-1.3625, 0.38, -2.5, -16)),
            c.S([(-0.996, 0.222), (-0.5, 0.212), (0, 0.206), (0.5, 0.206), (0.995, 0.212)]),
            c.S(arc(1.3625, 0.38, 197, 183)),
            c.S([(0.983, 0.294), (0.805, 0.278)]),
        ),
        h=0.04,
        side=1,
    )
    # glass, black frames, mouldings
    gu = c.S(UPg[kind])
    lift = lambda p, d: [(x, z + d) for x, z in p]
    gl = c.S(lift(L_[kind][:-1], 0.011))
    dlo = polyof(SIDE, ring(up, lo))

    def clip(x0, x1):  # vertical dividers, slightly raked like the measured ones
        return Polygon([(x0[0], x0[1]), (x1[0], x1[1]), (x1[2], x1[3]), (x0[2], x0[3])])

    gd = polyof(SIDE, ring(gu, gl)).intersection(dlo.buffer(-0.012))
    if kind == "fb":
        cuts = [
            clip((3, 1.5, 3, 0.8), (-0.297, 1.36, -0.175, 0.96)),
            clip((-0.468, 1.36, -0.392, 0.94), (-0.997, 1.29, -0.945, 1.03)),
            clip((-1.010, 1.29, -0.972, 1.03), (-2, 1.5, -2, 0.8)),
        ]
    else:
        cuts = [
            clip((3, 1.5, 3, 0.8), (-0.297, 1.38, -0.185, 0.98)),
            clip((-0.468, 1.38, -0.40, 0.96), (-1.088, 1.33, -1.045, 1.02)),
            clip((-1.103, 1.33, -1.060, 1.02), (-2, 1.5, -2, 0.8)),
        ]
    gs = []
    for q, nm in zip(cuts, ("glass_door_front", "glass_door_rear", "glass_quarter")):
        g = gd.intersection(q).buffer(-0.006).buffer(0.006)
        g = g if isinstance(g, Polygon) else max(g.geoms, key=lambda t: t.area)
        gs.append(g)
        panel(
            nm, "glass" if "front" in nm else "glassdark", b, SIDE, g, h=0.05, off=-0.007, gap=0.0008, hem=0.003, side=1
        )
    fr = dlo
    for g in gs:
        fr = fr.difference(g)
    panel("dlo_frame", "black", b, SIDE, fr, h=0.04, hb=0.014, off=-0.004, gap=0.0005, hem=0.012, side=1)
    e = ring(up, lo)
    e = e[::2]
    N = b.grad(e)
    sweep(
        "dlo_trim",
        "dlotrim",
        e + N * 0.001,
        [(-0.0062, -0.004), (-0.0062, 0.0008), (-0.0035, 0.0036), (0.0035, 0.0036), (0.0062, 0.0008), (0.0062, -0.004)],
        up=N,
        closed=True,
        side=1,
    )
    return dict(up=up, lo=lo, rd=rd, c=c)


def windshield(b, c):
    e = c.T([(0.905, 0.712), (0.8, 0.698), (0.7, 0.683), (0.51, 0.648), (0.35, 0.62), (0.235, 0.60), (0.175, 0.585)])
    t = c.T([(0.175, 0.585), (0.152, 0.55), (0.178, 0.40), (0.207, 0.2), (0.217, 0)])
    bt = c.T([(0.905, 0.712), (0.965, 0.66), (1.005, 0.5), (1.03, 0.25), (1.036, 0)])
    g = polyof(TOP, SY(ring(t[::-1], e[::-1], bt)))
    panel("windshield", "glass", b, TOP, g, h=0.06, off=-0.003, gap=0.004, hem=0.004)
    ins = g.buffer(-0.034)
    panel("windshield_frit", "frit", b, TOP, g.difference(ins), h=0.05, off=-0.0045, gap=0.0045, hem=0)
    # cowl between hood and glass
    hr = c.T([(0.915, 0.733), (0.985, 0.675), (1.03, 0.55), (1.062, 0.3), (1.074, 0)])
    cw = polyof(TOP, SY(ring(hr[::-1], bt)))
    panel("cowl", "trim", b, TOP, cw.buffer(0.03), h=0.05, off=-0.024, gap=0, hem=0)
    for y0, y1, xa, xb in ((-0.60, 0.02, 1.010, 0.995), (0.62, 0.12, 0.985, 1.010)):  # wiper arms at rest
        w = c.T([(xa, y0), ((xa + xb) / 2 + 0.012, (y0 + y1) / 2), (xb, y1)])
        w = w + [0, 0, 0.012]
        sweep("wiper", "trim", w, [(-0.007, -0.004), (0.007, -0.004), (0.004, 0.006), (-0.004, 0.006)], up=(0, 0, 1))
    return dict(edge=e, top=t)


def roof(b, c, W, kind, rear):
    dit = c.T(DITCH[kind])
    t = c.T([(0.140, 0.583), (0.128, 0.54), (0.155, 0.40), (0.185, 0.2), (0.195, 0)])
    j = np.array([t[0], dit[0]])
    p = polyof(TOP, SY(ring(t[::-1], dit, rear)))
    sr = Polygon([(-0.425, -0.405), (0.095, -0.405), (0.095, 0.405), (-0.425, 0.405)]).buffer(-0.05).buffer(0.05)
    P_("roof", "paint", b, TOP, p.difference(sr), h=0.04)
    panel("sunroof", "glassdark", b, TOP, sr, h=0.06, off=-0.001, gap=0.004, hem=0.01)
    seal(b, TOP, sr)
    d = np.r_[dit]
    N = b.grad(d)
    sweep(
        "roof_ditch",
        "trim",
        d - N * 0.0035,
        [(-0.006, -0.003), (0.006, -0.003), (0.005, 0.002), (-0.005, 0.002)],
        up=N,
        side=1,
    )
    fin = [(0, 0), (0.0, 0.012), (-0.05, 0.050), (-0.085, 0.060), (-0.105, 0.058), (-0.112, 0.030), (-0.118, 0)]
    x0 = -1.02 if kind == "fb" else -1.03
    z0 = b.cen(x0) if x0 > -0.5 else c.T([(x0, 0), (x0 - 1e-3, 0)])[0][2]
    n = 9
    V = []
    for i, w in enumerate(np.linspace(-1, 1, n)):
        s = np.sqrt(max(0, 1 - w * w))
        V.append([(x0 + x * (0.55 + 0.45 * s), w * 0.026 * (1 - 0.75 * z / 0.06), z0 - 0.004 + z * s) for x, z in fin])
    V = np.array(V).reshape(-1, 3)
    m = len(fin)
    I, J = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (I * m + J).ravel()
    f = np.r_[np.c_[a, a + 1, a + m], np.c_[a + 1, a + m + 1, a + m]]
    f = f[np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1) > 1e-10]
    add("antenna_fin", "paint", V, f, ang=60)
    return dit


DITCH = dict(
    fb=[
        (0.140, 0.583),
        (0.05, 0.592),
        (-0.1, 0.583),
        (-0.3, 0.566),
        (-0.5, 0.553),
        (-0.75, 0.541),
        (-1.0, 0.530),
        (-1.25, 0.507),
        (-1.285, 0.502),
    ],
    sd=[
        (0.140, 0.583),
        (0.05, 0.592),
        (-0.1, 0.578),
        (-0.3, 0.558),
        (-0.5, 0.543),
        (-0.7, 0.532),
        (-0.9, 0.534),
        (-1.0, 0.54),
        (-1.25, 0.557),
        (-1.33, 0.565),
    ],
)


def handle(b, x, z, s=1):
    """Pull handle: grab bar standing off a shallow cup."""
    c = Cut(b)
    p = c.S([(x - 0.108, z - 0.004), (x, z), (x + 0.108, z + 0.004)])
    N = b.grad(p)
    t = np.linspace(-1, 1, len(p))
    w = np.sqrt(np.clip(1 - t**6, 0, 1))
    sweep(
        "door_handle",
        "paint",
        p + N * (0.006 + 0.016 * (1 - t**4))[:, None],
        [
            (-0.015, -0.004),
            (-0.0175, 0.001),
            (-0.013, 0.007),
            (0, 0.0095),
            (0.013, 0.007),
            (0.0175, 0.001),
            (0.015, -0.004),
        ],
        up=N,
        scale=np.c_[w * 0.9 + 0.1, w * 0.9 + 0.1],
        side=1,
        ang=60,
    )


def mirror(b):
    # shell: superellipse sections from the stalk outwards
    n = 15
    V = []
    k = 26
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    for t in np.linspace(0, 1, n):
        y = 0.835 + 0.185 * t
        r = np.sqrt(np.clip(1 - (max(t - 0.45, 0) / 0.55) ** 2.6, 0, 1)) * (0.62 + 0.38 * ss(0, 0.4, t))
        zc = 1.036 + 0.012 * t
        xc = 0.455 - 0.030 * t
        X = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.8 * 0.088 * r
        Z = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.8 * 0.062 * r
        X = np.where(X < 0, X * 0.55, X * 1.12)
        V.append(np.c_[xc + X, np.full(k, y), zc + Z])
    V = np.vstack(V)
    I, J = np.meshgrid(np.arange(n - 1), np.arange(k), indexing="ij")
    a_ = (I * k + J).ravel()
    b_ = (I * k + (J + 1) % k).ravel()
    f = np.r_[np.c_[a_, a_ + k, b_], np.c_[b_, a_ + k, b_ + k]]
    f = f[np.linalg.norm(np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), axis=1) > 1e-10]
    fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    ce = V.mean(0)
    f = f if ((V[f[:, 0]] - ce) * fn).sum() > 0 else f[:, ::-1]
    add("mirror_shell", "paint", V, f, ang=70, side=1)
    lathe(
        "mirror_glass",
        "mirrorglass",
        [(0, 0), (0.056, 0), (0.060, -0.004)],
        (0.405, 0.928, 1.040),
        (-1, 0, 0),
        28,
        side=1,
    )
    scale_last((1, 1.38, 0.80), (0.405, 0.928, 1.040))
    p = np.array([(0.575, 0.90, 1.045), (0.565, 0.955, 1.047), (0.535, 0.992, 1.049), (0.50, 1.010, 1.049)])
    tube("mirror_indicator", "amberlens", crv(p - [0.045, 0, 0], 14), 0.0042, 6, side=1)
    rbox("mirror_stalk", "black", (0.475, 0.828, 0.985), (0.10, 0.07, 0.030), 0.012, 2, rot=(28, 0, 0), side=1)
