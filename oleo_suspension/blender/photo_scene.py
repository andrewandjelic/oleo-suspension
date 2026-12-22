"""Photoreal renders of the oleo strut (oleo_suspension/v4) in Blender Cycles.

    "F:/Programs/Blender/blender.exe" -b -P oleo_suspension/blender/photo_scene.py -- [--preview] [--shots a,b] [--save]

What makes it look like hardware rather than CAD:
  - every finish is a procedural material with its own grain: lathe marks and anisotropic sheen on
    turned parts, mottled zinc and yellow passivate, orange peel in paint and powder coat, moulded
    rubber and urethane, smudges and fine scratches in the roughness, a small bevel on every edge
  - threads are cut into the meshes here (the CAD draws them plain), from the zones in layout.json
  - the hose is rebuilt as a smooth tube in wrapped black rubber (a two-wire hydraulic hose)
  - labels and marks from textures/ (make_textures.py) are wrapped onto the parts
  - weld beads on the turret, a studio HDRI plus softboxes, depth of field on the close-ups
"""
import json
import math
import pathlib
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

HERE = pathlib.Path(__file__).resolve().parent
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VERSION = ARGS[ARGS.index("--version") + 1] if "--version" in ARGS else "v4"     # v4 = the Basic strut, v5 = the Pro
PRO = VERSION != "v4"
V8 = VERSION == "v8"                              # v8: v7 with a floating piston and a Fox base valve in the bottle
V7 = VERSION == "v7" or V8                              # v7: v6's struts with the gas in a bottle (front on the top stud, rear on a hose)
V6 = VERSION in ("v6", "v7", "v8")                      # v6: one made block with three Sun cartridges, steel fittings, 0.5 l accumulator
FOLDER = "front strut" if V6 else "remote reservoir"
BLOCK = "valve block" if V6 else "damping block"
HOST = "stem hose end" if V6 else "banjo eye"     # the hose's end on the strut: the gas side hangs from it in the exploded view
SFX = " v6" if V6 else ""
LSFX = f" {VERSION}" if V7 else SFX                       # labels and etchings that name the version
# v6's accumulator is the buyer's choice: "--accumulator piston" loads the assembly with our own piston accumulator
PISTON_ACC = V6 and "--accumulator" in ARGS and ARGS[ARGS.index("--accumulator") + 1] == "piston"
if PISTON_ACC:
    FOLDER = "front strut piston accumulator"
# v6's rear strut (v6/oleo_rear_v6.py): "--rear" loads it, with its own layout file, shots and output folder
REAR = V6 and "--rear" in ARGS
if REAR:
    FOLDER = "rear strut piston accumulator" if PISTON_ACC else "rear strut"
    HOST = "eye cap"
if V7 and not REAR:
    HOST = "top stem"
V2 = HERE.parent / VERSION
TEX = HERE / "textures"
OUT = HERE.parent / ("renders" if not PRO else f"renders {VERSION}" + (" rear" if REAR else "") + (" piston accumulator" if PISTON_ACC else ""))
PREVIEW = "--preview" in ARGS
SAVE = "--save" in ARGS
ONLY = [s.strip() for s in ARGS[ARGS.index("--shots") + 1].split(",")] if "--shots" in ARGS else None
S = 0.001
LAY = json.loads((V2 / ("layout_rear.json" if REAR and not V7 else "layout.json")).read_text())
FR = LAY["rear" if REAR else "front"]
if V7 and REAR:                                    # v7's rear strut is v6's, where v6 draws it: v6's figures, v7's hose and bottle
    FR = dict(json.loads((HERE.parent / "v6" / "layout_rear.json").read_text())["rear"], **FR)
    FR.update({k: FR["front_frame_" + k] for k in ("BODY_OD", "ROD_OD", "ROD_ID", "BORE")})
    FR.update(hose_points=LAY[FOLDER]["hose_points"], HOSE_OD=FR["HOSE8_OD"], ACC_X=FR["BOTTLE_X"])
BOTTLE_XY = (FR.get("BOTTLE_X", 0.0), FR.get("BOTTLE_Y", 0.0))      # v7: the bottle's axis (the front's is the strut's)
ACC_AXIS = FR.get("ACC_X", 0.0)                    # the accumulator's own axis, mm out from the strut's
if REAR and not V7:
    FR["hose_points"], FR["hose2_points"], FR["HOSE_OD"] = LAY[FOLDER]["hose_points"], LAY[FOLDER]["hose2_points"], FR["HOSE8_OD"]
    FR.update({k: FR["front_frame_" + k] for k in ("BODY_OD", "ROD_OD", "ROD_ID", "BORE")})      # sizes that turning over does not change
if PISTON_ACC:
    FR["hose2_points"] = LAY[FOLDER]["hose2_points"]
    ACC_AXIS = LAY[FOLDER]["ACC_X"]
HDRI = pathlib.Path(bpy.utils.resource_path("LOCAL")) / "datafiles" / "studiolights" / "world" / "studio.exr"


# ------------------------------------------------------------------ node helpers
class G:
    """A few shortcuts for building a node tree."""

    def __init__(self, nt):
        self.nt = nt
        self._p = None

    def n(self, kind, **kw):
        node = self.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(node, k, v)
        return node

    def put(self, sock, value):
        if hasattr(value, "is_output") or isinstance(value, bpy.types.NodeSocket):
            self.nt.links.new(value, sock)
        else:
            sock.default_value = value

    def math(self, op, a, b=None, clamp=False):
        node = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(node.inputs[0], a)
        if b is not None:
            self.put(node.inputs[1], b)
        return node.outputs[0]

    def P(self):
        """Object coordinates in millimetres."""
        if self._p is None:
            tc = self.n("ShaderNodeTexCoord")
            sc = self.n("ShaderNodeVectorMath", operation="SCALE")
            self.nt.links.new(tc.outputs["Object"], sc.inputs[0])
            sc.inputs["Scale"].default_value = 1000.0
            self._p = sc.outputs[0]
        return self._p

    def stretch(self, vec, xyz):
        node = self.n("ShaderNodeVectorMath", operation="MULTIPLY")
        self.nt.links.new(vec, node.inputs[0])
        node.inputs[1].default_value = xyz
        return node.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.5):
        node = self.n("ShaderNodeTexNoise")
        self.nt.links.new(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        return node.outputs[0]

    def remap(self, v, a, b, c=0.0, d=1.0):
        node = self.n("ShaderNodeMapRange")
        self.put(node.inputs["Value"], v)
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = a, b
        node.inputs["To Min"].default_value, node.inputs["To Max"].default_value = c, d
        return node.outputs[0]

    def mix(self, fac, c1, c2):
        node = self.n("ShaderNodeMix", data_type="RGBA")
        self.put(node.inputs[0], fac)
        self.put(node.inputs[6], c1 if not isinstance(c1, tuple) else (*c1, 1.0)[:4])
        self.put(node.inputs[7], c2 if not isinstance(c2, tuple) else (*c2, 1.0)[:4])
        return node.outputs[2]

    def bump(self, height, strength, distance, normal=None):
        node = self.n("ShaderNodeBump")
        node.inputs["Strength"].default_value = strength
        node.inputs["Distance"].default_value = distance
        self.put(node.inputs["Height"], height)
        if normal is not None:
            self.nt.links.new(normal, node.inputs["Normal"])
        return node.outputs[0]

    def bevel(self, radius_mm):
        node = self.n("ShaderNodeBevel", samples=6)
        node.inputs["Radius"].default_value = radius_mm * S
        return node.outputs[0]

    def radius_plus_z(self):
        """r + z in mm: rings on a turned part's faces and lines round its diameters."""
        sep = self.n("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.P(), sep.inputs[0])
        r2 = self.math("ADD", self.math("POWER", sep.outputs[0], 2.0), self.math("POWER", sep.outputs[1], 2.0))
        return self.math("ADD", self.math("SQRT", r2), sep.outputs[2])


MATS = {}


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    MATS[name] = m
    return m, G(nt), b


def metal(name, color, rough, aniso=0.0, lathe=0.0, pitch=0.3, mottle=None, smudge=0.06, hairline=0.0, film=None,
          bevel=0.25, ripple=None):
    """A metal. lathe = strength of turning marks at `pitch` mm; mottle = (colour b, colour c, blotch size mm);
    hairline = fine scratches running round the part; film = (nm, nm) thin-film range for a passivate's bloom."""
    m, g, b = new_mat(name)
    P = g.P()
    big = g.noise(P, 1 / 28.0, 3.0, 0.6)
    fine = g.noise(P, 5.0, 2.0)
    b.inputs["Metallic"].default_value = 1.0
    if mottle:
        cb, cc, size = mottle
        f1 = g.remap(g.noise(P, 1 / size, 4.0, 0.62), 0.32, 0.68)
        f2 = g.remap(g.noise(g.stretch(P, (1.0, 1.0, 1.0)), 1 / (size * 0.7), 2.0, 0.45), 0.5, 0.85, 0.0, 0.7)
        g.put(b.inputs["Base Color"], g.mix(f2, g.mix(f1, color, cb), cc))
    else:
        b.inputs["Base Color"].default_value = (*color, 1.0)
    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", big, 0.5), smudge * 2))
    r = g.math("ADD", r, g.math("MULTIPLY", g.math("SUBTRACT", fine, 0.5), 0.05))
    normal = g.bevel(bevel) if bevel else None
    if hairline:
        lines = g.remap(g.noise(g.stretch(P, (0.25, 0.25, 30.0)), 1.0, 2.0, 0.7), 0.55, 0.8)
        r = g.math("ADD", r, g.math("MULTIPLY", lines, hairline))
        normal = g.bump(lines, 0.05, 2e-6, normal)
    if lathe:
        t = g.math("ADD", g.math("MULTIPLY", g.radius_plus_z(), 2 * math.pi / pitch), g.math("MULTIPLY", fine, 2.5))
        wave = g.math("MULTIPLY", g.math("SINE", t), g.remap(big, 0.3, 0.7, 0.5, 1.0))
        normal = g.bump(wave, lathe, 6e-6, normal)
        r = g.math("ADD", r, g.math("MULTIPLY", wave, 0.03))
    if ripple:                                             # weld bead ripples along the UV's u
        tc = g.n("ShaderNodeTexCoord")
        sep = g.n("ShaderNodeSeparateXYZ")
        g.nt.links.new(tc.outputs["UV"], sep.inputs[0])
        w = g.math("SINE", g.math("ADD", g.math("MULTIPLY", sep.outputs[0], ripple * 2 * math.pi), g.math("MULTIPLY", fine, 3.0)))
        lump = g.noise(P, 0.6, 3.0)
        normal = g.bump(g.math("ADD", w, g.math("MULTIPLY", lump, 2.0)), 0.9, 4e-4, normal)
        r = g.math("ADD", r, 0.1)
    g.put(b.inputs["Roughness"], g.math("MAXIMUM", g.math("MINIMUM", r, 1.0), 0.015))
    if normal is not None:
        g.put(b.inputs["Normal"], normal)
    if aniso:
        b.inputs["Anisotropic"].default_value = aniso
        tan = g.n("ShaderNodeTangent", direction_type="RADIAL", axis="Z")
        g.put(b.inputs["Tangent"], tan.outputs[0])
    if film and "Thin Film Thickness" in b.inputs:
        g.put(b.inputs["Thin Film Thickness"], g.remap(g.noise(P, 1 / 9.0, 3.0, 0.6), 0.25, 0.75, film[0], film[1]))
        b.inputs["Thin Film IOR"].default_value = 1.45
    return m


def plastic(name, color, rough, peel=0.0, peel_mm=1.6, grain=0.0, grain_mm=0.12, sss=0.0, sss_mm=3.0, coat=0.0,
            speck=0.0, bevel=0.3, spec=0.5, colvar=0.0, sheen=0.0, transmission=0.0, weave=0.0, weave_mm=1.6):
    """Paint, powder coat, rubber, urethane, plastic. peel = orange-peel strength, grain = fine moulded texture,
    speck = dust, colvar = patchy colour."""
    m, g, b = new_mat(name)
    P = g.P()
    big = g.noise(P, 1 / 30.0, 3.0, 0.6)
    col = (*color, 1.0)
    if colvar:
        col = g.mix(g.remap(big, 0.3, 0.7), color, tuple(min(1.0, c * (1 + colvar)) for c in color))
    if speck:
        dust = g.remap(g.noise(P, 2.2, 5.0, 0.7), 0.62, 0.8)
        col = g.mix(g.math("MULTIPLY", dust, speck), col if not isinstance(col, tuple) else color, (0.55, 0.52, 0.47))
    g.put(b.inputs["Base Color"], col)
    r = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", big, 0.5), 0.12))
    g.put(b.inputs["Roughness"], g.math("MAXIMUM", g.math("MINIMUM", r, 1.0), 0.03))
    b.inputs["Specular IOR Level"].default_value = spec
    normal = g.bevel(bevel) if bevel else None
    if peel:
        normal = g.bump(g.noise(P, 1 / peel_mm, 2.0, 0.45), peel, 2.5e-5, normal)
    if grain:
        normal = g.bump(g.noise(P, 1 / grain_mm, 2.0, 0.6), grain, 6e-6, normal)
    if weave:                                             # woven webbing: a fine grid of raised threads
        ck = g.n("ShaderNodeTexChecker")
        g.put(ck.inputs["Vector"], P)
        ck.inputs["Scale"].default_value = 1 / weave_mm
        normal = g.bump(ck.outputs["Fac"], weave, 1.6e-4, normal)
    if normal is not None:
        g.put(b.inputs["Normal"], normal)
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
        g.put(b.inputs["Coat Normal"], g.bump(g.noise(P, 1 / (peel_mm * 1.5), 2.0), 0.25 if peel else 0.0, 2e-5))
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.3)
        b.inputs["Subsurface Scale"].default_value = sss_mm * S
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.4
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    return m


def image(path, clip=True, colorspace="sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def decal_mat(name, file, kind):
    """sticker = printed vinyl; etch = laser mark on bare metal (the image's alpha is the mark)."""
    m, g, b = new_mat(name)
    tex = g.n("ShaderNodeTexImage", image=image(TEX / file), extension="CLIP")
    if kind == "sticker":
        g.put(b.inputs["Base Color"], tex.outputs["Color"])
        g.put(b.inputs["Alpha"], tex.outputs["Alpha"])
        b.inputs["Roughness"].default_value = 0.22
        b.inputs["Coat Weight"].default_value = 0.4
        b.inputs["Coat Roughness"].default_value = 0.12
        g.put(b.inputs["Normal"], g.bump(g.noise(g.P(), 0.5, 2.0), 0.12, 1.5e-5))
    else:
        b.inputs["Base Color"].default_value = (0.05, 0.048, 0.045, 1.0)
        b.inputs["Metallic"].default_value = 0.5
        b.inputs["Roughness"].default_value = 0.75
        g.put(b.inputs["Alpha"], g.math("MULTIPLY", tex.outputs["Alpha"], 0.88))
    return m


def hose_mat(name, file, r_mm, start_mm=16.0):
    """Two-wire hydraulic hose: black rubber with the cloth-wrap impression and wrap lines of a wrapped cover,
    and its printed layline. Uses the UVs tube() makes. The texture is 40 px per mm."""
    m = plastic(name, (0.017, 0.017, 0.018), 0.55, grain=0.7, grain_mm=0.55, speck=0.3, sheen=0.25, bevel=0)
    nt = m.node_tree
    g = G(nt)
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = image(TEX / file)
    circ, period, band = 2 * math.pi * r_mm, img.size[0] / 40.0, img.size[1] / 40.0
    sep = g.n("ShaderNodeSeparateXYZ")
    nt.links.new(g.n("ShaderNodeTexCoord").outputs["UV"], sep.inputs[0])
    along = g.math("MULTIPLY", sep.outputs[0], circ)                         # mm along the hose
    round_mm = g.math("MULTIPLY", sep.outputs[1], circ)                      # mm round it
    uv = g.n("ShaderNodeCombineXYZ")
    g.put(uv.inputs[0], g.math("FRACT", g.math("DIVIDE", g.math("SUBTRACT", along, start_mm), period)))
    g.put(uv.inputs[1], g.math("ADD", g.math("DIVIDE", g.math("SUBTRACT", g.math("FRACT", sep.outputs[1]), 0.5), band / circ), 0.5))
    tex = g.n("ShaderNodeTexImage", image=img, extension="CLIP")
    nt.links.new(uv.outputs[0], tex.inputs["Vector"])
    base = b.inputs["Base Color"]
    under = base.links[0].from_socket if base.links else tuple(base.default_value)[:3]
    g.put(base, g.mix(g.math("MULTIPLY", tex.outputs["Alpha"], 0.92), under, (0.78, 0.78, 0.74)))
    cloth = g.n("ShaderNodeCombineXYZ")
    g.put(cloth.inputs[0], along)
    g.put(cloth.inputs[1], round_mm)
    ck = g.n("ShaderNodeTexChecker")
    nt.links.new(cloth.outputs[0], ck.inputs["Vector"])
    ck.inputs["Scale"].default_value = 1 / 0.55
    lap = g.math("FRACT", g.math("ADD", g.math("DIVIDE", along, 13.0), sep.outputs[1]))     # the wrap tape's overlaps
    nrm = b.inputs["Normal"]
    normal = nrm.links[0].from_socket if nrm.links else None
    normal = g.bump(ck.outputs["Fac"], 0.45, 3.5e-5, normal)
    g.put(nrm, g.bump(g.remap(lap, 0.0, 0.07, 1.0, 0.0), 0.55, 7e-5, normal))
    return m


def braid_mat():
    m, g, b = new_mat("braid")
    tc = g.n("ShaderNodeTexCoord")
    mp = g.n("ShaderNodeMapping")
    g.nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    col = g.n("ShaderNodeTexImage", image=image(TEX / "braid colour.png"))
    hgt = g.n("ShaderNodeTexImage", image=image(TEX / "braid height.png", colorspace="Non-Color"))
    for t in (col, hgt):
        g.nt.links.new(mp.outputs[0], t.inputs["Vector"])
    b.inputs["Metallic"].default_value = 1.0
    g.put(b.inputs["Base Color"], col.outputs["Color"])
    g.put(b.inputs["Roughness"], g.remap(hgt.outputs["Color"], 0.2, 1.0, 0.55, 0.26))
    g.put(b.inputs["Normal"], g.bump(hgt.outputs["Color"], 1.0, 2.2e-4))
    return m


def build_materials():
    metal("chrome", (0.93, 0.93, 0.95), 0.03, smudge=0.02, hairline=0.035, bevel=0.3)
    metal("machined alu", (0.87, 0.88, 0.89), 0.2, aniso=0.75, lathe=0.55, pitch=0.28)
    metal("machined steel", (0.60, 0.61, 0.62), 0.24, aniso=0.6, lathe=0.5, pitch=0.25)
    metal("milled alu", (0.86, 0.87, 0.88), 0.27, aniso=0.25, hairline=0.09, smudge=0.07, bevel=0.5)
    metal("ground steel", (0.66, 0.67, 0.69), 0.16, aniso=0.5, lathe=0.2, pitch=0.12, hairline=0.06)
    metal("anodised black", (0.022, 0.023, 0.026), 0.36, aniso=0.45, lathe=0.3, pitch=0.3, smudge=0.09)
    metal("anodised gold", (0.86, 0.58, 0.16), 0.27, aniso=0.6, lathe=0.45, pitch=0.25)
    metal("zinc", (0.74, 0.77, 0.81), 0.3, mottle=((0.80, 0.81, 0.82), (0.60, 0.67, 0.80), 7.0), smudge=0.1, film=(180, 320))
    metal("zinc plate", (0.76, 0.78, 0.80), 0.27, aniso=0.3, mottle=((0.79, 0.80, 0.81), (0.71, 0.74, 0.79), 26.0), smudge=0.08, hairline=0.05)
    metal("zinc yellow", (0.80, 0.62, 0.22), 0.3, mottle=((0.70, 0.68, 0.27), (0.80, 0.54, 0.34), 22.0), smudge=0.1, film=(300, 380))
    metal("zinc yellow weld", (0.74, 0.58, 0.24), 0.42, mottle=((0.60, 0.62, 0.30), (0.70, 0.46, 0.38), 5.0), ripple=22.0, bevel=0)
    metal("black oxide", (0.02, 0.02, 0.022), 0.42, smudge=0.1)
    metal("copper", (0.93, 0.50, 0.33), 0.27, mottle=((0.80, 0.42, 0.30), (0.95, 0.60, 0.42), 5.0), aniso=0.4, lathe=0.15)
    metal("shim", (0.78, 0.79, 0.81), 0.1, aniso=0.55, hairline=0.08, smudge=0.05, bevel=0.03)
    metal("bronze", (0.62, 0.43, 0.17), 0.38, mottle=((0.50, 0.38, 0.18), (0.66, 0.50, 0.24), 3.0))
    metal("stainless", (0.80, 0.80, 0.80), 0.22, aniso=0.5, lathe=0.3, pitch=0.3)
    metal("cut alu", (0.74, 0.745, 0.75), 0.4, smudge=0.04, hairline=0.05, bevel=0)
    metal("cut steel", (0.58, 0.585, 0.59), 0.36, smudge=0.05, hairline=0.06, bevel=0)
    metal("raw steel", (0.33, 0.33, 0.335), 0.46, aniso=0.4, lathe=0.4, pitch=0.5, smudge=0.12)
    braid_mat()
    hose_mat("hose layline 6", "hose layline 6.png", 17.4 / 2)
    hose_mat("hose layline 8", "hose layline 8.png", 20.6 / 2, start_mm=16.0 if V6 else 35.0)   # v4, v5: the hose runs 25 mm into its shell
    plastic("rubber", (0.014, 0.014, 0.015), 0.5, grain=0.5, grain_mm=0.15, speck=0.25, sheen=0.15, bevel=0.2)
    plastic("rubber hose", (0.017, 0.017, 0.018), 0.58, grain=0.9, grain_mm=0.55, speck=0.3, sheen=0.25, bevel=0)
    plastic("urethane amber", (0.78, 0.42, 0.04), 0.24, sss=0.7, sss_mm=6.0, grain=0.15, grain_mm=0.4, colvar=0.15, bevel=0.5)
    plastic("urethane blue", (0.03, 0.16, 0.55), 0.3, sss=0.4, sss_mm=2.0, grain=0.2, bevel=0.2)
    plastic("urethane red", (0.55, 0.03, 0.02), 0.3, sss=0.5, sss_mm=3.0, grain=0.2, grain_mm=0.3, colvar=0.15, bevel=0.5)
    metal("gold foil", (0.98, 0.72, 0.26), 0.16, mottle=((0.92, 0.62, 0.18), (1.0, 0.80, 0.40), 9.0), smudge=0.12, hairline=0.05, bevel=0)
    plastic("cushion orange", (0.72, 0.16, 0.02), 0.8, grain=1.0, grain_mm=0.35, sss=0.12, sss_mm=1.0, colvar=0.2, sheen=0.2)
    plastic("ptfe bronze", (0.27, 0.16, 0.07), 0.42, grain=0.3, grain_mm=0.2, colvar=0.3, bevel=0.15)
    plastic("acetal", (0.86, 0.85, 0.80), 0.36, sss=0.5, sss_mm=2.5, grain=0.15, bevel=0.3)
    plastic("nylon black", (0.02, 0.02, 0.021), 0.48, grain=0.6, grain_mm=0.1, speck=0.2)
    plastic("webbing black", (0.03, 0.03, 0.033), 0.66, grain=1.0, grain_mm=0.5, speck=0.25, sheen=0.6, bevel=0, weave=0.9)
    plastic("plastic black", (0.018, 0.018, 0.019), 0.42, grain=0.8, grain_mm=0.08, speck=0.25, bevel=0.4)
    plastic("paint black", (0.012, 0.012, 0.013), 0.2, peel=0.5, peel_mm=1.3, coat=0.5, speck=0.18, bevel=0.5)
    plastic("powder black", (0.013, 0.013, 0.014), 0.34, peel=0.75, peel_mm=0.9, coat=0.15, speck=0.3, bevel=0.6)
    plastic("chassis black", (0.02, 0.02, 0.021), 0.5, peel=0.5, peel_mm=2.0, speck=0.5, bevel=0.5)
    plastic("sweep", (0.27, 0.272, 0.28), 0.66, grain=0.3, grain_mm=0.5, bevel=0)
    plastic("flag", (0.004, 0.004, 0.004), 0.9, bevel=0)
    plastic("paper", (0.62, 0.615, 0.60), 0.7, grain=0.6, grain_mm=0.25, bevel=0)
    decal_mat("hydac label", f"hydac label{SFX}.png", "sticker")
    decal_mat("strut label", f"strut label{LSFX}{' rear' if REAR else ''}.png", "sticker")
    if V7:
        decal_mat("bottle label", f"bottle label {VERSION}{' rear' if REAR else ''}.png", "sticker")
    if (TEX / "accumulator tube label v6.png").exists():
        decal_mat("acc tube label", f"accumulator tube label v6{' rear' if REAR else ''}.png", "sticker")
    decal_mat("seal head etch", f"seal head etch{LSFX}.png", "etch")
    decal_mat("bolt mark", "bolt 8.8.png", "etch")
    decal_mat("valve mark", "valve mark.png", "etch")
    for f in ("sun needle mark", "sun relief mark", "sun orifice mark", "block mark"):
        if (TEX / f"{f}{SFX}.png").exists():
            decal_mat(f, f"{f}{SFX}.png", "etch")


# which finish each part gets: first match on the start of the part name wins (shared with tools/web_export.py)
FINISH = [tuple(row) for row in json.loads((V2 / "finishes.json").read_text())]
if REAR:                                           # the rear's own parts, ahead of the front's rows (first match wins)
    FINISH = [("eye cap o-ring", "rubber"), ("eye cap", "black oxide"), ("eye bush", "rubber"), ("lower stem", "machined steel"),
              ("cap port adapter", "zinc"), ("cap hose end", "zinc"), ("top mount washer", "zinc yellow"), ("top mount nut", "zinc"),
              ("top mount", "powder black"), ("axle shock bracket", "chassis black"), ("axle spring seat", "chassis black"),
              ("spring isolator", "rubber"), ("chassis spring seat", "chassis black"), ("dislocation cone", "zinc plate")] + FINISH
    if V7:                                         # his Terrafirma TF512: yellow passivated plate and pin, plain zinc washer and nut
        FINISH = [("top mount washer", "zinc"), ("top mount nut", "zinc"), ("top mount", "zinc yellow")] + FINISH

CUT_FACE = {"anodised black": "cut alu", "machined alu": "cut alu", "milled alu": "cut alu", "paint black": "cut steel",
            "zinc": "cut steel", "zinc plate": "cut steel", "zinc yellow": "cut steel", "black oxide": "cut steel", "chrome": "cut steel",
            "stainless": "cut steel", "machined steel": "cut steel", "ground steel": "cut steel"}
BORE = {"rod": "raw steel", "accumulator": "raw steel", "accumulator tube": "raw steel"}        # parts whose inside is a different finish


def finish_for(name):
    return next((m for prefix, m in FINISH if name.startswith(prefix)), "machined steel")


# ------------------------------------------------------------------ meshes
def link_only(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)


def smooth(me, angle=22):
    """Smooth shading with every edge sharper than `angle` kept crisp. The angle has to stay under 30 degrees:
    partlib's hexagons carry a hair-thin turned land on each corner whose normal is 30 degrees from both flats,
    and at 32 the flats were blended across it, which put wedge-shaped reflections on every hexagon. STL facets on
    round faces are at most 0.1 rad (5.7 degrees) apart, so they still blend."""
    me.shade_smooth()
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass


def mesh_object(name, verts, faces, coll, material=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if uvs:
        layer = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                layer.data[li].uv = uvs[vi]
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if material:
        me.materials.append(MATS[material])
    return ob


def thread_cutter(zone, coll, steps=40):
    """A helical V groove as a closed mesh, to subtract from a part drawn plain."""
    d, p = zone["d"], zone["pitch"]
    z0, z1, x, y = zone["z0"], zone["z1"], zone["x"], zone["y"]
    h = 0.6134 * p
    r_root, r_out = d / 2 - h, d / 2 + 0.3
    hw = (r_out - r_root) * math.tan(math.radians(30))
    n = max(2, int((z1 - z0) / p * steps))
    verts, faces = [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / steps
        z = z0 + p * i / steps
        c, s = math.cos(a), math.sin(a)
        verts += [((x + r_root * c) * S, (y + r_root * s) * S, z * S), ((x + r_out * c) * S, (y + r_out * s) * S, (z - hw) * S),
                  ((x + r_out * c) * S, (y + r_out * s) * S, (z + hw) * S)]
    for i in range(n):
        for k in range(3):
            k2 = (k + 1) % 3
            faces.append((3 * i + k, 3 * i + k2, 3 * i + 3 + k2, 3 * i + 3 + k))
    faces += [(0, 2, 1), (3 * n, 3 * n + 1, 3 * n + 2)]
    ob = mesh_object("thread cutter", verts, faces, coll)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def boolean_apply(ob, cutter, operation="DIFFERENCE"):
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(mod)
    old = ob.data
    ob.data = new
    new.name = old.name
    bpy.data.meshes.remove(old)


def recentre(ob):
    """Move the object's origin to the middle of its bounding box (procedural textures then sit on the part's axis)."""
    co = [v.co for v in ob.data.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    mid = (lo + hi) / 2
    ob.data.transform(Matrix.Translation(-mid))
    ob.location = Vector(ob.location) + mid


def load_part(path, coll, threads):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(path), global_scale=S, forward_axis="Y", up_axis="Z")
    ob = next(o for o in bpy.data.objects if o not in before)
    ob.name = path.stem
    link_only(ob, coll)
    ob.data.transform(ob.matrix_basis)                      # bake the importer's scale into the mesh
    ob.matrix_basis = Matrix.Identity(4)
    ob.data.materials.append(MATS[finish_for(path.stem)])
    for zone in threads:
        if zone["part"] == path.stem and not zone["internal"]:
            cutter = thread_cutter(zone, coll)
            bpy.context.view_layer.update()
            boolean_apply(ob, cutter)
            bpy.data.objects.remove(cutter)
    smooth(ob.data)
    recentre(ob)
    if path.stem in BORE:                                   # faces that look in at the part's middle
        ob.data.materials.append(MATS[BORE[path.stem]])
        for poly in ob.data.polygons:
            if poly.normal.dot(poly.center) < -1e-9:
                poly.material_index = 1
    return ob


def load_folder(folder, coll_name, skip=()):
    coll = bpy.data.collections.new(coll_name)
    bpy.context.scene.collection.children.link(coll)
    threads = LAY[folder]["threads"]
    parts = {}
    for f in sorted((V2 / folder).glob("*.stl")):
        if f.stem.startswith(skip) if skip else False:
            continue
        parts[f.stem] = load_part(f, coll, threads)
    bpy.context.view_layer.update()
    return coll, parts


def child_of(ob, parent):
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()


def clone(ob, coll, prefix):
    """Copy an object (sharing its mesh) with the decals and beads parented to it."""
    new = ob.copy()
    new.name = prefix + ob.name
    coll.objects.link(new)
    for ch in ob.children:
        c2 = ch.copy()
        c2.name = prefix + ch.name
        coll.objects.link(c2)
        c2.parent = new
        c2.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
    return new


def spline(points, per=28):
    """Centripetal-free Catmull-Rom through the points, the ends running on straight."""
    p = [Vector(q) for q in points]
    p = [p[0] - (p[1] - p[0])] + p + [p[-1] + (p[-1] - p[-2])]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t
                              + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out.append(p[-2])
    return out


LAYLINE_FACE = Vector((0.45, -0.85, 0.30))          # roughly towards the cameras


def tube(name, points_mm, r_mm, coll, material, seg=40, face=LAYLINE_FACE):
    """A hose along a smooth path, with UVs: u along it in circumferences; v round it, 0.5 on the side that
    faces `face` half way along (where the printed layline goes) and falling as the angle rises, so print
    reads the right way up from outside."""
    path = spline(points_mm)
    frames, verts, uvs, faces = [], [], [], []
    normal = None
    length = 0.0
    circ = 2 * math.pi * r_mm
    for i, c in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if normal is None:
            normal = t.cross(Vector((0, 1, 0)))
            if normal.length < 1e-6:
                normal = t.cross(Vector((1, 0, 0)))
        normal = (normal - t * normal.dot(t)).normalized()
        if i:
            length += (c - path[i - 1]).length
        frames.append((c, normal, t.cross(normal), length))
    _, n0, b0, _ = frames[len(frames) // 2]
    turn = math.atan2(face.dot(b0), face.dot(n0)) / (2 * math.pi)
    for c, n, b, along in frames:
        for k in range(seg + 1):
            a = 2 * math.pi * k / seg
            v = c + (n * math.cos(a) + b * math.sin(a)) * r_mm
            verts.append(tuple(v * S))
            uvs.append((along / circ, 0.5 - (k / seg - turn)))
    for i in range(len(path) - 1):
        for k in range(seg):
            a = i * (seg + 1) + k
            faces.append((a, a + 1, a + seg + 2, a + seg + 1))
    ob = mesh_object(name, verts, faces, coll, material, uvs)
    ob.data.shade_smooth()
    recentre(ob)
    return ob


def wrap_decal(name, target, material, cx, cy, z0, z1, a_mid_deg, width_mm, r_guess, coll, nu=72, nv=14, off=0.05):
    """A label wrapped round a part: rays are cast in at the part from outside, between heights z0 and z1
    (mm), over the angle that makes it width_mm wide. The image's left edge is on the viewer's left."""
    inv = target.matrix_world.inverted()
    span = width_mm / r_guess
    a_mid = math.radians(a_mid_deg)
    verts, uvs, faces, ok = [], [], [], True
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv
        for i in range(nu + 1):
            a = a_mid + (i / nu - 0.5) * span
            d = Vector((-math.cos(a), -math.sin(a), 0.0))
            o = Vector(((cx - d.x * (r_guess + 40)) * S, (cy - d.y * (r_guess + 40)) * S, z * S))
            hit, loc, nor, _ = target.ray_cast(inv @ o, inv.to_3x3() @ d)
            if not hit:
                ok = False
                loc, nor = inv @ (o + d * 40 * S), -d
            w = target.matrix_world @ loc + (target.matrix_world.to_3x3() @ nor).normalized() * off * S
            verts.append(tuple(w))
            uvs.append((i / nu, j / nv))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    if not ok:
        print("WARNING decal", name, "missed the part in places")
    ob = mesh_object(name, verts, faces, coll, material, uvs)
    ob.data.shade_smooth()
    ob.visible_shadow = False
    child_of(ob, target)
    return ob


def ring_decal(name, target, material, cx, cy, z, r_in, r_out, coll, n=180, off=0.03):
    """Etched text round a flat ring face, the letters' feet outwards so the near side reads upright."""
    verts, uvs, faces = [], [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        for r, v in ((r_in, 1.0), (r_out, 0.0)):
            verts.append(((cx + r * math.cos(a)) * S, (cy + r * math.sin(a)) * S, (z + off) * S))
            uvs.append((i / n, v))
    for i in range(n):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    ob = mesh_object(name, verts, faces, coll, material, uvs)
    ob.visible_shadow = False
    child_of(ob, target)
    return ob


def face_decal(name, target, material, centre_mm, normal, size_mm, coll, off=0.03, height_mm=None):
    """A flat decal size_mm wide (and height_mm tall, square if not given) on a face with this normal, its top up."""
    n = Vector(normal).normalized()
    u = Vector((0, 0, 1)).cross(n).normalized()      # to the right, seen from outside
    v = n.cross(u)
    c = Vector(centre_mm) + n * off
    h, k = size_mm / 2, (height_mm or size_mm) / 2
    verts = [tuple((c + u * a + v * b) * S) for a, b in ((-h, -k), (h, -k), (h, k), (-h, k))]
    ob = mesh_object(name, verts, [(0, 1, 2, 3)], coll, material, [(0, 0), (1, 0), (1, 1), (0, 1)])
    ob.visible_shadow = False
    child_of(ob, target)
    return ob


def hex_flat_decal(name, target, material, coll, towards=(1.0, 0.0, 0.25), fill=0.86, axis=1):
    """Put a decal on the flat of a cartridge's hexagon that looks most nearly along `towards`. The cartridge's axis
    is along Y; its hexagon is the widest thing on it with flat sides."""
    mw, me = target.matrix_world, target.data
    want = Vector(towards).normalized()
    groups = {}
    bb = [mw @ Vector(c) for c in target.bound_box]
    h = 0 if axis == 1 else 1                                                  # the level direction across the cartridge's axis
    ax, az = sum(q[h] for q in bb) / 8, sum(q.z for q in bb) / 8               # the cartridge's axis (the hexagon is its widest part)
    reach = max(q[h] for q in bb) - ax                                         # half the hexagon across its corners
    for poly in me.polygons:
        n = (mw.to_3x3() @ poly.normal).normalized()
        c = mw @ poly.center
        if abs(n[axis]) > 0.05 or math.hypot(c[h] - ax, c.z - az) < reach * 0.5:
            continue
        # One group per plane, not per direction: a hexagon's flat is many triangles in ONE plane, while the facets of a
        # round part that happens to face the same way each lie in their own. Grouping by direction alone pulled those
        # facets in, and the mark slid off the flat onto the round body beside it.
        d_mm = ((c[h] - ax) * n[h] + (c.z - az) * n.z) / S
        key = (round(n[h], 2), round(n.z, 2), round(d_mm * 5))
        g = groups.setdefault(key, {"n": Vector(), "c": Vector(), "a": 0.0, "pts": []})
        g["n"] += n * poly.area
        g["c"] += (mw @ poly.center) * poly.area
        g["a"] += poly.area
        g["pts"] += [mw @ me.vertices[i].co for i in poly.vertices]
    if not groups:
        return None
    g = max(groups.values(), key=lambda q: q["a"] * max(0.0, (q["n"] / q["a"]).dot(want)) ** 2)
    n = (g["n"] / g["a"]).normalized()
    c = g["c"] / g["a"]
    u = Vector((0, 0, 1)).cross(n).normalized()
    v = n.cross(u)
    w = max(abs((q - c).dot(u)) for q in g["pts"]) * 2 / S
    h = max(abs((q - c).dot(v)) for q in g["pts"]) * 2 / S
    return face_decal(name, target, material, tuple(c / S), tuple(n), w * fill, coll, height_mm=h * fill)


def weld_bead(name, target, centre_mm, major_mm, minor_mm, coll):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_mm * S, minor_radius=minor_mm * S, major_segments=72, minor_segments=14,
                                     location=tuple(Vector(centre_mm) * S))
    ob = bpy.context.active_object
    ob.name = name
    link_only(ob, coll)
    ob.data.materials.append(MATS["zinc yellow weld"])
    ob.data.shade_smooth()
    child_of(ob, target)
    return ob


def dress(parts, coll, folder):
    """Hose, labels, marks and weld beads for a loaded front-corner folder."""
    marks = LAY[folder]["marks"]
    bpy.context.view_layer.update()
    if "hose" in parts:
        old = parts["hose"]
        bpy.data.objects.remove(old)
        parts["hose"] = tube("hose", FR["hose_points"], FR["HOSE_OD"] / 2, coll, "hose layline 6" if FR["HOSE_OD"] < 19 else "hose layline 8")
    if "accumulator hose" in parts and "hose2_points" in FR:
        bpy.data.objects.remove(parts["accumulator hose"])
        parts["accumulator hose"] = tube("accumulator hose", FR["hose2_points"], FR["HOSE8_OD"] / 2, coll, "hose layline 8")
    if "damping valve" in parts and "damping valve" in marks:
        m = marks["damping valve"]                 # the flat next to the knob's, turned towards the cameras
        a = math.radians(-30)
        n = (math.cos(a), math.sin(a), 0)
        c = (m["x"] + n[0] * m["af"] / 2, n[1] * m["af"] / 2, (m["z0"] + m["z1"]) / 2)
        face_decal("etch valve", parts["damping valve"], "valve mark", c, n, 16.5, coll, height_mm=58.7)
    if "damping block" in parts and "block mark" in MATS:
        m = marks["damping block"]                 # engraved on the big face that looks at the cameras
        c = (m["x"] + m["width"] / 2, (m["y0"] + m["y1"]) / 2, (m["z0"] + m["z1"]) / 2)
        face_decal("etch block", parts["damping block"], "block mark", c, (1, 0, 0), m["y1"] - m["y0"] - 8, coll, height_mm=m["z1"] - m["z0"] - 8)
    if V6 and BLOCK in parts and "block mark" in MATS:
        m = marks[BLOCK]                           # engraved on the plugged face, the one that looks away from the panel
        c = (m["x1"], (m["y0"] + m["y1"]) / 2, (m["z0"] + m["z1"]) / 2)
        face_decal("etch block", parts[BLOCK], "block mark", c, (1, 0, 0), m["y1"] - m["y0"], coll, height_mm=m["z1"] - m["z0"])
    for part, mat in (("needle cartridge", "sun needle mark"), ("relief cartridge", "sun relief mark")):
        if part in parts and mat in MATS:
            hex_flat_decal("etch " + part, parts[part], mat, coll)
    if "orifice check cartridge" in parts and "sun orifice mark" in MATS:
        hex_flat_decal("etch orifice", parts["orifice check cartridge"], "sun orifice mark", coll)
    if "accumulator" in parts and "accumulator label" in marks:
        m = marks["accumulator label"]
        z_mid = (marks["accumulator stamp"]["z0"] + marks["accumulator stamp"]["z1"]) / 2 + 4
        wrap_decal("label hydac", parts["accumulator"], "hydac label", m["x"], 0, z_mid - 6.5, z_mid + 6.5, -52, 66, m["r"] * 0.93, coll)
    if "accumulator tube" in parts and "acc tube label" in MATS:
        m = marks["accumulator tube"]              # our own label, between the two clamps, turned towards the cameras
        z = (m["z_clamps"][0] + m["z_clamps"][1]) / 2
        wrap_decal("label acctube", parts["accumulator tube"], "acc tube label", m["x"], 0, z - 14, z + 14, -55, 58, m["r"], coll)
    if "body tube" in parts:
        z = FR["Z_TUBE_END"] - 105 if REAR else (FR["Z_FLOOR"] + FR["Z_SEAL_HEAD"]) / 2 + 60
        wrap_decal("label strut", parts["body tube"], "strut label", 0, 0, z - 14, z + 14, -75, 58, FR["BODY_OD"] / 2, coll)
    if "gas bottle" in parts and "gas bottle" in marks:
        m = marks["gas bottle"]                    # our label on the bottle, turned towards the cameras
        if REAR:
            z = (m["z_foot"] + m["z_top"]) / 2 + 6
        else:
            z = (m["z_floor"] + m["z_ceiling"]) / 2 + 6
        wrap_decal("label bottle", parts["gas bottle"], "bottle label", BOTTLE_XY[0], BOTTLE_XY[1], z - 14, z + 14, -62, 58, m["r"], coll)
    if "seal head" in parts and "seal head top" in marks and not REAR:      # the rear's seal head looks down
        m = marks["seal head top"]
        r0 = max(20.9, m["r_in"] + 0.4)
        ring_decal("etch seal head", parts["seal head"], "seal head etch", 0, 0, m["z"], r0, r0 + 4.2, coll)
    for n, ob in parts.items():
        if n.startswith("bracket bolt"):
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            c = sum(bb, Vector()) / 8 / S
            out = 1 if c.x < FR["ACC_X"] else -1         # the head looks at the accumulator, whichever side the bracket is
            x = (max if out > 0 else min)(v.x for v in bb) / S
            face_decal("mark " + n, ob, "bolt mark", (x, c.y, c.z), (out, 0, 0), 9.0, coll)
    if "front turret" in parts:
        z = FR["Z_TURRET"] + FR["TURRET_RING_T"] + 0.4
        for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            weld_bead(f"weld foot {i}", parts["front turret"], (sx * (FR["HOOP_BASE_X"] - 1.0), sy * FR["HOOP_BASE_Y"], z),
                      FR["TURRET_TUBE_D"] / 2 + 1.2, FR["weld_r"], coll)
    bpy.context.view_layer.update()


def quarter_cut(objs, coll, angle_deg=-45.0, cx=0.0, cy=0.0, half=False):
    """Cut the quadrant facing angle_deg (about the vertical through cx, cy, in mm) out of the objects; with half,
    everything on the angle_deg side of the plane through cx, cy. Coated metal parts show raw metal on the cut."""
    a = math.radians(angle_deg)
    d = 0.25 if half else 0.25 * math.sqrt(2)
    tag = "half" if half else "quarter"
    cutters = {}
    for ob in objs:
        face = CUT_FACE.get(ob.data.materials[0].name)
        if face not in cutters:
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            cutter = bpy.context.active_object
            cutter.name = f"cutter {tag} {face} {cx:.0f}"
            link_only(cutter, coll)
            cutter.scale = (0.5, 2.0 if half else 0.5, 3.0)
            cutter.location = (cx * S + d * math.cos(a), cy * S + d * math.sin(a), 0.3)
            cutter.rotation_euler = (0, 0, a if half else a - math.radians(45))
            cutter.hide_render = True
            cutter.display_type = "WIRE"
            if face:
                cutter.data.materials.append(MATS[face])
            cutters[face] = cutter
        mod = ob.modifiers.new("cutaway", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cutters[face]
        if face:
            mod.material_mode = "TRANSFER"
    bpy.context.view_layer.update()


def trim_decal(ob, angle_deg=-45.0, cx=0.0, cy=0.0):
    """Remove the part of a label or mark that lies in the cut-away quadrant (its own mesh copy)."""
    ob.data = ob.data.copy()
    a = math.radians(angle_deg)
    u = Vector((math.cos(a - math.pi / 4), math.sin(a - math.pi / 4), 0))
    v = Vector((math.cos(a + math.pi / 4), math.sin(a + math.pi / 4), 0))
    o = Vector((cx * S, cy * S, 0))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    gone = [f for f in bm.faces if (ob.matrix_world @ f.calc_center_median() - o).dot(u) > 0
            and (ob.matrix_world @ f.calc_center_median() - o).dot(v) > 0]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


# ------------------------------------------------------------------ studio
def clear_rig():
    for ob in [o for o in bpy.data.objects if o.name.startswith(("rig ", "cam "))]:
        bpy.data.objects.remove(ob)


def polar(target, az_deg, el_deg, dist):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return (target[0] + dist * math.cos(e) * math.cos(a), target[1] + dist * math.cos(e) * math.sin(a),
            target[2] + dist * math.sin(e))


def area(name, loc, target, size, watts, color=(1, 1, 1), spread=180.0):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = size
    ld.energy = watts
    ld.color = color
    ld.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def backdrop(target, az_deg, floor_z, material="sweep", back=1.6):
    """A paper sweep: floor, a curved rise and a wall behind the subject, as seen from azimuth az_deg."""
    prof = [(-6.0, 0.0), (back, 0.0)]
    R = 1.2
    for i in range(1, 17):
        t = math.pi / 2 * i / 16
        prof.append((back + R * math.sin(t), R - R * math.cos(t)))
    prof.append((back + R, 6.0))
    verts, faces = [], []
    for u, h in prof:
        verts += [(u, -8.0, h), (u, 8.0, h)]
    for i in range(len(prof) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    ob = mesh_object("rig backdrop", verts, faces, bpy.context.scene.collection, material)
    ob.data.shade_smooth()
    ob.location = (target[0], target[1], floor_z)
    ob.rotation_euler = (0, 0, math.radians(az_deg + 180))
    return ob


def studio(target, az, el, dist, lens, res, floor_z=0.0, span=0.6, fstop=None, material="sweep", focus=None, power=1.0):
    """Camera looking at target from (az, el, dist), softboxes that follow it, and the paper sweep."""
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
        cd.dof.focus_distance = focus or dist
        cd.dof.aperture_fstop = fstop
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    d = max(1.5, span * 3.0)
    k = 0.075 * (d / 1.95) ** 2 * (0.55 if span > 1.0 else 1.0) * power
    area("rig key", polar(target, az + 52, 46, d), target, (span * 2.4, span * 3.2), 820 * k)
    area("rig fill", polar(target, az - 64, 14, d * 1.25), target, (span * 2.8, span * 3.6), 210 * k, (0.92, 0.96, 1.0))
    area("rig rim", polar(target, az + 150, 30, d * 1.1), target, (span * 0.7, span * 3.2), 900 * k)
    area("rig strip", polar(target, az - 20, 4, d * 0.95), target, (span * 0.35, span * 3.4), 150 * k)
    area("rig top", (target[0], target[1], target[2] + d), target, (span * 2.6, span * 2.6), 260 * k)
    backdrop(target, az, floor_z, material)
    for i, off in enumerate((-78, 100)):                   # black cards: dark edges in the chrome
        c = polar(target, az + off, 0, span * 1.9 + 0.12)
        f = mesh_object(f"rig flag {i}", [(-0.5, 0, -0.5), (0.5, 0, -0.5), (0.5, 0, 0.5), (-0.5, 0, 0.5)], [(0, 1, 2, 3)],
                        bpy.context.scene.collection, "flag")
        f.location = c
        f.scale = (span * 1.1, 1, span * 4.0)
        f.rotation_euler = (0, 0, math.radians(az + off + 90))
        f.visible_camera = False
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
    sc.cycles.samples = 48 if PREVIEW else 420
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03 if PREVIEW else 0.012
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 12
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.sample_clamp_indirect = 8.0
    sc.render.resolution_percentage = 40 if PREVIEW else 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    if HDRI.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(110))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], env.inputs["Vector"])
        nt.links.new(env.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.28
    else:
        bg.inputs["Color"].default_value = (0.05, 0.052, 0.056, 1)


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
            u = world_to_camera_view(sc, cam, sum(bb, Vector()) / 8)
            pts[key] = [round(u.x, 4), round(1 - u.y, 4)]
        (OUT / (name + " labels.json")).write_text(json.dumps(pts, indent=1))
    print("RENDERED", path)


def zrange(ob):
    zs = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
    return min(zs), max(zs)


def new_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


# ------------------------------------------------------------------ scenes
CAR = ("front turret", "turret securing ring", "turret nut", "chassis spring seat", "coil spring", "axle",
       "limit strap", "strap ", "clevis ")                 # the droop strap and its anchors belong to the car, not the strut
BRACKET = ("accumulator bracket", "bracket bolt", "bottle bracket", "bottle screw")
SHIMS_C = [f"compression shim {i}" for i in range(6, 0, -1)]
SHIMS_R = [f"rebound shim {i}" for i in range(1, 6)]
EXPLODE_ORDER = (
    ["lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
     "end cap", "end cap o-ring", "body tube", "piston nut", "rebound clamp washer"] + SHIMS_R[::-1] +
    ["piston wear band", "piston"] + SHIMS_C[::-1] + ["compression clamp washer", "piston stem", "rod", "top-out spacer",
     "rod bushing", "seal head o-ring", "seal head", "rod seal energiser", "rod seal", "rod wiper", "bottom-out cushion", "rod top adapter",
     "upper cup washer 1", "upper bush 1", "upper isolation washer", "upper bush 2", "upper cup washer 2", "upper nut",
     "banjo washer 1", "banjo eye", "banjo washer 2", "banjo cap nut"])
GAPS = {"shim": 5.0, "o-ring": 9.0, "washer": 10.0}
RIDES_WITH = {"hose": "banjo eye", "hose collar": "banjo eye", "hose end": "banjo eye"}
# the gas side hangs below the hose's far end: elbow, valve, union, accumulator, each dropped clear of the last
ACC_DROP = {"valve elbow": -30.0, "damping valve": -75.0, "damping valve spindle": -75.0, "damping valve knob": -75.0,
            "valve union": -115.0, "accumulator": -165.0, "accumulator clamp": -165.0,
            "clamp bolt": -165.0, "clamp nut": -165.0, "accumulator valve plate": -165.0, "accumulator diaphragm": -165.0,
            "accumulator clamp ring": -165.0, "gas valve": -220.0, "gas valve cap": -265.0}
# the Pro: the valve block and everything in it rides as one piece in the long exploded view (its own view takes it apart)
BLOCK_SET = ("damping block", "relief cartridge", "relief adjuster", "needle cartridge", "needle knob", "float ball",
             "float retaining ring", "float spring lower", "float spring upper", "block plug 1", "block plug 2", "block plug 3")
if PRO:
    ACC_DROP = {k: v for k, v in ACC_DROP.items() if not k.startswith("damping valve")}
    ACC_DROP.update({n: -75.0 for n in BLOCK_SET})
# how the block comes apart, mm (x, y, z): cartridges out of the sides, the float and its springs out of the bottom
BLOCK_APART = {"valve elbow": (0, 0, 38), "needle cartridge": (0, -72, 0), "needle knob": (0, -72, 0),
               "relief cartridge": (0, 76, 0), "relief adjuster": (0, 76, 0), "float spring upper": (0, 0, -82),
               "float ball": (0, 0, -92), "float retaining ring": (0, 0, -89), "float spring lower": (0, 0, -110),
               "valve union": (0, 0, -121), "block plug 1": (0, 0, -24), "block plug 2": (0, 0, -24), "block plug 3": (0, -26, 0),
               "damping block": (0, 0, 0)}
if V6:
    EXPLODE_ORDER = (
        ["lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
         "end cap", "end cap o-ring", "body tube", "piston nut", "rebound clamp washer"] + SHIMS_R[::-1] +
        ["piston wear band", "piston"] + SHIMS_C[::-1] + ["compression clamp washer", "piston stem", "rod", "top-out washer",
         "top-out bumper", "rod wear ring", "seal head o-ring", "seal head", "buffer seal energiser", "buffer seal",
         "rod seal energiser", "rod seal", "rod wiper", "bottom-out cushion", "top stem",
         "upper cup washer 1", "upper bush 1", "upper isolation washer", "upper bush 2", "upper cup washer 2", "upper nut",
         "stem hose end"])
    RIDES_WITH = {"hose": HOST, "block hose end": HOST}
    BLOCK_SET = ("valve block", "relief cartridge", "relief adjuster", "needle cartridge", "needle knob", "orifice check cartridge",
                 "block plug 1", "block plug 2", "block plug 3", "block plug 4", "block screw 1", "block screw 2")
    # the flat block, then the accumulator's own hose, then the accumulator: each a step further down
    ACC_DROP = {"block elbow": -30.0, "accumulator port adapter": -112.0, "accumulator hose end 1": -140.0, "accumulator hose": -160.0,
                "accumulator hose end 2": -180.0, "valve union": -215.0, "accumulator": -265.0, "accumulator clamp": -265.0,
                "accumulator heat shield": -265.0, "clamp bolt": -265.0, "clamp nut": -265.0, "accumulator valve plate": -265.0,
                "accumulator diaphragm": -265.0, "accumulator clamp ring": -265.0, "gas valve": -320.0, "gas valve cap": -365.0}
    ACC_DROP.update({n: -75.0 for n in BLOCK_SET})
    # the three cartridges out of their one face, the plugs and the two screws out of the opposite of the panel
    BLOCK_APART = {"block elbow": (0, 0, 42), "needle cartridge": (0, -78, 0), "needle knob": (0, -78, 0),
                   "relief cartridge": (0, -78, 0), "relief adjuster": (0, -78, 0), "orifice check cartridge": (0, -62, 0),
                   "block plug 1": (26, 0, 0), "block plug 2": (26, 0, 0), "block plug 3": (26, 0, 0), "block plug 4": (0, 0, 24),
                   "block screw 1": (62, 0, 0), "block screw 2": (62, 0, 0), "accumulator port adapter": (0, 0, -36),
                   "valve block": (0, 0, 0)}
if REAR:
    CAR = ("top mount", "axle shock bracket", "axle spring seat", "coil spring", "spring isolator", "chassis spring seat", "dislocation cone")
    # bottom to top: the axle's bushes, the lower stem, the seal head's stack, the rod, the piston's stack, the tube, the eye cap
    EXPLODE_ORDER = (
        ["lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
         "lower stem", "bottom-out cushion", "rod wiper", "rod seal", "rod seal energiser", "buffer seal", "buffer seal energiser",
         "seal head", "seal head o-ring", "rod wear ring", "top-out bumper", "top-out washer", "rod", "piston stem",
         "compression clamp washer"] + SHIMS_C + ["piston", "piston wear band"] + SHIMS_R +
        ["rebound clamp washer", "piston nut", "body tube", "eye cap o-ring", "eye cap"])
    RIDES_WITH = {n: HOST for n in ("eye bush", "cap port adapter", "cap hose end", "hose", "block hose end")}
BOTTLE_SET = ("gas bottle", "spigot o-ring", "return check spring", "return check ring", "valve plate", "bleed shim", "blow-off disc",
              "disc spring 1", "disc spring 2", "disc spring 3", "valve bolt", "valve plate retaining ring", "bottle cap o-ring", "bottle cap",
              "charging valve", "bottle port adapter", "bottle hose end", "bottle bracket", "bottle screw 1", "bottle screw 2", "bottle screw 3")
if V7 and not REAR:
    # no hose: above the top mount's nut, the bottle, then what goes into it from the top, then its cap
    EXPLODE_ORDER = [n for n in EXPLODE_ORDER if n != "stem hose end"] + [
        "spigot o-ring", "gas bottle", "return check spring", "return check ring", "valve plate", "bleed shim", "blow-off disc",
        "disc spring 1", "disc spring 2", "disc spring 3", "valve bolt", "valve plate retaining ring", "bottle cap o-ring", "bottle cap",
        "charging valve"]
    RIDES_WITH, ACC_DROP, BLOCK_SET = {}, {}, ()
if V7 and REAR:
    # the hose rides with the eye cap; the bottle on its bracket, whole, a step away (its insides are in the front's view)
    RIDES_WITH = {n: HOST for n in ("eye bush", "cap port adapter", "cap hose end", "hose")}
    ACC_DROP = {n: -75.0 for n in BOTTLE_SET}
    BLOCK_SET = ()
if PISTON_ACC:
    # the piston accumulator comes apart along its own length: what goes in at the oil end above the tube, the gas end below
    for n in [k for k in ACC_DROP if k not in BLOCK_SET and not k.startswith(("block elbow", "accumulator port adapter", "accumulator hose"))]:
        del ACC_DROP[n]
    ACC_DROP.update({"accumulator oil port adapter": -210.0, "accumulator retaining ring 2": -240.0, "accumulator oil plug": -260.0,
                     "accumulator oil plug o-ring": -285.0, "accumulator piston": -235.0, "accumulator piston o-ring": -235.0,
                     "accumulator piston band": -235.0, "accumulator tube": -375.0, "accumulator gas plug o-ring": -415.0,
                     "accumulator gas plug": -440.0, "accumulator retaining ring 1": -455.0, "accumulator gas valve": -485.0,
                     "accumulator gas valve cap": -510.0})
    ACC_DROP.update({f"accumulator clamp {k} {i}": -375.0 for k in ("base", "cap") for i in (1, 2)})
    ACC_DROP.update({f"accumulator clamp screw {i}.{j}": -375.0 for i in (1, 2) for j in (1, 2)})
NO_CUT = ("accumulator gas valve", "accumulator clamp screw", "accumulator oil port adapter", "accumulator retaining ring", "orifice", "rod wear ring", "rod wiper", "rod bushing", "lower nut", "upper nut", "piston nut", "compression shim", "rebound shim",
          "clamp bolt", "clamp nut", "gas valve", "accumulator valve plate", "hose", "banjo cap nut",
          "relief", "needle", "float", "block plug", "block screw", "accumulator hose", "accumulator port adapter")


if V8:
    # what is in v8's bottle, in the order it goes in from the top
    BASE_V8 = (["base valve bolt", "base return clamp washer", "base return shim 1", "base valve piston", "base valve band"] +
               [f"base compression shim {i}" for i in range(1, 6)] + ["base compression clamp washer", "base valve nut", "base valve spacer",
                "base valve retaining ring", "floating piston band", "floating piston", "floating piston o-ring",
                "floating piston bleed washer", "floating piston bleed screw"])
    BOTTLE_SET = ("gas bottle", "spigot o-ring", "bottle cap o-ring", "bottle cap", "charging valve", "bottle port adapter", "bottle hose end",
                  "bottle bracket", "bottle screw 1", "bottle screw 2", "bottle screw 3") + tuple(BASE_V8)
    if REAR:
        ACC_DROP = {n: -75.0 for n in BOTTLE_SET}
    else:
        i, j = EXPLODE_ORDER.index("return check spring"), EXPLODE_ORDER.index("bottle cap o-ring")
        EXPLODE_ORDER[i:j] = BASE_V8
    NO_CUT = tuple(n for n in NO_CUT if n != "float") + ("floating piston bleed screw", "base compression shim", "base return shim")


def gap_after(name):
    return next((g for key, g in GAPS.items() if key in name), 16.0)


def exploded_shots(fp, want):
    # --- exploded: copies drawn apart along the strut's axis, the gas side dropped below it, laid over on its side
    if want("exploded") or want("exploded piston") or SAVE:
        ex = new_collection("Exploded")
        root = bpy.data.objects.new("exploded root", None)
        ex.objects.link(root)
        ep, shift = {}, {}
        cursor = None
        for n in EXPLODE_ORDER:
            z0, z1 = (v / S for v in zrange(fp[n]))
            cursor = z0 if cursor is None else cursor
            shift[n] = cursor - z0
            cursor = z1 + shift[n] + gap_after(n)
        for n, host in RIDES_WITH.items():
            shift[n] = shift[host]
        for n, drop in ACC_DROP.items():
            if n in fp:
                shift[n] = shift[HOST] + drop
        total = cursor
        for n, dz in shift.items():
            ob = clone(fp[n], ex, "ex ")
            ob.parent = root
            ob.location = Vector(fp[n].location) + Vector((0, 0, dz * S))
            ep[n] = ob
        root.rotation_euler = (0, math.radians(-90), 0)
        root.location = (total / 2 * S, 0, 0.05)
        bpy.context.view_layer.update()
        if want("exploded"):
            only_render(ex)
            # the rear's line of parts is shorter and starts above the floor: closer, and re-centred
            cam = studio((-0.03, 0, 0.155) if REAR else (0.0, 0, 0.15), -90, 14, 6.8 if REAR else 8.9 if V8 else 7.5, 135, (4600, 1300), floor_z=0.0, span=1.2)
            render("exploded", labels=ep, cam=cam)
        if want("exploded piston"):
            only_render(ex)
            c = ep["piston"].matrix_world.translation
            studio((c.x, c.y, c.z), -70, 18, 0.62, 100, (2800, 1500), floor_z=0.0, span=0.2, fstop=11)
            render("exploded piston")


def rear_shots(front, fp, alone, strut_names, want):
    """The rear strut's own pictures. The valve block and the accumulators are the front's: their close-ups are in the
    front's folders."""
    ze, zt, zp, aim = FR["Z_EYE"] * S, FR["Z_TUBE_END"] * S, FR["Z_PORT"] * S, FR["AIM"]
    z_piston = (FR["C_ROD"] - FR["front_frame_Z_ROD"] + 10) * S
    z_seal = (FR["C_BODY"] - FR["front_frame_Z_SEAL_HEAD"] - 12) * S
    bx, by = BOTTLE_XY[0] * S, BOTTLE_XY[1] * S
    if want("hero rear"):
        only_render(front)
        if V7:      # wider: the bottle stands out beside the strut
            studio((0.06, 0, 0.42 if V8 else 0.40), -62, 14, 2.9 if V8 else 2.75, 85, (2800, 3000), floor_z=-0.001, span=1.0, fstop=16)
        else:
            studio((0.045, 0, ze / 2 + 0.03), -62, 14, 2.42, 85, (2400, 3000), floor_z=-0.001, span=0.95, fstop=16)
        render("hero rear")
    if want("strut rear"):
        only_render(alone)
        if V7:
            studio((0.14, 0, 0.44 if V8 else 0.42), -68, 10, 2.65 if V8 else 2.5, 85, (2600, 3000), floor_z=-0.001, span=0.9, fstop=16)
        else:
            studio((0.135, 0, ze / 2 + 0.03), -68, 10, 2.25, 85, (2400, 3000), floor_z=-0.001, span=0.85, fstop=16)
        render("strut rear")
    if V7 and want("bottle"):
        m = LAY[FOLDER]["marks"]["gas bottle"]
        only_render(front)
        studio((bx - 0.03, by, (m["z_foot"] + m["z_cap_top"]) / 2 * S + 0.005), -56, 16, 1.65 if V8 else 1.45, 100, (2400, 2400), floor_z=-0.001, span=0.34, fstop=11)
        render("bottle")
    if want("top mount"):
        only_render(front)
        studio((0.045, 0, ze - 0.022), -60, 18, 1.0, 100, (2400, 2000), floor_z=-0.001, span=0.25, fstop=11)
        render("top mount")
    if want("eye cap"):
        only_render(alone)
        studio((0.04, 0, ze - 0.022), -64, 16, 0.86, 100, (2400, 2000), floor_z=-0.001, span=0.22, fstop=11)
        render("eye cap")

    # --- cutaway: the quadrant between the camera and the hose port's own line is taken out, so one cut face runs
    #     along the port, its drillings and the adapter
    if any(want(s) for s in ("cutaway", "cutaway eye cap", "cutaway piston", "cutaway seal head", "cutaway bottle")) or SAVE:
        ang = aim - 45.0
        cut = new_collection("Cutaway")
        cp = {n: clone(fp[n], cut, "cut ") for n in strut_names}
        for ob in cp.values():
            ob.data = ob.data.copy()
        bpy.context.view_layer.update()
        on_axis = [ob for n, ob in cp.items() if not n.startswith(NO_CUT) and abs(ob.location.x) < 0.075
                   and not n.startswith(("accumulator", "gas valve", "clamp", "block"))]
        on_acc = [ob for n, ob in cp.items() if n.startswith(("accumulator", "gas valve", BLOCK)) and not n.startswith(NO_CUT)]
        decals = [ch for n, ob in cp.items() if not n.startswith(NO_CUT) for ch in ob.children if ch.name.startswith(("cut label", "cut etch"))]
        quarter_cut(on_axis, cut, angle_deg=ang)
        quarter_cut([ob for ob in on_acc if ob.name.endswith(BLOCK)], cut, angle_deg=-45, cx=FR["ACC_X"])
        quarter_cut([ob for ob in on_acc if not ob.name.endswith(BLOCK)], cut, angle_deg=-45, cx=ACC_AXIS)
        if V7:      # the bottle, cut on the same line as the strut
            quarter_cut([ob for n, ob in cp.items() if n.startswith(BOTTLE_SET) and not n.startswith(NO_CUT)], cut, angle_deg=ang,
                        cx=BOTTLE_XY[0], cy=BOTTLE_XY[1])
        for d in decals:
            if "bottle" in d.name:
                trim_decal(d, ang, BOTTLE_XY[0], BOTTLE_XY[1])
            elif "hydac" in d.name or "acctube" in d.name:
                trim_decal(d, -45, ACC_AXIS)
            elif "block" in d.name:
                trim_decal(d, -45, FR["ACC_X"])
            else:
                trim_decal(d, ang, 0.0)
        if want("cutaway"):
            only_render(cut)
            if V7:
                studio((0.14, 0, 0.44 if V8 else 0.42), ang, 8, 2.65 if V8 else 2.5, 85, (2600, 3000), floor_z=-0.001, span=0.9, fstop=16)
            else:
                studio((0.135, 0, ze / 2 + 0.03), ang, 8, 2.35, 85, (2400, 3200), floor_z=-0.001, span=0.85, fstop=16)
            render("cutaway")
        if V7 and want("cutaway bottle"):
            m = LAY[FOLDER]["marks"]["gas bottle"]
            only_render(cut)
            studio((bx - 0.04, by, (m["z_foot"] + m["z_cap_top"]) / 2 * S), ang, 12, 1.65 if V8 else 1.5, 100, (2600, 2400), floor_z=-0.001, span=0.36, fstop=11)
            render("cutaway bottle")
        if want("cutaway eye cap"):
            only_render(cut)
            studio((0.03, 0, zp - 0.012), ang, 14, 0.72, 100, (2400, 2000), floor_z=-0.001, span=0.18, fstop=11)
            render("cutaway eye cap")
        if want("cutaway piston"):
            only_render(cut)
            studio((0.0, 0, z_piston), ang, 16, 0.46, 100, (2400, 2000), floor_z=-0.001, span=0.14, fstop=11)
            render("cutaway piston")
        if want("cutaway seal head"):
            only_render(cut)
            studio((0.0, 0, z_seal), ang, 14, 0.5, 100, (2400, 2000), floor_z=-0.001, span=0.14, fstop=11)
            render("cutaway seal head")
    exploded_shots(fp, want)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_render()
    build_materials()
    want = lambda n: ONLY is None or n in ONLY

    front, fp = load_folder(FOLDER, "Front corner")
    dress(fp, front, FOLDER)
    strut_names = [n for n in fp if not n.startswith(CAR) and not n.startswith(BRACKET)]
    alone = new_collection("Strut alone")
    for n in strut_names:
        alone.objects.link(fp[n])
        for ch in fp[n].children:
            alone.objects.link(ch)

    if REAR:
        rear_shots(front, fp, alone, strut_names, want)
        return
    gb = LAY[FOLDER]["marks"].get("gas bottle", {}) if V7 else {}
    if want("hero front"):
        only_render(front)
        if V7:      # tall and narrow: the bottle stands on the top stud
            studio((0.0, 0, 0.415 if V8 else 0.395), -62, 14, 2.3 if V8 else 2.15, 85, (2200, 3200), floor_z=-0.001, span=0.86, fstop=16)
        else:
            studio((0.125, 0, 0.305) if V6 else (0.10, 0, 0.305), -62, 14, 1.88 if V6 else 1.86, 85, (2400, 3000), floor_z=-0.001, span=0.75, fstop=16)
        render("hero front")
    if want("strut front"):
        only_render(alone)
        if V7:
            studio((0.0, 0, 0.415 if V8 else 0.395), -70, 10, 2.3 if V8 else 2.15, 85, (2000, 3200), floor_z=-0.001, span=0.86, fstop=16)
        else:
            studio((0.135, 0, 0.305) if V6 else (0.12, 0, 0.305), -70, 10, 1.88 if V6 else 1.86, 85, (2400, 3000), floor_z=-0.001, span=0.75, fstop=16)
        render("strut front")
    if want("top mount"):
        only_render(front)
        if V7:      # the turret's top, the mount and the bottle's foot on the nut
            studio((0.0, 0, 0.60 if V8 else 0.56), -58, 20, 1.45 if V8 else 1.1, 100, (2400, 2200), floor_z=-0.001, span=0.28, fstop=11)
        else:
            studio((0.04, 0, 0.535 if V6 else 0.50), -58, 20, 1.0, 100, (2400, 2000), floor_z=-0.001, span=0.25, fstop=11)
        render("top mount")
    if V7 and want("bottle"):
        only_render(alone)
        studio((0.0, 0, (gb["z0"] + gb["z1"]) / 2 * S + 0.015), -56, 16, 1.5 if V8 else 1.35, 100, (2000, 2400), floor_z=-0.001, span=0.3, fstop=11)
        render("bottle")
    if V6 and "limit strap" in fp:
        # the droop strap, from its own side: the whole corner, then each anchor
        a = math.radians(-90.0 + FR.get("STRAP_TURN", 0.0))
        sx, sy = FR["STRAP_R"] * S * math.cos(a), FR["STRAP_R"] * S * math.sin(a)
        az = math.degrees(a) - 38.0
        if want("limit strap"):
            only_render(front)
            studio((sx * 0.45, sy * 0.45, 0.30), az, 12, 1.75, 85, (2400, 3000), floor_z=-0.001, span=0.7, fstop=16)
            render("limit strap")
        if want("strap top anchor"):
            only_render(front)
            studio((sx * 0.9, sy * 0.9, FR["Z_PLATE"] * S - 0.02), az, 16, 0.62, 100, (2400, 2000), floor_z=-0.001, span=0.18, fstop=11)
            render("strap top anchor")
        if want("strap axle anchor"):
            only_render(front)
            studio((sx * 0.9, sy * 0.9, FR["Z_STRAP_LOW"] * S + 0.01), az, 18, 0.7, 100, (2400, 2000), floor_z=-0.001, span=0.18, fstop=11, power=1.3)
            render("strap axle anchor")
    if want("seal head"):
        only_render(alone)
        z = (FR["Z_SEAL_HEAD"] + FR["SEAL_HEAD_T"] + 6) * S
        studio((0.0, 0, z), -72, 32, 0.5, 100, (2400, 2000), floor_z=-0.001, span=0.14, fstop=11, focus=0.478)
        render("seal head")
    if V7:
        acc_z = 0.0                                                                                  # no accumulator
    elif PISTON_ACC:
        tm = LAY[FOLDER]["marks"]["accumulator tube"]
        acc_z = (tm["z_bottom"] + tm["z_port"] + 60.0) / 2 * S                                    # tube, valve and the hose's end
    else:
        acc_z = (LAY[FOLDER]["marks"]["accumulator label"]["z0"] + 51.0) * S if V6 else 0.375      # the middle of what its views show
    if want("accumulator") and not V7:
        only_render(alone)
        studio((ACC_AXIS * S + (0.012 if PISTON_ACC else -0.005), 0, acc_z) if V6 else (FR["ACC_X"] * S - 0.02, 0, 0.385), -58, 16, 1.62 if PISTON_ACC else 1.3 if V6 else 1.12, 100, (2000, 2400),
               floor_z=-0.001, span=0.3, fstop=11)
        render("accumulator")

    # --- cutaway: copies with the quadrant facing the camera removed
    if any(want(s) for s in ("cutaway", "cutaway piston", "cutaway seal head", "cutaway accumulator", "cutaway bottle", "cutaway valve")) or SAVE:
        cut = new_collection("Cutaway")
        cp = {n: clone(fp[n], cut, "cut ") for n in strut_names}
        for n, ob in cp.items():
            ob.data = ob.data.copy()
        bpy.context.view_layer.update()
        on_axis = [ob for n, ob in cp.items() if not n.startswith(NO_CUT) and abs(ob.location.x) < 0.06
                   and not n.startswith(("accumulator", "gas valve", "clamp"))]
        on_acc = [ob for n, ob in cp.items() if n.startswith(("accumulator", "gas valve", BLOCK)) and not n.startswith(NO_CUT)]
        decals = [ch for n, ob in cp.items() if not n.startswith(NO_CUT) for ch in ob.children if ch.name.startswith(("cut label", "cut etch"))]
        quarter_cut(on_axis, cut, angle_deg=-45)
        quarter_cut([ob for ob in on_acc if ob.name.endswith(BLOCK)], cut, angle_deg=-45, cx=FR["ACC_X"])
        quarter_cut([ob for ob in on_acc if not ob.name.endswith(BLOCK)], cut, angle_deg=-45, cx=ACC_AXIS)
        for d in decals:
            trim_decal(d, -45, ACC_AXIS if "hydac" in d.name or "acctube" in d.name else FR["ACC_X"] if "block" in d.name else 0.0)
        if want("cutaway"):
            only_render(cut)
            if V7:
                studio((0.0, 0, 0.415 if V8 else 0.395), -45, 8, 2.3 if V8 else 2.15, 85, (2000, 3200), floor_z=-0.001, span=0.86, fstop=16)
            else:
                studio((0.125, 0, 0.31) if V6 else (0.11, 0, 0.305), -45, 8, 1.98 if V6 else 1.8, 85, (2400, 3200), floor_z=-0.001, span=0.75, fstop=16)
            render("cutaway")
        if V7 and want("cutaway bottle"):
            only_render(cut)
            studio((0.0, 0, (gb["z0"] + gb["z1"]) / 2 * S + 0.01), -45, 12, 1.35 if V8 else 1.4, 100, (2200, 2400), floor_z=-0.001, span=0.32, fstop=11)
            render("cutaway bottle")
        if V7 and want("cutaway valve"):
            only_render(cut)
            studio((0.0, 0, (gb["z_plate"] + (10 if V8 else 2)) * S), -45, 16, 0.5, 100, (2400, 2000), floor_z=-0.001, span=0.12, fstop=11)
            render("cutaway valve")
        if want("cutaway piston"):
            only_render(cut)
            studio((0.0, 0, (FR["Z_ROD"] - 10) * S), -45, 16, 0.46, 100, (2400, 2000), floor_z=-0.001, span=0.14, fstop=11)
            render("cutaway piston")
        if want("cutaway seal head"):
            only_render(cut)
            studio((0.0, 0, (FR["Z_SEAL_HEAD"] + 12) * S), -45, 14, 0.5, 100, (2400, 2000), floor_z=-0.001, span=0.14, fstop=11)
            render("cutaway seal head")
        if want("cutaway accumulator") and not V7:
            only_render(cut)
            studio((ACC_AXIS * S, 0, acc_z), -45, 12, 1.6 if PISTON_ACC else 1.28 if V6 else 1.02, 100, (2000, 2400), floor_z=-0.001, span=0.28, fstop=11)
            render("cutaway accumulator")

    # --- v6's flat valve block: close up, cut through the valves, cut through the return drilling, and taken apart
    if V6 and BLOCK in fp:
        mk = LAY[FOLDER]["marks"][BLOCK]
        bx, bz = (mk["x0"] + mk["x1"]) / 2 * S, (mk["z0"] + mk["z1"]) / 2 * S
        by = ((mk["y0"] + mk["y1"]) / 2 - 26.0) * S                       # the middle of the block with its valves
        if want("valve block"):
            only_render(alone)
            studio((bx, by, bz + 0.004), -56, 15, 0.98, 100, (2400, 2400), floor_z=-0.001, span=0.24, fstop=29, focus=0.93)
            render("valve block")
        near = [n for n in strut_names if n in BLOCK_APART or n in BLOCK_SET or n.startswith(("accumulator", "gas valve", "clamp", "hose", "block hose end"))]
        loose = ("block plug 1", "block plug 2", "block plug 3", "block screw")      # in the metal that the cuts take away

        def block_cut(tag, x_mm, also=()):
            """Copies of the block's neighbourhood with everything beyond x_mm (the side away from the panel) cut off the block."""
            coll = new_collection("Block cut " + tag)
            cp = {n: clone(fp[n], coll, tag + " ") for n in near if not n.startswith(loose) and n not in also}
            for ob in cp.values():
                ob.data = ob.data.copy()
            bpy.context.view_layer.update()
            quarter_cut([cp[n] for n in (BLOCK, "block elbow") if n in cp], coll, angle_deg=0, cx=x_mm, half=True)
            for ob in cp.values():
                for ch in list(ob.children):
                    if ch.name.startswith((tag + " etch block", tag + " label")):
                        bpy.data.objects.remove(ch)
            return coll

        if want("cutaway block") or SAVE:
            hb = block_cut("half", mk["x_valves"], also=("block plug 4",))     # through the three valves and the strut's drilling
            if want("cutaway block"):
                only_render(hb)
                studio((bx, by, bz + 0.002), -14, 7, 0.98, 100, (2400, 2400), floor_z=-0.001, span=0.24, fstop=13)
                render("cutaway block")
        if want("cutaway block top") or SAVE:
            tb = block_cut("top", mk["x_side"])                                # through the drilling that joins the three side ports
            if want("cutaway block top"):
                only_render(tb)
                studio((bx, by, bz + 0.002), -14, 7, 0.98, 100, (2400, 2400), floor_z=-0.001, span=0.24, fstop=13)
                render("cutaway block top")
        if want("exploded block") or SAVE:
            xb = new_collection("Block apart")
            xp = {}
            for n, (dx, dy, dz) in BLOCK_APART.items():
                if n in fp:
                    xp[n] = clone(fp[n], xb, "apart ")
                    xp[n].location = Vector(fp[n].location) + Vector((dx, dy, dz)) * S
            bpy.context.view_layer.update()
            if want("exploded block"):
                only_render(xb)
                lowest = min(zrange(ob)[0] for ob in xp.values())
                cam = studio((bx + 0.012, by - 0.03, bz), -38, 16, 1.2, 100, (2400, 3000), floor_z=lowest - 0.004, span=0.42, fstop=16)
                render("exploded block", labels=xp, cam=cam)

    # --- the Pro's valve block: close up, cut in half, and taken apart
    if PRO and not V6 and BLOCK in fp:
        mk = LAY[FOLDER]["marks"][BLOCK]
        bx, bz = mk["x"] * S, (mk["z0"] + mk["z1"]) / 2 * S
        bmid = bx + ((mk["x1"] - mk["width"] / 2) / 2 * S if V6 else -0.012)      # the middle of what the close-up shows
        if want("valve block"):
            only_render(alone)
            studio((bmid, 0, bz + 0.004), -56, 15, 0.8 if V6 else 0.74, 100, (2400, 2400), floor_z=-0.001, span=0.2, fstop=29, focus=0.76 if V6 else 0.70)
            render("valve block")
        near = [n for n in strut_names if n in BLOCK_APART or n in BLOCK_SET or n.startswith(("accumulator", "gas valve", "clamp", "hose", "block hose end"))]
        if want("cutaway block") or SAVE:
            hb = new_collection("Block cut")
            hp = {n: clone(fp[n], hb, "half ") for n in near if n not in ("orifice check cartridge", "block plug 4", "block plug 5")}
            for ob in hp.values():
                ob.data = ob.data.copy()
            bpy.context.view_layer.update()
            quarter_cut([hp[n] for n in (BLOCK, "valve elbow", "block elbow", "valve union", "accumulator", "accumulator heat shield") if n in hp], hb,
                        angle_deg=0, cx=mk["x"], half=True)
            for ob in hp.values():
                for ch in list(ob.children):
                    if ch.name.startswith(("half etch block", "half label")):
                        bpy.data.objects.remove(ch)
            if want("cutaway block"):
                only_render(hb)
                studio((bx, 0.002, bz + 0.002), -14, 7, 0.8, 100, (2400, 2400), floor_z=-0.001, span=0.2, fstop=13)
                render("cutaway block")
        if V6 and (want("cutaway block top") or SAVE):
            # the top of the block taken off at the cartridges' centre line: all three valves lie in their bores
            tb = new_collection("Block top cut")
            tp = {n: clone(fp[n], tb, "top ") for n in near if n not in ("block elbow", "block hose end", "hose")}
            blk = tp[BLOCK]
            blk.data = blk.data.copy()
            bpy.ops.mesh.primitive_cube_add(size=1.0)
            lid = bpy.context.active_object
            lid.name = "cutter block top"
            link_only(lid, tb)
            lid.scale = (0.4, 0.4, 0.2)
            lid.location = (bx, 0, mk["z_cartridges"] * S + 0.1)
            lid.hide_render = True
            lid.display_type = "WIRE"
            lid.data.materials.append(MATS["cut alu"])
            mod = blk.modifiers.new("cutaway", "BOOLEAN")
            mod.operation, mod.solver, mod.object, mod.material_mode = "DIFFERENCE", "EXACT", lid, "TRANSFER"
            for ch in list(blk.children):
                bpy.data.objects.remove(ch)
            bpy.context.view_layer.update()
            if want("cutaway block top"):
                only_render(tb)
                studio((bmid, 0.0, mk["z_cartridges"] * S - 0.02), 0, 60, 0.9, 100, (2400, 2000), floor_z=-0.001, span=0.2, fstop=16)
                render("cutaway block top")
        if want("exploded block") or SAVE:
            xb = new_collection("Block apart")
            xp = {}
            for n, (dx, dy, dz) in BLOCK_APART.items():
                if n in fp:
                    xp[n] = clone(fp[n], xb, "apart ")
                    xp[n].location = Vector(fp[n].location) + Vector((dx, dy, dz)) * S
            bpy.context.view_layer.update()
            if want("exploded block"):
                only_render(xb)
                lowest = min(zrange(ob)[0] for ob in xp.values())
                cam = studio((bmid + 0.02, 0.0, bz - 0.01) if V6 else (bx, 0.0, bz - 0.035), -38, 16, 1.5, 100, (2400, 3000), floor_z=lowest - 0.004, span=0.42, fstop=16)
                render("exploded block", labels=xp, cam=cam)

    exploded_shots(fp, want)

    # --- flat lay: the valving and seal parts on paper, the way a rebuild kit is photographed
    if want("flat lay") or SAVE:
        fl = new_collection("Flat lay")
        rows = [
            (0.085, 14.0, ["rod wiper", "rod seal", "rod seal energiser", "buffer seal", "buffer seal energiser", "rod wear ring", "seal head",
                           "seal head o-ring", "top-out bumper", "top-out washer", "bottom-out cushion"] if V6 else
             ["rod wiper", "rod seal", "rod seal energiser", "rod bushing", "seal head", "seal head o-ring", "top-out spacer", "bottom-out cushion"]),
            (0.0, 9.0, ["piston nut", "rebound clamp washer"] + SHIMS_R + ["piston wear band", "piston"] + SHIMS_C + ["compression clamp washer"]),
            (-0.075, 12.0, ["upper nut", "upper cup washer 2", "upper bush 2", "upper isolation washer", "upper bush 1",
                            "upper cup washer 1"] + ([] if V6 else ["banjo washer 1", "banjo washer 2", "banjo cap nut"]) + ["end cap o-ring"]),
        ]
        for y, gap, names in rows:
            placed, x, lift = [], 0.0, 0.0
            for i, n in enumerate(names):
                w = fp[n].dimensions.x / S
                fan = " shim " in n
                last_of_fan = fan and not (i + 1 < len(names) and " shim " in names[i + 1])
                lift = lift + 0.32 if fan else 0.0
                placed.append((n, x + w / 2, lift))
                x += w * 0.36 if fan and not last_of_fan else w + gap
            shift = -(x - gap) / 2
            for n, xc, lift in placed:
                ob = clone(fp[n], fl, "lay ")
                ob.location = Vector(((xc + shift) * S, y, fp[n].location.z - zrange(fp[n])[0] + lift * S))
        bpy.context.view_layer.update()
        if want("flat lay"):
            only_render(fl)
            studio((0.0, 0.045, 0.0), -90, 54, 1.6 if V6 else 1.32, 85, (3000, 1500), floor_z=0.0, span=0.42 if V6 else 0.34, fstop=13, material="paper", power=0.8)
            render("flat lay")

    if want("icons") and not V6:                        # v6 has no parts list on the page yet
        # one small picture per line of the parts list (web/data/bom.json names the model parts for each)
        from mathutils import Matrix
        spec = json.loads((HERE.parent / "web" / "data" / ("bom-pro.json" if PRO else "bom.json")).read_text(encoding="utf-8"))
        have = {f.stem for f in (HERE.parent / "renders" / "icons").glob("*.png")} if PRO else set()    # the Pro only adds its own
        ic = new_collection("Icons")
        (OUT / "icons").mkdir(parents=True, exist_ok=True)

        def box(obs):
            pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
            return Vector([min(q[i] for q in pts) for i in range(3)]), Vector([max(q[i] for q in pts) for i in range(3)])

        for item in [i for g in spec["groups"] for i in g["items"]]:
            names = [n for n in item.get("model", []) if n in fp]
            if not names or item["icon"] in have:
                continue
            obs = [clone(fp[n], ic, "icon ") for n in names]
            bpy.context.view_layer.update()
            lo, hi = box(obs)
            long = (hi - lo).z > 2.2 * max((hi - lo).x, (hi - lo).y)
            if long:                                                    # long parts lie across the picture
                c = (lo + hi) / 2
                turn = Matrix.Translation(c) @ Matrix.Rotation(math.radians(62), 4, "Y") @ Matrix.Translation(-c)
                for o in obs:
                    o.matrix_world = turn @ o.matrix_world
                bpy.context.view_layer.update()
                lo, hi = box(obs)
            c, r = (lo + hi) / 2, (hi - lo).length / 2
            only_render(ic)
            studio(tuple(c), -58, 32, max(0.22, r / 0.2116 * (0.86 if long else 1.06)), 85, (1080, 1080), floor_z=lo.z - 0.0003, span=max(0.2, r * 2.4))
            render("icons/" + item["icon"])
            for o in obs:
                for ch in list(o.children):
                    bpy.data.objects.remove(ch)
                bpy.data.objects.remove(o)

    if want("gas in rod top") and "gas in rod" in LAY:
        g, gp = load_folder("gas in rod", "Front gas in rod")
        dress(gp, g, "gas in rod")
        only_render(g)
        studio((0.0, 0, 0.51), -58, 18, 0.95, 100, (2000, 2400), floor_z=-0.001, span=0.25, fstop=11)
        render("gas in rod top")

    if SAVE:
        clear_rig()
        for c in bpy.data.collections:
            c.hide_render = False
            c.hide_viewport = False
        studio((0.045, 0, 0.30), -62, 14, 2.55, 85, (2400, 3000), floor_z=-0.001, span=0.65)
        offsets = {"Cutaway": (-0.7, 0, 0), "Flat lay": (0, 1.0, 0)}
        for cname, off in offsets.items():
            c = bpy.data.collections.get(cname)
            for ob in (c.objects if c else []):
                if ob.parent is None:
                    ob.location = Vector(ob.location) + Vector(off)
        if bpy.data.collections.get("Exploded"):
            bpy.data.objects["exploded root"].location.y = -1.2
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (f"oleo strut {VERSION} photoreal.blend" if V6 else "oleo strut pro photoreal.blend" if PRO else "oleo strut photoreal.blend")))
        print("SAVED", HERE / "oleo strut photoreal.blend")


main()
