"""Brakes, suspension, steering, fuel, electrics, sensors, underbody. x forward, y left, z up."""

from kit import *
import mk

XF, XR, ZW = 1.3625, -1.3625, 0.3255


def sector(r0, r1, a, n=12, c=0.0):
    t = np.radians(np.linspace(c - a, c + a, n))
    return Pg(np.r_[np.c_[r1 * np.cos(t), r1 * np.sin(t)], np.c_[r0 * np.cos(t[::-1]), r0 * np.sin(t[::-1])]])


def corner(tag, x, s, front):
    """One wheel's brake and hub; s=+1 left, -1 right."""
    ym = 0.815 if front else 0.820
    R = 0.1475 if front else 0.1325
    t = 0.025 if front else 0.010
    h = 0.072 if front else 0.066
    yd = ym - 0.036 if front else ym - 0.036
    Y = lambda y: s * y
    n = f"disc_{tag}"
    if front:
        for y in (yd - t / 2 + 0.0035, yd + t / 2 - 0.0035):
            lathe(
                n,
                "disc",
                [
                    (0.088, -0.0035),
                    (R - 0.001, -0.0035),
                    (R, -0.0025),
                    (R, 0.0025),
                    (R - 0.001, 0.0035),
                    (0.088, 0.0035),
                    (0.088, -0.0035),
                ],
                (x, Y(y), ZW),
                "y",
                56,
            )
        for i in range(36):
            a = 2 * np.pi * i / 36
            B(
                n,
                "castiron",
                (x + 0.118 * np.cos(a), Y(yd), ZW + 0.118 * np.sin(a)),
                (0.056, t - 0.013, 0.004),
                0.0008,
                rot=(0, -np.degrees(a), 0),
            )
    else:
        lathe(
            n,
            "disc",
            [
                (0.082, -t / 2),
                (R - 0.001, -t / 2),
                (R, -t / 2 + 0.001),
                (R, t / 2 - 0.001),
                (R - 0.001, t / 2),
                (0.082, t / 2),
                (0.082, -t / 2),
            ],
            (x, Y(yd), ZW),
            "y",
            56,
        )
    q = [
        (0.092, -t / 2 + 0.001),
        (h, -t / 2 + 0.002),
        (h, ym - yd - 0.004),
        (h - 0.003, ym - yd),
        (0.030, ym - yd),
        (0.030, ym - yd - 0.006),
        (h - 0.007, ym - yd - 0.006),
        (h - 0.007, -t / 2 - 0.004),
        (0.092, -t / 2 - 0.004),
    ]
    lathe(n, "castiron", [(r, s * v) for r, v in (q if s > 0 else q[::-1])], (x, Y(yd), ZW), "y", 44)
    n = f"hub_{tag}"
    C(n, "steel", (x, Y(ym - 0.075), ZW), "y", 0.046, 0.066, 28, 0.004)
    C(n, "steel", (x, Y(ym + 0.004), ZW), "y", 0.0305, 0.018, 28, 0.002)
    C(n, "steel", (x, Y(ym - 0.052), ZW), "y", 0.060, 0.010, 28)
    for i in range(5):
        a = 2 * np.pi * i / 5 + np.pi / 2
        C(n, "steel", (x + 0.0572 * np.cos(a), Y(ym - 0.010), ZW + 0.0572 * np.sin(a)), "y", 0.0060, 0.040, 10)
    n = f"wss_{tag}"
    B(n, "plastic", (x - 0.030, Y(ym - 0.115), ZW + 0.050), (0.020, 0.026, 0.018), 0.004, rot=(0, 30, 0))
    C(n, "plastic", (x - 0.022, Y(ym - 0.098), ZW + 0.040), "y", 0.0075, 0.022, 12)
    T(
        n,
        "rubber",
        [
            (x - 0.032, Y(ym - 0.126), ZW + 0.054),
            (x - 0.06, Y(ym - 0.17), ZW + 0.11),
            (x - (0.10 if front else -0.06), Y(ym - 0.25), ZW + 0.20),
        ],
        0.0032,
        6,
        h=0.03,
    )
    # caliper sits ahead of the front disc, ahead of and above the rear one
    n = f"caliper_{tag}"
    ca = 6 if front else 38
    aa = 33 if front else 27
    r0, r1 = (0.092, 0.160) if front else (0.084, 0.144)
    w = yd - t / 2 - 0.012
    ex = lambda nm, m, g, y0, y1: extrude(
        nm, m, g, min(Y(y0), Y(y1)), max(Y(y0), Y(y1)), "y", (x, 0, ZW), hd=0.03, ang=25
    )
    ex(n, "castiron", sector(r0 + 0.004, r1, aa, c=ca), w - 0.050, w)
    ex(n, "castiron", sector(R + 0.004, r1 + 0.006, aa * 0.62, c=ca), w - 0.012, yd + t / 2 + 0.013)
    ex(n, "castiron", sector(r0 + 0.022, r1 + 0.006, aa * 0.62, c=ca), yd + t / 2 + 0.012, yd + t / 2 + 0.026)
    for d in (-1, 1) if front else (0,):
        a = np.radians(ca + d * 0)
        p = (x + (r0 + r1) / 2 * np.cos(a), Y(w - 0.052), ZW + (r0 + r1) / 2 * np.sin(a))
        C(n, "castiron", p, "y", 0.030 if front else 0.024, 0.030, 24, 0.005)
    for d in (-1, 1):
        a = np.radians(ca + d * (aa + 6))
        p = (x + (r0 + 0.030) * np.cos(a), Y(w - 0.012), ZW + (r0 + 0.030) * np.sin(a))
        C(n, "steel", p, "y", 0.0085, 0.046, 10)
        B(n, "castiron", p, (0.034, 0.018, 0.026), 0.005, rot=(0, -np.degrees(a), 0))
    n = f"pads_{tag}"
    for y in (yd - t / 2 - 0.006, yd + t / 2 + 0.006):
        ex(n, "steeldark", sector(R - 0.050, R - 0.004, aa * 0.80, c=ca), y - 0.0055, y + 0.0055)
    T(
        f"brake_hose_{tag}",
        "rubber",
        [
            (x + 0.10 * np.cos(np.radians(ca)) + 0.0, Y(w - 0.066), ZW + 0.10 * np.sin(np.radians(ca)) + 0.02),
            (x + 0.05, Y(w - 0.12), ZW + 0.13),
            (x - 0.02 if front else x + 0.12, Y(w - 0.17), ZW + (0.21 if front else 0.08)),
        ],
        0.0055,
        8,
        h=0.025,
    )
    if not front:
        a = np.radians(ca)
        p = np.array([x + 0.108 * np.cos(a), Y(w - 0.090), ZW + 0.108 * np.sin(a)])
        n = f"epb_{tag}"
        B(n, "plastic", p + [0.004, 0, 0.018], (0.060, 0.045, 0.088), 0.012, 2, rot=(0, -ca + 12, 0))
        C(n, "plastic", p + [0.018, -s * 0.020, 0.040], "y", 0.0255, 0.070, 24, 0.004)
        B(n, "plastic", p + [-0.012, -s * 0.022, -0.026], (0.024, 0.030, 0.020), 0.004)


def front():
    for s in (1, -1):
        tg = "l" if s > 0 else "r"
        Y = lambda y: s * y
        n = f"knuckle_f{tg}"
        T(
            n,
            "castiron",
            [
                (1.352, Y(0.622), 0.500),
                (1.354, Y(0.655), 0.430),
                (1.358, Y(0.695), 0.360),
                (1.362, Y(0.722), 0.315),
                (1.358, Y(0.715), 0.245),
                (1.355, Y(0.706), 0.228),
            ],
            [0.026, 0.030, 0.040, 0.044, 0.030, 0.022],
            14,
            h=0.02,
        )
        T(
            n,
            "castiron",
            [(1.330, Y(0.715), 0.315), (1.280, Y(0.712), 0.310), (1.236, Y(0.700), 0.308)],
            [0.024, 0.018, 0.014],
            12,
        )
        T(
            n,
            "castiron",
            [(1.375, Y(0.715), 0.36), (1.430, Y(0.722), 0.37), (1.470, Y(0.730), 0.350)],
            [0.022, 0.018, 0.014],
            10,
        )
        n = f"strut_f{tg}"
        lo, hi = V3(1.352, Y(0.622), 0.440), V3(1.336, Y(0.556), 0.862)
        d = U(hi - lo)
        L = np.linalg.norm(hi - lo)
        C(n, "steeldark", lo + d * 0.095, d, 0.0265, 0.190, 22, 0.003)
        C(n, "chrome", lo + d * (L * 0.70), d, 0.0110, L * 0.55, 14)
        lathe(
            n,
            "steeldark",
            [(0.026, -0.006), (0.074, 0.004), (0.086, 0.012), (0.086, 0.015), (0.072, 0.008), (0.026, 0)],
            lo + d * 0.165,
            d,
            28,
        )
        lathe(
            n,
            "rubber",
            [
                (0.012, -0.050),
                (0.024, -0.048),
                (0.030, -0.030),
                (0.024, -0.018),
                (0.031, -0.004),
                (0.025, 0.010),
                (0.032, 0.026),
                (0.032, 0.040),
                (0, 0.040),
            ],
            hi - d * 0.052,
            d,
            18,
        )
        C(n, "rubber", hi - d * 0.008, d, 0.058, 0.022, 30, 0.006)
        C(n, "steel", hi + d * 0.012, d, 0.0125, 0.024, 6, ang=20)
        for i in range(3):
            a = 2 * np.pi * i / 3 + 0.4
            b = basis(d)
            C(n, "steel", hi + d * 0.010 + b[0] * 0.045 * np.cos(a) + b[1] * 0.045 * np.sin(a), d, 0.0045, 0.030, 8)
        spring(f"spring_f{tg}", "springmat", lo + d * 0.178, hi - d * 0.022, 0.0720, 0.0064, 4.6, 7, 18)
        n = f"arm_f{tg}"
        g = unary_union(
            [
                LineString([(1.355, 0.690), (1.375, 0.54), (1.392, 0.40)]).buffer(0.032),
                LineString([(1.355, 0.690), (1.290, 0.56), (1.185, 0.455), (1.075, 0.368)]).buffer(0.036),
                Pg([(1.355, 0.68), (1.385, 0.44), (1.30, 0.44), (1.22, 0.49)]),
            ]
        ).difference(
            unary_union(
                [
                    Point(1.325, 0.520).buffer(0.020),
                    Point(1.392, 0.392).buffer(0.022),
                    Point(1.075, 0.365).buffer(0.026),
                ]
            )
        )
        g = (
            g
            if s > 0
            else Pg(np.array(g.exterior.coords) * [1, -1], [np.array(i.coords) * [1, -1] for i in g.interiors])
        )
        extrude(n, "steeldark", g, 0.212, 0.242, "z", hd=0.03, ang=25)
        C(n, "rubber", (1.392, Y(0.392), 0.227), "x", 0.0215, 0.050, 20)
        C(n, "rubber", (1.075, Y(0.365), 0.227), "z", 0.0255, 0.050, 22)
        C(n, "steel", (1.392, Y(0.392), 0.227), "x", 0.007, 0.074, 8)
        n = f"balljoint_f{tg}"
        C(n, "steel", (1.355, Y(0.705), 0.216), "z", 0.0195, 0.028, 20, 0.004)
        C(n, "rubber", (1.355, Y(0.705), 0.240), "z", 0.0160, 0.020, 18, 0.005)
        C(n, "steel", (1.355, Y(0.705), 0.262), "z", 0.0068, 0.040, 10)
        n = f"tierod_{tg}"
        T(
            n,
            "steel",
            [(1.170, Y(0.420), 0.305), (1.215, Y(0.600), 0.307), (1.236, Y(0.690), 0.308)],
            0.0078,
            10,
            h=0.06,
        )
        C(n, "steel", (1.236, Y(0.700), 0.306), "z", 0.0150, 0.030, 16, 0.004)
        C(n, "rubber", (1.236, Y(0.700), 0.326), "z", 0.0125, 0.014, 16)
        bellows(
            "steering_rack",
            "rubber",
            [(1.170, Y(0.335), 0.305), (1.176, Y(0.390), 0.305), (1.186, Y(0.445), 0.306)],
            [0.030, 0.026, 0.013],
            7,
            18,
            amp=0.13,
        )
        n = "stab_bar_front"
        T(
            n,
            "steel",
            [
                (1.262, Y(0.600), 0.330),
                (1.190, Y(0.590), 0.292),
                (1.118, Y(0.545), 0.272),
                (1.092, Y(0.44), 0.272),
                (1.092, Y(0.20), 0.274),
                (1.092, 0, 0.274),
            ],
            0.0115,
            12,
            h=0.03,
        )
        C(n, "rubber", (1.092, Y(0.330), 0.274), "y", 0.0200, 0.032, 18)
        n = f"stab_link_f{tg}"
        T(n, "steel", [(1.264, Y(0.612), 0.330), (1.300, Y(0.618), 0.470), (1.322, Y(0.618), 0.560)], 0.0058, 8, h=0.08)
        for q in ((1.264, Y(0.606), 0.330), (1.322, Y(0.612), 0.560)):
            C(n, "steel", q, "y", 0.0135, 0.024, 14, 0.003)
        n = "subframe_front"
        T(
            n,
            "under",
            [
                (1.250, Y(0.375), 0.222),
                (1.400, Y(0.400), 0.232),
                (1.600, Y(0.430), 0.215),
                (1.820, Y(0.440), 0.212),
                (1.945, Y(0.420), 0.225),
            ],
            [0.036, 0.034, 0.026, 0.024, 0.024],
            12,
            h=0.05,
        )
        B(n, "under", (1.085, Y(0.365), 0.205), (0.100, 0.085, 0.022), 0.006)
        C(n, "steel", (1.055, Y(0.345), 0.190), "z", 0.014, 0.016, 6, ang=20)
        n = "body_front"
        B(n, "bodymetal", (1.50, Y(0.535), 0.520), (0.92, 0.070, 0.110), 0.010, 2)
        lathe(
            n,
            "bodymetal",
            [(0.020, 0.018), (0.070, 0.016), (0.096, 0.006), (0.108, -0.020), (0.112, -0.090)],
            (1.336, Y(0.556), 0.872),
            U(V3(-0.03, s * -0.13, 1)),
            32,
        )
    g = (
        box(1.03, -0.375, 1.275, 0.375)
        .buffer(0.022)
        .difference(
            unary_union(
                [
                    box(1.085, -0.20, 1.150, 0.02).buffer(0.02),
                    Point(1.235, 0.09).buffer(0.045),
                    box(1.085, 0.12, 1.15, 0.26).buffer(0.02),
                ]
            )
        )
    )
    extrude("subframe_front", "under", g, 0.185, 0.235, "z", hd=0.05, ang=25)
    T("subframe_front", "under", [(1.945, -0.43, 0.225), (1.950, 0, 0.225), (1.945, 0.43, 0.225)], 0.024, 12, h=0.1)
    C("steering_rack", "alu", (1.170, 0, 0.305), "y", 0.0265, 0.660, 24, 0.004)
    C("steering_rack", "alu", (1.170, 0.165, 0.318), V3(0.05, 0, 1), 0.031, 0.085, 22, 0.005)
    B("steering_rack", "alu", (1.170, -0.24, 0.285), (0.055, 0.045, 0.040), 0.008)
    B("steering_rack", "alu", (1.170, 0.27, 0.285), (0.055, 0.045, 0.040), 0.008)
    P = [(1.163, 0.168, 0.360), (1.120, 0.205, 0.420), (0.960, 0.300, 0.520)]
    T("steering_shaft", "steel", P, 0.0115, 12, h=0.05)
    for q, d in ((P[0], V3(-0.4, 0.35, 0.55)), (P[2], V3(-0.75, 0.45, 0.47))):
        C("steering_shaft", "steeldark", q, U(d), 0.0185, 0.052, 16, 0.004)


def steering():
    # assist motor and its control unit sit on the column, behind the dash
    a = V3(0.960, 0.300, 0.520)
    w = V3(0.365, 0.370, 0.905)
    m = V3(0.800, 0.368, 0.640)
    T("steering_column", "steel", [tuple(a), tuple(m)], 0.0125, 12)
    d = U(w - m)
    C("steering_column", "steeldark", m + d * 0.30, d, 0.026, 0.440, 20, 0.004)
    B("steering_column", "steeldark", m + d * 0.24 + V3(0, 0, 0.03), (0.170, 0.110, 0.020), 0.005, rot=(0, 31, 0))
    q = m + d * 0.075
    C("eps_motor", "alu", q, d, 0.052, 0.060, 28, 0.008)
    C("eps_motor", "alu", q + V3(0.02, -0.075, -0.012), V3(0.15, -1, -0.1), 0.0400, 0.105, 28, 0.006)
    B("eps_motor", "plastic", q + V3(0.032, -0.145, -0.020), (0.085, 0.050, 0.085), 0.010, 2, rot=(0, 20, 0))


def rear():
    for s in (1, -1):
        tg = "l" if s > 0 else "r"
        Y = lambda y: s * y
        T(
            "torsion_beam",
            "steeldark",
            [
                (-0.965, Y(0.570), 0.335),
                (-1.060, Y(0.560), 0.318),
                (-1.170, Y(0.570), 0.300),
                (-1.280, Y(0.620), 0.300),
                (-1.3625, Y(0.690), 0.3255),
            ],
            [0.026, 0.032, 0.036, 0.034, 0.034],
            14,
            h=0.03,
        )
        C("torsion_beam", "rubber", (-0.975, Y(0.565), 0.335), V3(0.25, s * 1, 0), 0.036, 0.062, 26, 0.004)
        B("torsion_beam", "bodymetal", (-0.965, Y(0.565), 0.385), (0.110, 0.080, 0.040), 0.006)
        C("torsion_beam", "steel", (-1.3625, Y(0.705), 0.3255), "y", 0.058, 0.020, 24)
        g = Point(-1.215, 0.500).buffer(0.070).union(box(-1.29, 0.48, -1.14, 0.60))
        g = g if s > 0 else Pg(np.array(g.exterior.coords) * [1, -1])
        extrude("torsion_beam", "steeldark", g, 0.292, 0.300, "z", hd=0.04, ang=25)
        spring(
            f"spring_r{tg}",
            "springmat",
            (-1.215, Y(0.500), 0.306),
            (-1.215, Y(0.498), 0.548),
            0.0540,
            0.0062,
            5.2,
            7,
            18,
            r1=0.060,
        )
        C(f"spring_r{tg}", "rubber", (-1.215, Y(0.498), 0.556), "z", 0.050, 0.018, 24, 0.004)
        C(f"spring_r{tg}", "rubber", (-1.215, Y(0.498), 0.505), "z", 0.021, 0.080, 18, 0.006)
        n = f"damper_r{tg}"
        lo, hi = V3(-1.468, Y(0.606), 0.292), V3(-1.520, Y(0.560), 0.775)
        d = U(hi - lo)
        C(n, "steeldark", lo + d * 0.150, d, 0.0250, 0.270, 20, 0.003)
        C(n, "chrome", lo + d * 0.350, d, 0.0075, 0.190, 12)
        lathe(
            n,
            "plastic",
            [(0.026, -0.12), (0.029, -0.119), (0.029, 0.055), (0.012, 0.066), (0, 0.066)],
            lo + d * 0.390,
            d,
            18,
        )
        C(n, "rubber", lo, "y", 0.0215, 0.036, 18)
        C(n, "rubber", hi, d, 0.034, 0.034, 20, 0.005)
        T(
            "torsion_beam",
            "steeldark",
            [(-1.390, Y(0.660), 0.310), (-1.440, Y(0.628), 0.298), (-1.468, Y(0.606), 0.292)],
            [0.024, 0.018, 0.014],
            10,
        )
    a = np.radians(np.linspace(215, 505, 20))
    q = np.c_[0.050 * np.cos(a), 0.044 * np.sin(a)]
    prof = np.r_[q, q[::-1] * 0.86]
    sweep(
        "torsion_beam",
        "steeldark",
        np.c_[np.full(9, -1.128), np.linspace(-0.565, 0.565, 9), np.full(9, 0.312)],
        [(u, v) for u, v in prof],
        (0, 0, 1),
        ang=35,
    )


def fuel():
    g = unary_union([box(-1.075, -0.455, -0.505, 0.455).buffer(0.022)]).difference(
        box(-1.2, -0.02, -0.40, 0.16).buffer(0.01)
    )
    extrude("fuel_tank", "tankmat", g, 0.212, 0.330, "z", hd=0.05, ang=30)
    B("fuel_tank", "tankmat", (-0.790, 0, 0.385), (0.600, 0.930, 0.130), 0.035, 3)
    for y in (-0.30, 0.32):
        B("fuel_tank", "steeldark", (-0.790, y, 0.208), (0.640, 0.038, 0.004), 0.001)
    c = V3(-0.720, 0.280, 0.455)
    C("fuel_pump", "plastic", c, "z", 0.066, 0.018, 30, 0.003)
    C("fuel_pump", "plastic", c + V3(0, 0, -0.115), "z", 0.050, 0.205, 26, 0.005)
    B("fuel_pump", "plastic", c + V3(0.015, 0.010, 0.018), (0.034, 0.030, 0.024), 0.004)
    T(
        "fuel_pump",
        "plastic",
        [tuple(c + V3(-0.05, 0, -0.14)), tuple(c + V3(-0.09, 0.07, -0.17)), tuple(c + V3(-0.10, 0.13, -0.19))],
        0.0025,
        6,
    )
    B("fuel_pump", "plastic", c + V3(-0.105, 0.145, -0.19), (0.040, 0.022, 0.018), 0.003)
    B("fuel_pump_module", "plastic", (-0.462, 0.300, 0.300), (0.022, 0.075, 0.060), 0.005, 2)
    for i, (dy, r) in enumerate(((0, 0.0050), (0.016, 0.0042), (0.032, 0.0042))):
        T(
            "fuel_line" if i < 1 else ("evap_line" if i < 2 else "brake_line_rear"),
            "steel" if i != 1 else "rubber",
            [
                (-0.700, 0.262 + dy, 0.472),
                (-0.560, 0.225 + dy, 0.440),
                (-0.440, 0.195 + dy, 0.300),
                (-0.20, 0.180 + dy, 0.205),
                (0.40, 0.176 + dy, 0.202),
                (0.92, 0.176 + dy, 0.215),
                (1.060, 0.178 + dy, 0.300),
                (1.125, 0.170 + dy, 0.480),
                (1.180, 0.150 + dy, 0.640),
                (1.320, 0.100 + dy * 0.8, 0.745),
                (1.480, 0.042 + dy * 0.5, 0.775),
            ],
            r,
            8,
            h=0.05,
        )
    T(
        "fuel_filler",
        "plastic",
        [
            (-1.425, 0.792, 0.905),
            (-1.420, 0.755, 0.850),
            (-1.390, 0.715, 0.740),
            (-1.330, 0.660, 0.580),
            (-1.200, 0.590, 0.470),
            (-1.070, 0.500, 0.405),
            (-1.020, 0.440, 0.385),
        ],
        [0.031, 0.028, 0.021, 0.020, 0.020, 0.021, 0.022],
        14,
        h=0.04,
    )
    C("fuel_cap", "plastic", (-1.428, 0.805, 0.924), U(V3(-0.1, 0.75, 0.5)), 0.0330, 0.022, 26, 0.004)
    B("fuel_cap", "plastic", (-1.430, 0.814, 0.933), (0.050, 0.010, 0.012), 0.003, rot=(-35, 0, 0))
    B("canister", "plastic", (-1.335, -0.200, 0.440), (0.150, 0.240, 0.115), 0.018, 3)
    for y in (-0.28, -0.20, -0.12):
        B("canister", "plastic", (-1.335, y, 0.440), (0.156, 0.006, 0.121), 0.016, 2)
    T(
        "evap_line",
        "rubber",
        [
            (-1.258, -0.150, 0.470),
            (-1.150, -0.02, 0.480),
            (-1.000, 0.150, 0.480),
            (-0.860, 0.260, 0.478),
            (-0.700, 0.278, 0.472),
        ],
        0.0060,
        8,
        h=0.05,
    )
    C("canister_valve", "plastic", (-1.335, -0.052, 0.455), "y", 0.021, 0.050, 20, 0.004)


def electrics():
    B("battery_24v", "alu", (0.280, -0.325, 0.222), (0.800, 0.168, 0.145), 0.014, 2)
    B("battery_24v", "steeldark", (0.280, -0.325, 0.298), (0.810, 0.178, 0.008), 0.003)
    for x in np.linspace(-0.08, 0.64, 13):
        B("battery_24v", "alu", (x, -0.325, 0.148), (0.010, 0.160, 0.008), 0.002)
    B("battery_24v", "orange", (0.692, -0.300, 0.225), (0.022, 0.060, 0.040), 0.005, 2)
    B("battery_24v", "plastic", (0.692, -0.370, 0.225), (0.020, 0.040, 0.030), 0.004)
    B("dcdc", "alu", (1.905, 0.610, 0.430), (0.175, 0.060, 0.145), 0.008, 2)
    for x in np.linspace(1.832, 1.978, 11):
        B("dcdc", "alu", (x, 0.648, 0.430), (0.004, 0.024, 0.135), 0.001)
    B("dcdc", "plastic", (1.875, 0.600, 0.515), (0.060, 0.034, 0.030), 0.005)
    T(
        "cable_24v",
        "orange",
        [
            (1.875, 0.590, 0.530),
            (1.840, 0.560, 0.570),
            (1.760, 0.500, 0.540),
            (1.690, 0.330, 0.590),
            (1.690, 0.100, 0.600),
        ],
        0.0075,
        10,
        h=0.04,
    )
    # brake actuator with reservoir on the driver's side of the firewall; ABS/DSC unit in the right rear corner
    C("brake_booster", "steeldark", (1.135, 0.330, 0.705), "x", 0.108, 0.085, 40, 0.012)
    C("brake_booster", "steeldark", (1.075, 0.330, 0.705), "x", 0.080, 0.050, 34, 0.010)
    C("master_cyl", "alu", (1.245, 0.330, 0.705), "x", 0.026, 0.150, 22, 0.004)
    B("brake_reservoir", "tank", (1.255, 0.330, 0.782), (0.125, 0.080, 0.062), 0.014, 3)
    B("brake_reservoir", "brakefluid", (1.255, 0.330, 0.774), (0.118, 0.073, 0.040), 0.010, 2)
    C("brake_reservoir", "plastic", (1.255, 0.330, 0.824), "z", 0.0260, 0.024, 26, 0.004)
    u = (1.140, -0.490, 0.640)
    B("dsc_unit", "alu", u, (0.085, 0.095, 0.100), 0.006, 2)
    B("dsc_unit", "plastic", (u[0] - 0.004, u[1] - 0.075, u[2] - 0.004), (0.110, 0.056, 0.118), 0.010, 2)
    C("dsc_unit", "steeldark", (u[0], u[1] + 0.084, u[2] - 0.004), "y", 0.0400, 0.078, 28, 0.005)
    B("dsc_unit", "steeldark", (u[0], u[1] + 0.01, u[2] - 0.070), (0.060, 0.110, 0.030), 0.006)
    for i in range(4):
        x = u[0] - 0.028 + 0.0185 * i
        C("dsc_unit", "steel", (x, u[1], u[2] + 0.056), "z", 0.0060, 0.014, 6, ang=20)
        T(
            "brake_line",
            "steel",
            [
                (x, u[1], u[2] + 0.062),
                (x, u[1] + 0.004, u[2] + 0.095 + 0.006 * i),
                (1.098 - 0.004 * i, -0.38 + 0.02 * i, u[2] + 0.125 + 0.008 * i),
                (1.090 - 0.004 * i, -0.10, u[2] + 0.120 + 0.010 * i),
            ]
            + (
                [
                    (1.090 - 0.004 * i, 0.12, u[2] + 0.095 + 0.01 * i),
                    (1.075, 0.190 + 0.02 * i, 0.46),
                    (1.045, 0.195 + 0.012 * i, 0.24),
                    (0.92, 0.20 + 0.012 * i, 0.205),
                ]
                if i < 2
                else [(1.095, 0.20, u[2] + 0.11), (1.130, 0.44, u[2] + 0.02), (1.260, 0.500, 0.560)]
            ),
            0.0026,
            6,
            h=0.05,
        )
    for i in (0, 1):
        T(
            "brake_line",
            "steel",
            [
                (u[0] + 0.043, u[1] - 0.012 + 0.024 * i, u[2] + 0.02),
                (1.215 + 0.01 * i, u[1] + 0.02, u[2] + 0.08),
                (1.105, -0.25, u[2] + 0.150),
                (1.105, 0.10, u[2] + 0.150),
                (1.180 + 0.05 * i, 0.24, u[2] + 0.120),
                (1.200 + 0.055 * i, 0.306, 0.705),
            ],
            0.0032,
            8,
            h=0.05,
        )
    B("srs_unit", "plastic", (0.100, 0, 0.418), (0.120, 0.090, 0.036), 0.006, 2)
    B("srs_unit", "yellow", (0.170, 0, 0.418), (0.024, 0.050, 0.024), 0.004)
    B("fusebox_cabin", "plastic", (0.795, 0.690, 0.470), (0.150, 0.040, 0.190), 0.008, 2)
    for i in range(5):
        for j in range(3):
            B(
                "fusebox_cabin",
                ("red", "blue", "yellow")[(i + j) % 3],
                (0.745 + 0.024 * i, 0.6675, 0.430 + 0.026 * j),
                (0.014, 0.008, 0.018),
                0.002,
            )
    B("obd_port", "plastic", (0.612, 0.485, 0.520), (0.026, 0.050, 0.024), 0.004, rot=(0, 35, 0))
    B("obd_port", "under", (0.604, 0.485, 0.509), (0.010, 0.042, 0.016), 0.002, rot=(0, 35, 0))
    B("hvac", "plastic", (0.720, -0.040, 0.640), (0.260, 0.360, 0.320), 0.040, 3)
    B("hvac", "plastic", (0.735, -0.330, 0.640), (0.230, 0.260, 0.230), 0.050, 3)
    C("blower", "plastic", (0.735, -0.345, 0.545), "z", 0.080, 0.100, 34, 0.010)
    C("blower", "steeldark", (0.735, -0.345, 0.490), "z", 0.036, 0.030, 24)
    B("cabin_filter", "paper", (0.640, -0.270, 0.660), (0.028, 0.205, 0.200), 0.003)
    for z in np.linspace(0.570, 0.750, 14):
        B("cabin_filter", "white", (0.6245, -0.270, z), (0.006, 0.198, 0.0045), 0.001)
    B("evaporator", "alu", (0.790, -0.020, 0.660), (0.055, 0.250, 0.230), 0.004)
    (
        B("horn", "plastic", (2.050, 0.300, 0.330), (0.040, 0.080, 0.080), 0.012, 2)
        if False
        else C("horn", "plastic", (2.045, -0.390, 0.390), "x", 0.038, 0.036, 24, 0.008)
    )


def sensors():
    B("radar_front", "plastic", (2.196, 0, 0.560), (0.030, 0.110, 0.090), 0.008, 2)
    B("camera_front", "plastic", (0.415, 0, 1.262), (0.110, 0.110, 0.034), 0.010, 2, rot=(0, 28, 0))
    C("camera_front", "lensdark", (0.470, 0, 1.243), "x", 0.013, 0.020, 18)
    for s in (1, -1):
        t = "l" if s > 0 else "r"
        B(
            f"radar_rear_{t}",
            "plastic",
            (-2.030, s * 0.655, 0.600),
            (0.034, 0.100, 0.085),
            0.008,
            2,
            rot=(0, 0, s * -38),
        )
        B(
            f"radar_corner_{t}",
            "plastic",
            (2.000, s * 0.690, 0.540),
            (0.034, 0.095, 0.080),
            0.008,
            2,
            rot=(0, 0, s * 50),
        )
        for i, (x, y, z) in enumerate(((2.165, s * 0.300, 0.420), (1.965, s * 0.760, 0.440))):
            C("sonar_front", "plastic", (x - 0.016, y, z), V3(1, s * (0.1 if i == 0 else 1.3), 0), 0.0115, 0.036, 16)
        for x, y in ((-2.110, s * 0.483), (-1.965, s * 0.735)):
            C("sonar_rear", "plastic", (x, y, 0.515), V3(-1, s * (0.1 if y * s < 0.6 else 1.6), 0), 0.0115, 0.036, 16)
        C("camera_360", "lensdark", (0.470, s * 0.930, 0.978), "z", 0.011, 0.014, 18)
    C("camera_360", "lensdark", (2.248, 0, 0.520), "x", 0.011, 0.014, 18)
    C("camera_rear", "lensdark", (-2.150, 0.060, 0.700), U(V3(-1, 0, -0.6)), 0.011, 0.020, 18)
    C("sonar_alarm", "plastic", (-1.70, 0.45, 0.62), "y", 0.02, 0.02, 16) if False else None


def underbody():
    # arch liners, closed inner wall, plain pan: they stop the shell reading as hollow; the workshop view hides them
    for x, yo in ((XF, 0.800), (XR, 0.805)):
        a = np.radians(np.linspace(-22, 202, 30))
        r = 0.352
        P = np.c_[x + r * np.cos(a), ZW + r * np.sin(a)]
        for s in (1, -1):
            y0, y1 = s * 0.545, s * yo
            V = np.r_[np.c_[P[:, 0], np.full(30, y0), P[:, 1]], np.c_[P[:, 0], np.full(30, y1), P[:, 1]]]
            F = [f for i in range(29) for f in ((i, i + 1, i + 30), (i + 1, i + 31, i + 30))]
            orient(add("liner", "liner_w", V, np.array(F), ang=60), pt=(x, s * 0.67, ZW))
            tri = Delaunay(P).simplices
            orient(add("liner", "liner_w", np.c_[P[:, 0], np.full(30, y0), P[:, 1]], tri, ang=60), d=V3(0, s, 0))
    g = Pg(
        [
            (2.13, -0.45),
            (2.13, 0.45),
            (1.93, 0.70),
            (1.76, 0.78),
            (-1.80, 0.78),
            (-1.98, 0.66),
            (-1.98, -0.66),
            (-1.80, -0.78),
            (1.76, -0.78),
            (1.93, -0.70),
        ]
    )
    w = unary_union(
        [
            box(x - 0.375, s * 0.54 - (0 if s > 0 else 0.4), x + 0.375, s * 0.54 + (0.4 if s > 0 else 0))
            for x in (XF, XR)
            for s in (1, -1)
        ]
    )
    g = g.difference(w)
    f = g.intersection(box(-1.02, -1, 3, 1))
    r = g.intersection(box(-3, -1, -1.02, 1)).difference(box(-3, -0.62, -1.74, 0.62))
    extrude("under_cover", "liner_w", f, 0.182, 0.188, "z", hd=0.12, ang=25)
    extrude("under_cover", "liner_w", r, 0.400, 0.406, "z", hd=0.12, ang=25)
    B("under_cover", "liner_w", (-1.02, 0, 0.295), (0.006, 1.08, 0.22), 0.002)
    C("spare", "rubber", (-1.800, 0, 0.500), "z", 0.300, 0.115, 48, 0.030)
    C("spare", "steel", (-1.800, 0, 0.530), "z", 0.205, 0.070, 40, 0.006)
    C("subwoofer", "plastic", (-1.800, 0, 0.565), "z", 0.150, 0.070, 40, 0.016)
    lathe(
        "subwoofer",
        "under",
        [(0, 0.012), (0.030, 0.014), (0.060, 0.004), (0.090, 0.010), (0.098, 0.014), (0.104, 0.010)],
        (-1.800, 0, 0.592),
        "z",
        36,
    )


if __name__ == "__main__":
    import pickle

    mk.PARTS.clear()
    n0 = 0
    for t, x, s, f in (("fl", XF, 1, 1), ("fr", XF, -1, 1), ("rl", XR, 1, 0), ("rr", XR, -1, 0)):
        corner(t, x, s, f)
    print("corners", tris())
    for fn in (front, steering, rear, fuel, electrics, sensors, underbody):
        n0 = tris()
        fn()
        print(f"{fn.__name__:10s}{tris()-n0:7d}")
    pickle.dump(list(mk.PARTS), open("chassis.pkl", "wb"))
    print("total", tris(), "parts", len(mk.PARTS), "names", len({p["name"] for p in mk.PARTS}))
