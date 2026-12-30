"""Studio, lights and cameras for the quick previews in pv.py."""

import bpy, sys, tempfile, numpy as np, math
from mathutils import Vector


def setup(w=800, h=430, spp=14):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_denoising = True
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.view_settings.view_transform = "AgX"
    return s


def mat(name, c, metal=0, rough=0.3, coat=0, alpha=1, em=0, trans=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.02
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
        b.inputs["IOR"].default_value = 1.05
    if em:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = em
    return m


def addmesh(name, v, f, n=None, m=None, mirror=False):
    if mirror:
        k = len(v)
        v = np.r_[v, v * [1, -1, 1]]
        f = np.r_[f, f[:, ::-1] + k]
        n = None if n is None else np.r_[n, n * [1, -1, 1]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.update()
    me.shade_smooth()
    if n is not None:
        me.normals_split_custom_set_from_vertices(n.tolist())
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if m:
        me.materials.append(m)
    return o


def light(loc, rot, sx, sy, e, c=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA")
    l.shape = "RECTANGLE"
    l.size = sx
    l.size_y = sy
    l.energy = e
    l.color = c
    o = bpy.data.objects.new("l", l)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.collection.objects.link(o)


def studio(zebra=False):
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.045, 0.045, 0.05, 1)
    bg.inputs[1].default_value = 1
    if zebra:
        for i in range(-6, 7):
            light((i * 0.0, 0 + i * 1.0, 5.0), (0, 0, 0), 14, 0.38, 240)
        for i in range(5):
            for s in (-1, 1):
                light((0, s * 6, 0.4 + i * 0.8), (math.radians(90) * s, 0, 0), 14, 0.3, 200)
    else:
        light((0, 0, 4.2), (0, 0, 0), 7.5, 1.5, 420)
        light((0, 5.2, 2.3), (math.radians(-68), 0, 0), 9, 0.9, 260)
        light((0, -5.2, 2.3), (math.radians(68), 0, 0), 9, 0.9, 260)
        light((6.5, 0, 2.4), (0, math.radians(62), 0), 1.2, 5, 200)
        light((-6.5, 0, 2.4), (0, math.radians(-62), 0), 1.2, 5, 200)
    if "nofloor" not in sys.argv:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        "nofloor" in sys.argv or bpy.context.object.data.materials.append(mat("fl", (0.18, 0.18, 0.19), 0, 0.45))


VIEWS = {
    "f34": ((4.7, 3.3, 1.35), (0.25, 0, 0.62), 42),
    "r34": ((-4.8, 3.2, 1.5), (-0.25, 0, 0.66), 42),
    "side": ((0, 9, 0.85), (0, 0, 0.68), 62),
    "front": ((8, 0, 0.9), (0, 0, 0.66), 75),
    "rear": ((-8, 0, 1.0), (0, 0, 0.7), 75),
    "top": ((0.001, 0, 9), (0, 0, 0), 60),
    "f34h": ((3.6, 2.6, 2.3), (0.4, 0, 0.6), 38),
    "r34h": ((-4, 2.6, 2.6), (-0.5, 0, 0.6), 40),
    "nose": ((4.2, 1.5, 1.0), (1.7, 0.2, 0.6), 50),
    "tail": ((-4.4, 1.6, 1.15), (-1.7, 0.2, 0.75), 50),
    "eng": ((3.4, 0.25, 2.3), (1.6, 0, 0.7), 45),
    "sidef": ((1.6, 5.5, 0.9), (1.1, 0, 0.65), 70),
    "sider": ((-1.5, 5.5, 0.95), (-1.2, 0, 0.7), 70),
}


def cam(v):
    loc, tgt, lens = VIEWS[v] if isinstance(v, str) else v
    c = bpy.data.cameras.new("c")
    c.lens = lens
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o


def shoot(out, views):
    from PIL import Image

    ims = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, v in enumerate(views):
            cam(v)
            bpy.context.scene.render.filepath = p = f"{tmp}/{i}.png"
            bpy.ops.render.render(write_still=True)
            ims.append(Image.open(p).convert("RGB"))
    c = 2 if len(ims) > 1 else 1
    w, h = ims[0].size
    r = (len(ims) + c - 1) // c
    A = Image.new("RGB", (w * c, h * r))
    for i, im in enumerate(ims):
        A.paste(im, ((i % c) * w, (i // c) * h))
    A.save(out)
