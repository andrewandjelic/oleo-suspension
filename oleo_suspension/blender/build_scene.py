"""Build the oleo strut in Blender from the generator's parts and render it.

    "F:/Programs/Blender/blender.exe" -b -P oleo_suspension/blender/build_scene.py -- [--preview] [--shots a,b] [--save]

Reads the STL parts in oleo_suspension/v1/<folder>/ and v1/layout.json (written by the generators),
gives every part the finish it has in the reference photos (hard chrome rod, yellow zinc turret,
black accumulator, braided hose ...), and renders the shots listed in SHOTS into oleo_suspension/renders/.
--save also writes oleo_suspension/blender/oleo strut.blend with one collection per view.
Scene units are metres (parts are imported at 0.001).
"""
import json
import math
import pathlib
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
V1 = HERE.parent / "v1"
OUT = HERE.parent / "renders"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
SAVE = "--save" in ARGS
ONLY = ARGS[ARGS.index("--shots") + 1].split(",") if "--shots" in ARGS else None
S = 0.001
LAY = json.loads((V1 / "layout.json").read_text())
FR = LAY["front"]

# ------------------------------------------------------------------ materials
_mats = {}


def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    bev = nt.nodes.new("ShaderNodeBevel")           # rounds every sharp edge a little in the render
    bev.samples = 6
    bev.inputs["Radius"].default_value = 0.00035
    nt.links.new(bev.outputs["Normal"], b.inputs["Normal"])
    return m, nt, b, bev


def _set(b, **kw):
    names = {"color": "Base Color", "metallic": "Metallic", "rough": "Roughness", "coat": "Coat Weight",
             "coat_rough": "Coat Roughness", "sss": "Subsurface Weight", "alpha": "Alpha", "ior": "IOR",
             "transmission": "Transmission Weight", "spec": "Specular IOR Level"}
    for k, v in kw.items():
        inp = b.inputs[names[k]]
        inp.default_value = (*v, 1.0) if k == "color" else v


def _noise_rough(nt, b, base, spread, scale):
    """Slight uneven roughness, so large metal faces do not look computer-flat."""
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 6
    co = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(co.outputs["Object"], tex.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = base - spread
    mr.inputs["To Max"].default_value = base + spread
    nt.links.new(tex.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])


def _bump(nt, b, bev, height_socket, strength, distance):
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, bump.inputs["Height"])
    nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def _axis_wave(nt, expr_axes, period):
    """sin(2 pi (sum of chosen object-space axes) / period), as a 0..1 socket."""
    co = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co.outputs["Object"], sep.inputs[0])
    acc = None
    for axis, sign in expr_axes:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = sign * 2 * math.pi / period
        nt.links.new(sep.outputs[axis], mul.inputs[0])
        if acc is None:
            acc = mul.outputs[0]
        else:
            add = nt.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            nt.links.new(acc, add.inputs[0])
            nt.links.new(mul.outputs[0], add.inputs[1])
            acc = add.outputs[0]
    sin = nt.nodes.new("ShaderNodeMath")
    sin.operation = "SINE"
    nt.links.new(acc, sin.inputs[0])
    return sin.outputs[0]


def mat(name):
    if name in _mats:
        return _mats[name]
    thread = name.endswith(" thread")
    base = name[:-7] if thread else name
    m, nt, b, bev = _principled(name)
    if base == "chrome":                      # hard-chromed rod (Fox shaft)
        _set(b, color=(0.92, 0.93, 0.95), metallic=1.0, rough=0.035)
    elif base == "steel":                     # machined steel, light oil-black sheen
        _set(b, color=(0.52, 0.53, 0.55), metallic=1.0, rough=0.28)
        _noise_rough(nt, b, 0.28, 0.06, 900)
    elif base == "zinc":                      # bright zinc plated fasteners and washers
        _set(b, color=(0.74, 0.77, 0.82), metallic=1.0, rough=0.25)
        _noise_rough(nt, b, 0.25, 0.08, 1500)
    elif base == "zinc yellow":               # yellow passivated zinc: gold with green and pink bloom (Terrafirma)
        _set(b, metallic=1.0, rough=0.3)
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 14
        tex.inputs["Detail"].default_value = 3
        tex.inputs["Distortion"].default_value = 1.2
        co = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(co.outputs["Object"], tex.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.28, (0.84, 0.68, 0.26, 1)
        cr.elements[1].position, cr.elements[1].color = 0.72, (0.88, 0.74, 0.30, 1)
        for pos, col in ((0.42, (0.58, 0.74, 0.40, 1)), (0.5, (0.88, 0.70, 0.26, 1)), (0.6, (0.90, 0.52, 0.46, 1))):
            e = cr.elements.new(pos)
            e.color = col
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    elif base == "anodised dark":             # hard-anodised body tube
        _set(b, color=(0.11, 0.115, 0.125), metallic=1.0, rough=0.4)
        _noise_rough(nt, b, 0.4, 0.05, 600)
    elif base == "anodised clear":            # end cap, seal head
        _set(b, color=(0.62, 0.64, 0.67), metallic=1.0, rough=0.3)
    elif base == "anodised gold":             # piston
        _set(b, color=(0.78, 0.5, 0.12), metallic=1.0, rough=0.3)
    elif base == "shim steel":                # blued spring steel shims
        _set(b, color=(0.22, 0.27, 0.38), metallic=1.0, rough=0.18)
    elif base == "bronze":                    # DU bushing
        _set(b, color=(0.62, 0.42, 0.16), metallic=1.0, rough=0.35)
    elif base == "copper":                    # banjo sealing washers
        _set(b, color=(0.86, 0.48, 0.28), metallic=1.0, rough=0.3)
    elif base == "ptfe":                      # bronze-filled PTFE wear band
        _set(b, color=(0.2, 0.1, 0.045), rough=0.5)
    elif base == "black paint":               # accumulator shell (HYDAC), chassis parts
        _set(b, color=(0.012, 0.012, 0.013), rough=0.42, coat=0.4, coat_rough=0.25)
    elif base == "chassis black":
        _set(b, color=(0.016, 0.016, 0.017), rough=0.62)
        _noise_rough(nt, b, 0.6, 0.12, 300)
    elif base == "powder black":              # coil spring
        _set(b, color=(0.01, 0.01, 0.011), rough=0.5, coat=0.25, coat_rough=0.4)
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 2500
        _bump(nt, b, bev, tex.outputs["Fac"], 0.15, 0.0002)
    elif base == "rubber":
        _set(b, color=(0.012, 0.012, 0.012), rough=0.72)
    elif base == "plastic black":
        _set(b, color=(0.02, 0.02, 0.02), rough=0.35)
    elif base == "poly":                      # polyurethane bushes
        _set(b, color=(0.93, 0.58, 0.04), rough=0.38, sss=0.25)
    elif base == "urethane blue":             # bottom-out cushion
        _set(b, color=(0.03, 0.12, 0.5), rough=0.5, sss=0.2)
    elif base == "seal":                      # polyurethane rod seal
        _set(b, color=(0.02, 0.22, 0.34), rough=0.45)
    elif base == "acetal":                    # top-out spacer, isolation washers
        _set(b, color=(0.82, 0.82, 0.76), rough=0.42, sss=0.15)
    elif base == "braid":                     # stainless braided hose
        _set(b, color=(0.72, 0.73, 0.76), metallic=1.0, rough=0.38)
        a = _axis_wave(nt, ((0, 1), (1, 1), (2, 1)), 0.0022)
        c = _axis_wave(nt, ((0, 1), (1, 1), (2, -1)), 0.0022)
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(a, mul.inputs[0])
        nt.links.new(c, mul.inputs[1])
        _bump(nt, b, bev, mul.outputs[0], 0.9, 0.0004)
    elif base == "oil":                       # shown only in the cutaway
        _set(b, color=(1.0, 0.62, 0.12), rough=0.15, alpha=0.2)
    elif base == "gas":
        _set(b, color=(0.45, 0.75, 1.0), rough=0.3, alpha=0.16)
    elif base == "floor":
        _set(b, color=(0.022, 0.023, 0.026), rough=0.4)
    else:
        raise KeyError(name)
    if thread:
        _bump(nt, b, bev, _axis_wave(nt, ((2, 1),), 0.002), 1.0, 0.0006)
    if base in ("oil", "gas"):
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    _mats[name] = m
    return m


FINISH = [  # first matching beginning of the part name wins
    ("rod top adapter", "steel"), ("rod end", "steel"), ("rod bushing", "bronze"), ("rod seal", "seal"),
    ("rod wiper", "rubber"), ("rod", "chrome"),
    ("piston stem", "steel"), ("piston nut", "zinc"), ("piston wear band", "ptfe"), ("piston", "anodised gold"),
    ("shim stack", "shim steel"),
    ("body tube", "anodised dark"), ("end cap o-ring", "rubber"), ("end cap", "anodised clear"),
    ("eye cap", "anodised clear"), ("eye bush", "poly"),
    ("seal head o-ring", "rubber"), ("seal head", "anodised clear"), ("top-out spacer", "acetal"),
    ("bottom-out cushion", "urethane blue"),
    ("lower cup", "zinc"), ("upper cup", "zinc"), ("lower bush", "poly"), ("upper bush", "poly"),
    ("lower isolation", "acetal"), ("upper isolation", "acetal"), ("lower nut", "zinc"), ("upper nut", "zinc"),
    ("banjo washer", "copper"), ("banjo eye", "zinc"), ("banjo cap nut", "zinc"),
    ("hose collar", "zinc"), ("hose end", "zinc"), ("hose", "braid"), ("port adapter", "zinc"),
    ("accumulator adapter", "zinc"), ("accumulator clamp", "zinc"), ("accumulator bracket", "chassis black"),
    ("accumulator", "black paint"), ("gas valve cap", "plastic black"),
    ("fill valve block", "anodised clear"), ("fill valve", "zinc"),
    ("front turret", "zinc yellow"), ("turret securing ring", "zinc"), ("turret nut", "zinc"),
    ("top mount washer", "zinc"), ("top mount nut", "zinc"), ("top mount", "zinc yellow"),
    ("dislocation cone", "zinc yellow"), ("spring isolator", "rubber"),
    ("chassis spring seat", "chassis black"), ("axle", "chassis black"), ("coil spring", "powder black"),
]
THREADED = {"rod top adapter": 8.0, "end cap": 8.0}       # part: stem radius (mm) that gets a thread look


def finish_for(name):
    for start, fin in FINISH:
        if name.startswith(start):
            return fin
    raise KeyError(f"no finish for {name!r}")


# ------------------------------------------------------------------ parts
def load_part(path, coll):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(path), global_scale=S, forward_axis="Y", up_axis="Z")
    ob = next(o for o in bpy.data.objects if o not in before)
    ob.name = path.stem
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    me = ob.data
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(32))
    except Exception:
        for p in me.polygons:
            p.use_smooth = True
    fin = finish_for(path.stem)
    me.materials.append(mat(fin))
    r = THREADED.get(path.stem)
    if r:                                                    # paint the stem's cylinder faces as thread
        me.materials.append(mat(fin + " thread"))
        for p in me.polygons:
            c = p.center
            if abs(math.hypot(c.x, c.y) - r * S) < 0.0005 and abs(p.normal.z) < 0.3:
                p.material_index = 1
    return ob


def load_folder(folder, coll_name, skip=()):
    coll = bpy.data.collections.new(coll_name)
    bpy.context.scene.collection.children.link(coll)
    parts = {}
    for f in sorted((V1 / folder).glob("*.stl")):
        if any(f.stem.startswith(s) for s in skip):
            continue
        parts[f.stem] = load_part(f, coll)
    return coll, parts


def zrange(ob):
    zs = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
    return min(zs), max(zs)


def cylinder(name, r, z0, z1, material, coll, x=0.0, y=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r * S, depth=(z1 - z0) * S,
                                        location=(x * S, y * S, (z0 + z1) / 2 * S))
    ob = bpy.context.active_object
    ob.name = name
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    ob.data.materials.append(mat(material))
    bpy.ops.object.shade_smooth()
    return ob


def quarter_cut(objs, coll, angle_deg=-45.0):
    """Cut the quadrant facing `angle_deg` (about Z) out of every object in objs."""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    cutter = bpy.context.active_object
    cutter.name = "cutter"
    for c in list(cutter.users_collection):
        c.objects.unlink(cutter)
    coll.objects.link(cutter)
    cutter.scale = (0.5, 0.5, 3.0)
    a = math.radians(angle_deg)
    d = 0.25 * math.sqrt(2)
    cutter.location = (d * math.cos(a), d * math.sin(a), 0.3)
    cutter.rotation_euler = (0, 0, a - math.radians(45))
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    bpy.context.view_layer.update()
    for ob in objs:
        mod = ob.modifiers.new("cutaway", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cutter
    return cutter


# ------------------------------------------------------------------ studio
def clear_rig():
    for ob in [o for o in bpy.data.objects if o.name.startswith(("rig ", "cam "))]:
        bpy.data.objects.remove(ob)


def backdrop(target, az_deg, floor_z):
    """Floor and a curved wall behind the subject, as seen from azimuth az_deg."""
    prof = [(-6.0, 0.0), (1.6, 0.0)]
    R = 1.2
    for i in range(1, 17):
        t = math.pi / 2 * i / 16
        prof.append((1.6 + R * math.sin(t), R - R * math.cos(t)))
    prof.append((1.6 + R, 6.0))
    verts, faces = [], []
    for u, h in prof:
        verts += [(u, -8.0, h), (u, 8.0, h)]
    for i in range(len(prof) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new("rig backdrop")
    me.from_pydata(verts, [], faces)
    me.shade_smooth()
    me.materials.append(mat("floor"))
    ob = bpy.data.objects.new("rig backdrop", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (target[0], target[1], floor_z)
    ob.rotation_euler = (0, 0, math.radians(az_deg + 180))     # wall on the far side from the camera
    return ob


def area(name, loc, target, size, watts, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = watts
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def polar(target, az_deg, el_deg, dist):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return (target[0] + dist * math.cos(e) * math.cos(a), target[1] + dist * math.cos(e) * math.sin(a),
            target[2] + dist * math.sin(e))


def studio(target, az, el, dist, lens, res, floor_z=0.0, span=0.6, fstop=None):
    """Camera looking at target from (az, el, dist), a three-light rig that follows it, and the backdrop."""
    clear_rig()
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_start, cd.clip_end = 0.01, 100
    cam = bpy.data.objects.new("cam shot", cd)
    sc.collection.objects.link(cam)
    cam.location = polar(target, az, el, dist)
    cam.rotation_euler = (Vector(target) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dist
        cd.dof.aperture_fstop = fstop
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    d = max(1.6, span * 3.0)
    k = 0.13 * (d / 1.95) ** 2 * (0.55 if span > 1.0 else 1.0)
    area("rig key", polar(target, az + 48, 42, d), target, (span * 2.2, span * 3.0), 900 * k)
    area("rig fill", polar(target, az - 62, 12, d * 1.2), target, (span * 2.5, span * 3.5), 260 * k, (0.9, 0.95, 1.0))
    area("rig rim", polar(target, az + 155, 35, d * 1.1), target, (span * 1.2, span * 3.0), 1100 * k)
    area("rig top", (target[0], target[1], target[2] + d), target, (span * 2.5, span * 2.5), 300 * k)
    backdrop(target, az, floor_z)
    bpy.context.view_layer.update()
    return cam


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    sc.cycles.device = "CPU"
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            break
    sc.cycles.samples = 40 if PREVIEW else 300
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 10
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_percentage = 35 if PREVIEW else 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.03, 0.032, 0.036, 1)
    bg.inputs["Strength"].default_value = 1.0


def only_render(*colls):
    for c in bpy.data.collections:
        c.hide_render = c not in colls
        c.hide_viewport = c not in colls


def render(name, labels=None, cam=None):
    sc = bpy.context.scene
    OUT.mkdir(exist_ok=True)
    path = OUT / (name + (" preview" if PREVIEW else "") + ".png")
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if labels:
        pts = {}
        for key, ob in labels.items():
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            centre = sum(bb, Vector()) / 8
            u = world_to_camera_view(sc, cam, centre)
            pts[key] = [round(u.x, 4), round(1 - u.y, 4)]
        (OUT / (name + " labels.json")).write_text(json.dumps(pts, indent=1))
    print("RENDERED", path)


# ------------------------------------------------------------------ scenes
CAR = ("front turret", "turret securing ring", "turret nut", "chassis spring seat", "coil spring", "axle")
GAS = ("hose", "accumulator", "gas valve cap", "banjo")
EXPLODE_ORDER = [
    "lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
    "end cap", "end cap o-ring", "body tube", "piston nut", "shim stack rebound", "piston wear band", "piston",
    "shim stack compression", "piston stem", "rod", "top-out spacer", "rod bushing", "seal head o-ring", "seal head",
    "rod seal", "rod wiper", "bottom-out cushion", "rod top adapter", "upper cup washer 1", "upper bush 1",
    "upper isolation washer", "upper bush 2", "upper cup washer 2", "upper nut", "banjo washer 1", "banjo eye",
    "banjo washer 2", "banjo cap nut",
]
RIDES_WITH = {"hose": "banjo eye", "hose collar": "banjo eye"}
ACC_DROP = {"hose end": -45.0, "accumulator adapter": -95.0, "accumulator": -150.0, "accumulator clamp": -150.0,
            "gas valve cap": -215.0}
CUT = ("body tube", "end cap", "seal head", "rod", "top-out spacer", "bottom-out cushion", "lower", "upper",
       "banjo", "hose collar")
WHOLE = ("rod seal", "rod wiper", "rod bushing", "lower nut", "upper nut")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_render()
    want = lambda n: ONLY is None or n in ONLY

    front, fp = load_folder("remote reservoir", "Front corner")
    strut_names = [n for n in fp if not n.startswith(CAR) and not n.startswith(("accumulator bracket",))]

    # --- strut alone (with its gas side), a second collection sharing the meshes
    alone = bpy.data.collections.new("Strut alone")
    bpy.context.scene.collection.children.link(alone)
    for n in strut_names:
        alone.objects.link(fp[n])

    if want("hero front"):
        only_render(front)
        studio((0.05, 0, 0.305), -62, 14, 1.72, 85, (2400, 3000), floor_z=-0.001, span=0.65)
        render("hero front")
    if want("strut front"):
        only_render(alone)
        studio((0.07, 0, 0.305), -70, 10, 1.72, 85, (2400, 3000), floor_z=-0.001, span=0.65)
        render("strut front")
    if want("top mount"):
        only_render(front)
        studio((0.04, 0, 0.50), -58, 20, 1.05, 85, (2400, 2000), floor_z=-0.001, span=0.25, fstop=11)
        render("top mount")
    if want("accumulator"):
        only_render(front)
        studio((0.15, 0, 0.34), -75, 8, 1.0, 85, (2000, 2400), floor_z=-0.001, span=0.25, fstop=11)
        render("accumulator")

    # --- cutaway: its own copies, a quarter removed, oil shown
    if want("cutaway") or want("cutaway piston") or want("cutaway top") or SAVE:
        cut = bpy.data.collections.new("Cutaway")
        bpy.context.scene.collection.children.link(cut)
        cp = {}
        for n in strut_names:
            if n.startswith(("hose", "accumulator", "gas valve cap")) and n != "hose collar":
                continue
            ob = fp[n].copy()
            ob.data = fp[n].data.copy()
            ob.name = "cut " + n
            cut.objects.link(ob)
            cp[n] = ob
        to_cut = [cp[n] for n in cp if n.startswith(CUT) and not n.startswith(WHOLE)]
        oil = [cylinder("cut oil", FR["BORE"] / 2 - 0.15, FR["Z_FLOOR"] + 0.2, FR["Z_SEAL_HEAD"] - 0.2, "oil", cut),
               cylinder("cut oil in rod", FR["ROD_ID"] / 2 - 0.15, FR["Z_ROD"] + 6.5, FR["Z_FLANGE"] - 12.5, "oil", cut),
               cylinder("cut oil in stem", 3.9, FR["Z_FLANGE"] - 12.5, FR["Z_EYE"] + 4, "oil", cut)]
        quarter_cut(to_cut + oil, cut, angle_deg=-45)
        if want("cutaway"):
            only_render(cut)
            studio((0.0, 0, 0.305), -45, 8, 1.62, 85, (1800, 3200), floor_z=-0.001, span=0.65)
            render("cutaway")
        if want("cutaway piston"):
            only_render(cut)
            studio((0.0, 0, (FR["Z_ROD"] - 8) * S), -45, 14, 0.78, 85, (2400, 2000), floor_z=-0.001, span=0.2, fstop=16)
            render("cutaway piston")
        if want("cutaway top"):
            only_render(cut)
            studio((0.0, 0, 0.48), -45, 10, 0.9, 85, (2000, 2800), floor_z=-0.001, span=0.3, fstop=16)
            render("cutaway top")

    # --- exploded: copies laid end to end along the axis, then the row laid on its side
    if want("exploded") or SAVE:
        ex = bpy.data.collections.new("Exploded")
        bpy.context.scene.collection.children.link(ex)
        root = bpy.data.objects.new("exploded root", None)
        ex.objects.link(root)
        ep, shift = {}, {}
        cursor, gap = None, 16.0
        for n in EXPLODE_ORDER:
            z0, z1 = (v / S for v in zrange(fp[n]))
            cursor = z0 if cursor is None else cursor
            shift[n] = cursor - z0
            cursor = z1 + shift[n] + gap
        for n, host in RIDES_WITH.items():
            shift[n] = shift[host]
        for n, drop in ACC_DROP.items():
            shift[n] = shift["banjo eye"] + drop
        total = cursor
        for n, dz in shift.items():
            ob = fp[n].copy()
            ob.name = "ex " + n
            ex.objects.link(ob)
            ob.parent = root
            ob.location = (0, 0, dz * S)
            ep[n] = ob
        root.rotation_euler = (0, math.radians(-90), 0)         # the axis now runs along -X, the accumulator above it
        root.location = (total / 2 * S, 0, 0.14)
        bpy.context.view_layer.update()
        if want("exploded"):
            only_render(ex)
            cam = studio((0.0, 0, 0.17), -76, 22, 6.9, 135, (4200, 1500), floor_z=0.0, span=1.3)
            render("exploded", labels=ep, cam=cam)

    # --- gas in the rod: the valve-topped version
    if want("gas in rod top"):
        g, gp = load_folder("gas in rod", "Front gas in rod")
        only_render(g)
        studio((0.0, 0, 0.51), -58, 18, 0.95, 85, (2000, 2400), floor_z=-0.001, span=0.25, fstop=11)
        render("gas in rod top")

    # --- rear corner
    if want("hero rear") or SAVE:
        rear, rp = load_folder("rear remote reservoir", "Rear corner")
        if want("hero rear"):
            only_render(rear)
            studio((0.0, -0.03, 0.29), -118, 12, 2.0, 85, (2600, 3000), floor_z=-0.001, span=0.7)
            render("hero rear")

    if SAVE:
        clear_rig()
        for c in bpy.data.collections:
            c.hide_render = False
            c.hide_viewport = c.name not in ("Front corner",)
        studio((0.045, 0, 0.30), -62, 14, 2.55, 85, (2400, 3000), floor_z=-0.001, span=0.65)
        # spread the views out so they can all be shown at once in the viewport
        offsets = {"Cutaway": (-0.7, 0, 0), "Rear corner": (0.8, 0, 0), "Front gas in rod": (0, 1.0, 0)}
        for cname, off in offsets.items():
            c = bpy.data.collections.get(cname)
            if c:
                for ob in c.objects:
                    if ob.parent is None:
                        ob.location = Vector(ob.location) + Vector(off)
        ex = bpy.data.collections.get("Exploded")
        if ex:
            ex.objects["exploded root"].location.y = -1.2
        for c in bpy.data.collections:
            c.hide_viewport = False
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "oleo strut.blend"))
        print("SAVED", HERE / "oleo strut.blend")


main()
