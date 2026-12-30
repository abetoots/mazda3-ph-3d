"""Bake ambient occlusion per vertex and write one GLB. usage: export.py ao <scene> | export.py glb"""

import sys, pickle, json, struct, numpy as np, time
from collections import OrderedDict

L = lambda f: pickle.load(open(f, "rb"))


def both(ps):
    o = []
    for p in ps:
        o.append(dict(p, f=np.asarray(p["f"])))
        if p.get("side"):
            v = p["v"] * [1, -1, 1]
            n = p["n"] * [1, -1, 1]
            o.append(dict(p, v=v, n=n, f=np.asarray(p["f"])[:, ::-1]))
    return o


def groups(flips=True):
    sh, fb = L("ext_fb.pkl")
    _, sd = L("ext_sd.pkl")
    G = OrderedDict()

    def put(g, node, ps):
        for p in ps:
            G.setdefault((g, node(p) if callable(node) else node), []).append(p)

    put("ext", lambda p: "hood" if p["name"] == "hood" else "shared", both(sh))
    # inside face of the bonnet, so it can open
    for p in both([q for q in sh if q["name"] == "hood"]):
        G[("ext", "hood")].append(dict(p, mat="under", v=p["v"] - p["n"] * 0.010, n=-p["n"], f=p["f"][:, ::-1]))
    put("ext", "fb", both(fb) + badge("fb"))
    put("ext", "sd", both(sd) + badge("sd"))
    put("ext", "wheel", L("wheel.pkl"))
    put("ext", "under", [p for p in both(L("chassis.pkl")) if p["name"] in ("liner", "under_cover")])
    put(
        "mech",
        lambda p: p["name"],
        both(L("eng.pkl")) + [p for p in both(L("chassis.pkl")) if p["name"] not in ("liner", "under_cover")],
    )
    mu = L("muffler.pkl")
    put("mech", "muffler_fb", both(mu["fb"]))
    put("mech", "muffler_sd", both(mu["sd"]))
    put("rig", lambda p: p["name"], L("rig.pkl"))

    def cab(p):
        n = p["name"]
        return (
            n
            if n.startswith("airbag") or n in ("steering_wheel",)
            else (
                "speakers"
                if n.startswith("speaker")
                else (
                    "cabin_top"
                    if n in ("headliner", "pillar_a", "pillar_b", "mirror_inside")
                    else "cabin_doors" if n.startswith("door_card") else "cabin"
                )
            )
        )

    put("cabin", cab, both(L("cabin.pkl")))
    for k, ps in L("actors.pkl").items():
        put("actors", k, ps)
    if flips:  # islands that face inward, listed by flip.py
        for (k, i), m in L("flips.pkl").items():
            p = dict(G[k][i])
            f = p["f"].copy()
            assert len(m) == len(f), ("run flip.py again", k, p["name"])
            f[m] = f[m][:, ::-1]
            n = p["n"].copy()
            n[np.unique(f[m])] *= -1
            G[k][i] = dict(p, f=f, n=n)
    return G


def badge(kind):
    """Plain-type model name on the tail, laid on the panel surface."""
    import bpy
    from body_def import Body
    from field import solve_ray

    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.curves.new("t", "FONT")
    c.body = "MAZDA3"
    c.size = 0.036
    c.space_character = 1.22
    c.resolution_u = 3
    o = bpy.data.objects.new("t", c)
    bpy.context.scene.collection.objects.link(o)
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    m.calc_loop_triangles()
    v = np.array([q.co[:] for q in m.vertices])
    f = np.array([t.vertices[:] for t in m.loop_triangles])
    v = v - [(v[:, 0].min() + v[:, 0].max()) / 2, 0, 0]
    y0, z0 = {"fb": (0.33, 0.79), "sd": (0.37, 0.755)}[kind]
    y = y0 - v[:, 0]
    z = z0 + v[:, 1]
    b = Body(kind)
    O = np.c_[np.full(len(v), -1.2), y, z]
    P, ok = solve_ray(b, O, np.tile([-1.0, 0, 0], (len(v), 1)), 0.2, 1.2)
    n = b.grad(P)
    n /= np.linalg.norm(n, axis=1)[:, None]
    P = P + n * 0.0022
    fn = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]])
    w = (fn * n[f[:, 0]]).sum(1) < 0
    f[w] = f[w][:, ::-1]
    assert ok.all()
    return [dict(name="badge_text", mat="chrome", v=P, n=n, f=f)]


HEV = {"isg", "belt_isg", "ring_tensioner", "battery_24v", "dcdc", "cable_24v"}
SPORT = {"alternator", "belt_gen", "tensioner"}
OPEN = {"block_rear", "oil_pan", "engine_oil", "chamber", "port_in", "port_ex", "oil_pump", "head_gasket"}
SOLO = {
    "air_filter",
    "cabin_filter",
    "evaporator",
    "valve_body",
    "fuel_pump",
    "timing_chain",
    "chain_guide",
    "chain_tensioner",
    "engine_oil",
    "oil_pump",
    "spare",
    "subwoofer",
    "battery_24v",
} | {f"{a}_{i}" for a in ("plug", "coil", "injector") for i in (1, 2, 3, 4)}


def scenes(G):
    """scene -> (occluder keys, keys whose result is kept, distance, ground)"""
    M = [k for k in G if k[0] == "mech"]
    nm = lambda k: k[1]
    full = [k for k in G if k[0] == "cabin" and not k[1].startswith("airbag")]
    hid = (
        lambda k: nm(k)
        in OPEN
        | {"block_front", "oil_pan_front", "head", "cam_cover", "engine_cover", "chain_cover", "muffler_sd"}
        | HEV
    )
    base = [k for k in M if not nm(k) in HEV | {"muffler_sd", "spare", "subwoofer"}]
    return {
        "fb": (
            [("ext", q) for q in ("hood", "shared", "fb", "under", "W")]
            + full
            + [k for k in M if nm(k).startswith(("disc", "caliper", "hub"))],
            [("ext", q) for q in ("hood", "shared", "fb", "under", "W")],
            0.55,
            1,
        ),
        "sd": ([("ext", q) for q in ("hood", "shared", "sd", "under", "W")] + full, [("ext", "sd")], 0.55, 1),
        "cabin": ([k for k in full if nm(k) != "cabin_top"], [k for k in full if nm(k) != "cabin_top"], 0.45, 0),
        "mech": (base, [k for k in base if nm(k) not in OPEN | SOLO], 0.20, 0),
        "mech2": (
            [
                k
                for k in M
                if nm(k) in HEV | {"muffler_sd"}
                or nm(k) in ("crank_pulley", "ac_compressor", "block_front", "block_rear", "radiator", "cam_cover")
            ],
            [k for k in M if nm(k) in HEV | {"muffler_sd"} and nm(k) not in SOLO],
            0.20,
            0,
        ),
        "open": ([k for k in M if nm(k) in OPEN], [k for k in M if nm(k) in OPEN - SOLO], 0.10, 0),
    }


def mesh(ps):
    v = np.vstack([p["v"] for p in ps])
    n = np.vstack([p["n"] for p in ps])
    o = np.r_[0, np.cumsum([len(p["v"]) for p in ps])]
    return v, n, np.vstack([np.asarray(p["f"]) + k for p, k in zip(ps, o)])


def bake(v, n, f, dist, ground, spp=48, plane=None):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    S.cycles.device = "CPU"
    S.cycles.samples = spp
    S.render.threads_mode = "FIXED"
    S.render.threads = 2
    S.world = bpy.data.worlds.new("w")
    S.world.light_settings.distance = dist
    S.cycles.use_denoising = False
    m = bpy.data.meshes.new("m")
    m.from_pydata(v.tolist(), [], f.tolist())
    m.shade_smooth()
    m.normals_split_custom_set_from_vertices(n.tolist())
    o = bpy.data.objects.new("m", m)
    S.collection.objects.link(o)
    mt = bpy.data.materials.new("a")
    mt.use_nodes = True
    m.materials.append(mt)
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
        g = bpy.context.object
        g.scale = (6.4, 3.4, 1)
    if plane:
        im = bpy.data.images.new("g", plane[0], plane[1], float_buffer=True)
        gm = bpy.data.materials.new("g")
        gm.use_nodes = True
        t = gm.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = im
        gm.node_tree.nodes.active = t
        g.data.materials.append(gm)
        S.world.light_settings.distance = 1.3
        bpy.ops.object.select_all(action="DESELECT")
        g.select_set(True)
        bpy.context.view_layer.objects.active = g
        S.cycles.samples = 160
        bpy.ops.object.bake(type="AO", margin=0)
        return np.array(im.pixels[:], np.float32).reshape(plane[1], plane[0], 4)[..., 0]
    a = m.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    m.color_attributes.active_color = a
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    c = np.empty(len(m.loops) * 4, np.float32)
    m.color_attributes["ao"].data.foreach_get("color", c)
    li = np.empty(len(m.loops), np.int32)
    m.loops.foreach_get("vertex_index", li)
    s = np.bincount(li, c[::4], len(v))
    k = np.bincount(li, minlength=len(v))
    return s / np.maximum(k, 1)


def calm(v, n, a):
    """Close then blur occlusion over each panel: single vertices under a moulding or sensor would show as dark teeth."""
    from scipy.spatial import cKDTree
    from scipy.sparse import csr_matrix

    q = cKDTree(v).query_pairs(0.075, output_type="ndarray")
    i = np.r_[q[:, 0], q[:, 1], np.arange(len(v))]
    j = np.r_[q[:, 1], q[:, 0], np.arange(len(v))]
    k = (n[i] * n[j]).sum(1) > 0.86
    i, j = i[k], j[k]
    d = np.linalg.norm(v[i] - v[j], axis=1)
    s = d < 0.034
    hi = np.zeros(len(v))
    np.maximum.at(hi, i[s], a[j[s]])
    w = np.exp(-((d / 0.03) ** 2))
    W = csr_matrix((w, (i, j)), (len(v),) * 2)
    return np.asarray(W @ hi) / np.asarray(W.sum(1)).ravel()


def wheels(G):
    o = []
    for x, y in ((1.3625, 0.785), (1.3625, -0.785), (-1.3625, 0.79), (-1.3625, -0.79)):
        s = np.sign(y)
        R = np.diag([s, s, 1.0])
        o += [dict(p, v=p["v"] @ R + [x, y, 0.3255], n=p["n"] @ R) for p in G[("ext", "wheel")]]
    return o


if __name__ == "__main__":
    t = time.time()
    G = groups()
    if sys.argv[1] == "ao":
        G[("ext", "W")] = wheels(G)
        for sc in sys.argv[2].split(","):
            if sc == "solo":
                out = {}
                for k in G:
                    if (k[0] == "mech" and k[1] in SOLO) or k[0] == "rig":
                        v, n, f = mesh(G[k])
                        out[k] = bake(v, n, f, 0.03, 0, 24)
            elif sc == "actors":
                out = {}
                for k in G:
                    if k[0] == "actors":
                        v, n, f = mesh(G[k])
                        out[k] = bake(v, n, f, 0.5, 1, 32)
            elif sc.startswith("ground"):
                occ = scenes(G)[sc[-2:]][0]
                ps = [
                    p
                    for k in occ
                    if k[1] not in ("cabin", "cabin_doors", "cabin_top", "steering_wheel", "speakers")
                    for p in G[k]
                ]
                v, n, f = mesh(ps)
                out = bake(v, n, f, 1.3, 1, plane=(512, 272))
            else:
                occ, keep, d, gr = scenes(G)[sc]
                v, n, f = mesh([p for k in occ for p in G[k]])
                a = bake(v, n, f, d, gr)
                out = {}
                i = 0
                for k in occ:
                    c = sum(len(p["v"]) for p in G[k])
                    out.update({k: a[i : i + c]} if k in keep else {})
                    i += c
            pickle.dump(out, open(f"ao_{sc}.pkl", "wb"))
            print(sc, f"{time.time()-t:.0f}s", flush=True)
    else:
        import glob
        from pv import M as MAT

        AO = {}
        for sc in ("solo", "mech", "mech2", "open", "cabin", "fb", "sd", "actors"):
            AO.update(L(f"ao_{sc}.pkl"))
        SPECIAL = (
            "paint",
            "wing",
            "grille",
            "dlotrim",
            "alloy",
            "glass",
            "glassdark",
            "lens",
            "lensred",
            "drl",
            "tail",
            "amberlens",
        )
        TRANS = ("oil", "tank", "coolant", "brakefluid", "airbag", "glassball")
        cls = lambda m: m if m in SPECIAL else "trans" if m in TRANS else "packed"
        J = dict(
            asset=dict(version="2.0"),
            scene=0,
            scenes=[dict(nodes=[])],
            nodes=[],
            meshes=[],
            materials=[],
            accessors=[],
            bufferViews=[],
            buffers=[],
        )
        B = bytearray()
        mats = []

        def acc(a, ct, ty, tgt, norm=False, mm=False):
            while len(B) % 4:
                B.append(0)
            J["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=tgt))
            B.extend(a.tobytes())
            d = dict(
                bufferView=len(J["bufferViews"]) - 1,
                componentType=ct,
                count=len(a) if ty != "SCALAR" else a.size,
                type=ty,
            )
            if norm:
                d["normalized"] = True
            if mm:
                d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            J["accessors"].append(d)
            return len(J["accessors"]) - 1

        roots = {}
        stat = {}
        for (g, node), ps in G.items():
            if g not in roots:
                J["nodes"].append(dict(name=g, children=[]))
                roots[g] = len(J["nodes"]) - 1
                J["scenes"][0]["nodes"].append(roots[g])
            key = ("ext", "W") if node == "wheel" else (g, node)
            a = AO.get(key)
            n = sum(len(p["v"]) for p in ps)
            a = np.ones(n) if a is None else a[:n] if node == "wheel" else a
            assert len(a) == n, ("stale bake, run export.py ao", g, node, len(a), n)
            i = 0
            by = OrderedDict()
            for p in ps:
                k = len(p["v"])
                by.setdefault(cls(p["mat"]), []).append((p, a[i : i + k]))
                i += k
            prim = []
            for c, l in by.items():
                v, nn, f = mesh([p for p, _ in l])
                col = []
                rm = []
                for p, ao in l:
                    if p["name"].startswith("badge"):
                        ao = np.maximum(ao, 0.8)  # thin parts laid on a panel read as fully shaded
                    if g == "ext" and p["mat"] in ("paint", "black", "trim"):
                        ao = calm(p["v"], p["n"], ao)
                    m = MAT.get(p["mat"], {})
                    base = (1, 1, 1) if c in SPECIAL else m["c"] if "c" in m else (0.02, 0.02, 0.02)
                    col.append(np.c_[np.tile(np.sqrt(base), (len(ao), 1)), np.clip(ao, 0, 1)])
                    rm.append(np.tile([m.get("rough", 0.5), m.get("metal", 0)], (len(ao), 1)))
                y = lambda q: np.c_[q[:, 0], q[:, 2], -q[:, 1]]
                nn = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
                if c not in mats:
                    mats.append(c)
                    J["materials"].append(dict(name=c, pbrMetallicRoughness=dict(metallicFactor=0)))
                # drop zero-area faces, they only cost index space
                ar = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
                f = f[ar > 1e-11]
                prim.append(
                    dict(
                        attributes=dict(
                            POSITION=acc(y(v).astype(np.float32), 5126, "VEC3", 34962, mm=True),
                            NORMAL=acc(y(nn).astype(np.float32), 5126, "VEC3", 34962),
                            COLOR_0=acc((np.vstack(col) * 255 + 0.5).astype(np.uint8), 5121, "VEC4", 34962, True),
                            TEXCOORD_0=acc(np.vstack(rm).astype(np.float32), 5126, "VEC2", 34962),
                        ),
                        indices=acc(f.astype(np.uint32).ravel(), 5125, "SCALAR", 34963),
                        material=mats.index(c),
                    )
                )
            J["meshes"].append(dict(name=node, primitives=prim))
            J["nodes"].append(dict(name=node, mesh=len(J["meshes"]) - 1))
            J["nodes"][roots[g]]["children"].append(len(J["nodes"]) - 1)
            stat[g] = stat.get(g, 0) + len(prim)
        J["buffers"] = [dict(byteLength=len(B))]
        js = json.dumps(J, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        B.extend(b"\0" * (-len(B) % 4))
        out = sys.argv[2]
        open(out, "wb").write(
            struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(B))
            + struct.pack("<II", len(js), 0x4E4F534A)
            + js
            + struct.pack("<II", len(B), 0x004E4942)
            + bytes(B)
        )
        print(out, len(B) // 1024, "KB draws", stat, "nodes", len(J["nodes"]))
        for k in (("ext", "shared"), ("ext", "fb"), ("ext", "sd")):
            for p in G[k]:
                if p["name"] in ("plate_front_face", "plate_rear_face", "badge_front", "badge_rear"):
                    v = p["v"]
                    print(
                        k[1],
                        p["name"],
                        v.min(0).round(4).tolist(),
                        v.max(0).round(4).tolist(),
                        p["n"].mean(0).round(3).tolist(),
                    )
        from PIL import Image

        for k in ("fb", "sd"):
            try:
                g = L(f"ao_ground{k}.pkl")
                t = np.linspace(0, 1, g.shape[1])[None], np.linspace(0, 1, g.shape[0])[:, None]
                w = 1.0
                w = np.prod([np.clip(np.minimum(q, 1 - q) / 0.16, 0, 1) for q in np.broadcast_arrays(*t)], 0)
                w = w * w * (3 - 2 * w)
                Image.fromarray((np.clip(1 - g, 0, 1) * w * 255).astype(np.uint8)[::-1]).save(f"ground_{k}.png")
                print(k, g.min(), g.max())
            except FileNotFoundError:
                print("no ground", k)
