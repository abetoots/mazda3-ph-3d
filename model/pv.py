"""Quick look at finished parts: pv.py out.png eng.pkl[,chassis.pkl] f34[+side] [only=regex] [hide=regex]
The view names are in rv.py. only and hide match part names, hide also matches a material name."""

import sys, pickle, re
from rv import *

M = dict(
    paint=dict(c=(0.30, 0.006, 0.010), metal=0.75, rough=0.28, coat=1),
    under=dict(c=(0.006, 0.006, 0.006), rough=0.9),
    trim=dict(c=(0.018, 0.018, 0.019), rough=0.55),
    black=dict(c=(0.006, 0.006, 0.006), rough=0.12, coat=1),
    glass=dict(c=(0.02, 0.024, 0.024), rough=0.02, coat=1, alpha=0.45),
    glassdark=dict(c=(0.006, 0.007, 0.007), rough=0.02, coat=1, alpha=0.8),
    frit=dict(c=(0.004, 0.004, 0.004), rough=0.3),
    chrome=dict(c=(0.85, 0.86, 0.87), metal=1, rough=0.08),
    chromedark=dict(c=(0.25, 0.25, 0.26), metal=1, rough=0.2),
    wing=dict(c=(0.80, 0.81, 0.82), metal=1, rough=0.10),
    grille=dict(c=(0.05, 0.05, 0.053), metal=0.6, rough=0.3),
    badge=dict(c=(0.62, 0.63, 0.65), metal=0.55, rough=0.30),
    dlotrim=dict(c=(0.75, 0.76, 0.77), metal=1, rough=0.12),
    lens=dict(c=(0.8, 0.8, 0.8), rough=0.0, alpha=0.13, coat=1),
    lensred=dict(c=(0.30, 0.002, 0.004), rough=0.03, coat=1, alpha=0.78),
    lampdark=dict(c=(0.02, 0.02, 0.022), rough=0.35),
    glassball=dict(c=(0.5, 0.55, 0.6), rough=0.02, coat=1),
    drl=dict(c=(1, 1, 1), em=5),
    tail=dict(c=(1, 0.02, 0.01), em=2.2),
    plate=dict(c=(0.02, 0.02, 0.02), rough=0.5),
    plateface=dict(c=(0.8, 0.8, 0.78), rough=0.5),
    mirrorglass=dict(c=(0.8, 0.8, 0.82), metal=1, rough=0.03),
    amberlens=dict(c=(0.9, 0.35, 0.02), rough=0.2),
    rubber=dict(c=(0.012, 0.012, 0.012), rough=0.75),
    alloy=dict(c=(0.55, 0.56, 0.57), metal=1, rough=0.25),
    steel=dict(c=(0.45, 0.45, 0.46), metal=1, rough=0.3),
    alu=dict(c=(0.52, 0.53, 0.54), metal=0.9, rough=0.42),
    plastic=dict(c=(0.022, 0.022, 0.024), rough=0.6),
    leather=dict(c=(0.016, 0.015, 0.015), rough=0.5),
    screen=dict(c=(0.02, 0.05, 0.09), em=0.6),
    copper=dict(c=(0.7, 0.32, 0.16), metal=1, rough=0.3),
    orange=dict(c=(0.95, 0.32, 0.03), rough=0.5),
    blue=dict(c=(0.08, 0.3, 0.8), rough=0.5),
    yellow=dict(c=(0.95, 0.68, 0.05), rough=0.5),
    carpet=dict(c=(0.014, 0.014, 0.015), rough=0.95),
    headliner=dict(c=(0.35, 0.34, 0.32), rough=0.9),
    red=dict(c=(0.7, 0.03, 0.03), rough=0.45),
    green=dict(c=(0.1, 0.6, 0.35), rough=0.5),
    white=dict(c=(0.75, 0.75, 0.73), rough=0.5),
    steeldark=dict(c=(0.12, 0.12, 0.125), metal=0.9, rough=0.4),
    cutface=dict(c=(0.62, 0.10, 0.05), metal=0.2, rough=0.45),
    liner=dict(c=(0.60, 0.61, 0.62), metal=1, rough=0.22),
    brass=dict(c=(0.75, 0.55, 0.22), metal=1, rough=0.3),
    ceramic=dict(c=(0.85, 0.85, 0.82), rough=0.25),
    castiron=dict(c=(0.17, 0.15, 0.135), metal=0.6, rough=0.6),
    heatshield=dict(c=(0.42, 0.41, 0.39), metal=0.9, rough=0.45),
    portin=dict(c=(0.10, 0.35, 0.75), rough=0.5),
    portex=dict(c=(0.75, 0.28, 0.08), rough=0.5),
    paper=dict(c=(0.75, 0.62, 0.38), rough=0.9),
    coolant=dict(c=(0.05, 0.55, 0.30), rough=0.2),
    tank=dict(c=(0.75, 0.76, 0.74), rough=0.4, alpha=0.55),
    oil=dict(c=(0.75, 0.42, 0.05), rough=0.1, alpha=0.75),
    filter=dict(c=(0.05, 0.05, 0.055), metal=0.2, rough=0.35),
    covermat=dict(c=(0.02, 0.02, 0.022), rough=0.42),
    floor=dict(c=(0.05, 0.05, 0.053), rough=0.7),
    springmat=dict(c=(0.10, 0.12, 0.16), metal=0.3, rough=0.4),
    disc=dict(c=(0.52, 0.52, 0.52), metal=1, rough=0.32),
    bodymetal=dict(c=(0.30, 0.31, 0.33), metal=0.4, rough=0.5),
    tankmat=dict(c=(0.045, 0.045, 0.05), rough=0.55),
    brakefluid=dict(c=(0.80, 0.62, 0.20), rough=0.2),
    lensdark=dict(c=(0.01, 0.01, 0.02), rough=0.05),
    soft=dict(c=(0.020, 0.020, 0.021), rough=0.62),
    satin=dict(c=(0.60, 0.60, 0.61), metal=1, rough=0.30),
    piano=dict(c=(0.006, 0.006, 0.007), rough=0.08),
    belt=dict(c=(0.02, 0.02, 0.022), rough=0.8),
    airbag=dict(c=(0.85, 0.86, 0.88), rough=0.6, alpha=0.55),
    headtan=dict(c=(0.3, 0.3, 0.3), rough=0.9),
    glassdark2=dict(c=(0.01, 0.012, 0.013), rough=0.06),
    bluejean=dict(c=(0.05, 0.09, 0.18), rough=0.8),
    skin=dict(c=(0.42, 0.23, 0.14), rough=0.6),
    liner_w=dict(c=(0.02, 0.02, 0.021), rough=0.9),
)


def load(parts):
    mats = {}
    for p in parts:
        k = p["mat"]
        d = dict(M.get(k, dict(c=(0.5, 0.1, 0.7))))
        al = d.pop("alpha", 1)
        if k not in mats:
            m = mat(k, d.pop("c"), **{a: b for a, b in d.items()})
            mats[k] = m
            if al < 1:
                nt = m.node_tree
                b = nt.nodes["Principled BSDF"]
                b.inputs["Alpha"].default_value = al
        addmesh(p["name"], p["v"], p["f"], p["n"], mats[k], bool(p.get("side")))


if __name__ == "__main__":
    out, fs, vs = sys.argv[1:4]
    kw = dict(a.split("=") for a in sys.argv[4:] if "=" in a)
    setup(int(kw.get("w", 800)), int(kw.get("h", 430)), int(kw.get("spp", 16)))
    studio("zebra" in sys.argv)
    ps = []
    for f in fs.split(","):
        d = pickle.load(open(f, "rb"))
        ps += [*d[0], *d[1]] if isinstance(d, tuple) else d
    if "hide" in kw:
        ps = [p for p in ps if not re.search(kw["hide"], p["name"]) and not re.fullmatch(kw["hide"], p["mat"])]
    if "only" in kw:
        ps = [p for p in ps if re.search(kw["only"], p["name"])]
    load(ps)
    shoot(out, [eval(v) if v[0] == "(" else v for v in vs.split("+")])
