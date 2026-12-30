"""Skyactiv-G 2.0 power unit, transaxle and engine-bay ancillaries. x forward, y left, z up; crank axis along y."""

from kit import *
import mk

XE, ZE = 1.585, 0.405
CY = (-0.345, -0.2535, -0.162, -0.0705)
BORE = 0.04175
THROW = 0.0456
ROD = 0.155
COMP = 0.029
DECK = ZE + THROW + ROD + COMP
Y0, Y1 = -0.398, -0.018
TI = 18.0
CAMX = 0.058
CAMZ = 0.768 - DECK
PUL = dict(
    crank=(XE, ZE, 0.075, 1),
    wp=(1.433, 0.515, 0.057, 1),
    alt=(1.727, 0.556, 0.029, 1),
    ac=(1.763, 0.418, 0.056, 1),
    ten=(1.683, 0.497, 0.031, -1),
)


def internals():
    """Moving parts at their own origins; the page places and animates them."""
    # piston: origin at the pin, crown up. Pent crown with the central cavity that gives a round flame room
    p = [
        (0, COMP - 0.0045),
        (0.008, COMP - 0.0040),
        (0.015, COMP - 0.0008),
        (0.0185, COMP + 0.0062),
        (0.021, COMP + 0.0072),
        (0.030, COMP + 0.0035),
        (0.0385, COMP),
        (0.0411, COMP - 0.0006),
    ]
    z = COMP - 0.0045
    for w in (0.0012, 0.0012, 0.0022):
        p += [(0.0413, z), (0.0386, z - 0.0002), (0.0386, z - w), (0.0413, z - w - 0.0002)]
        z -= w + 0.0040
    p += [(0.0414, z), (0.0414, -0.004), (0.0408, -0.014), (0.0375, -0.014), (0.0365, z - 0.004), (0, z - 0.003)]
    lathe("piston", "alu", p, (0, 0, 0), "z", 36, ang=28)
    for i, zz in enumerate((COMP - 0.0052, COMP - 0.0104, COMP - 0.0162)):
        lathe(
            "piston",
            "steel",
            [(0.0390, -0.0006), (0.04165, -0.0006), (0.04165, 0.0006), (0.0390, 0.0006)],
            (0, 0, zz),
            "z",
            36,
        )
    C("piston", "steel", (0, 0, 0), "y", 0.0100, 0.058, 16)
    # rod: origin at the pin, crank end below
    for r, ri, zc, w in ((0.0155, 0.0101, 0, 0.019), (0.0305, 0.0242, -ROD, 0.0195)):
        lathe(
            "rod",
            "steel",
            [
                (ri, -w / 2),
                (r - 0.001, -w / 2),
                (r, -w / 2 + 0.001),
                (r, w / 2 - 0.001),
                (r - 0.001, w / 2),
                (ri, w / 2),
                (ri, -w / 2),
            ],
            (0, 0, zc),
            "y",
            28,
        )
    for hx, hy in ((0.0105, 0.0035), (0.0035, 0.0085)):
        v = []
        for zz, k in ((-0.013, 0.78), (-ROD + 0.027, 1.35)):
            v += [(-hx * k, -hy, zz), (hx * k, -hy, zz), (hx * k, hy, zz), (-hx * k, hy, zz)]
        add(
            "rod",
            "steel",
            np.array(v),
            [(0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)],
            ang=20,
        )
    for s in (-1, 1):
        C("rod", "steel", (s * 0.0262, 0, -ROD - 0.004), "z", 0.0058, 0.040, 10)
    # crank: origin on the axis at y=0 of the car, number 1 up
    m = [CY[0] - 0.0458] + [(CY[i] + CY[i + 1]) / 2 for i in range(3)] + [CY[3] + 0.0458]
    for y in m:
        C("crank", "steel", (0, y, 0), "y", 0.0245, 0.0290, 28)
    for i, y in enumerate(CY):
        s = 1 if i in (0, 3) else -1
        C("crank", "steel", (0, y, s * THROW), "y", 0.0238, 0.0230, 28)
        for sy in (-1, 1):
            a = np.linspace(np.radians(205), np.radians(335), 14)
            q = np.r_[
                np.c_[0.071 * np.cos(a), 0.071 * np.sin(a)],
                [
                    [0.036, 0.010],
                    [0.030, THROW + 0.010],
                    [0.016, THROW + 0.027],
                    [-0.016, THROW + 0.027],
                    [-0.030, THROW + 0.010],
                    [-0.036, 0.010],
                ],
            ]
            q[:, 1] *= 1
            g = Pg(q * [1, s]).buffer(0.003).buffer(-0.003)
            extrude("crank", "steel", g, -0.0055, 0.0055, "y", (0, y + sy * 0.0170, 0), ang=30, hd=0.012)
    C("crank", "steel", (0, -0.424, 0), "y", 0.0160, 0.060, 20)
    C("crank", "steel", (0, -0.018, 0), "y", 0.040, 0.012, 28)
    lathe(
        "crank",
        "steel",
        [(0.020, -0.0055), (0.0215, -0.0055), (0.0235, -0.003), (0.0235, 0.003), (0.0215, 0.0055), (0.020, 0.0055)],
        (0, -0.4075, 0),
        "y",
        26,
        ang=20,
    )
    # camshafts: origin on the cam axis. Lobe angle = where the nose points when the valve is fully open (0 = towards the valve)
    fire = (0, 540, 180, 360)  # crank angle at which each cylinder fires, order 1-3-4-2
    for nm, sx, peak in (("cam_in", 1, 470), ("cam_ex", -1, 250)):
        C(nm, "steel", (0, (Y0 + Y1) / 2 - 0.004, 0), "y", 0.0115, 0.400, 20)
        for y in [Y0 + 0.012] + [(CY[i] + CY[i + 1]) / 2 for i in range(3)] + [Y1 - 0.010]:
            C(nm, "steel", (0, y, 0), "y", 0.0142, 0.016, 22)
        th = np.radians(sx * TI)
        for i, cy in enumerate(CY):
            at = np.radians((peak + fire[i]) / 2)  # cam angle at full lift; the cam turns with the crank, about +y
            for o in (-0.0185, 0.0185):
                a = np.linspace(0, 2 * np.pi, 30, endpoint=False)
                r = 0.0155 + 0.0088 * np.exp(-((np.angle(np.exp(1j * a)) / 0.62) ** 2)) * 1.0
                # at full lift the nose points down the stem: direction (-sin th, -cos th); undo the cam rotation
                nose = np.array([-np.sin(th), -np.cos(th)])
                ang0 = np.arctan2(nose[1], nose[0])
                A = a + ang0 + at
                pts = np.c_[r * np.cos(A), r * np.sin(A)]
                extrude(nm, "steel", Pg(pts), -0.0062, 0.0062, "y", (0, cy + o, 0), hd=0.004, ang=40)
        lathe(
            nm,
            "steel",
            [
                (0.012, -0.0045),
                (0.0405, -0.0045),
                (0.0430, -0.0025),
                (0.0430, 0.0025),
                (0.0405, 0.0045),
                (0.012, 0.0045),
            ],
            (0, -0.4075, 0),
            "y",
            40,
            ang=20,
        )
    # valves: origin at the seat face centre, stem up
    for nm, R in (("valve_in", 0.0168), ("valve_ex", 0.0142)):
        lathe(
            nm,
            "steel" if nm == "valve_in" else "steeldark",
            [
                (0, -0.0010),
                (R * 0.93, -0.0010),
                (R, 0.0002),
                (R, 0.0014),
                (R * 0.62, 0.0052),
                (0.0060, 0.0115),
                (0.0031, 0.020),
                (0.0030, 0.0985),
                (0.0024, 0.1000),
                (0, 0.1000),
            ],
            (0, 0, 0),
            "z",
            20,
            ang=34,
        )
    spring("valve_spring", "steel", (0, 0, 0.058), (0, 0, 0.090), 0.0098, 0.00145, 4.6, 5, 12)
    C("valve_spring", "steel", (0, 0, 0.0915), "z", 0.0118, 0.003, 16)
    return mk.PARTS


def block():
    zb = ZE - 0.085
    zc = ZE + 0.080
    mains = [CY[0] - 0.0458] + [(CY[i] + CY[i + 1]) / 2 for i in range(3)] + [CY[3] + 0.0458]
    cut = [box(Y0, zb, Y1, DECK)]
    cut = cut[0]
    for c in CY:
        cut = cut.difference(
            unary_union([box(c - BORE, zc - 0.004, c + BORE, DECK + 1), box(c - 0.0315, zb - 1, c + 0.0315, zc)])
        )
    for y in mains:
        cut = cut.difference(box(y - 0.0155, ZE - 0.0255, y + 0.0155, ZE + 0.0255))
    # water jacket slots either side of the bore row
    cut = cut.difference(
        unary_union(
            [
                box(Y0 + 0.007, DECK - 0.075, Y0 + 0.0095, DECK - 0.012),
                box(Y1 - 0.0095, DECK - 0.075, Y1 - 0.007, DECK - 0.012),
            ]
        )
    )
    for g in (cut.geoms if hasattr(cut, "geoms") else [cut]):
        extrude("block_rear", "cutface", g, -0.003, 0, "x", (XE, 0, 0), hd=0.05, ang=25)
    for c in CY:
        orient(
            lathe(
                "block_rear",
                "liner",
                [(BORE, zc - 0.004), (BORE, DECK)],
                (XE, c, 0),
                "z",
                20,
                arc=(np.pi / 2, 3 * np.pi / 2),
            ),
            pt=(XE + 0.3, c, 0.55),
        )
        a = np.linspace(np.pi / 2, 3 * np.pi / 2, 15)[::-1]
        q = np.c_[XE + 0.092 * np.cos(a), ZE + 0.004 + 0.080 * np.sin(a)]
        shell(
            "block_rear",
            "alu",
            np.r_[[[XE, zc]], q[1:-1], [[XE, zb + 0.004]]],
            c - 0.0315,
            c + 0.0315,
            False,
            pt=(XE + 0.2, c, ZE),
        )
        for s in (-1, 1):
            g = Pg(np.r_[[[XE, zc]], q[1:-1], [[XE, zb + 0.004]]]).buffer(0).difference(Point(XE, ZE).buffer(0.0255))
            (
                orient(
                    extrude("block_rear", "alu", g, -0.0004, 0.0004, "y", (0, c + s * 0.0317, 0), hd=0.03, ang=20),
                    d=V3(0, -s, 0),
                )
                if False
                else extrude("block_rear", "alu", g, -0.0004, 0.0004, "y", (0, c + s * 0.0319, 0), hd=0.03, ang=20)
            )
    pr = [
        (XE, DECK),
        (XE - 0.088, DECK),
        (XE - 0.092, DECK - 0.014),
        (XE - 0.086, DECK - 0.018),
        (XE - 0.088, ZE + 0.098),
        (XE - 0.112, ZE + 0.045),
        (XE - 0.114, ZE - 0.040),
        (XE - 0.104, zb + 0.012),
        (XE - 0.112, zb + 0.010),
        (XE - 0.112, zb),
        (XE, zb),
    ]
    shell("block_rear", "alu", pr, Y0, Y1, True, pt=(XE - 0.6, -0.2, 0.5), k=2)
    pf = [(2 * XE - x, z) for x, z in pr]
    g = Pg(pf)
    extrude("block_front", "alu", g, Y0, Y1, "y", hd=0.2, ang=25)
    for s, nm in ((-1, "block_rear"), (1, "block_front")):
        for i, y in enumerate(np.linspace(Y0 + 0.045, Y1 - 0.045, 5)):
            B(nm, "alu", (XE + s * 0.099, y, ZE + 0.075), (0.030, 0.0055, 0.115), 0.002, rot=(0, s * 18, 0))
        for z in (ZE + 0.125, ZE + 0.165):
            B(nm, "alu", (XE + s * 0.0875, (Y0 + Y1) / 2, z), (0.008, 0.36, 0.005), 0.002)
        for y in CY[:3]:
            C(nm, "steel", (XE + s * 0.0885, y + 0.046, ZE + 0.145), "x", 0.0135, 0.006, 18)
    # lower block / ladder frame bolts, bellhousing flange
    extrude(
        "block_rear",
        "alu",
        Pg(
            [
                (XE - 0.128, ZE - 0.075),
                (XE - 0.118, ZE + 0.06),
                (XE - 0.07, ZE + 0.150),
                (XE, ZE + 0.170),
                (XE, ZE - 0.10),
                (XE - 0.09, ZE - 0.10),
            ]
        ),
        Y1 - 0.002,
        Y1 + 0.012,
        "y",
        hd=0.05,
        ang=25,
    )
    extrude(
        "block_front",
        "alu",
        Pg(
            [
                (XE + 0.128, ZE - 0.075),
                (XE + 0.118, ZE + 0.06),
                (XE + 0.07, ZE + 0.150),
                (XE, ZE + 0.170),
                (XE, ZE - 0.10),
                (XE + 0.09, ZE - 0.10),
            ]
        ),
        Y1 - 0.002,
        Y1 + 0.012,
        "y",
        hd=0.05,
        ang=25,
    )
    # sump, cut like the block; oil at the full mark
    zt = zb - 0.001
    ps = [
        (XE, 0.2065),
        (XE - 0.060, 0.2055),
        (XE - 0.084, 0.217),
        (XE - 0.092, 0.250),
        (XE - 0.110, zt - 0.010),
        (XE - 0.112, zt),
    ]
    shell("oil_pan", "steeldark", ps, Y0 + 0.004, Y1 - 0.004, True, pt=(XE - 0.5, -0.2, 0.1), close=[(XE, zt)])
    g = box(Y0 + 0.004, 0.2065, Y1 - 0.004, zt).difference(box(Y0 + 0.008, 0.2105, Y1 - 0.008, zt + 0.1))
    extrude("oil_pan", "cutface", g, -0.003, 0, "x", (XE, 0, 0), hd=0.1)
    pin = [
        (XE - 0.0005, 0.2105),
        (XE - 0.058, 0.2095),
        (XE - 0.080, 0.220),
        (XE - 0.088, 0.252),
        (XE - 0.106, zt - 0.010),
        (XE - 0.108, zt),
    ]
    shell("oil_pan", "steeldark", pin, Y0 + 0.008, Y1 - 0.008, False, pt=(XE, -0.2, 0.5))
    shell(
        "oil_pan_front",
        "steeldark",
        [(2 * XE - x, z) for x, z in ps],
        Y0 + 0.004,
        Y1 - 0.004,
        True,
        pt=(XE + 0.5, -0.2, 0.1),
        close=[(XE, zt)],
    )
    zo = 0.262
    g = Pg(
        [
            (XE - 0.001, 0.211),
            (XE - 0.057, 0.2105),
            (XE - 0.078, 0.2205),
            (XE - 0.0862, 0.252),
            (XE - 0.0895, zo),
            (XE - 0.001, zo),
        ]
    )
    extrude("engine_oil", "oil", g, Y0 + 0.0085, Y1 - 0.0085, "y", hd=0.1)
    C("oil_pump", "alu", (XE - 0.030, Y0 + 0.040, 0.305), "y", 0.034, 0.030, 24)
    T(
        "oil_pump",
        "steeldark",
        [
            (XE - 0.030, Y0 + 0.058, 0.300),
            (XE - 0.030, -0.29, 0.285),
            (XE - 0.032, -0.262, 0.245),
            (XE - 0.032, -0.258, 0.232),
        ],
        0.0085,
        10,
    )
    C("oil_pump", "steeldark", (XE - 0.032, -0.258, 0.226), "z", 0.030, 0.012, 22)
    C("drain_plug", "steel", (XE - 0.030, Y1 - 0.055, 0.2015), "z", 0.0105, 0.010, 6, ang=20)
    C("drain_plug", "copper", (XE - 0.030, Y1 - 0.055, 0.2068), "z", 0.0125, 0.0016, 18)
    # filter hangs at the rear, belt end; adapter carries the oil control solenoid and the pressure/temperature sender
    lathe(
        "oil_filter",
        "filter",
        [(0, -0.045), (0.026, -0.045), (0.0325, -0.040), (0.0335, 0.030), (0.0345, 0.038), (0.0345, 0.044), (0, 0.044)],
        (XE - 0.122, -0.318, 0.262),
        "z",
        28,
    )
    for k in range(12):
        a = 2 * np.pi * k / 12
        B(
            "oil_filter",
            "filter",
            (XE - 0.122 + 0.0320 * np.cos(a), -0.318 + 0.0320 * np.sin(a), 0.236),
            (0.004, 0.004, 0.030),
            0.0012,
            rot=(0, 0, np.degrees(a)),
        )
    B("oil_filter_base", "alu", (XE - 0.116, -0.318, 0.325), (0.062, 0.075, 0.040), 0.010, 2)
    C("oil_solenoid", "plastic", (XE - 0.140, -0.352, 0.372), "z", 0.0125, 0.056, 18)
    B("oil_solenoid", "plastic", (XE - 0.151, -0.352, 0.405), (0.022, 0.018, 0.016), 0.004)
    C("sens_oilpress", "brass", (XE - 0.140, -0.300, 0.372), "z", 0.0095, 0.026, 6)
    C("sens_oilpress", "plastic", (XE - 0.140, -0.300, 0.398), "z", 0.0085, 0.030, 16)


def head():
    zh = 0.752
    pr = [
        (XE - 0.090, DECK),
        (XE - 0.094, DECK + 0.028),
        (XE - 0.100, DECK + 0.050),
        (XE - 0.084, zh - 0.018),
        (XE - 0.092, zh - 0.014),
        (XE - 0.092, zh),
        (XE + 0.092, zh),
        (XE + 0.092, zh - 0.014),
        (XE + 0.084, zh - 0.018),
        (XE + 0.108, DECK + 0.066),
        (XE + 0.100, DECK + 0.030),
        (XE + 0.090, DECK),
    ]
    extrude("head", "alu", Pg(pr), Y0, Y1, "y", hd=0.2, ang=25)
    C("head", "steel", (XE, (Y0 + Y1) / 2, DECK - 0.0002), "z", 0.0001, 0.0001, 4)
    B("head_gasket", "steel", (XE, (Y0 + Y1) / 2, DECK + 0.0004), (0.184, Y1 - Y0, 0.0012), 0.0004)
    for i, c in enumerate(CY):
        # half dome of the combustion room, seen in the cutaway
        orient(
            lathe(
                "chamber",
                "steeldark",
                [
                    (BORE, DECK + 0.0012),
                    (BORE * 0.92, DECK + 0.0030),
                    (BORE * 0.60, DECK + 0.0100),
                    (BORE * 0.25, DECK + 0.0140),
                    (0, DECK + 0.0142),
                ],
                (XE, c, 0),
                "z",
                18,
                arc=(np.pi / 2, 3 * np.pi / 2),
            ),
            pt=(XE + 0.05, c, DECK - 0.05),
        )
        for s, m, x0 in ((1, "port", 0.0), (-1, "port", 0.0)):
            for o in (-0.0185, 0.0185):
                P = [
                    (XE + s * 0.026, c + o, DECK + 0.018),
                    (XE + s * 0.045, c + o, DECK + 0.038),
                    (XE + s * 0.075, c + o * 0.7, DECK + (0.052 if s > 0 else 0.046)),
                    (XE + s * 0.103, c + o * 0.55, DECK + (0.060 if s > 0 else 0.050)),
                ]
                T(
                    "port_in" if s > 0 else "port_ex",
                    "portin" if s > 0 else "portex",
                    P,
                    0.0132 if s > 0 else 0.0115,
                    10,
                    cap=False,
                )
    # plugs, coils (each its own id: the ion/misfire codes name the cylinder), injectors
    for i, c in enumerate(CY):
        n = f"plug_{i+1}"
        zt = DECK + 0.0140
        C(n, "ceramic", (XE, c, zt + 0.052), "z", 0.0050, 0.050, 14)
        C(n, "steel", (XE, c, zt + 0.022), "z", 0.0085, 0.016, 6, ang=20)
        C(n, "steel", (XE, c, zt + 0.007), "z", 0.0060, 0.018, 14)
        C(n, "steel", (XE, c, zt - 0.0045), "z", 0.0013, 0.006, 8)
        B(n, "steel", (XE + 0.003, c, zt - 0.0088), (0.0085, 0.0024, 0.0012), 0.0004)
        B(n, "steel", (XE + 0.0065, c, zt - 0.005), (0.0014, 0.0024, 0.0085), 0.0004)
        n = f"coil_{i+1}"
        C(n, "plastic", (XE, c, 0.752), "z", 0.0105, 0.070, 16)
        B(n, "plastic", (XE - 0.004, c, 0.796), (0.050, 0.034, 0.026), 0.006, 2)
        B(n, "plastic", (XE - 0.036, c, 0.792), (0.022, 0.020, 0.016), 0.003)
        B(n, "plastic", (XE + 0.026, c, 0.788), (0.022, 0.014, 0.008), 0.003)
        bolt(n, (XE + 0.030, c, 0.792), "z", 0.0055, 0.005)
        n = f"injector_{i+1}"
        a = np.radians(27)
        d = V3(np.cos(a), 0, np.sin(a))
        p0 = V3(XE + 0.034, c, DECK + 0.0085)
        lathe(
            n,
            "steel",
            [
                (0, 0),
                (0.0032, 0),
                (0.0034, 0.022),
                (0.0060, 0.026),
                (0.0062, 0.045),
                (0.0095, 0.048),
                (0.0095, 0.066),
                (0.0070, 0.070),
                (0.0070, 0.086),
                (0, 0.086),
            ],
            p0,
            d,
            14,
        )
        B(n, "plastic", p0 + d * 0.058 + V3(-0.006, 0.0, 0.014), (0.016, 0.012, 0.018), 0.003, rot=(0, -27, 0))
    r = V3(XE + 0.034, 0, DECK + 0.0085) + V3(np.cos(np.radians(27)), 0, np.sin(np.radians(27))) * 0.090
    T(
        "fuel_rail",
        "steel",
        [(r[0], Y0 + 0.012, r[2]), (r[0], -0.2, r[2]), (r[0], Y1 + 0.004, r[2])],
        0.0105,
        12,
        h=0.05,
    )
    for c in CY:
        B("fuel_rail", "steel", (r[0] - 0.004, c, r[2] - 0.002), (0.022, 0.022, 0.022), 0.003)
    C("sens_fuelpress", "brass", (r[0], Y0 + 0.002, r[2]), "y", 0.0095, 0.022, 6)
    C("sens_fuelpress", "plastic", (r[0], Y0 - 0.022, r[2]), "y", 0.0090, 0.030, 16)
    # high-pressure pump on the exhaust cam, gearbox end, and its steel pipe to the rail
    hp = (XE - 0.044, 0.006, 0.795)
    C("hp_pump", "steel", hp, "z", 0.0235, 0.044, 24, 0.004)
    C("hp_pump", "alu", (hp[0], hp[1], hp[2] - 0.034), "z", 0.018, 0.030, 20)
    C("hp_pump", "steel", (hp[0], hp[1] + 0.027, hp[2]), "y", 0.0080, 0.024, 14)
    B("hp_pump", "plastic", (hp[0] - 0.030, hp[1], hp[2] + 0.004), (0.024, 0.018, 0.016), 0.003)
    T(
        "fuel_pipe_hp",
        "steel",
        [
            (hp[0], hp[1] + 0.040, hp[2]),
            (hp[0] + 0.012, hp[1] + 0.052, hp[2] - 0.010),
            (XE + 0.06, 0.040, 0.735),
            (r[0] + 0.004, 0.030, r[2] + 0.012),
            (r[0], 0.010, r[2]),
            (r[0], Y1 + 0.002, r[2]),
        ],
        0.0042,
        8,
    )
    # cam cover, oil cap, dipstick, PCV
    pc = [
        (XE - 0.088, zh),
        (XE - 0.084, zh + 0.020),
        (XE - 0.062, zh + 0.036),
        (XE - 0.030, zh + 0.034),
        (XE - 0.024, zh + 0.020),
        (XE + 0.024, zh + 0.020),
        (XE + 0.030, zh + 0.034),
        (XE + 0.062, zh + 0.036),
        (XE + 0.084, zh + 0.020),
        (XE + 0.088, zh),
    ]
    extrude("cam_cover", "plastic", Pg(pc), Y0 + 0.002, Y1 - 0.002, "y", hd=0.2, ang=30)
    C("oil_cap", "plastic", (XE + 0.012, -0.300, 0.862), "z", 0.0235, 0.018, 28, 0.004)
    B("oil_cap", "plastic", (XE + 0.012, -0.300, 0.873), (0.038, 0.009, 0.010), 0.003)
    C("cam_cover", "plastic", (XE + 0.012, -0.300, 0.822), "z", 0.0195, 0.064, 24)
    T(
        "dipstick",
        "steel",
        [
            (XE + 0.066, -0.245, 0.40),
            (XE + 0.098, -0.245, 0.60),
            (XE + 0.062, -0.248, 0.80),
            (XE + 0.052, -0.248, 0.852),
        ],
        0.0036,
        8,
        h=0.05,
    )
    T(
        "dipstick",
        "yellow",
        [
            (XE + 0.052, -0.248, 0.850),
            (XE + 0.052, -0.262, 0.866),
            (XE + 0.052, -0.248, 0.880),
            (XE + 0.052, -0.234, 0.866),
        ],
        0.0032,
        8,
        h=0.008,
        closed=False,
    )
    C("dipstick", "yellow", (XE + 0.052, -0.248, 0.850), "z", 0.0075, 0.012, 14)
    # actuators and cam sensors at the ends of the cams
    C("svt_in", "alu", (XE + CAMX, -0.438, DECK + CAMZ), "y", 0.034, 0.042, 28, 0.005)
    C("svt_in", "plastic", (XE + CAMX, -0.463, DECK + CAMZ), "y", 0.026, 0.012, 24)
    B("svt_in", "plastic", (XE + CAMX + 0.020, -0.452, DECK + CAMZ + 0.034), (0.022, 0.026, 0.018), 0.003)
    C("svt_ex", "alu", (XE - CAMX, -0.436, DECK + CAMZ), "y", 0.0325, 0.034, 28, 0.004)
    C("svt_ex", "plastic", (XE - CAMX, -0.458, DECK + CAMZ - 0.004), "y", 0.012, 0.026, 16)
    B("svt_ex", "plastic", (XE - CAMX - 0.012, -0.470, DECK + CAMZ + 0.012), (0.018, 0.014, 0.018), 0.003)
    for n, s in (("sens_cmp_in", 1), ("sens_cmp_ex", -1)):
        C(n, "plastic", (XE + s * CAMX, -0.040, 0.800), "z", 0.0080, 0.030, 14)
        B(n, "plastic", (XE + s * CAMX, -0.040, 0.818), (0.024, 0.015, 0.013), 0.003)
    C("sens_knock", "steel", (XE + 0.104, -0.205, ZE + 0.118), "x", 0.0125, 0.016, 18)
    C("sens_knock", "plastic", (XE + 0.112, -0.205, ZE + 0.118), "x", 0.0155, 0.010, 18)
    B("sens_knock", "plastic", (XE + 0.112, -0.205, ZE + 0.140), (0.012, 0.016, 0.024), 0.003)
    B("sens_ckp", "plastic", (XE - 0.070, -0.432, ZE - 0.040), (0.032, 0.018, 0.020), 0.004, rot=(0, 28, 0))
    C("sens_ckp", "plastic", (XE - 0.094, -0.440, ZE - 0.052), "x", 0.0075, 0.022, 12)


def timing():
    cs = [(XE, ZE, 0.0235), (XE + CAMX, DECK + CAMZ, 0.0440), (XE - CAMX, DECK + CAMZ, 0.0440)]
    h = unary_union([Point(x, z).buffer(r, 64) for x, z, r in cs]).convex_hull
    q = np.array(h.exterior.coords)[:-1]
    ls = LineString(np.r_[q, q[:1]])
    n = 128
    P = np.array([ls.interpolate(i / n, normalized=True).coords[0] for i in range(n)])
    P3 = np.c_[P[:, 0], np.full(n, -0.4075), P[:, 1]]
    sweep(
        "timing_chain",
        "steeldark",
        P3,
        [(-0.0032, -0.0042), (0.0032, -0.0042), (0.0032, 0.0042), (-0.0032, 0.0042)],
        (0, 1, 0),
        True,
        ang=30,
    )
    # link plates as short dark/bright blocks
    for k in range(0, n, 2):
        a = P3[k]
        b = P3[(k + 1) % n]
        B(
            "timing_chain",
            "steel",
            (a + b) / 2,
            (np.linalg.norm(b - a) * 0.9, 0.0100, 0.0052),
            0.0012,
            rot=(0, -np.degrees(np.arctan2(b[2] - a[2], b[0] - a[0])), 0),
        )
    for s, nm in ((1, "chain_guide"), (-1, "chain_guide")):
        t = np.linspace(0, 1, 12)
        x = (
            XE
            + s * (0.0275 + (CAMX + 0.044 - 0.0275) * t + (-0.012 if s < 0 else -0.004) * np.sin(np.pi * t))
            + s * 0.0045
        )
        z = ZE + 0.02 + (DECK + CAMZ - 0.03 - ZE - 0.02) * t
        sweep(
            nm,
            "plastic",
            np.c_[x, np.full(12, -0.4075), z],
            [(-0.004, -0.008), (0.004, -0.008), (0.004, 0.008), (-0.004, 0.008)],
            (0, 1, 0),
        )
    C("chain_tensioner", "alu", (XE - 0.090, -0.4075, 0.560), "x", 0.0100, 0.040, 14)
    g = unary_union(
        [
            Point(XE + CAMX, DECK + CAMZ).buffer(0.060),
            Point(XE - CAMX, DECK + CAMZ).buffer(0.060),
            box(XE - 0.112, 0.32, XE + 0.112, 0.335),
            Point(XE, ZE).buffer(0.080),
            Point(1.433, 0.515).buffer(0.05),
        ]
    ).convex_hull
    extrude("chain_cover", "alu", g, -0.4245, -0.4165, "y", hd=0.05, ang=25)
    for a in np.linspace(0, 1, 17)[:-1]:
        q = g.buffer(-0.008).exterior.interpolate(a, normalized=True)
        bolt("chain_cover", (q.x, -0.4245, q.y), V3(0, -1, 0), 0.0062, 0.005)
    for (x0, z0), (x1, z1) in (
        ((XE - 0.05, 0.44), (XE - 0.04, 0.70)),
        ((XE + 0.06, 0.46), (XE + 0.03, 0.70)),
        ((XE - 0.09, 0.42), (XE + 0.09, 0.62)),
    ):
        L = np.hypot(x1 - x0, z1 - z0)
        B(
            "chain_cover",
            "alu",
            ((x0 + x1) / 2, -0.4265, (z0 + z1) / 2),
            (L, 0.006, 0.006),
            0.002,
            rot=(0, -np.degrees(np.arctan2(z1 - z0, x1 - x0)), 0),
        )


def belts():
    c, w, a, k, t = (PUL[q] for q in ("crank", "wp", "alt", "ac", "ten"))
    yg, yw = -0.4575, -0.4365
    lathe(
        "crank_pulley",
        "steeldark",
        [(0, -0.021), (0.020, -0.021), (0.022, -0.012), (0.052, -0.010), (0.055, -0.020), (0.0730, -0.021)]
        + sum([[(0.0750, -0.021 + 0.0032 * i + 0.0008), (0.0728, -0.021 + 0.0032 * i + 0.0022)] for i in range(6)], [])
        + [(0.066, 0.000), (0.066, 0.002)]
        + sum([[(0.0680, 0.003 + 0.0032 * i + 0.0008), (0.0660, 0.003 + 0.0032 * i + 0.0022)] for i in range(5)], [])
        + [(0.064, 0.0205), (0.020, 0.0205)],
        (c[0], -0.4470, c[1]),
        "y",
        44,
        ang=30,
    )
    bolt("crank_pulley", (c[0], -0.468, c[1]), V3(0, -1, 0), 0.013, 0.010)
    pulley("water_pump", (w[0], yw, w[1]), w[2], 0.017, "steeldark")
    C("water_pump", "alu", (w[0], -0.412, w[1]), "y", 0.034, 0.030, 26, 0.004)
    B("water_pump", "alu", (w[0] - 0.02, -0.402, w[1] - 0.012), (0.095, 0.024, 0.085), 0.010, 2)
    C("water_pump", "alu", (w[0] - 0.045, -0.36, w[1] - 0.05), "y", 0.018, 0.09, 18)
    for q in range(4):
        bolt(
            "water_pump",
            (w[0] + 0.026 * np.cos(q * np.pi / 2), yw - 0.0035, w[1] + 0.026 * np.sin(q * np.pi / 2)),
            V3(0, -1, 0),
            0.0052,
            0.004,
        )
    belt("belt_wp", "rubber", [(c[0], c[1], 0.0685, 1), (w[0], w[1], w[2] + 0.0015, 1)][::-1], yw, 0.0165)
    # Sport: alternator with a separate automatic tensioner
    pulley("alternator", (a[0], yg, a[1]), a[2], 0.019, "steel", 5, 28)
    C("alternator", "alu", (a[0], -0.367, a[1]), "y", 0.0640, 0.118, 32, 0.012)
    for s in (-0.052, 0.050):
        for q in range(14):
            an = 2 * np.pi * q / 14
            B(
                "alternator",
                "under",
                (a[0] + 0.046 * np.cos(an), -0.367 + s * 1.135, a[1] + 0.046 * np.sin(an)),
                (0.020, 0.003, 0.0055),
                0.001,
                rot=(0, -np.degrees(an), 0),
            )
    for q in range(18):
        an = 2 * np.pi * q / 18
        B(
            "alternator",
            "alu",
            (a[0] + 0.0645 * np.cos(an), -0.367, a[1] + 0.0645 * np.sin(an)),
            (0.004, 0.050, 0.004),
            0.001,
            rot=(0, -np.degrees(an), 0),
        )
    B("alternator", "plastic", (a[0] + 0.02, -0.300, a[1] + 0.045), (0.040, 0.022, 0.022), 0.004)
    C("alternator", "copper", (a[0] - 0.03, -0.298, a[1] + 0.048), "y", 0.005, 0.026, 10)
    lathe(
        "tensioner",
        "plastic",
        [
            (0, -0.0105),
            (0.010, -0.0105),
            (t[2] - 0.002, -0.0105),
            (t[2], -0.0085),
            (t[2], 0.0085),
            (t[2] - 0.002, 0.0105),
            (0, 0.0105),
        ],
        (t[0], yg, t[1]),
        "y",
        30,
    )
    C("tensioner", "alu", (t[0] - 0.030, -0.437, t[1] - 0.040), "y", 0.026, 0.028, 24, 0.004)
    B("tensioner", "alu", (t[0] - 0.014, -0.442, t[1] - 0.019), (0.055, 0.014, 0.026), 0.006, 2, rot=(0, -53, 0))
    bolt("tensioner", (t[0], yg - 0.0105, t[1]), V3(0, -1, 0), 0.008, 0.006)
    pulley("ac_compressor", (k[0], yg, k[1]), k[2], 0.019, "steeldark", 5, 32)
    C("ac_compressor", "alu", (k[0], -0.352, k[1]), "y", 0.0530, 0.165, 30, 0.008)
    C("ac_compressor", "alu", (k[0], -0.420, k[1]), "y", 0.058, 0.020, 30)
    C("ac_compressor", "alu", (k[0], -0.285, k[1]), "y", 0.056, 0.016, 30)
    for q in range(5):
        an = 2 * np.pi * q / 5 + 0.3
        C(
            "ac_compressor",
            "steel",
            (k[0] + 0.052 * np.cos(an), -0.35, k[1] + 0.052 * np.sin(an)),
            "y",
            0.0042,
            0.150,
            8,
        )
    B("ac_compressor", "alu", (k[0] + 0.012, -0.330, k[1] + 0.060), (0.045, 0.050, 0.022), 0.005)
    out = lambda q: (q[0], q[1], q[2] + 0.0015, q[3])
    belt("belt_gen", "rubber", [out(c), out(k), out(a), out(t)], yg, 0.0185)
    # HEV: belt-driven starter generator, its ring tensioner pinches both belt runs beside the pulley
    pulley("isg", (a[0], yg, a[1]), a[2], 0.019, "steel", 5, 28)
    C("isg", "alu", (a[0], -0.350, a[1]), "y", 0.0720, 0.128, 36, 0.010)
    C("isg", "plastic", (a[0], -0.276, a[1]), "y", 0.0680, 0.030, 32, 0.010)
    for q in range(26):
        an = 2 * np.pi * q / 26
        B(
            "isg",
            "alu",
            (a[0] + 0.0735 * np.cos(an), -0.350, a[1] + 0.0735 * np.sin(an)),
            (0.006, 0.090, 0.0034),
            0.001,
            rot=(0, -np.degrees(an), 0),
        )
    B("isg", "plastic", (a[0] + 0.030, -0.262, a[1] + 0.050), (0.050, 0.030, 0.030), 0.006)
    T(
        "cable_24v",
        "orange",
        [
            (a[0] + 0.020, -0.262, a[1] + 0.066),
            (a[0] + 0.03, -0.20, 0.660),
            (1.70, -0.10, 0.640),
            (1.665, 0.055, 0.600),
            (1.40, 0.075, 0.500),
            (1.16, 0.045, 0.440),
            (1.08, -0.03, 0.330),
            (0.95, -0.17, 0.225),
            (0.80, -0.25, 0.200),
            (0.690, -0.300, 0.205),
        ],
        0.0085,
        10,
        h=0.035,
    )
    lathe(
        "ring_tensioner",
        "plastic",
        [
            (0.040, -0.006),
            (0.062, -0.006),
            (0.064, -0.004),
            (0.064, 0.006),
            (0.062, 0.008),
            (0.040, 0.008),
            (0.040, -0.006),
        ],
        (a[0], -0.4405, a[1]),
        "y",
        40,
    )
    r1 = (1.672, 0.523, 0.017, -1)
    r2 = (1.772, 0.497, 0.017, -1)
    for r in (r1, r2):
        lathe(
            "ring_tensioner",
            "plastic",
            [
                (0, -0.0105),
                (r[2] - 0.0015, -0.0105),
                (r[2], -0.009),
                (r[2], 0.009),
                (r[2] - 0.0015, 0.0105),
                (0, 0.0105),
            ],
            (r[0], yg, r[1]),
            "y",
            24,
        )
        bolt("ring_tensioner", (r[0], yg - 0.0105, r[1]), V3(0, -1, 0), 0.006, 0.005)
    belt("belt_isg", "rubber", [out(c), out(k), out(r2), out(a), out(r1)], yg, 0.0185)


def intake():
    PX = 1.838
    for c in CY:
        P = spl(
            [
                (XE + 0.106, c, DECK + 0.062),
                (XE + 0.150, c, DECK + 0.090),
                (XE + 0.205, c * 0.985 - 0.004, DECK + 0.100),
                (XE + 0.262, c * 0.97 - 0.007, DECK + 0.062),
                (XE + 0.284, c * 0.96 - 0.009, DECK + 0.000),
                (XE + 0.272, c * 0.95 - 0.011, DECK - 0.056),
            ],
            0.022,
        )
        s = np.linspace(0, 1, len(P))
        r = 0.0225 + 0.0045 * s
        t = np.linspace(0, 2 * np.pi, 12, endpoint=False)
        tube("intake_manifold", "plastic", P, r, 12)
        for j in range(2, len(P) - 1, 3):
            tt = U(P[j + 1] - P[j - 1])
            lathe(
                "intake_manifold",
                "plastic",
                [(r[j] * 0.95, -0.0016), (r[j] * 1.10, -0.0016), (r[j] * 1.10, 0.0016), (r[j] * 0.95, 0.0016)],
                P[j],
                tt,
                14,
            )
        B("intake_manifold", "plastic", (XE + 0.108, c, DECK + 0.062), (0.012, 0.078, 0.056), 0.006, 2, rot=(0, -20, 0))
    B("intake_manifold", "plastic", (PX, -0.182, DECK - 0.078), (0.086, 0.405, 0.084), 0.026, 3)
    for y in np.linspace(-0.36, -0.0, 7):
        B("intake_manifold", "plastic", (PX, y, DECK - 0.078), (0.092, 0.0045, 0.090), 0.024, 2)
    # throttle on the gearbox end, motor housing below; manifold pressure sensor on the plenum
    tz = DECK - 0.074
    C("throttle", "alu", (PX, 0.052, tz), "y", 0.0385, 0.050, 32, 0.004)
    C("throttle", "alu", (PX, 0.030, tz), "y", 0.044, 0.010, 32)
    B("throttle", "alu", (PX - 0.004, 0.052, tz - 0.050), (0.060, 0.046, 0.044), 0.012, 2)
    B("throttle", "plastic", (PX + 0.040, 0.052, tz - 0.012), (0.020, 0.044, 0.070), 0.006, 2)
    C("throttle", "brass", (PX, 0.052, tz), V3(0.35, 0.94, 0), 0.0325, 0.0018, 28)
    B("sens_map", "plastic", (PX + 0.052, -0.045, tz - 0.026), (0.026, 0.036, 0.022), 0.005, 2)
    B("sens_map", "plastic", (PX + 0.062, -0.045, tz - 0.044), (0.018, 0.018, 0.022), 0.003)
    bellows(
        "air_hose",
        "rubber",
        [
            (PX, 0.078, tz),
            (PX - 0.004, 0.118, tz + 0.008),
            (PX - 0.030, 0.165, tz + 0.050),
            (PX - 0.068, 0.205, tz + 0.106),
            (PX - 0.088, 0.245, tz + 0.128),
        ],
        [0.041, 0.043, 0.045, 0.045, 0.043],
        9,
        20,
    )
    C("sens_maf", "plastic", (PX - 0.090, 0.285, tz + 0.130), V3(-0.03, 1, 0.02), 0.0415, 0.080, 28, 0.004)
    B("sens_maf", "plastic", (PX - 0.090, 0.283, tz + 0.183), (0.030, 0.030, 0.034), 0.005, 2)
    B("sens_maf", "plastic", (PX - 0.104, 0.283, tz + 0.206), (0.022, 0.018, 0.014), 0.003)
    B("air_cleaner", "plastic", (1.742, 0.430, 0.592), (0.235, 0.205, 0.130), 0.020, 3)
    B("air_cleaner", "plastic", (1.742, 0.430, 0.712), (0.232, 0.200, 0.108), 0.030, 3, taper=0.86)
    B("air_cleaner", "plastic", (1.742, 0.430, 0.6575), (0.250, 0.220, 0.010), 0.004, 1)
    for x in np.linspace(1.650, 1.834, 8):
        B("air_cleaner", "plastic", (x, 0.430, 0.766), (0.0045, 0.170, 0.010), 0.002)
    for y in np.linspace(0.345, 0.515, 7):
        B("air_cleaner", "plastic", (1.860, y, 0.590), (0.006, 0.0045, 0.110), 0.002)
    for y in (0.36, 0.50):
        B("air_cleaner", "steel", (1.868, y, 0.664), (0.010, 0.016, 0.036), 0.003)
    B("air_filter", "paper", (1.742, 0.430, 0.660), (0.205, 0.175, 0.034), 0.003)
    for x in np.linspace(1.647, 1.837, 20):
        B("air_filter", "paper", (x, 0.430, 0.678), (0.0045, 0.170, 0.010), 0.001)
    B("air_duct", "plastic", (2.035, 0.215, 0.752), (0.070, 0.190, 0.030), 0.010, 2)
    T(
        "air_duct",
        "plastic",
        [
            (2.005, 0.225, 0.748),
            (1.955, 0.270, 0.735),
            (1.915, 0.330, 0.690),
            (1.885, 0.375, 0.640),
            (1.862, 0.400, 0.600),
        ],
        0.034,
        16,
    )
    # purge valve and catch tank by the end of the engine cover; PCV under the manifold
    C("purge_valve", "plastic", (1.640, 0.085, 0.800), "x", 0.0145, 0.046, 18)
    B("purge_valve", "plastic", (1.640, 0.085, 0.822), (0.022, 0.018, 0.018), 0.003)
    C("purge_valve", "plastic", (1.695, 0.080, 0.812), "z", 0.020, 0.040, 18)
    T(
        "evap_hose",
        "rubber",
        [
            (1.617, 0.085, 0.800),
            (1.560, 0.110, 0.805),
            (1.480, 0.135, 0.815),
            (1.300, 0.160, 0.800),
            (1.170, 0.170, 0.700),
        ],
        0.0065,
        8,
        h=0.04,
    )
    T(
        "evap_hose",
        "rubber",
        [(1.664, 0.085, 0.800), (1.72, 0.075, 0.790), (1.790, 0.055, 0.660), (PX - 0.01, 0.040, tz + 0.044)],
        0.0060,
        8,
        h=0.035,
    )
    C("pcv_valve", "plastic", (XE + 0.112, -0.112, ZE + 0.150), "x", 0.0105, 0.030, 14)
    T(
        "pcv_valve",
        "rubber",
        [(XE + 0.126, -0.112, ZE + 0.150), (XE + 0.160, -0.105, ZE + 0.165), (XE + 0.205, -0.090, ZE + 0.160)],
        0.0075,
        8,
    )


def cooling():
    xr = 2.030
    B("radiator", "under", (xr, 0, 0.510), (0.024, 0.640, 0.400), 0.003)
    for z in np.linspace(0.322, 0.698, 28):
        B("radiator", "alu", (xr, 0, z), (0.0262, 0.636, 0.0030), 0.0006)
    for y in np.linspace(-0.30, 0.30, 16):
        B("radiator", "alu", (xr, y, 0.510), (0.0252, 0.0014, 0.392), 0.0004)
    for s in (-1, 1):
        B("radiator", "plastic", (xr, s * 0.342, 0.510), (0.048, 0.046, 0.420), 0.012, 2)
    for y in (-0.24, 0.24):
        C("radiator", "rubber", (xr, y, 0.297), "z", 0.012, 0.024, 12)
    B("condenser", "alu", (xr + 0.030, 0, 0.505), (0.012, 0.620, 0.350), 0.002)
    for z in np.linspace(0.335, 0.675, 22):
        B("condenser", "steel", (xr + 0.0305, 0, z), (0.0132, 0.614, 0.0022), 0.0005)
    C("rad_cap", "plastic", (xr - 0.012, 0.112, 0.752), "z", 0.0225, 0.016, 28, 0.003)
    B("rad_cap", "plastic", (xr - 0.012, 0.112, 0.763), (0.036, 0.010, 0.010), 0.003)
    C("radiator", "plastic", (xr - 0.012, 0.112, 0.728), "z", 0.018, 0.036, 20)
    # fan in its shroud
    g = box(-0.320, 0.330, 0.320, 0.690).buffer(0.012).difference(Point(-0.045, 0.505).buffer(0.178, 48))
    g = g.difference(unary_union([box(0.19 + 0.04 * i, 0.36, 0.215 + 0.04 * i, 0.66) for i in range(3)]))
    extrude("fan_shroud", "plastic", g, 0, 0.006, "x", (xr - 0.046, 0, 0), hd=0.03, ang=30)
    lathe(
        "fan_shroud",
        "plastic",
        [(0.178, 0.004), (0.178, -0.050), (0.183, -0.050), (0.186, 0.004)],
        (xr - 0.046, -0.045, 0.505),
        "x",
        48,
    )
    for i in range(6):
        a = 2 * np.pi * i / 6 + 0.2
        B(
            "fan_shroud",
            "plastic",
            (xr - 0.090, -0.045 + 0.117 * np.cos(a), 0.505 + 0.117 * np.sin(a)),
            (0.010, 0.125, 0.010),
            0.003,
            rot=(np.degrees(a), 0, 0),
        )
    C("fan_shroud", "plastic", (xr - 0.090, -0.045, 0.505), "x", 0.056, 0.014, 28)
    C("fan", "plastic", (xr - 0.060, -0.045, 0.505), "x", 0.058, 0.030, 30, 0.005)
    C("fan_motor", "steeldark", (xr - 0.112, -0.045, 0.505), "x", 0.044, 0.040, 28, 0.006)
    B("fan_motor", "plastic", (xr - 0.118, 0.010, 0.505), (0.020, 0.030, 0.022), 0.003)
    for i in range(7):
        a0 = 2 * np.pi * i / 7
        G = []
        for r in np.linspace(0.054, 0.172, 6):
            t = (r - 0.054) / 0.118
            a = a0 + 0.34 * t**1.3
            w = 0.030 + 0.022 * t
            tw = np.radians(38 - 14 * t)
            c = np.array([0, np.cos(a), np.sin(a)]) * r
            tn = np.array([0, -np.sin(a), np.cos(a)])
            d = tn * np.cos(tw) + np.array([1, 0, 0]) * np.sin(tw)
            n = np.cross(d, c / r)
            G.append(
                [
                    c - d * w - n * 0.001,
                    c + n * 0.004 - n * 0.001,
                    c + d * w - n * 0.001,
                    c + d * w + n * 0.001,
                    c + n * 0.004 + n * 0.0015,
                    c - d * w + n * 0.001,
                ]
            )
        G = np.array(G) + [xr - 0.060, -0.045, 0.505]
        V = G.reshape(-1, 3)
        f = []
        for a in range(5):
            for b in range(6):
                p = a * 6 + b
                q = a * 6 + (b + 1) % 6
                f += [(p, q, p + 6), (q, q + 6, p + 6)]
        f = outward(
            V,
            np.array(
                f
                + [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
                + [(30, 31, 32), (30, 32, 33), (30, 33, 34), (30, 34, 35)]
            ),
        )
        add("fan", "plastic", V, f, ang=40)
    # reserve tank, washer filler
    B("coolant_tank", "tank", (1.752, -0.548, 0.742), (0.150, 0.105, 0.150), 0.026, 3)
    B("coolant_tank", "coolant", (1.752, -0.548, 0.712), (0.142, 0.097, 0.078), 0.020, 2)
    C("coolant_tank", "plastic", (1.752, -0.560, 0.830), "z", 0.0235, 0.030, 26, 0.004)
    B("coolant_tank", "plastic", (1.752, -0.548, 0.7435), (0.156, 0.111, 0.006), 0.002)
    T("washer_tank", "tank", [(1.905, -0.600, 0.800), (1.915, -0.615, 0.700), (1.925, -0.625, 0.560)], 0.024, 14)
    B("washer_tank", "tank", (1.905, -0.640, 0.430), (0.200, 0.130, 0.210), 0.040, 3)
    C("washer_tank", "blue", (1.905, -0.600, 0.812), "z", 0.030, 0.016, 26, 0.004)
    C("washer_pump", "plastic", (1.82, -0.600, 0.350), "z", 0.016, 0.055, 16)
    # hoses, control valve (Mazda's electronic thermostat) on the gearbox end of the head
    v = (1.592, 0.038, 0.688)
    B("coolant_valve", "alu", v, (0.090, 0.070, 0.080), 0.014, 2)
    C("coolant_valve", "plastic", (v[0] - 0.018, v[1] + 0.046, v[2] + 0.010), "y", 0.0290, 0.036, 24, 0.005)
    B("coolant_valve", "plastic", (v[0] + 0.022, v[1] + 0.052, v[2] + 0.020), (0.030, 0.026, 0.024), 0.004)
    C("coolant_valve", "alu", (v[0] + 0.056, v[1] + 0.006, v[2] - 0.006), "x", 0.0185, 0.030, 18)
    C("sens_ect", "brass", (v[0] - 0.040, v[1] + 0.004, v[2] + 0.048), "z", 0.0085, 0.020, 6)
    C("sens_ect", "plastic", (v[0] - 0.040, v[1] + 0.004, v[2] + 0.070), "z", 0.0080, 0.026, 14)
    T(
        "hose_upper",
        "rubber",
        [
            (v[0] + 0.072, v[1] + 0.006, v[2] - 0.006),
            (1.720, 0.055, 0.690),
            (1.790, 0.120, 0.705),
            (1.880, 0.205, 0.700),
            (1.960, 0.270, 0.690),
            (2.012, 0.325, 0.672),
        ],
        0.0185,
        14,
    )
    T(
        "hose_lower",
        "rubber",
        [
            (2.012, -0.330, 0.350),
            (1.950, -0.310, 0.335),
            (1.850, -0.300, 0.305),
            (1.700, -0.340, 0.285),
            (1.560, -0.380, 0.325),
            (1.440, -0.385, 0.420),
            (1.395, -0.365, 0.462),
        ],
        0.0185,
        14,
    )
    for y in (0.02, 0.055):
        T(
            "hose_heater",
            "rubber",
            [
                (v[0] - 0.045, v[1] + y * 0.4, v[2] - 0.01 - y * 0.3),
                (1.500, 0.075 + y, 0.700),
                (1.350, 0.090 + y, 0.735),
                (1.200, 0.085 + y, 0.725),
                (1.125, 0.080 + y, 0.700),
            ],
            0.0095,
            10,
            h=0.035,
        )
    T(
        "hose_tank",
        "rubber",
        [
            (2.010, 0.098, 0.738),
            (1.990, -0.05, 0.748),
            (1.965, -0.30, 0.755),
            (1.880, -0.46, 0.765),
            (1.800, -0.52, 0.790),
        ],
        0.0050,
        8,
        h=0.05,
    )


def exhaust():
    zf = DECK + 0.050
    xf = XE - 0.106
    B("exhaust_manifold", "castiron", (xf, -0.208, zf), (0.012, 0.372, 0.066), 0.004, 2)
    cat = V3(1.325, -0.175, 0.600)
    ax = U(V3(-0.55, 0.18, -0.70))
    for i, c in enumerate(CY):
        T(
            "exhaust_manifold",
            "castiron",
            [
                (xf - 0.004, c, zf),
                (xf - 0.045, c * 0.90 - 0.018, zf + 0.006),
                (xf - 0.085, c * 0.55 - 0.085, zf - 0.008),
                tuple(cat - ax * 0.085 + V3(0.010, (i - 1.5) * 0.012, 0.012)),
            ],
            0.0195,
            12,
        )
    lathe(
        "cat_front",
        "heatshield",
        [
            (0.030, -0.100),
            (0.052, -0.082),
            (0.070, -0.055),
            (0.0735, -0.030),
            (0.0735, 0.055),
            (0.066, 0.080),
            (0.040, 0.108),
            (0.032, 0.118),
            (0, 0.118),
        ],
        cat,
        ax,
        28,
    )
    for h in (-0.030, 0.012, 0.055):
        lathe("cat_front", "heatshield", [(0.0735, -0.003), (0.0765, 0), (0.0735, 0.003)], cat + ax * h, ax, 28)
    e = cat + ax * 0.115
    T(
        "exhaust_front",
        "castiron",
        [
            tuple(e),
            tuple(e + ax * 0.035),
            (1.195, -0.125, 0.440),
            (1.120, -0.080, 0.330),
            (1.060, -0.040, 0.268),
            (1.000, -0.012, 0.246),
        ],
        0.0265,
        14,
    )
    bellows(
        "exhaust_front",
        "steel",
        [(1.100, -0.068, 0.308), (1.060, -0.040, 0.268), (1.015, -0.018, 0.250)],
        0.034,
        7,
        18,
        amp=0.07,
    )
    for n, p, d in (
        ("sens_af", cat - ax * 0.076 + V3(0.020, -0.05, 0.030), U(V3(0.25, -0.72, 0.62))),
        ("sens_ho2s", V3(1.165, -0.108, 0.392), U(V3(-0.35, -0.90, 0.10))),
    ):
        lathe(
            n,
            "steel",
            [
                (0, -0.012),
                (0.0060, -0.012),
                (0.0062, 0.004),
                (0.0110, 0.005),
                (0.0110, 0.013),
                (0.0078, 0.015),
                (0.0078, 0.045),
                (0.0050, 0.050),
                (0, 0.050),
            ],
            p,
            d,
            12,
        )
        T(
            n,
            "rubber",
            [tuple(p + d * 0.048), tuple(p + d * 0.085 + V3(0, 0, 0.01)), tuple(p + d * 0.11 + V3(0.02, 0.03, 0.06))],
            0.0032,
            6,
        )
    lathe(
        "cat_rear",
        "heatshield",
        [
            (0.027, -0.165),
            (0.050, -0.135),
            (0.064, -0.105),
            (0.066, -0.080),
            (0.066, 0.080),
            (0.064, 0.105),
            (0.050, 0.135),
            (0.027, 0.165),
        ],
        (0.830, 0.000, 0.252),
        V3(-1, 0, -0.02),
        26,
    )
    for h in (-0.05, 0, 0.05):
        lathe("cat_rear", "heatshield", [(0.066, -0.004), (0.069, 0), (0.066, 0.004)], (0.830 - h, 0, 0.252), "x", 26)
    T("exhaust_front", "castiron", [(1.005, -0.012, 0.247), (0.985, -0.004, 0.254)], 0.0265, 14)
    T(
        "exhaust_mid",
        "castiron",
        [(0.670, 0.000, 0.249), (0.560, 0.002, 0.246), (0.450, 0.000, 0.245)],
        0.0255,
        14,
        h=0.04,
    )
    lathe(
        "exhaust_mid",
        "heatshield",
        [(0.026, -0.215), (0.044, -0.200), (0.050, -0.185), (0.050, 0.185), (0.044, 0.200), (0.026, 0.215)],
        (0.250, 0, 0.245),
        "x",
        24,
    )
    T(
        "exhaust_mid",
        "castiron",
        [
            (0.040, 0, 0.245),
            (-0.150, 0.000, 0.243),
            (-0.330, 0.012, 0.243),
            (-0.440, 0.060, 0.240),
            (-0.560, 0.080, 0.176),
            (-0.780, 0.080, 0.170),
            (-1.020, 0.075, 0.172),
            (-1.150, 0.050, 0.196),
            (-1.300, 0.020, 0.220),
            (-1.480, 0.005, 0.262),
            (-1.640, 0.000, 0.285),
        ],
        0.0255,
        14,
        h=0.03,
    )
    C("exhaust_mid", "castiron", (-1.610, 0, 0.281), V3(-1, 0, 0.12), 0.040, 0.012, 20)


def muffler(kind):
    x = -1.875 if kind == "fb" else -1.93
    tx, tz = {"fb": (-1.93, 0.313), "sd": (-1.95, 0.30)}[kind]
    s = [
        (-0.105, -0.062),
        (0.105, -0.062),
        (0.118, -0.045),
        (0.118, 0.045),
        (0.105, 0.062),
        (-0.105, 0.062),
        (-0.118, 0.045),
        (-0.118, -0.045),
    ]
    B("muffler", "heatshield", (x, 0, 0.292), (0.225, 0.820, 0.118), 0.048, 3)
    for y in np.linspace(-0.33, 0.33, 9):
        B("muffler", "heatshield", (x, y, 0.292), (0.229, 0.010, 0.122), 0.050, 3)
    T("muffler", "castiron", [(-1.640, 0, 0.285), (-1.70, 0, 0.290), (x + 0.10, 0, 0.292)], 0.0255, 14)
    for sg in (1, -1):
        T(
            "muffler",
            "castiron",
            [
                (x + 0.02, sg * 0.395, 0.300),
                (x - 0.005, sg * 0.470, 0.304),
                (x - 0.045, sg * 0.545, 0.310),
                (x - 0.085, sg * 0.575, 0.313),
            ],
            0.026,
            14,
        )


def transaxle():
    yb = Y1 + 0.012
    lathe(
        "transaxle",
        "alu",
        [
            (0.150, 0),
            (0.166, 0),
            (0.166, 0.012),
            (0.156, 0.016),
            (0.150, 0.060),
            (0.128, 0.105),
            (0.100, 0.120),
            (0, 0.120),
        ],
        (XE, yb, ZE),
        "y",
        44,
        ang=30,
    )
    for i in range(12):
        a = 2 * np.pi * i / 12
        B(
            "transaxle",
            "alu",
            (XE + 0.150 * np.cos(a), yb + 0.055, ZE + 0.150 * np.sin(a)),
            (0.020, 0.082, 0.006),
            0.002,
            rot=(0, -np.degrees(a), 0),
        )
    B("transaxle", "alu", (1.560, 0.255, 0.425), (0.285, 0.250, 0.270), 0.040, 3)
    B("transaxle", "alu", (1.470, 0.250, 0.400), (0.230, 0.240, 0.200), 0.045, 3)
    lathe(
        "transaxle",
        "alu",
        [(0, 0.062), (0.080, 0.062), (0.108, 0.050), (0.116, 0.030), (0.116, 0)],
        (1.575, 0.350, 0.435),
        "y",
        36,
    )
    lathe("transaxle", "alu", [(0, 0.045), (0.060, 0.045), (0.078, 0.034), (0.082, 0)], (1.455, 0.350, 0.420), "y", 30)
    lathe(
        "transaxle",
        "alu",
        [
            (0.052, -0.110),
            (0.085, -0.100),
            (0.112, -0.070),
            (0.118, -0.030),
            (0.118, 0.060),
            (0.095, 0.100),
            (0.052, 0.115),
        ],
        (1.385, 0.120, 0.338),
        "y",
        36,
    )
    for x in np.linspace(1.44, 1.68, 6):
        B("transaxle", "alu", (x, 0.255, 0.562), (0.005, 0.215, 0.012), 0.002)
    for z in np.linspace(0.33, 0.52, 5):
        B("transaxle", "alu", (1.704, 0.255, z), (0.012, 0.220, 0.005), 0.002)
    B("atf_pan", "steeldark", (1.560, 0.255, 0.276), (0.290, 0.255, 0.040), 0.018, 2)
    for i in range(10):
        a = 2 * np.pi * i / 10
        bolt(
            "atf_pan",
            (1.560 + 0.134 * np.cos(a) * 1.02, 0.255 + 0.118 * np.sin(a) * 1.0, 0.262),
            V3(0, 0, -1),
            0.0058,
            0.004,
        )
    C("atf_level", "steel", (1.665, 0.330, 0.262), "z", 0.0100, 0.012, 6, ang=20)
    # valve body / solenoids behind the front cover; the control module sits with them
    B("valve_body", "alu", (1.728, 0.255, 0.412), (0.034, 0.215, 0.190), 0.014, 2)
    for i in range(5):
        C("valve_body", "steel", (1.752, 0.175 + 0.040 * i, 0.378), "x", 0.0125, 0.030, 14)
    B("valve_body", "plastic", (1.752, 0.255, 0.462), (0.026, 0.120, 0.038), 0.006, 2)
    C("atf_cooler", "alu", (1.690, 0.180, 0.300), V3(0.8, 0, -0.6), 0.044, 0.052, 26, 0.006)
    for s in (-1, 1):
        T(
            "atf_cooler",
            "rubber",
            [
                (1.735, 0.180 + s * 0.020, 0.288),
                (1.775, 0.170 + s * 0.03, 0.330),
                (1.760, 0.120 + s * 0.02, 0.480),
                (1.690, 0.090 + s * 0.018, 0.630),
                (1.645, 0.062 + s * 0.014, 0.672),
            ],
            0.0100,
            10,
            h=0.035,
        )
    for n, p in (("sens_input", (1.560, 0.200, 0.575)), ("sens_output", (1.430, 0.210, 0.520))):
        C(n, "plastic", p, "z", 0.0085, 0.026, 14)
        B(n, "plastic", (p[0], p[1], p[2] + 0.018), (0.026, 0.016, 0.014), 0.003)
    C("shift_lever", "steel", (1.500, 0.300, 0.575), "z", 0.012, 0.030, 14)
    B("shift_lever", "steel", (1.480, 0.300, 0.592), (0.060, 0.018, 0.006), 0.002)
    T(
        "shift_cable",
        "rubber",
        [
            (1.455, 0.300, 0.594),
            (1.330, 0.290, 0.600),
            (1.200, 0.200, 0.560),
            (1.080, 0.080, 0.440),
            (0.700, 0.020, 0.415),
        ],
        0.0055,
        8,
        h=0.05,
    )
    C("starter", "steeldark", (1.708, -0.092, 0.462), "y", 0.037, 0.115, 26, 0.005)
    C("starter", "steeldark", (1.728, -0.080, 0.518), "y", 0.0215, 0.078, 20, 0.004)
    C("starter", "alu", (1.708, -0.024, 0.470), "y", 0.042, 0.026, 26)


def shafts():
    x, z = 1.3625, 0.3255
    for s in (1, -1):
        n = "driveshaft_l" if s > 0 else "driveshaft_r"
        yi = 0.285 if s > 0 else -0.300
        C(n, "steel", (1.383, s * abs(yi) - s * 0.012, 0.336), "y", 0.040, 0.050, 26, 0.004)
        bellows(
            n,
            "rubber",
            [(1.383, yi + s * 0.014, 0.336), (1.380, yi + s * 0.055, 0.334), (1.377, yi + s * 0.095, 0.332)],
            [0.040, 0.031, 0.018],
            5,
            18,
            amp=0.13,
        )
        T(
            n,
            "steel",
            [(1.378, yi + s * 0.085, 0.333), (1.370, (yi + s * 0.62) / 2, 0.330), (1.364, s * 0.600, 0.3265)],
            0.0128,
            12,
            h=0.08,
        )
        bellows(
            n,
            "rubber",
            [(1.364, s * 0.565, 0.327), (1.363, s * 0.600, 0.326), (1.3625, s * 0.635, 0.3255)],
            [0.018, 0.031, 0.042],
            5,
            18,
            amp=0.13,
        )
        C(n, "steel", (x, s * 0.652, z), "y", 0.045, 0.034, 26, 0.005)
        C(n, "steel", (x, s * 0.70, z), "y", 0.0135, 0.075, 18)
    C("driveshaft_r", "steel", (1.384, -0.135, 0.336), "y", 0.0155, 0.300, 18)
    B("driveshaft_r", "alu", (1.400, -0.262, 0.345), (0.090, 0.026, 0.090), 0.012, 2)


def electrics():
    b = (1.437, 0.365, 0.772)
    B("battery_12v", "plastic", b, (0.232, 0.170, 0.172), 0.008, 2)
    B("battery_12v", "under", (b[0], b[1], b[2] + 0.0885), (0.226, 0.164, 0.012), 0.004)
    for i in range(6):
        C("battery_12v", "plastic", (b[0] - 0.080 + 0.032 * i, b[1] - 0.030, b[2] + 0.0965), "z", 0.0095, 0.005, 16)
    for dx, m, n in ((0.085, "red", "battery_12v"), (-0.085, "under", "battery_12v")):
        C(n, "steel", (b[0] + dx, b[1] + 0.050, b[2] + 0.104), "z", 0.0085, 0.018, 16)
        B(n, m, (b[0] + dx, b[1] + 0.050, b[2] + 0.104), (0.040, 0.030, 0.012), 0.004)
    B("battery_12v", "red", (b[0] + 0.085, b[1] + 0.052, b[2] + 0.116), (0.056, 0.044, 0.014), 0.005)
    B("sens_current", "plastic", (b[0] - 0.085, b[1] + 0.012, b[2] + 0.108), (0.034, 0.050, 0.022), 0.005, 2)
    T(
        "sens_current",
        "rubber",
        [
            (b[0] - 0.085, b[1] - 0.012, b[2] + 0.108),
            (b[0] - 0.13, b[1] - 0.05, b[2] + 0.07),
            (b[0] - 0.14, b[1] - 0.07, b[2] - 0.05),
            (1.300, 0.280, 0.600),
        ],
        0.0085,
        10,
    )
    B("battery_tray", "plastic", (b[0], b[1], 0.672), (0.262, 0.200, 0.024), 0.008, 2)
    B("battery_tray", "plastic", (b[0], b[1] + 0.098, 0.705), (0.250, 0.006, 0.075), 0.003)
    B("pcm", "alu", (b[0] + 0.002, b[1] - 0.108, 0.765), (0.176, 0.026, 0.128), 0.006, 2)
    for x in np.linspace(-0.070, 0.070, 9):
        B("pcm", "alu", (b[0] + x, b[1] - 0.123, 0.765), (0.005, 0.006, 0.110), 0.001)
    B("pcm", "plastic", (b[0] - 0.035, b[1] - 0.108, 0.842), (0.080, 0.024, 0.030), 0.004)
    B("pcm", "plastic", (b[0] + 0.052, b[1] - 0.108, 0.842), (0.064, 0.024, 0.030), 0.004)
    B("fusebox_engine", "plastic", (1.425, 0.572, 0.800), (0.265, 0.118, 0.110), 0.018, 3)
    B("fusebox_engine", "plastic", (1.425, 0.572, 0.866), (0.258, 0.112, 0.030), 0.014, 3)
    B("fusebox_engine", "plastic", (1.425, 0.572, 0.8505), (0.272, 0.124, 0.006), 0.002)
    T(
        "loom",
        "rubber",
        [
            (1.425, 0.530, 0.810),
            (1.380, 0.470, 0.880),
            (1.300, 0.300, 0.860),
            (1.250, 0.100, 0.830),
            (1.220, -0.150, 0.810),
            (1.240, -0.420, 0.800),
            (1.330, -0.560, 0.790),
        ],
        0.0110,
        8,
        h=0.05,
    )
    T(
        "loom",
        "rubber",
        [
            (1.402, 0.250, 0.862),
            (1.500, 0.120, 0.835),
            (1.540, 0.040, 0.838),
            (1.545, -0.120, 0.836),
            (1.545, -0.360, 0.834),
        ],
        0.0085,
        8,
        h=0.05,
    )
    T(
        "loom",
        "rubber",
        [
            (1.540, 0.040, 0.838),
            (1.660, 0.060, 0.760),
            (1.745, 0.020, 0.690),
            (1.752, -0.200, 0.610),
            (1.758, -0.300, 0.600),
        ],
        0.0075,
        8,
        h=0.05,
    )
    T(
        "loom",
        "rubber",
        [
            (1.560, 0.570, 0.800),
            (1.700, 0.600, 0.760),
            (1.900, 0.580, 0.700),
            (1.985, 0.420, 0.720),
            (1.985, 0.000, 0.735),
            (1.985, -0.420, 0.720),
        ],
        0.0080,
        8,
        h=0.06,
    )
    B("mount_engine", "alu", (1.590, -0.468, 0.700), (0.120, 0.060, 0.042), 0.012, 2)
    C("mount_engine", "rubber", (1.560, -0.560, 0.712), "z", 0.044, 0.052, 26, 0.006)
    B("mount_engine", "steel", (1.560, -0.560, 0.744), (0.150, 0.050, 0.012), 0.004)
    B("mount_engine", "alu", (1.575, -0.510, 0.728), (0.060, 0.110, 0.026), 0.008, 2)
    B("mount_trans", "steel", (1.480, 0.430, 0.612), (0.170, 0.080, 0.020), 0.006, 2)
    C("mount_trans", "rubber", (1.480, 0.430, 0.594), "z", 0.040, 0.038, 24, 0.005)
    B("mount_trans", "alu", (1.500, 0.350, 0.585), (0.090, 0.110, 0.028), 0.008, 2)
    B("mount_rear", "steel", (1.310, 0.090, 0.240), (0.170, 0.036, 0.028), 0.008, 2)
    C("mount_rear", "rubber", (1.385, 0.090, 0.243), "y", 0.034, 0.040, 24)
    C("mount_rear", "rubber", (1.232, 0.090, 0.238), "y", 0.026, 0.040, 22)


def cover():
    # moulded engine cover: domed, two round openings (filler, dipstick)
    x0, x1, y0, y1 = 1.468, 1.792, -0.432, 0.030
    n = 26
    X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n + 8), indexing="ij")
    q = 0.92
    a = X * np.sqrt(1 - Y**2 * 0.5 * 0.25)
    b_ = Y * np.sqrt(1 - X**2 * 0.5 * 0.22)
    px = (x0 + x1) / 2 + (x1 - x0) / 2 * a
    py = (y0 + y1) / 2 + (y1 - y0) / 2 * b_
    r = np.maximum(abs(X), abs(Y))
    z = (
        0.868
        - 0.030 * np.maximum(0, (px - 1.62) / 0.17) ** 2 * 1.0
        - 0.012 * (Y**2)
        - 0.040 * np.clip((r - 0.86) / 0.14, 0, 1) ** 2.2
    )
    z -= 0.0045 * np.exp(-(((abs(py + 0.2) - 0.150) / 0.007) ** 2))
    P = np.stack([px, py, z], -1).reshape(-1, 3)
    hol = lambda p: (np.hypot(p[:, 0] - (XE + 0.012), p[:, 1] + 0.300) < 0.030) | (
        np.hypot(p[:, 0] - (XE + 0.052), p[:, 1] + 0.248) < 0.021
    )
    i = np.arange(n * (n + 8)).reshape(n, n + 8)
    f = np.r_[
        np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()],
        np.c_[i[:-1, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()],
    ]
    # cut the openings with a fine local remesh
    poly = (
        Pg(P[np.r_[i[:, 0], i[-1, 1:], i[::-1, -1][1:], i[0, ::-1][1:-1]]][:, :2])
        .buffer(0)
        .difference(
            unary_union([Point(XE + 0.012, -0.300).buffer(0.030, 32), Point(XE + 0.052, -0.248).buffer(0.021, 28)])
        )
    )
    rs = [resample(g.coords, 0.012) for g in [poly.exterior, *poly.interiors]]
    core = P[:, :2][contains_xy(poly.buffer(-0.006), P[:, 0], P[:, 1])]
    Q = np.vstack(rs + [core])
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator

    Z = LinearNDInterpolator(P[:, :2], P[:, 2])(Q)
    Z = np.where(np.isnan(Z), NearestNDInterpolator(P[:, :2], P[:, 2])(Q), Z)
    tr = Delaunay(Q).simplices
    c = Q[tr].mean(1)
    tr = tr[contains_xy(poly, c[:, 0], c[:, 1])]
    ar = x2(Q[tr[:, 1]] - Q[tr[:, 0]], Q[tr[:, 2]] - Q[tr[:, 0]])
    tr = tr[abs(ar) > 1e-9]
    V = np.c_[Q, Z]
    orient(add("engine_cover", "covermat", V, tr, ang=50), d=V3(0, 0, 1)) if False else None
    fn = np.cross(V[tr[:, 1]] - V[tr[:, 0]], V[tr[:, 2]] - V[tr[:, 0]])
    tr[fn[:, 2] < 0] = tr[fn[:, 2] < 0][:, ::-1]
    add("engine_cover", "covermat", V, tr, ang=50)
    for R_, (cx, cy) in ((0.030, (XE + 0.012, -0.300)), (0.021, (XE + 0.052, -0.248))):
        lathe(
            "engine_cover",
            "covermat",
            [(R_ - 0.001, -0.022), (R_ - 0.001, 0.0005), (R_ + 0.0015, 0.0018), (R_ + 0.0035, 0.0002)],
            (cx, cy, 0.866),
            "z",
            28,
        )
    k = np.r_[i[:, 0], i[-1, 1:], i[::-1, -1][1:], i[0, ::-1][1:-1]]
    e = P[k]
    m = len(e)
    c0 = e.mean(0)
    d = e - [0, 0, 0.030]
    V = np.r_[e, d]
    f = []
    for j in range(m):
        q = (j + 1) % m
        f += [(j, q, j + m), (q, q + m, j + m)]
    p = add("engine_cover", "covermat", V, np.array(f), ang=60)
    orient(p, pt=c0)
    p["f"] = p["f"][:, ::-1]
    p["n"] = -p["n"]
    B("engine_cover", "badge", (1.700, -0.150, 0.8655), (0.018, 0.090, 0.0012), 0.0004, rot=(0, 2, 0))


if __name__ == "__main__":
    import pickle, time

    t = time.time()
    mk.PARTS.clear()
    internals()
    rig = list(mk.PARTS)
    mk.PARTS.clear()
    for fn in (block, head, timing, belts, intake, cooling, exhaust, transaxle, shafts, electrics, cover):
        n0 = tris()
        fn()
        print(f"{fn.__name__:10s}{tris()-n0:7d}")
    st = list(mk.PARTS)
    mk.PARTS.clear()
    mu = {}
    for k in ("fb", "sd"):
        muffler(k)
        mu[k] = list(mk.PARTS)
        mk.PARTS.clear()
    pickle.dump(rig, open("rig.pkl", "wb"))
    pickle.dump(st, open("eng.pkl", "wb"))
    pickle.dump(mu, open("muffler.pkl", "wb"))
    # the same parts in place at crank angle 60 deg, for a still preview
    th = np.radians(60)
    R = lambda a: np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    out = []

    def put(nm, M, t):
        for p in rig:
            if p["name"] == nm:
                out.append(dict(p, v=p["v"] @ M.T + t, n=p["n"] @ M.T))

    I = np.eye(3)
    put("crank", R(th), V3(XE, 0, ZE))
    put("cam_in", R(th / 2), V3(XE + CAMX, 0, DECK + CAMZ))
    put("cam_ex", R(th / 2), V3(XE - CAMX, 0, DECK + CAMZ))
    for i, c in enumerate(CY):
        a = th + (0 if i in (0, 3) else np.pi)
        x = THROW * np.sin(a)
        z = THROW * np.cos(a)
        pz = z + np.sqrt(ROD**2 - x * x)
        put("piston", I, V3(XE, c, ZE + pz))
        put("rod", R(-np.arcsin(-x / ROD)) if False else R(np.arcsin(-x / ROD)), V3(XE, c, ZE + pz))
        for s, nm in ((1, "valve_in"), (-1, "valve_ex")):
            for o in (-0.0185, 0.0185):
                put(nm, R(np.radians(s * TI)), V3(XE + s * 0.019, c + o, DECK + 0.0095))
                put("valve_spring", R(np.radians(s * TI)), V3(XE + s * 0.019, c + o, DECK + 0.0095))
    pickle.dump(out, open("rig_placed.pkl", "wb"))
    print("rig", tris(rig), "static", tris(st), "muffler", tris(mu["fb"]), "parts", len(st), f"{time.time()-t:.1f}s")
