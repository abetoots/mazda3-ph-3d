"""LHD cabin: seats, dash, wheel, console, doors, trim, pedals, speakers, airbags. x forward, y left, z up."""

from kit import *
import mk
from field import solve_ray
from body_def import Body

BF, BS = Body("fb"), Body("sd")


def side_y(x, z):  # inner limit both bodies share, minus trim depth
    O = np.c_[x, np.zeros(len(x)), z]
    D = np.tile([0, 1.0, 0], (len(x), 1))
    r = []
    for b in (BF, BS):
        P, ok = solve_ray(b, O, D, 0.15, 1.05)
        r.append(np.where(ok, P[:, 1], np.nan))
    return np.nanmin(r, 0)


def roof_z(x, y):
    O = np.c_[x, y, np.full(len(x), 0.6)]
    D = np.tile([0, 0, 1.0], (len(x), 1))
    r = []
    for b in (BF, BS):
        P, ok = solve_ray(b, O, D, 0.1, 1.0)
        r.append(np.where(ok, P[:, 2], np.nan))
    return np.nanmin(r, 0)


def loft(n, m, S, cap=True, ang=50, **kw):
    """Closed sections S[i,k,3] skinned in order; ends fanned to their centre."""
    S = np.asarray(S, float)
    a, b = S.shape[:2]
    V = S.reshape(-1, 3)
    F = []
    for i in range(a - 1):
        for j in range(b):
            p = i * b + j
            q = i * b + (j + 1) % b
            F += [(p, q, p + b), (q, q + b, p + b)]
    if cap:
        V = np.vstack([V, S[0].mean(0), S[-1].mean(0)])
        c = a * b
        o = (a - 1) * b
        F += [(c, (j + 1) % b, j) for j in range(b)] + [(c + 1, o + j, o + (j + 1) % b) for j in range(b)]
    F = np.array(F)
    v = V[F]
    ok = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) > 1e-11
    F = F[ok]
    v = v[ok]
    vol = (np.cross(v[:, 0], v[:, 1]) * v[:, 2]).sum()
    if vol < 0:
        F = F[:, ::-1]
    return add(n, m, V, F, ang=ang, **kw)


def grid(n, m, P, d, ang=40, **kw):
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    F = np.r_[
        np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()],
        np.c_[i[:-1, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()],
    ]
    V = P.reshape(-1, 3)
    ok = ~np.isnan(V[F]).any((1, 2))
    V = np.nan_to_num(V)
    F = F[ok]
    u, F = np.unique(F, return_inverse=True)
    F = F.reshape(-1, 3)
    return orient(add(n, m, V[u], F, ang=ang, **kw), d=np.asarray(d, float))


g_ = lambda u, c, w: np.exp(-(((u - c) / w) ** 2))


def pad(n, m, path, W, Th, front, seam=(), back=0.0, k=25, **kw):
    """Upholstered cushion: path of centres (x,z) with half width W, thickness Th, front(u) = face relief."""
    path = np.asarray(path, float)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    nr = np.c_[-t[:, 1], t[:, 0]]
    S = []
    u = np.linspace(-1, 1, k)
    u = np.unique(np.r_[u, [s + d for s in seam for d in (-0.022, 0, 0.022)]])
    for i, (p, w, th) in enumerate(zip(path, W, Th)):
        f = front(u) * min(1, min(i, len(path) - 1 - i) / 1.5 + 0.35) - sum(
            0.0045 * np.exp(-(((u - s) / 0.016) ** 2)) for s in seam
        ) * (0 < i < len(path) - 1)
        y = w * np.sin(np.pi / 2 * np.clip(u, -1, 1) * 0.96) / np.sin(np.pi / 2 * 0.96)
        e = np.sqrt(np.clip(1 - np.abs(u) ** 7, 0, 1))
        top = th * 0.5 * e + f * e
        bot = -(th * 0.5) * e
        A = np.c_[p[0] + nr[i, 0] * top, y, p[1] + nr[i, 1] * top]
        B_ = np.c_[p[0] + nr[i, 0] * bot, y * 1.0, p[1] + nr[i, 1] * bot][::-1][1:-1]
        S.append(np.r_[A, B_])
    return loft(n, m, S, ang=55, **kw)


def seats():
    Y = 0.352
    bol = lambda h: (lambda u: h * (g_(np.abs(u), 0.80, 0.17)) - 0.010 * (1 - np.abs(u) ** 2))
    sh = lambda n0: [q.update(v=q["v"] + [0, Y, 0]) for q in mk.PARTS[n0:]]
    n0 = len(mk.PARTS)
    K = dict(side=1)
    pad(
        "seat_front",
        "leather",
        [
            (-0.215, 0.470),
            (-0.190, 0.482),
            (-0.12, 0.482),
            (0, 0.485),
            (0.12, 0.494),
            (0.22, 0.505),
            (0.285, 0.505),
            (0.315, 0.485),
            (0.322, 0.455),
        ],
        [0.215, 0.235, 0.248, 0.255, 0.258, 0.256, 0.248, 0.232, 0.215],
        [0.08, 0.125, 0.150, 0.155, 0.150, 0.142, 0.128, 0.100, 0.06],
        bol(0.050),
        (-0.56, 0.56),
        **K,
    )
    pad(
        "seat_front",
        "leather",
        [
            (-0.150, 0.490),
            (-0.185, 0.525),
            (-0.215, 0.62),
            (-0.245, 0.74),
            (-0.285, 0.86),
            (-0.330, 0.970),
            (-0.365, 1.045),
            (-0.382, 1.080),
        ],
        [0.200, 0.232, 0.252, 0.262, 0.262, 0.245, 0.205, 0.165],
        [0.06, 0.105, 0.120, 0.118, 0.112, 0.100, 0.085, 0.05],
        bol(0.062),
        (-0.55, 0.55),
        **K,
    )
    pad(
        "seat_front",
        "leather",
        [(-0.392, 1.118), (-0.396, 1.135), (-0.410, 1.19), (-0.428, 1.245), (-0.440, 1.272), (-0.446, 1.284)],
        [0.095, 0.118, 0.128, 0.122, 0.105, 0.08],
        [0.045, 0.085, 0.098, 0.090, 0.070, 0.04],
        lambda u: -0.008 * (1 - u * u),
        (),
        k=15,
        **K,
    )
    for y in (-0.062, 0.062):
        T("seat_front", "chrome", [(-0.372, y, 1.060), (-0.402, y, 1.150)], 0.0058, 10, **K)
    B("seat_front", "plastic", (0.03, 0.262, 0.385), (0.46, 0.024, 0.095), 0.010, 2, **K)
    B("seat_front", "plastic", (0.03, -0.262, 0.385), (0.46, 0.024, 0.075), 0.010, 2, **K)
    for y in (-0.20, 0.20):
        B("seat_front", "steeldark", (0.02, y, 0.262), (0.62, 0.040, 0.034), 0.006, 1, **K)
        [B("seat_front", "steeldark", (x, y, 0.320), (0.045, 0.020, 0.12), 0.004, 1, **K) for x in (-0.16, 0.20)]
    B("seat_front", "plastic", (-0.262, 0.0, 0.70), (0.020, 0.34, 0.40), 0.008, 2, rot=(0, -14, 0), **K)
    T(
        "seat_front",
        "plastic",
        [(-0.165, -0.252, 0.600), (-0.150, -0.262, 0.56), (-0.140, -0.262, 0.47)],
        0.016,
        10,
        **K,
    )
    B("seat_front", "red", (-0.135, -0.268, 0.520), (0.022, 0.014, 0.024), 0.003, 1, **K)
    sh(n0)
    # rear bench, one piece with two formed places
    form = lambda h: (
        lambda u: h * (g_(np.abs(u), 0.93, 0.09) + 0.75 * g_(np.abs(u), 0.24, 0.10) + 0.55 * g_(u, 0, 0.15))
        - 0.012 * g_(np.abs(u), 0.58, 0.22)
    )
    pad(
        "seat_rear",
        "leather",
        [
            (-1.080, 0.480),
            (-1.040, 0.492),
            (-0.95, 0.492),
            (-0.82, 0.500),
            (-0.70, 0.512),
            (-0.635, 0.512),
            (-0.600, 0.490),
            (-0.592, 0.455),
        ],
        [0.560, 0.600, 0.625, 0.635, 0.638, 0.632, 0.615, 0.590],
        [0.07, 0.125, 0.150, 0.155, 0.150, 0.135, 0.105, 0.06],
        form(0.022),
        (-0.86, -0.34, 0.34, 0.86),
        k=49,
    )
    pad(
        "seat_rear",
        "leather",
        [
            (-1.010, 0.500),
            (-1.045, 0.535),
            (-1.085, 0.63),
            (-1.130, 0.75),
            (-1.185, 0.875),
            (-1.225, 0.955),
            (-1.248, 1.000),
            (-1.256, 1.018),
        ],
        [0.545, 0.590, 0.612, 0.615, 0.600, 0.575, 0.545, 0.51],
        [0.06, 0.105, 0.120, 0.118, 0.108, 0.095, 0.075, 0.04],
        form(0.026),
        (-0.86, -0.32, 0.32, 0.86),
        k=49,
    )
    for y in (-0.355, 0, 0.355):
        w = 0.112 if y else 0.098
        n1 = len(mk.PARTS)
        pad(
            "seat_rear",
            "leather",
            [(-1.262, 1.020), (-1.268, 1.036), (-1.282, 1.080), (-1.296, 1.122), (-1.302, 1.136)],
            [w * 0.82, w, w * 1.04, w * 0.96, w * 0.78],
            [0.045, 0.075, 0.082, 0.070, 0.04],
            lambda u: -0.006 * (1 - u * u),
            (),
            k=13,
        )
        [q.update(v=q["v"] + [0, y, 0]) for q in mk.PARTS[n1:]]


def dash():
    ys = np.r_[np.linspace(-0.725, -0.62, 4), np.linspace(-0.56, 0.56, 13), np.linspace(0.62, 0.725, 4)]
    wrap = lambda y: -0.115 * np.clip((np.abs(y) - 0.52) / 0.205, 0, 1) ** 2  # ends wrap towards the doors

    def bar(n, m, pts, ys=ys, wr=1.0, **k):
        return loft(n, m, [[(x + wrap(y) * wr, y, z) for x, z in pts] for y in ys], ang=k.pop("ang", 42), **k)

    sm = lambda P, h=0.022: [tuple(q[[0, 2]]) for q in spl([(x, 0, z) for x, z in P], h, True)]
    bar(
        "dash",
        "soft",
        sm(
            [
                (1.020, 0.905),
                (0.93, 0.930),
                (0.80, 0.934),
                (0.70, 0.922),
                (0.628, 0.894),
                (0.600, 0.868),
                (0.612, 0.842),
                (0.68, 0.832),
                (0.84, 0.828),
                (1.00, 0.850),
            ]
        ),
    )
    bar(
        "dash",
        "leather",
        sm(
            [
                (0.600, 0.820),
                (0.572, 0.802),
                (0.553, 0.768),
                (0.556, 0.730),
                (0.585, 0.706),
                (0.64, 0.700),
                (0.74, 0.702),
                (0.74, 0.820),
            ],
            0.02,
        ),
    )
    ye = np.linspace(-0.690, 0.690, 40)
    for z, x, r in ((0.829, 0.603, 0.0030), (0.704, 0.578, 0.0022)):
        sweep(
            "dash",
            "satin",
            np.c_[x + wrap(ye), ye, np.full(40, z)],
            [(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]],
            (0, 0, 1),
        )
    for y0, y1 in ((-0.715, -0.165), (0.165, 0.715)):
        bar(
            "dash",
            "plastic",
            sm(
                [
                    (0.610, 0.690),
                    (0.584, 0.655),
                    (0.590, 0.560),
                    (0.625, 0.480),
                    (0.700, 0.430),
                    (0.84, 0.430),
                    (0.86, 0.69),
                ],
                0.03,
            ),
            np.linspace(y0, y1, 9),
        )
    B("dash", "plastic", (0.5875, -0.440, 0.585), (0.004, 0.440, 0.160), 0.002, rot=(0, -3, 0))
    B("dash", "satin", (0.583, -0.440, 0.648), (0.006, 0.090, 0.012), 0.003)
    # centre: climate strip, then the piano-black panel that runs into the console
    B("climate", "piano", (0.565, 0, 0.735), (0.030, 0.315, 0.050), 0.008, 2, rot=(0, 12, 0))
    for s in (-1, 1):
        C("climate", "satin", (0.545, s * 0.122, 0.739), V3(-1, 0, 0.2), 0.0225, 0.026, 30, 0.003)
        C("climate", "plastic", (0.531, s * 0.122, 0.742), V3(-1, 0, 0.2), 0.0165, 0.006, 26)
    for i in range(6):
        B("climate", "plastic", (0.5495, -0.072 + 0.0288 * i, 0.738), (0.006, 0.0235, 0.022), 0.002, 1, rot=(0, 12, 0))
    B("climate", "red", (0.5455, 0, 0.754), (0.004, 0.026, 0.012), 0.0015, 1, rot=(0, 12, 0))
    bar(
        "dash",
        "piano",
        sm(
            [(0.600, 0.700), (0.575, 0.680), (0.560, 0.640), (0.545, 0.600), (0.62, 0.58), (0.74, 0.60), (0.74, 0.70)],
            0.02,
        ),
        np.linspace(-0.155, 0.155, 5),
        0.0,
    )
    # vents: a slim pair hugging the cluster, one each end
    for y, w in ((0.560, 0.085), (0.178, 0.085), (-0.565, 0.150)):
        x = 0.602 + wrap(y) * 1.0
        B("vents", "satin", (x - 0.003, y, 0.864), (0.018, w + 0.010, 0.034), 0.006, 2)
        B("vents", "under", (x - 0.009, y, 0.864), (0.016, w, 0.024), 0.005, 2)
        for dz in (-0.005, 0.005):
            B("vents", "plastic", (x - 0.0165, y, 0.864 + dz), (0.012, w - 0.006, 0.0022), 0.0008)
    # binnacle and 7-inch cluster; free-standing 10.25-inch display set far forward, turned to the driver
    a = np.linspace(0, np.pi, 17)
    q = []
    leg = lambda y, z, z0: (
        np.r_[y[0], y, y[-1]],
        np.r_[z0 - 0.045, z, z0 - 0.045],
    )  # straight legs run down into the dash
    for x, rw, rh, z0 in (
        (0.700, 0.165, 0.062, 0.925),
        (0.655, 0.180, 0.084, 0.916),
        (0.600, 0.186, 0.092, 0.912),
        (0.560, 0.186, 0.094, 0.909),
        (0.548, 0.183, 0.091, 0.908),
    ):
        o, i = (
            np.c_[np.full(19, x), np.c_[leg(0.370 + (rw - d) * np.cos(a), z0 + (rh - d) * np.sin(a), z0)]]
            for d in (0, 0.012)
        )
        q.append(np.r_[o, i[::-1]])
    e = (q[-1] + q[-1][::-1]) / 2
    e[:, 0] -= 0.004
    loft(
        "cluster", "soft", [np.tile([0.700, 0.370, 0.93], (38, 1))] + q + [e], cap=False
    )  # closed at the far end, open to the driver with a rounded rim
    for y, r in ((0.370, 0.047), (0.270, 0.034), (0.470, 0.034)):
        lathe(
            "cluster",
            "satin",
            [(r - 0.003, -0.004), (r, -0.004), (r + 0.0015, 0), (r - 0.002, 0.003), (r - 0.003, -0.004)],
            (0.642, y, 0.938),
            V3(-1, 0, 0.25),
            40,
        )
    B("screen", "plastic", (0.790, 0.005, 0.968), (0.018, 0.262, 0.106), 0.007, 2, rot=(0, 10, -7))
    B("screen", "plastic", (0.812, 0.005, 0.925), (0.050, 0.150, 0.030), 0.008, 2)
    B("hud", "plastic", (0.785, 0.370, 0.936), (0.120, 0.170, 0.010), 0.005, 2)
    B("mirror_inside", "plastic", (0.330, 0, 1.238), (0.022, 0.235, 0.062), 0.012, 3, rot=(0, 8, -14))
    T("mirror_inside", "plastic", [(0.345, 0, 1.25), (0.385, 0, 1.285)], 0.009, 10)
    B("mirror_inside", "mirrorglass", (0.3185, -0.0025, 1.2365), (0.002, 0.222, 0.050), 0.001, rot=(0, 8, -14))
    B("speaker_centre", "plastic", (0.900, 0, 0.937), (0.070, 0.150, 0.006), 0.003)


def wheel():
    c = V3(0.392, 0.370, 0.898)
    ax = U(V3(-0.854, 0, 0.520))
    b = basis(ax)
    e1 = V3(0, 1, 0)
    e2 = U(np.cross(ax, e1))
    e2 = e2 if e2[2] > 0 else -e2
    P = lambda y, z, d=0: c + e1 * y + e2 * z + ax * d
    a = np.linspace(0, 2 * np.pi, 57)[:-1]
    R = 0.181 + 0.0015 * np.cos(2 * a)
    sweep(
        "steering_wheel",
        "leather",
        np.array([P(R[i] * np.cos(t), R[i] * np.sin(t) * 0.985) for i, t in enumerate(a)]),
        [(0.0150 * np.cos(t), 0.0172 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)[:-1]],
        ax,
        True,
        ang=70,
    )

    def plate(m, pts, d0, d1):  # flat spoke parts in the wheel plane
        g = Pg(pts).buffer(0.006).buffer(-0.006).buffer(0.004)
        r = np.array(g.exterior.coords)[:-1]
        r = resample(r, 0.012)
        ring_ = lambda d, k: [
            P(*(np.array(p) * 1.0), d)
            for p in (np.array(g.buffer(-k).exterior.coords)[:-1][:0] if False else r * (1 - k) + r.mean(0) * k)
        ]
        loft(
            "steering_wheel", m, [ring_(d0, 0.06), ring_(d0 + 0.004, 0), ring_(d1 - 0.004, 0), ring_(d1, 0.08)], ang=40
        )

    for s in (-1, 1):
        plate(
            "plastic",
            [
                (s * 0.055, 0.024),
                (s * 0.120, 0.022),
                (s * 0.172, 0.026),
                (s * 0.174, -0.014),
                (s * 0.120, -0.030),
                (s * 0.055, -0.036),
            ],
            -0.012,
            0.006,
        )
        plate(
            "satin",
            [
                (s * 0.066, -0.006),
                (s * 0.150, 0.002),
                (s * 0.170, 0.002),
                (s * 0.170, -0.010),
                (s * 0.12, -0.018),
                (s * 0.066, -0.016),
            ],
            0.000,
            0.0085,
        )
    for s in (-1, 1):
        plate(
            "satin", [(s * 0.022, -0.050), (s * 0.038, -0.050), (s * 0.050, -0.170), (s * 0.034, -0.174)], -0.010, 0.006
        )
        for y, z in ((0.080, 0.010), (0.098, 0.012), (0.116, 0.013)):
            B("steering_wheel", "piano", P(s * y, z, 0.008), (0.006, 0.014, 0.012), 0.002, rot=(0, 31.3, 0))
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    prof = np.c_[
        0.070 * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.75,
        0.056 * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.75 - 0.012,
    ]
    loft(
        "steering_wheel",
        "plastic",
        [
            [P(y * k, (z + 0.012) * k - 0.012, d) for y, z in prof]
            for d, k in ((-0.030, 0.86), (0.004, 1), (0.020, 0.96), (0.028, 0.82), (0.031, 0.5))
        ],
        ang=50,
    )
    lathe("steering_wheel", "badge", [(0, 0.002), (0.016, 0.002), (0.018, 0)], P(0, -0.006, 0.0305), ax, 28)
    C("steering_wheel", "plastic", P(0, 0, -0.055), ax, 0.052, 0.060, 28, 0.006)
    for s, n in ((1, "stalk"), (-1, "stalk")):
        T(
            n,
            "plastic",
            [P(s * 0.045, 0.004, -0.048), P(s * 0.100, 0.020, -0.050), P(s * 0.150, 0.034, -0.046)],
            [0.0085, 0.0075, 0.0090],
            10,
        )


def console():
    ys = (-0.118, -0.110, 0.110, 0.118)
    top = lambda x: np.interp(x, [-0.36, -0.10, 0.10, 0.30, 0.46, 0.60], [0.560, 0.560, 0.560, 0.572, 0.590, 0.612])
    xs = np.linspace(-0.36, 0.60, 17)
    S = []
    for x in xs:
        h = top(x)
        S.append(
            [
                (x, y, z)
                for y, z in (
                    (-0.122, 0.250),
                    (-0.120, h - 0.030),
                    (-0.112, h - 0.008),
                    (-0.098, h),
                    (0.098, h),
                    (0.112, h - 0.008),
                    (0.120, h - 0.030),
                    (0.122, 0.250),
                )
            ]
        )
    loft("console", "soft", S, ang=35)
    B("console", "piano", (0.285, 0, 0.5765), (0.330, 0.176, 0.006), 0.004, rot=(0, -5.4, 0))
    # shifter, commander knob, volume knob, parking-brake switch, cup holders ahead of the lever
    c = V3(0.262, 0.012, 0.580)
    loft(
        "shifter",
        "leather",
        [
            [
                (c[0] + 0.044 * k * np.cos(a) - d * 0.16, c[1] + 0.036 * k * np.sin(a), c[2] + d)
                for a in np.linspace(0, 2 * np.pi, 19)[:-1]
            ]
            for d, k in ((0, 1), (0.012, 0.86), (0.030, 0.60), (0.050, 0.42), (0.066, 0.34))
        ],
        ang=70,
    )
    C("shifter", "satin", c + V3(-0.012, 0, 0.074), "z", 0.0135, 0.018, 20)
    loft(
        "shifter",
        "leather",
        [
            [
                (c[0] - 0.016 + 0.029 * k * np.cos(a), c[1] + 0.0225 * k * np.sin(a), c[2] + d)
                for a in np.linspace(0, 2 * np.pi, 21)[:-1]
            ]
            for d, k in ((0.080, 0.52), (0.088, 0.80), (0.104, 1), (0.126, 1.02), (0.142, 0.86), (0.149, 0.5))
        ],
        ang=70,
    )
    B("shifter", "satin", (0.246, 0.012, 0.5865 + 0.144), (0.030, 0.020, 0.003), 0.001)
    lathe(
        "shifter",
        "satin",
        [(0.040, 0), (0.047, 0.001), (0.049, 0.004), (0.046, 0.006), (0.040, 0.004)],
        (c[0], c[1], c[2] - 0.001),
        "z",
        30,
    )
    C("commander", "satin", (0.118, 0.018, 0.580), "z", 0.0255, 0.026, 36, 0.003)
    C("commander", "plastic", (0.118, 0.018, 0.594), "z", 0.0215, 0.004, 30)
    lathe(
        "commander",
        "plastic",
        [(0.029, -0.002), (0.036, 0.002), (0.041, 0.006), (0.046, 0.002)],
        (0.118, 0.018, 0.565),
        "z",
        30,
    )
    C("commander", "satin", (0.128, -0.050, 0.574), "z", 0.0120, 0.018, 24, 0.002)
    for i, y in enumerate((-0.030, 0.010, 0.050, 0.075)):
        B("commander", "piano", (0.172 if i < 2 else 0.072, y * 0.9, 0.5705), (0.018, 0.024, 0.006), 0.002)
    B("epb_switch", "plastic", (0.078, 0.066, 0.572), (0.034, 0.022, 0.012), 0.003)
    B("epb_switch", "satin", (0.090, 0.066, 0.576), (0.004, 0.020, 0.006), 0.001)
    B("epb_switch", "plastic", (0.040, 0.066, 0.570), (0.024, 0.022, 0.008), 0.002)
    for y in (-0.041, 0.041):
        lathe("console", "satin", [(0.036, 0), (0.0395, 0.0015), (0.041, 0.0005)], (0.400, y, 0.5925), "z", 30)
        C("console", "under", (0.400, y, 0.5920), "z", 0.0365, 0.001, 30)
    B("console", "plastic", (0.505, 0, 0.612), (0.090, 0.150, 0.012), 0.006, 2, rot=(0, -9, 0))
    pad(
        "console",
        "leather",
        [(-0.350, 0.600), (-0.335, 0.608), (-0.25, 0.610), (-0.15, 0.610), (-0.06, 0.608), (-0.040, 0.600)],
        [0.088, 0.100, 0.106, 0.106, 0.100, 0.086],
        [0.03, 0.052, 0.058, 0.058, 0.050, 0.028],
        lambda u: 0.004 * (1 - u * u),
        (-0.72, 0.72),
        k=17,
    )
    # pedals, foot rest
    B("pedals", "rubber", (0.905, 0.225, 0.325), (0.018, 0.050, 0.160), 0.006, 2, rot=(0, 28, 0))
    B("pedals", "rubber", (0.860, 0.330, 0.400), (0.016, 0.075, 0.055), 0.008, 2, rot=(0, 24, 0))
    T("pedals", "steeldark", [(0.868, 0.330, 0.402), (0.905, 0.330, 0.480), (0.905, 0.330, 0.600)], 0.008, 8)
    B("pedals", "rubber", (0.900, 0.600, 0.320), (0.016, 0.085, 0.190), 0.006, 2, rot=(0, 35, 0))


def shell():
    # floor with tunnel, toe board
    X = np.linspace(1.02, -1.02, 26)
    Yy = np.linspace(-0.72, 0.72, 41)
    G = np.zeros((26, 41, 3))
    for i, x in enumerate(X):
        fl = (
            0.232
            + 0.30 * np.clip((x - 0.86) / 0.16, 0, 1) ** 1.4
            + (0.10 * np.clip((-0.50 - x) / 0.10, 0, 1) if x < -0.50 else 0)
        )
        tun = (0.165 - 0.05 * np.clip(-x - 0.2, 0, 1)) * np.exp(-((np.abs(Yy) / 0.125) ** 6))
        G[i] = np.c_[np.full(41, x), Yy, fl + tun * np.where(x < -0.5, 0.35, 1)]
    grid("floor", "carpet", G, (0, 0, 1))
    for s in (1, -1):
        B("floor", "carpet", (0.52, s * 0.375, 0.243), (0.56, 0.42, 0.010), 0.004)
        B("floor", "carpet", (-0.58, s * 0.36, 0.345), (0.20, 0.44, 0.010), 0.004)
    # door cards follow the body side; armrest, pocket, handle, speaker grille
    for tag, x0, x1 in (("front", 0.830, -0.300), ("rear", -0.415, -1.020)):
        X = np.linspace(x0, x1, 34 if tag == "front" else 20)
        Z = np.r_[np.linspace(0.262, 0.60, 14), np.linspace(0.62, 0.915, 15)]
        XX, ZZ = np.meshgrid(X, Z, indexing="ij")
        Yb = side_y(XX.ravel(), ZZ.ravel()).reshape(XX.shape)
        mid = (X - x1) / (x0 - x1)
        arm = (
            0.062
            * np.exp(-(((ZZ - 0.655) / 0.045) ** 4))
            * np.clip(np.sin(np.pi * np.clip(mid * 1.05, 0, 1))[:, None] * 2.2, 0, 1)
        )
        pk = (
            0.034
            * np.exp(-(((ZZ - 0.40) / 0.085) ** 4))
            * np.clip(np.sin(np.pi * np.clip(mid, 0, 1))[:, None] * 2.4, 0, 1)
        )
        base = np.nanmin(np.stack([Yb, np.full_like(Yb, 0.885)]), 0) - 0.062 - 0.012 * np.clip((ZZ - 0.80) / 0.10, 0, 1)
        Yc = base - arm - pk
        P = np.stack([XX, Yc, ZZ], -1)
        up = ZZ[0] > 0.735
        j = np.argmax(up)
        grid(f"door_card_{tag}", "plastic", P[:, : j + 1], (0, -1, 0), side=1)
        grid(f"door_card_{tag}", "leather", P[:, j:], (0, -1, 0), side=1)
        rim = P[:, -1]
        back = rim + [0, 0.075, -0.004]
        grid(f"door_card_{tag}", "soft", np.stack([rim, rim + [0, 0.010, 0.008], back], 1), (0, 0, 1), side=1)
        line = P[:, j] - [0, 0.002, 0]
        sweep(
            f"door_card_{tag}",
            "satin",
            line,
            [(0.0022 * np.cos(a), 0.0022 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 7)[:-1]],
            (0, 0, 1),
            side=1,
        )
        k = len(X) // (3 if tag == "front" else 3)
        hx, hy = X[k], P[k, -6, 1]
        B(f"door_card_{tag}", "satin", (hx, hy - 0.010, 0.835), (0.105, 0.012, 0.020), 0.005, 2, side=1)
        B(f"door_card_{tag}", "under", (hx - 0.004, hy - 0.004, 0.835), (0.130, 0.008, 0.036), 0.004, 2, side=1)
        i = 5 if tag == "front" else 4
        sp = P[i, -7]
        C(
            f"speaker_door_{tag}",
            "satin",
            (sp[0], sp[1] - 0.004, sp[2]),
            V3(0.0, -1, 0.12),
            0.045,
            0.010,
            34,
            0.003,
            side=1,
        )
        C(f"speaker_door_{tag}", "under", (sp[0], sp[1] - 0.0095, sp[2]), V3(0, -1, 0.12), 0.040, 0.003, 34, side=1)
        if tag == "front":
            for q in range(4):
                B(
                    "door_card_front",
                    "piano",
                    (0.300 + 0.035 * q, P[14, 16, 1] + 0.018, 0.700),
                    (0.024, 0.020, 0.006),
                    0.002,
                    side=1,
                )
    # tweeters by the mirrors, cowl-side woofers, rear satellites
    C("speaker_tweeter", "satin", (0.560, 0.742, 0.955), U(V3(-0.6, -0.75, 0.1)), 0.0200, 0.012, 26, 0.002, side=1)
    C("speaker_woofer", "plastic", (0.930, 0.690, 0.470), V3(-0.25, -1, 0), 0.085, 0.090, 36, 0.010, side=1)
    C("speaker_woofer", "under", (0.918, 0.643, 0.470), V3(-0.25, -1, 0), 0.068, 0.004, 34, side=1)
    C("speaker_rear", "plastic", (-1.390, 0.560, 0.935), U(V3(0.5, -0.5, 0.6)), 0.042, 0.018, 30, 0.003, side=1)
    # headliner and pillar trims stay inside both bodies
    X = np.linspace(0.30, -1.30, 24)
    Yy = np.linspace(0, 0.52, 14)
    XX, YY = np.meshgrid(X, Yy, indexing="ij")
    Z = roof_z(XX.ravel(), YY.ravel()).reshape(XX.shape) - 0.032
    grid("headliner", "headliner", np.stack([XX, YY, Z], -1), (0, 0, -1), side=1)
    B("headliner", "plastic", (0.150, 0, Z[2, 0] - 0.012), (0.150, 0.150, 0.022), 0.010, 2)
    for s in (1, -1):
        B(
            "headliner",
            "headliner",
            (0.200, s * 0.330, float(roof_z(np.array([0.2]), np.array([0.33]))[0]) - 0.052),
            (0.160, 0.340, 0.014),
            0.006,
            2,
            rot=(0, 14, 0),
        )
    zs = np.linspace(0.86, 1.30, 9)
    for xa, xb, w, nm in ((-0.335, -0.415, 0.040, "pillar_b"),):
        L = []
        for z in zs:
            x = xa + (xb - xa) * (z - 0.86) / 0.44
            y = float(side_y(np.array([x]), np.array([z]))[0]) - 0.030
            L.append(
                [(x + w, y + 0.012, z), (x + w * 0.8, y - 0.014, z), (x - w * 0.8, y - 0.014, z), (x - w, y + 0.012, z)]
            )
        loft(nm, "soft", L, side=1)
        a = V3(L[-1][1][0] - 0.03, L[-1][1][1] - 0.006, 1.075)
        (
            T(
                "belt_front",
                "belt",
                [
                    (a[0], a[1] - 0.004, a[2]),
                    (a[0] + 0.02, a[1] - 0.022, 0.95),
                    (-0.300, 0.600, 0.70),
                    (-0.260, 0.612, 0.42),
                ],
                0.0,
                4,
                side=1,
            )
            if False
            else sweep(
                "belt_front",
                "belt",
                spl(
                    [(a[0], a[1] - 0.010, 1.075), (-0.372, 0.655, 0.90), (-0.330, 0.640, 0.66), (-0.300, 0.640, 0.42)],
                    0.05,
                ),
                [(-0.022, -0.0008), (0.022, -0.0008), (0.022, 0.0008), (-0.022, 0.0008)],
                (0, 1, 0),
                side=1,
            )
        )
        B("belt_front", "plastic", (a[0], a[1] - 0.008, 1.080), (0.050, 0.016, 0.070), 0.008, 2, side=1)
        C("belt_front", "plastic", (-0.170, 0.735, 0.455), "z", 0.040, 0.070, 24, 0.006, side=1)
    z = np.linspace(0, 1, 9)
    L = []
    for t in z:
        x = 0.86 - 0.60 * t
        zz = 0.955 + 0.345 * t
        y = 0.690 - 0.135 * t
        L.append(
            [
                (x + 0.020, y + 0.030, zz - 0.012),
                (x + 0.026, y + 0.004, zz + 0.010),
                (x - 0.012, y - 0.018, zz + 0.004),
                (x - 0.034, y + 0.008, zz - 0.022),
            ]
        )
    loft("pillar_a", "soft", L, side=1)
    # parcel shelf / tonneau
    B("shelf", "carpet", (-1.500, 0, 0.930), (0.400, 1.02, 0.014), 0.006, 2)


def airbags():
    def egg(n, c, r, p=2.6, rot=0, k=20):
        u = np.linspace(-np.pi / 2, np.pi / 2, k)
        v = np.linspace(0, 2 * np.pi, k * 2, endpoint=False)
        s = lambda a, e: np.sign(a) * np.abs(a) ** (2 / e)
        S = np.stack(
            [
                np.stack(
                    [
                        r[0] * s(np.cos(a), p) * s(np.cos(v), p),
                        r[1] * s(np.cos(a), p) * s(np.sin(v), p),
                        np.full(len(v), r[2] * s(np.sin(a), p)),
                    ],
                    -1,
                )
                for a in u[1:-1]
            ]
        )
        R = rotm(0, rot, 0)
        return loft(n, "airbag", S @ R.T + np.asarray(c, float), ang=80)

    egg("airbag_driver", (0.235, 0.370, 0.985), (0.125, 0.300, 0.300), 2.3, 31)
    egg("airbag_passenger", (0.370, -0.390, 0.990), (0.235, 0.270, 0.250), 2.8, 12)
    egg("airbag_knee", (0.520, 0.390, 0.560), (0.060, 0.270, 0.155), 2.8, -20)
    for s, t in ((1, "l"), (-1, "r")):
        egg(f"airbag_side_{t}", (-0.080, s * 0.620, 0.720), (0.180, 0.050, 0.235), 2.6, -14)
        L = []
        for i, x in enumerate(np.linspace(0.56, -1.20, 30)):
            zt = min(
                1.275,
                float(np.interp(x, [-1.25, -0.9, -0.2, 0.1, 0.35, 0.60], [1.17, 1.23, 1.265, 1.245, 1.165, 1.055])),
            )
            h = 0.36 * min(1, (0.60 - x) / 0.25 + 0.25) * min(1, (x + 1.30) / 0.22)
            y = np.array([float(side_y(np.array([x]), np.array([zz]))[0]) for zz in (zt, zt - h * 0.5)])
            th = 0.020 + 0.018 * abs(np.sin(i * np.pi / 4.5))
            a = np.linspace(0, 2 * np.pi, 15)[:-1]
            ym = np.interp(np.sin(a), [-1, 1], [y[1] - 0.03, y[0] - 0.075]) - 0.012
            L.append(np.c_[np.full(14, x), s * (ym - th * np.cos(a) - 0.02), zt - h / 2 + h / 2 * np.sin(a)])
        loft(f"airbag_curtain_{t}", "airbag", L, ang=80)


if __name__ == "__main__":
    import pickle, time

    t = time.time()
    mk.PARTS.clear()
    for fn in (seats, dash, wheel, console, shell, airbags):
        n0 = tris()
        fn()
        print(f"{fn.__name__:9s}{tris()-n0:7d}")
    pickle.dump(list(mk.PARTS), open("cabin.pkl", "wb"))
    print("total", tris(), "parts", len(mk.PARTS), f"{time.time()-t:.1f}s")
