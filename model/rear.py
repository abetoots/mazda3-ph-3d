"""Rear end, lights and glass, then the whole outside of one body. usage: rear.py fb | rear.py sd"""

from ext import *


def loft(name, mat, G, up=None, ang=50, **k):
    G = np.asarray(G)
    n, m = G.shape[:2]
    V = G.reshape(-1, 3)
    I, J = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
    a = (I * m + J).ravel()
    f = np.r_[np.c_[a, a + m, a + 1], np.c_[a + 1, a + m, a + m + 1]]
    fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    f = f[np.linalg.norm(fn, axis=1) > 1e-11]
    if up is not None:
        fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
        s = (fn @ np.asarray(up)).sum()
        f = f if s > 0 else f[:, ::-1]
    return add(name, mat, V, f, ang=ang, **k)


SPEC = dict(
    fb=dict(
        roofend=[(-1.285, 0.502), (-1.303, 0.35), (-1.312, 0.15), (-1.314, 0)],
        hside=[
            (-1.285, 0.502),
            (-1.38, 0.548),
            (-1.51, 0.597),
            (-1.61, 0.628),
            (-1.71, 0.622),
            (-1.80, 0.611),
            (-1.90, 0.590),
            (-1.945, 0.578),
        ],
        lup=[(0.32, 0.955), (0.35, 0.965), (0.5, 0.977), (0.62, 0.987), (0.7, 0.989), (0.75, 0.972), (0.768, 0.950)],
        llo=[
            (0.768, 0.950),
            (0.765, 0.925),
            (0.72, 0.888),
            (0.6, 0.875),
            (0.5, 0.876),
            (0.42, 0.89),
            (0.36, 0.92),
            (0.32, 0.955),
        ],
        split=[(0.578, 0.985), (0.574, 0.93), (0.572, 0.876)],
        low=[(0.572, 0.876), (0.55, 0.80), (0.52, 0.752), (0.48, 0.727), (0.40, 0.724), (0, 0.724)],
        seam=[(-1.80, 0.905), (-1.79, 0.80), (-1.765, 0.66), (-1.701, 0.497)],
        bot=[(0.80, 0.262), (0.70, 0.262), (0.56, 0.298), (0.5, 0.306), (0, 0.306)],
        rings=((0.65, 0.935), (0.50, 0.933)),
        pipe=(0.575, 0.31),
        arc1=153,
    ),
    sd=dict(
        roofend=[(-1.10, 0.538), (-1.15, 0.40), (-1.18, 0.2), (-1.19, 0)],
        hside=[
            (-1.10, 0.546),
            (-1.30, 0.562),
            (-1.5, 0.583),
            (-1.7, 0.600),
            (-1.85, 0.612),
            (-1.95, 0.617),
            (-2.05, 0.622),
            (-2.14, 0.622),
            (-2.185, 0.615),
        ],
        lup=[(0.33, 0.95), (0.4, 0.957), (0.55, 0.967), (0.7, 0.975), (0.77, 0.960), (0.80, 0.935)],
        llo=[
            (0.80, 0.935),
            (0.797, 0.895),
            (0.765, 0.864),
            (0.7, 0.853),
            (0.5, 0.858),
            (0.42, 0.882),
            (0.37, 0.91),
            (0.33, 0.95),
        ],
        split=[(0.609, 0.968), (0.595, 0.92), (0.578, 0.856)],
        low=[(0.578, 0.856), (0.55, 0.78), (0.515, 0.722), (0.45, 0.701), (0.38, 0.698), (0, 0.698)],
        seam=[(-1.95, 0.878), (-1.935, 0.79), (-1.87, 0.66), (-1.701, 0.497)],
        bot=[(0.80, 0.262), (0.70, 0.268), (0.58, 0.290), (0.5, 0.300), (0, 0.300)],
        rings=((0.67, 0.91), (0.52, 0.908)),
        pipe=(0.57, 0.315),
        arc1=153,
    ),
)


def rear(b, kind, F, W):
    q = SPEC[kind]
    c = Cut(b)
    up, rd = F["up"], F["rd"]
    dit = roof(b, c, W, kind, c.T(q["roofend"]))
    hs = c.T(q["hside"])
    lu, ll = c.R(q["lup"]), c.R(q["llo"])
    sp = c.R(q["split"])
    low = c.R(q["low"])
    seam = c.S(q["seam"])
    i = near(lu, sp[0])
    j = near(ll, sp[-1])
    k = near(ll[: near(ll, sp[-1])], seam[0])
    # body side: A-pillar, cant rail, C-pillar and rear quarter in one piece
    dl = dit[: near(dit, hs[0]) + 1]
    P_(
        "side",
        "paint",
        b,
        XC(),
        ring(
            up,
            rd,
            c.S([(rd[-1][0], 0.312), (-0.9826, 0.311)]),
            c.S(arc(-1.3625, 0.38, -2, q["arc1"], 70)),
            seam[::-1],
            ll[:k][::-1],
            lu[i:][::-1],
            hs[::-1],
            dl[::-1],
            W["edge"][::-1],
            np.array([W["edge"][0], up[0]]),
        ),
        h=0.03,
        side=1,
    )
    # lamps
    lamp = polyof(RM, ring(lu, ll))
    hw = RM.uv(sp)
    cut = (
        Polygon(np.r_[hw + (hw - hw.mean(0)) * 0.6, [[-1.0, 2], [-1.0, -1]]])
        if hw[0, 0] < 0
        else Polygon(np.r_[hw + (hw - hw.mean(0)) * 0.6, [[-0.5, hw[-1, 1] - 0.4], [-0.5, hw[0, 1] + 0.4]]])
    )
    for nm, pl in (("in", lamp.intersection(cut)), ("out", lamp.difference(cut))):
        pl = pl if isinstance(pl, Polygon) else max(pl.geoms, key=lambda t: t.area)
        panel("tail_lens_" + nm, "lensred", b, RM, pl, h=0.03, hb=0.012, off=-0.001, gap=0.002, hem=0.010, side=1)
        panel("tail_bowl_" + nm, "lampdark", b, RM, pl, h=0.04, off=-0.085, gap=0.004, hem=-0.082, side=1)
    for n_, (y, z) in enumerate(q["rings"]):
        p = c.R([(y, z), (y + 1e-4, z)])[0]
        n = b.grad(p[None])[0]
        ax = U(np.array([-1.0, 0, 0]) + n * [1, 1, 0] * 0.8)
        p = seat(b, p, n, ax, 0.045, 0.008) - ax * 0.008
        lathe(
            "tail_ring",
            "tail",
            [(0.0415, -0.006), (0.043, 0.004), (0.040, 0.009), (0.034, 0.008), (0.0325, 0.0)],
            p,
            ax,
            36,
            side=1,
        )
        lathe(
            "tail_core",
            "chromedark",
            [(0.0325, 0.005), (0.030, 0.002), (0.018, -0.012), (0, -0.014)],
            p,
            ax,
            30,
            side=1,
        )
    # rear bumper
    bot = c.R(q["bot"])
    a = c.S(arc(-1.3625, 0.38, q["arc1"], 190, 24))
    o = ring(low[::-1], ll[k : j + 1][::-1] if 1 else 0, seam, a, np.array([a[-1], bot[0]]), bot)
    pr = SY(
        c.R(
            [
                (0, 0.628),
                (0.23, 0.627),
                (0.285, 0.612),
                (0.315, 0.585),
                (0.42, 0.475),
                (0.425, 0.450),
                (0.39, 0.432),
                (0, 0.430),
            ]
        )
    )
    P_("bumper_rear", "paint", b, RS, SY(o), [pr], h=0.024, hb=0.012)
    pocket("plate_recess", "paint", pr[::2], (1, 0, 0.05), 0.040, 0.90)
    x = r_x(b, 0, 0.52)
    plate("rear", x + 0.024, 0.515, -1)
    rbox("plate_lamp", "black", (x + 0.016, 0, 0.606), (0.03, 0.34, 0.012), 0.004, 1)
    va = c.R([(0, 0.318), (0.5, 0.318), (0.57, 0.309), (0.70, 0.274), (0.80, 0.272)])
    vb = c.R([(0.80, 0.215), (0.55, 0.185), (0, 0.185)])
    panel("valance_rear", "trim", b, RS, SY(ring(va, vb)), h=0.04, off=-0.013, gap=0, hem=0.02)
    y, z = q["pipe"]
    xp = r_x(b, y, z + 0.03)
    lathe(
        "exhaust_tip",
        "chrome",
        [(0.036, 0.12), (0.036, 0.012), (0.0385, 0.002), (0.0425, 0.0), (0.045, 0.004), (0.045, 0.17)],
        (xp - 0.018, y, z),
        (1, 0, 0.04),
        36,
        side=1,
    )
    lathe(
        "exhaust_bore",
        "under",
        [(0, 0.10), (0.036, 0.10), (0.0362, 0.03)],
        (xp - 0.018, y, z),
        (1, 0, 0.04),
        24,
        side=1,
    )
    if kind == "sd":
        l = c.R([(0, 0.408), (0.4, 0.408), (0.62, 0.404), (0.78, 0.392)])
        l = np.r_[(l * [1, -1, 1])[::-1], l[1:]]
        sweep(
            "bumper_strip",
            "chrome",
            l + b.grad(l) * 0.001,
            [(-0.006, -0.003), (0.006, -0.003), (0.004, 0.0035), (-0.004, 0.0035)],
            up=b.grad(l),
        )
    rf = (
        c.R([(0.565, 0.470), (0.70, 0.470), (0.76, 0.437), (0.60, 0.433)])
        if kind == "fb"
        else c.R([(0.60, 0.375), (0.74, 0.368), (0.775, 0.345), (0.63, 0.347)])
    )
    panel("reflector", "lensred", b, RS, rf, h=0.03, off=0.001, gap=0, hem=0.004, side=1)
    for y0, z0 in ((0.483, 0.500), (0.745, 0.535)):
        p = c.R([(y0, z0), (y0 + 1e-4, z0)])[0]
        n = b.grad(p[None])[0]
        lathe("sensor_rear", "paint", [(0, 0.0012), (0.0095, 0.001), (0.0105, -0.001)], p, n, 18, side=1)
        lathe("sensor_rear_gap", "under", [(0.0104, 0.0004), (0.0125, 0.0004)], p, n, 18, side=1)
    # lid and glass
    if kind == "fb":
        m = RCYL(-1.25, 0.55)
        gb = c.R([(0, 1.058), (0.3, 1.060), (0.5, 1.071), (0.6165, 1.083)])
        s = hs[near(hs, gb[-1]) :]
        P_("hatch", "paint", b, m, SY(ring(gb, s, lu[: i + 1][::-1], ll[j:][::-1], low)), h=0.03, hb=0.013)
        gt = c.T([(-1.40, 0), (-1.40, 0.3), (-1.385, 0.45), (-1.375, 0.532)])
        gs = c.T([(-1.375, 0.532), (-1.51, 0.584), (-1.61, 0.614), (-1.70, 0.608), (-1.728, 0.602)])
        g = polyof(m, SY(ring(gt, gs, c.R([(0.604, 1.088), (0.5, 1.077), (0.3, 1.066), (0, 1.064)]))))
        panel("glass_rear", "glassdark", b, m, g, h=0.06, off=-0.003, gap=0.001, hem=0.006)
        panel("glass_rear_frit", "frit", b, m, g.difference(g.buffer(-0.03)), h=0.05, off=-0.0045, gap=0.001, hem=0)
        seal(b, m, g, w=0.02)
        # spoiler blade wrapping down the sides of the glass
        A = c.T(
            [
                (-1.318, 0),
                (-1.316, 0.15),
                (-1.308, 0.35),
                (-1.293, 0.495),
                (-1.385, 0.552),
                (-1.51, 0.600),
                (-1.615, 0.6315),
            ]
        )
        T = crv(
            [
                (-1.62, 0, 1.335),
                (-1.617, 0.15, 1.332),
                (-1.608, 0.3, 1.322),
                (-1.592, 0.42, 1.298),
                (-1.590, 0.505, 1.262),
                (-1.618, 0.567, 1.208),
                (-1.668, 0.606, 1.140),
            ],
            60,
        )
        E = c.T(
            [(-1.50, 0), (-1.50, 0.15), (-1.495, 0.3), (-1.485, 0.42), (-1.50, 0.50), (-1.55, 0.558), (-1.64, 0.604)]
        )
        re = lambda q: np.array(
            [
                np.interp(
                    np.linspace(0, 1, 60),
                    np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
                    / np.linalg.norm(np.diff(q, axis=0), axis=1).sum(),
                    q[:, i],
                )
                for i in range(3)
            ]
        ).T
        A, E = re(A), re(E)
        N = b.grad(A)
        L = np.linalg.norm(T - A, axis=1)[:, None]
        tA = U((T - A) - N * ((T - A) * N).sum(1)[:, None])
        rows = [A - N * 0.012, A]
        for t in (0.12, 0.25, 0.4, 0.55, 0.7, 0.82, 0.92):  # hermite: leaves the roof tangentially, ends straight
            h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
            rows.append(A * h00 + tA * L * h10 + T * h01 + (T - A + tA * L * -0.05) * 0.95 * h11)
        dn = U(E - T)
        up_ = U(np.cross(np.gradient(T, axis=0), dn))
        up_ *= np.sign(up_[:, 2:] + 1e-9)
        q1 = T + [-0.002, 0, -0.004]
        rows += [T, q1 - [0, 0, 0.007], T + [0.006, 0, -0.014], T * 0.5 + E * 0.5 + [0, 0, -0.004], E - N * 0.004]
        G = np.stack(rows, 1)
        G = np.r_[(G * [1, -1, 1])[::-1], G[1:]]
        loft("spoiler", "paint", G, (0, 0, 1), ang=42)
        h = crv([(-1.612, -0.25, 1.314), (-1.6165, 0, 1.319), (-1.612, 0.25, 1.314)], 20)
        sweep(
            "stop_high",
            "lensred",
            h + [-0.003, 0, 0],
            [(-0.004, -0.005), (0.004, -0.005), (0.004, 0.005), (-0.004, 0.005)],
        )
        w = c.R([(0.0, 1.078), (0.17, 1.095), (0.36, 1.115)]) + [-0.003, 0, 0.006]
        sweep(
            "wiper_rear",
            "trim",
            w,
            [(-0.006, -0.004), (0.006, -0.004), (0.004, 0.005), (-0.004, 0.005)],
            up=(-0.4, 0, 0.9),
        )
        by, bz = 0.0, 0.848
        tx, tz = 0.33, 0.79
    else:
        m = RCYL(-1.72, 0.55)
        e = near(hs, c.T([(-1.862, 0.6125), (-1.8621, 0.6125)])[0])
        fr = c.T([(-1.933, 0), (-1.925, 0.3), (-1.902, 0.48), (-1.862, 0.6125)])
        s = hs[e:]
        ed = np.array(
            [
                (-2.305 + 0.045 * abs(y / 0.5) ** 2.2 + 0.05 * max(abs(y) - 0.45, 0), y)
                for y in np.linspace(-0.58, 0.58, 60)
            ]
        )
        fe = np.vstack(
            [c.T(ed + [d, 0], sm=0) for d in (0.012, 0.030)]
            + [
                c.R([(y, 1.058 - 0.03 * abs(y / 0.5) ** 2 - d) for y in np.linspace(-0.55, 0.55, 60)], sm=0)
                for d in (0.010, 0.028)
            ]
        )
        P_(
            "boot",
            "paint",
            b,
            m,
            SY(ring(fr, s, lu[: i + 1][::-1], ll[j:][::-1], low)),
            h=0.026,
            hb=0.013,
            feats=m.uv(fe),
        )
        gt = c.T([(-1.115, 0.530), (-1.162, 0.40), (-1.192, 0.2), (-1.202, 0)])
        gs = c.T([(-1.115, 0.530), (-1.30, 0.549), (-1.5, 0.570), (-1.7, 0.587), (-1.835, 0.597)])
        gb = c.T([(-1.835, 0.597), (-1.880, 0.48), (-1.908, 0.3), (-1.916, 0)])
        g = polyof(TOP, SY(ring(gt[::-1], gs, gb)))
        panel("glass_rear", "glassdark", b, TOP, g, h=0.06, off=-0.003, gap=0.003, hem=0.006)
        panel("glass_rear_frit", "frit", b, TOP, g.difference(g.buffer(-0.03)), h=0.05, off=-0.0045, gap=0.003, hem=0)
        seal(b, TOP, g, w=0.02)
        rbox("stop_high", "lensred", (-1.215, 0, 1.345), (0.02, 0.26, 0.012), 0.003, 1)
        by, bz = 0, 0.90
        tx, tz = 0.37, 0.755
    x = r_x(b, by, bz)
    n = b.grad(np.array([[x, by, bz]]))[0] * [1, 0, 1]
    for mt, q in BADGE:
        lathe("badge_rear", mt, q, np.array([x, by, bz]) + U(n) * 0.0015, U(n), 48, ang=60)
        scale_last((1, 1, 0.80), (x, by, bz))
    return dict(tx=tx, tz=tz)


def fuel(b):
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    c = Cut(b)
    O, D = SIDE.ray(np.c_[-1.43 + 0.083 * np.cos(a), 0.915 + 0.083 * np.sin(a)])
    P = solve_ray(b, O, D, *SIDE.t)[0]
    N = b.grad(P)
    sweep(
        "fuel_door", "under", P + N * 0.0004, [(-0.0013, 0), (0, 0.0006), (0.0013, 0), (0, -0.002)], up=N, closed=True
    )


def body(kind, shared=True):
    mk.PARTS.clear()
    b = Body(kind)
    F = front(b)
    sh = list(mk.PARTS)
    mk.PARTS.clear()
    nose(b, F, kind)
    S = body_side(b, kind, F)
    W = windshield(b, S["c"])
    rear(b, kind, S, W)
    fuel(b)
    if kind == "fb":
        for x, z in ((-0.10, 0.845), (-1.0, 0.875)):
            handle(b, x, z)
    else:
        for x, z in ((-0.10, 0.845), (-1.0, 0.875)):
            handle(b, x, z)
    own = list(mk.PARTS)
    mk.PARTS.clear()
    mirror(b)
    sh += mk.PARTS
    mk.PARTS.clear()
    return b, sh, own


if __name__ == "__main__":
    import time

    t = time.time()
    k = sys.argv[1]
    b, sh, own = body(k)
    pickle.dump((sh, own), open(f"ext_{k}.pkl", "wb"))
    print(k, round(time.time() - t, 1), "s; parts", len(sh) + len(own), "tris", sum(len(p["f"]) for p in sh + own))
    for p in sorted(sh + own, key=lambda p: -len(p["f"]))[:9]:
        print("  ", p["name"], len(p["f"]))
