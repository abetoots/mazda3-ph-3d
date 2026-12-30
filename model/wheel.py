"""18-inch wheel, 215/45 R18 tire and brakes, built at the origin with the axle along +y (outside = +y)."""

from mk import *
import mk


def wheel():
    mk.PARTS.clear()
    R = 0.3255
    w = 0.1075
    rr = 0.2286
    # tire: slightly barrelled sidewall, rounded shoulder, four grooves
    pr = [
        (0.222, 0.092),
        (0.232, 0.101),
        (0.246, 0.1065),
        (0.265, 0.1105),
        (0.285, 0.1100),
        (0.303, 0.1045),
        (0.3155, 0.0960),
        (0.3225, 0.0840),
        (0.3248, 0.0700),
    ]
    for g in (0.050, 0.0165):
        pr += [(R, g + 0.0055), (R - 0.0065, g + 0.0045), (R - 0.0065, g - 0.0045), (R, g - 0.0055)]
    pr = pr + [(a, -b) for a, b in pr[::-1]]
    lathe("tyre", "rubber", pr, (0, 0, 0), "y", 72, ang=32)
    # shoulder sipes
    V = []
    F = []
    n = 0
    for s in (-1, 1):
        for k in range(64):
            a = 2 * np.pi * (k + (s > 0) * 0.5) / 64
            q = []
            for r_, y_ in ((R + 0.0004, 0.062), (0.3236, 0.080), (0.3172, 0.0945), (0.309, 0.1012)):
                for da in (-0.0045, 0.0045):
                    q.append((r_ * np.sin(a + da) * 1.0006, s * y_, r_ * np.cos(a + da) * 1.0006))
            V += q
            f = [(i, i + 1, i + 2) for i in range(0, 6, 2)] + [(i + 1, i + 3, i + 2) for i in range(0, 6, 2)]
            F += [tuple(n + j for j in (t if s > 0 else t[::-1])) for t in f]
            n += 8
    add("tyre_sipes", "under", V, F, ang=180)
    # rim barrel and lip
    lathe(
        "rim",
        "alloy",
        [
            (0.2375, 0.0935),
            (0.2405, 0.0975),
            (0.2410, 0.1015),
            (0.2385, 0.1035),
            (0.2345, 0.1030),
            (0.2290, 0.0975),
            (0.2230, 0.080),
            (0.2205, 0.045),
            (0.2060, 0.010),
            (0.2040, -0.050),
            (0.2150, -0.085),
            (0.2300, -0.098),
            (0.2375, -0.095),
        ],
        (0, 0, 0),
        "y",
        72,
        ang=34,
    )
    # ten spokes in five pairs: each tapers outwards and bows out towards the hub
    for k in range(5):
        for sg in (-1, 1):
            c = 2 * np.pi * k / 5
            t = np.linspace(0, 1, 9)
            r = 0.044 + t * (0.2262 - 0.044)
            an = c + sg * (0.20 - 0.012 * t + 0.085 * t**2) * (0.30 + 0.70 * np.clip(1.25 - t * 0, 0, 1))
            an = c + sg * np.arcsin(np.clip((0.0125 + 0.034 * t + 0.018 * t**2) / r, -1, 1))
            y = 0.078 + 0.020 * t**1.6 - 0.004 * np.sin(np.pi * t)
            W = 0.0155 - 0.0035 * np.sin(np.pi * t) + 0.0035 * np.clip(t - 0.8, 0, 1) * 5 * 0.9
            D = 0.034 - 0.008 * t
            G = []
            for i in range(9):
                p = np.array([r[i] * np.sin(an[i]), y[i], r[i] * np.cos(an[i])])
                rad = np.array([np.sin(an[i]), 0, np.cos(an[i])])
                tan = np.array([np.cos(an[i]), 0, -np.sin(an[i])])
                h = W[i]
                G.append(
                    [
                        p + tan * a * h + np.array([0, b * D[i], 0])
                        for a, b in (
                            (-1.0, -1),
                            (-1.0, -0.20),
                            (-0.80, -0.02),
                            (-0.30, 0.0),
                            (0.30, 0.0),
                            (0.80, -0.02),
                            (1.0, -0.20),
                            (1.0, -1),
                        )
                    ]
                )
            G = np.array(G)
            V = G.reshape(-1, 3)
            m = 8
            f = []
            for i in range(8):
                for j in range(m):
                    a_ = i * m + j
                    b_ = i * m + (j + 1) % m
                    f += [(a_, b_, a_ + m), (b_, b_ + m, a_ + m)]
            f = np.array(f)
            fn = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
            f = f if (fn @ np.array([0, 1.0, 0]) * ((f % m).max(1) < 6)).sum() > 0 else f[:, ::-1]
            add("spoke", "alloy", V, f, ang=35)
    lathe(
        "hub_face",
        "alloy",
        [(0.0325, 0.0795), (0.036, 0.0815), (0.056, 0.0775), (0.066, 0.070), (0.070, 0.050), (0.070, 0.030)],
        (0, 0, 0),
        "y",
        40,
    )
    lathe("hub_cap", "chromedark", [(0, 0.0835), (0.022, 0.083), (0.0285, 0.0812), (0.0305, 0.078)], (0, 0, 0), "y", 28)
    for k in range(5):
        a = 2 * np.pi * (k + 0.5) / 5
        lathe(
            "lug_nut",
            "chromedark",
            [(0.0100, 0.060), (0.0095, 0.0795), (0.0065, 0.082), (0, 0.082)],
            (0.0572 * np.sin(a), 0, 0.0572 * np.cos(a)),
            "y",
            6,
            ang=20,
        )
    W = list(mk.PARTS)
    mk.PARTS.clear()
    return W


def merge(ps, name=None):
    """Join parts sharing a material into one mesh each."""
    out = {}
    for p in ps:
        out.setdefault((p["mat"], p.get("side", 0), name or p["name"]), []).append(p)
    r = []
    for (m, s, nm), g in out.items():
        o = np.cumsum([0] + [len(p["v"]) for p in g])
        d = dict(
            name=nm,
            mat=m,
            v=np.vstack([p["v"] for p in g]),
            n=np.vstack([p["n"] for p in g]),
            f=np.vstack([p["f"] + k for p, k in zip(g, o)]),
        )
        if s:
            d["side"] = 1
        r.append(d)
    return r


def placed(ps, x, y, z=0.3255, flip=False):
    r = []
    for p in ps:
        s = np.array([1, -1, 1]) if flip else np.ones(3)
        r.append(dict(p, v=p["v"] * s + [x, y, z], n=p["n"] * s, f=p["f"][:, ::-1] if flip else p["f"], side=0))
    return r


if __name__ == "__main__":
    import pickle

    W = wheel()
    print("wheel tris", sum(len(p["f"]) for p in W))
    pickle.dump(W, open("wheel.pkl", "wb"))
    o = []
    for x, t in ((1.3625, 0.785), (-1.3625, 0.79)):
        for s in (1, -1):
            o += placed(W, x, s * (t - 0.0), flip=s < 0)
    pickle.dump(o, open("wheels_placed.pkl", "wb"))
