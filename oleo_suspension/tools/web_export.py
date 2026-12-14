"""Write the strut as a web 3D model: web/model/strut.glb and web/model/parts.json.

    python oleo_suspension/tools/web_export.py

Reads   v3/remote reservoir/*.stl   one file per part, all in the car's frame (mm, Z up)
        v3/layout.json              key heights and which parts move with the rod or the body
        v3/finishes.json            which finish each part has (shared with blender/photo_scene.py)
Writes  web/model/strut.glb         every part its own named node, crease-angle normals, a plain PBR material per finish,
                                    simplified and meshopt-compressed by gltfpack (through npx; set GLTFPACK to use another)
        web/model/parts.json        for the page: each part's group, finish, exploded position and what it is
"""
import json
import sys
import math
import os
import pathlib
import subprocess
import tempfile

import numpy as np
import trimesh

ROOT = pathlib.Path(__file__).resolve().parent.parent
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v4"      # "v4" = the Basic strut, "v5" = the Pro
V2 = ROOT / VERSION
SUFFIX = "" if VERSION == "v4" else "-pro"                # web/model/strut-pro.glb, parts-pro.json
OUT = ROOT / "web" / "model"
FOLDER = "remote reservoir"
GLTFPACK = os.environ.get("GLTFPACK", "npx -y gltfpack@1.3.0")
SIMPLIFY = "-si 0.75 -se 0.00012"
CREASE = 32.0          # degrees: an edge sharper than this stays hard in the shading

# finish -> (colour, metalness, roughness, label on the page)
PBR = {
    "chrome": ((0.93, 0.93, 0.95), 1.0, 0.07, "Hard chrome, ground"),
    "machined alu": ((0.82, 0.83, 0.84), 1.0, 0.32, "Machined aluminium"),
    "milled alu": ((0.80, 0.81, 0.82), 1.0, 0.36, "Milled aluminium"),
    "machined steel": ((0.58, 0.59, 0.60), 1.0, 0.36, "Machined steel"),
    "ground steel": ((0.64, 0.65, 0.67), 1.0, 0.25, "Ground steel"),
    "anodised black": ((0.03, 0.03, 0.035), 1.0, 0.45, "Black hard anodise"),
    "anodised gold": ((0.86, 0.58, 0.16), 1.0, 0.32, "Gold anodise"),
    "zinc": ((0.72, 0.75, 0.79), 1.0, 0.36, "Clear zinc plate"),
    "zinc yellow": ((0.80, 0.62, 0.22), 1.0, 0.36, "Yellow zinc passivate"),
    "black oxide": ((0.03, 0.03, 0.032), 1.0, 0.5, "Black oxide"),
    "copper": ((0.93, 0.50, 0.33), 1.0, 0.3, "Copper"),
    "shim": ((0.76, 0.77, 0.79), 1.0, 0.2, "Spring steel"),
    "bronze": ((0.62, 0.43, 0.17), 1.0, 0.42, "Bronze-backed PTFE"),
    "stainless": ((0.78, 0.78, 0.78), 1.0, 0.3, "Stainless steel"),
    "braid": ((0.70, 0.71, 0.72), 1.0, 0.46, "PTFE hose, stainless braid"),
    "rubber hose": ((0.03, 0.03, 0.032), 0.0, 0.66, "Synthetic rubber cover"),
    "rubber": ((0.02, 0.02, 0.022), 0.0, 0.62, "Nitrile rubber"),
    "urethane amber": ((0.78, 0.42, 0.04), 0.0, 0.36, "Polyurethane"),
    "urethane blue": ((0.03, 0.16, 0.55), 0.0, 0.38, "Polyurethane"),
    "cushion orange": ((0.72, 0.16, 0.02), 0.0, 0.8, "Cellular urethane"),
    "ptfe bronze": ((0.27, 0.16, 0.07), 0.0, 0.5, "Bronze-filled PTFE"),
    "acetal": ((0.86, 0.85, 0.80), 0.0, 0.42, "Acetal"),
    "nylon black": ((0.03, 0.03, 0.032), 0.0, 0.55, "Nylon"),
    "plastic black": ((0.03, 0.03, 0.032), 0.0, 0.5, "Plastic"),
    "paint black": ((0.02, 0.02, 0.022), 0.0, 0.25, "Gloss black paint on steel"),
    "powder black": ((0.025, 0.025, 0.027), 0.0, 0.42, "Black powder coat"),
    "chassis black": ((0.035, 0.035, 0.037), 0.0, 0.55, "Chassis black"),
}

# what each part is, where it comes from: first match on the start of the part name wins
INFO = [
    ("rod top adapter", "Top stem", "Screws into the top of the hollow rod and passes up through the turret. It is drilled through, with two cross drillings at the banjo, so the oil reaches the hose through it. Its M16 tip is the banjo bolt.", "Make: turned from 4140 steel"),
    ("rod bushing", "Rod bushing", "Split bronze-backed PTFE bush that guides the rod in the seal head.", "Buy: Fox DU bearing 1-1/4 in"),
    ("rod seal energiser", "Seal O-ring", "The rubber ring behind the PTFE seal. It presses the seal onto the rod and seals the groove.", "Buy: comes with the CRC KR-12502 seal"),
    ("rod seal", "Low-friction rod seal", "A bronze-filled PTFE ring that slides on the rod with far less drag than a rubber lip. It holds the gas pressure in. Made for a 1.250 in rod; the Fox shaft is listed at 1.240 in, so the fit has to be checked.", "Buy: CRC KR-12502"),
    ("rod wiper", "Rod wiper", "Keeps grit off the rod seal.", "Buy: Fox air shock rebuild kit"),
    ("rod", "Hollow chrome rod", "This is the spring. Gas pressure times the rod's 7.79 cm2 section carries the car, and the oil the rod displaces is what squeezes the gas.", "Buy: Fox 2.0 air shock shaft, 1.240 in OD x 1.000 in ID"),
    ("piston stem", "Piston stem", "Plugs the bottom of the hollow rod and carries the piston and both shim stacks.", "Make: turned from 4140 steel (the Fox shaft kit has one welded in)"),
    ("piston wear band", "Wear band", "Bronze-filled PTFE band the piston slides on.", "Buy: Fox 2.0 wear band"),
    ("piston nut", "Piston nut", "Clamps the shim stacks and the piston against the stem's shoulder.", "Buy: M12 nyloc"),
    ("piston", "Damping piston", "Three kidney ports feed the compression stack and three round ports the rebound stack. It does no springing: the pressure is the same on both sides.", "Buy: Fox 2.0 piston"),
    ("compression shim", "Compression shim", "One leaf of the stack that bends open when the wheel moves up. Changing these leaves is how the compression damping is tuned.", "Buy: 0.504 in bore valve shims"),
    ("compression clamp", "Clamp washer", "Backs the smallest compression shim and sets where the stack bends.", "Buy: with the shim set"),
    ("rebound shim", "Rebound shim", "One leaf of the stack that bends open when the wheel moves down.", "Buy: 0.504 in bore valve shims"),
    ("rebound clamp", "Clamp washer", "Backs the smallest rebound shim.", "Buy: with the shim set"),
    ("bottom-out cushion", "Bottom-out cushion", "Cellular urethane bump rubber for the last of the stroke, on top of the gas spring's own rise.", "Buy: 1-1/4 in shaft bump rubber"),
    ("body tube", "Body tube with bypass grooves", "Honed 46.6 mm bore (assumed), threaded both ends, full of oil at ride pressure. Four shallow grooves are cut in the bore round the piston's ride position: for the first quarter of travel either way oil slips past the piston, so small bumps meet less damping.", "Buy and modify: Fox 2.0 smooth body tube, cut to length, grooves cut in the bore"),
    ("end cap o-ring", "End cap O-ring", "Static seal at the bottom of the body.", "Buy: standard O-ring"),
    ("seal head o-ring", "Seal head O-ring", "Static seal at the top of the body.", "Buy: standard O-ring"),
    ("end cap", "End cap and lower stem", "Closes the bottom of the body. Its stem is the pin that goes through the axle bracket.", "Make: turned from 6061 or 4140"),
    ("seal head", "Seal head", "Screws into the top of the body and holds the bushing, seal and wiper. A groove is cut in it for the catalogue PTFE seal.", "Buy and modify: Fox bearing assembly, groove re-cut; or turned new from 6061 if the Fox head has too little metal"),
    ("top-out spacer", "Top-out spacer", "Stops the piston short of the seal head at full droop.", "Make: acetal, or from the rebuild kit"),
    ("lower cup", "Cup washer", "Holds a bush on the lower pin.", "Buy: Defender shock washer kit"),
    ("upper cup", "Cup washer", "Holds a bush on the top stem.", "Buy: Defender shock washer kit"),
    ("lower bush", "Lower bush", "Polyurethane bush at the axle bracket.", "Buy: Defender shock bush kit"),
    ("upper bush", "Upper bush", "Polyurethane bush at the turret.", "Buy: Defender shock bush kit"),
    ("lower isolation", "Isolation washer", "Keeps the pin off the bracket's hole.", "Buy: Defender shock bush kit"),
    ("upper isolation", "Isolation washer", "Keeps the stem off the turret's hole.", "Buy: Defender shock bush kit"),
    ("lower nut", "Lower nut", "Nyloc nut on the lower pin.", "Buy: standard nut"),
    ("upper nut", "Upper nut", "Clamps the top bushes.", "Buy: standard nut"),
    ("banjo washer", "Copper washer", "Seals one face of the banjo.", "Buy: M16 copper washer"),
    ("banjo eye", "Banjo fitting", "Takes the oil from the hollow stem out sideways to the hose. The rod end does not move with the wheel, so the hose barely flexes.", "Buy: Vibrant 11535, M16 x 1.5 banjo to -8 AN"),
    ("banjo cap nut", "Banjo cap nut", "Closes the top of the hollow stem and clamps the banjo.", "Make or buy: M16 domed nut"),
    ("hose collar", "Hose end, strut side", "Swivel nut and crimped ferrule on the banjo's -8 thread.", "Buy: part of the hose assembly"),
    ("hose end", "Hose end, valve side", "Swivel nut and crimped ferrule on the elbow's -8 cone.", "Buy: part of the hose assembly"),
    ("hose", "Hydraulic hose", "1/2 in two-wire rubber hydraulic hose rated 4000 psi, -8 JIC swivel ends. It carries oil, not gas. It is a size up from v3's hose because this rod pushes a lot of oil: about 47 litres a minute at 1 m/s.", "Buy: 1/2 in SAE 100R2 hose assembly, made to length (about 215 mm)"),
    ("valve elbow", "Elbow", "90 degree fitting from the valve's inlet to the hose: SAE-8 O-ring boss to -8 JIC.", "Buy: Brennan 6801-08-08-NWO"),
    ("damping valve knob", "Valve knob", "Turn it to set how hard the strut resists a big hit. A set screw locks it, and the scale on its edge lets a setting be repeated.", "Part of the valve"),
    ("damping valve spindle", "Valve spindle", "Carries the needle that throttles the oil.", "Part of the valve"),
    ("damping valve", "Accumulator valve", "A needle valve with a one-way bypass, between the strut and the accumulator. Oil pushed towards the accumulator has to pass the needle; oil coming back lifts the check valve and returns freely. Rated 350 bar, 90 l/min.", "Buy: HYDAC DRV-12-01.X/12, part 705546"),
    ("damping block", "Valve block", "The Pro's one new made part: an aluminium block on the accumulator's port, 46 x 95 x 104 mm. The two ports are in line; between them is the floating ball's bore, and a valve screws into each long side. Three drillings join the valves' side ports to the accumulator's side.", "Made: milled, bored and tapped from 6061 bar"),
    ("relief adjuster", "Relief valve adjuster", "Screw and lock nut that set the pressure at which the relief valve opens. Sun says to turn it only with the pressure off, so the nitrogen comes out first. It arrives set at 70 bar; this design uses 50.", "Part of the relief valve"),
    ("relief cartridge", "Relief valve", "Opens a way round the needle when the pressure across it reaches the setting (20 to 105 bar), in about two thousandths of a second. It caps the jolt and the oil pressure on a sharp hit.", "Buy: Sun RDDA-LBN"),
    ("needle knob", "Needle valve knob", "Turn it to set how hard the strut resists a big hit.", "Part of the needle valve"),
    ("needle cartridge", "Needle valve", "A needle valve with a one-way return, screwed into the block. The knob sets it and the knurled ring behind the knob locks it. Oil going to the accumulator passes the needle; oil coming back lifts the check once the pressure across it passes 2 bar. Five turns from shut to fully open.", "Buy: Sun NCCB-KCN"),
    ("float ball", "Floating ball", "A 16 mm bearing ball, free to slide 15 mm each way in the block's bore between two light springs. It lets 3 cc of oil cross each way without passing the needle, so washboard and chatter miss the valve; on anything bigger it sits on a stop: the retaining ring below, the edge of the spring pocket above.", "Buy: 16 mm chrome steel ball"),
    ("float retaining ring", "Retaining ring", "The ball's bottom stop. A spiral ring with no lugs, so the lower spring passes through it.", "Buy: spiral internal ring for a 16 mm bore"),
    ("float spring", "Centring spring", "One each side of the ball, to bring it back to the middle: 12.2 mm outside, 25.4 mm long, 1.26 N/mm.", "Buy: SPEC C04800351000M"),
    ("block plug", "Drilling plug", "Closes the end of one of the block's three drillings.", "Buy: 7/16-20 hollow hex plug"),
    ("valve union", "Union", "Short male-to-male fitting that stands the valve on the accumulator's oil port (SAE-8 O-ring boss both ends).", "Buy: Brennan 6464-08-08-O"),
    ("accumulator clamp ring", "Diaphragm clamp ring", "Holds the edge of the diaphragm inside the shell (drawn from HYDAC's cutaway picture).", "Part of the accumulator"),
    ("accumulator diaphragm", "Diaphragm", "Rubber wall between the oil and the nitrogen. The gas can never mix into the oil.", "Part of the accumulator"),
    ("accumulator valve plate", "Valve plate", "Metal button that closes the oil port if the accumulator empties.", "Part of the accumulator"),
    ("gas valve cap", "Gas valve cap", "Screws over the gas valve to keep dirt out.", "Part of the accumulator"),
    ("accumulator clamp", "Accumulator clamp", "Band clamp that holds the shell to its bracket.", "Buy: 93 mm accumulator clamp"),
    ("accumulator bracket", "Accumulator bracket", "Plate that carries the clamp. Where it bolts to the car is not decided.", "Make: 4 mm steel plate"),
    ("accumulator", "Diaphragm accumulator", "The gas spring's air volume: 0.32 l, rated 210 bar, welded shell. Its nitrogen pre-charge sets the ride height and rate.", "Buy: HYDAC SBO210-0.32E4/112S-210CK"),
    ("gas valve", "Gas valve", "A tyre-type valve, as on a shock absorber. An ordinary nitrogen shock chuck screws onto it to charge or check the gas.", "Part of the accumulator"),
    ("clamp bolt", "Clamp bolt", "Tightens the band clamp.", "Buy: M6"),
    ("clamp nut", "Clamp nut", "Tightens the band clamp.", "Buy: M6"),
    ("bracket bolt", "Bracket bolt", "Fixes the bracket.", "Buy: M8"),
    ("front turret", "Front shock turret", "Terrafirma tubular turret, 2 in lowered: the top of the strut hangs from it.", "On the car: Terrafirma TF503"),
    ("turret securing ring", "Turret securing ring", "Ring with four studs that clamps the turret to the chassis spring seat.", "On the car"),
    ("turret nut", "Turret nut", "One of four.", "On the car"),
    ("chassis spring seat", "Chassis spring seat", "Stand-in for the chassis: the top of the coil sits here.", "On the car"),
    ("coil spring", "Coil spring", "The car's own coil. The strut can share the load with it or, with more pressure, replace it.", "On the car"),
    ("axle shock bracket", "Axle bracket", "Stand-in for the bracket on the axle that takes the lower pin.", "On the car"),
    ("axle spring seat", "Axle spring seat", "Stand-in for the seat on the axle.", "On the car"),
]
CAR = ("front turret", "turret securing ring", "turret nut", "chassis spring seat", "coil spring", "axle")
GAS = ("hose", "accumulator", "gas valve", "clamp", "bracket bolt", "damping valve", "valve union", "valve elbow",
       "damping block", "relief", "needle", "float", "block plug")
LOWER = ("lower cup", "lower bush", "lower isolation", "lower nut", "axle")
SHIMS_C = [f"compression shim {i}" for i in range(6, 0, -1)]
SHIMS_R = [f"rebound shim {i}" for i in range(1, 6)]
EXPLODE_ORDER = (
    ["lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
     "end cap", "end cap o-ring", "body tube", "piston nut", "rebound clamp washer"] + SHIMS_R[::-1] +
    ["piston wear band", "piston"] + SHIMS_C[::-1] + ["compression clamp washer", "piston stem", "rod", "top-out spacer",
     "rod bushing", "seal head o-ring", "seal head", "rod seal energiser", "rod seal", "rod wiper", "bottom-out cushion", "rod top adapter",
     "upper cup washer 1", "upper bush 1", "upper isolation washer", "upper bush 2", "upper cup washer 2", "upper nut",
     "banjo washer 1", "banjo eye", "banjo washer 2", "banjo cap nut"])
RIDES_WITH = {"hose": "banjo eye", "hose collar": "banjo eye", "hose end": "banjo eye"}
# the gas side: out to the side of the banjo, then down the stack (elbow, valve, union, accumulator and its insides)
ACC_OUT = {"valve elbow": (60, -30), "damping valve": (60, -75), "damping valve spindle": (60, -75), "damping valve knob": (60, -75),
           "valve union": (60, -115), "accumulator": (60, -165), "accumulator clamp": (60, -165),
           "clamp bolt": (60, -165), "clamp nut": (60, -165), "accumulator valve plate": (60, -210), "accumulator diaphragm": (60, -240),
           "accumulator clamp ring": (60, -270), "gas valve": (60, -315), "gas valve cap": (60, -350),
           "accumulator bracket": (140, -165), "bracket bolt 1": (165, -165), "bracket bolt 2": (165, -165)}
# the Pro's gas side: the cartridges drawn out of the block's sides, the float and its springs out of its bottom
# (they go in from below and the union holds them), then the union and the accumulator
ACC_OUT_PRO = {"valve elbow": (60, 0, -20), "damping block": (60, 0, -70),
               "relief cartridge": (60, 75, -70), "relief adjuster": (60, 75, -70), "needle cartridge": (60, -75, -70),
               "needle knob": (60, -75, -70), "block plug 1": (60, 0, -94), "block plug 2": (60, 0, -94), "block plug 3": (60, -28, -70),
               "float spring upper": (60, 0, -152), "float ball": (60, 0, -162), "float retaining ring": (60, 0, -159),
               "float spring lower": (60, 0, -180), "valve union": (60, 0, -191), "accumulator": (60, 0, -236),
               "accumulator clamp": (60, 0, -236), "clamp bolt": (60, 0, -236), "clamp nut": (60, 0, -236),
               "accumulator valve plate": (60, 0, -281), "accumulator diaphragm": (60, 0, -311), "accumulator clamp ring": (60, 0, -341),
               "gas valve": (60, 0, -386), "gas valve cap": (60, 0, -421), "accumulator bracket": (140, 0, -236),
               "bracket bolt 1": (165, 0, -236), "bracket bolt 2": (165, 0, -236)}
GAPS = {"shim": 5.0, "o-ring": 9.0, "washer": 10.0}


def first(table, name, col=1):
    return next((row[col] if col is not None else row for row in table if name.startswith(row[0])), None)


def main():
    layout = json.loads((V2 / "layout.json").read_text())
    front = layout["front"]
    finishes = [tuple(r) for r in json.loads((V2 / "finishes.json").read_text())]
    names = layout[FOLDER]["parts"]
    scene = trimesh.Scene()
    materials, zr, parts = {}, {}, []
    for name in names:
        mesh = trimesh.load(V2 / FOLDER / f"{name}.stl", force="mesh")
        zr[name] = (float(mesh.bounds[0][2]), float(mesh.bounds[1][2]))
        finish = first(finishes, name) or "machined steel"
        colour, metal, rough, label = PBR[finish]
        if finish not in materials:
            materials[finish] = trimesh.visual.material.PBRMaterial(
                name=finish, baseColorFactor=[*colour, 1.0], metallicFactor=metal, roughnessFactor=rough)
        centre = mesh.bounds.mean(axis=0)
        smooth = trimesh.graph.smooth_shade(mesh, angle=math.radians(CREASE))
        smooth.apply_translation(-centre)             # each node turns about its own middle
        smooth.visual = trimesh.visual.TextureVisuals(material=materials[finish])
        scene.add_geometry(smooth, node_name=name, geom_name=name, transform=trimesh.transformations.translation_matrix(centre))
        info = first(INFO, name, None) or (name, name.capitalize(), "", "")
        group = ("car" if name.startswith(CAR) else "gas" if name.startswith(GAS) else "rod" if name in front["rod_group"]
                 else "body" if name in front["body_group"] else "mount")
        parts.append({"name": name, "title": info[1], "what": info[2], "source": info[3], "finish": label, "group": group,
                      "moves": name in front["body_group"] or name.startswith(LOWER), "centre": [round(float(c), 2) for c in centre],
                      "size": [round(float(v), 1) for v in mesh.extents], "explode": [0, 0, 0]})
    # exploded positions: up the strut's axis, the gas side out to the side
    shift, cursor = {}, None
    for n in EXPLODE_ORDER:
        z0, z1 = zr[n]
        cursor = z0 if cursor is None else cursor
        shift[n] = cursor - z0
        cursor = z1 + shift[n] + next((g for key, g in GAPS.items() if key in n), 16.0)
    for n, host in RIDES_WITH.items():
        shift[n] = shift[host]
    by_name = {p["name"]: p for p in parts}
    for n, dz in shift.items():
        by_name[n]["explode"] = [0, 0, round(dz, 1)]
    if VERSION == "v4":
        for n, (dx, dz) in ACC_OUT.items():
            by_name[n]["explode"] = [dx, 0, round(shift["banjo eye"] + dz, 1)]
    else:
        for n, (dx, dy, dz) in ACC_OUT_PRO.items():
            by_name[n]["explode"] = [dx, dy, round(shift["banjo eye"] + dz, 1)]
    OUT.mkdir(parents=True, exist_ok=True)
    glb = OUT / f"strut{SUFFIX}.glb"
    with tempfile.TemporaryDirectory() as tmp:
        raw = pathlib.Path(tmp) / "raw.glb"
        raw.write_bytes(scene.export(file_type="glb"))
        r = subprocess.run(f'{GLTFPACK} -i "{raw}" -o "{glb}" {SIMPLIFY} -cc -kn -km', shell=True, capture_output=True, text=True)
        if r.returncode:
            print("PROBLEM gltfpack failed, writing the model uncompressed:", r.stderr.strip()[:300])
            glb.write_bytes(raw.read_bytes())
    meta = {"units": "mm", "frame": "Z up, strut axis at X = Y = 0, Z = 0 at the bottom of the lower pin's nut",
            "travel": {"bump": front["BUMP_TRAVEL"], "droop": front["STROKE"] - front["BUMP_TRAVEL"],
                       "spring_top": front["Z_SPRING_TOP"], "spring_length": front["SPRING_RIDE_L"]},
            # what the viewer needs to move things truthfully: the coil as a helix, the cushion as it squashes,
            # the accumulator's diaphragm as the gas volume changes
            "spring": {"od": front["SPRING_OD"], "wire": front["SPRING_WIRE"], "bottom": front["Z_AXLE_PLATE"],
                       "length": front["SPRING_RIDE_L"], "free": front["SPRING_FREE_L"],
                       "soft": front["SPRING_RATE_SOFT"], "firm": front["SPRING_RATE_FIRM"],
                       "turns": [front["SPRING_END_LOW"], front["SPRING_OPEN"], front["SPRING_TIGHT"], front["SPRING_END_TOP"]],
                       "shut": front["SPRING_WIRE"] + front["SPRING_CLOSED_GAP"], "tight_travel": front["SPRING_TIGHT_TRAVEL"]},
            "cushion": {"top": front["Z_FLANGE"], "free": front["CUSHION_FREE"], "squashed": front["CUSHION_SQUASHED"],
                        "meets_at": round(front["Z_FLANGE"] - front["CUSHION_FREE"] - zr["rod wiper"][1], 1)},
            "gas": {**layout["remote reservoir"]["marks"]["accumulator gas"],
                    "rod_area_mm2": round(math.pi / 4 * front["ROD_OD"] ** 2, 1)},
            "exploded_height": round(cursor, 1), "parts": parts}
    (OUT / f"parts{SUFFIX}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    tris = sum(len(g.faces) for g in scene.geometry.values())
    print(f"{len(parts)} parts, {tris} triangles, {glb.stat().st_size / 1e6:.2f} MB -> {glb}")
    missing = [p["name"] for p in parts if not p["what"]]
    if missing:
        print("PROBLEM no description for:", missing)


if __name__ == "__main__":
    main()
