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
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v4"      # "v4" = the Basic strut, "v5" = the Pro, "v6" and "v6p" = v6,
V8 = VERSION in ("v8", "v8r")                              # v8 = v7 with a floating piston and a shimmed base valve in the bottle
V7 = VERSION in ("v7", "v7r") or V8                       # "v7" and "v7r" = v7: v6's struts with the gas in a bottle
V6 = VERSION in ("v6", "v6p", "v6r", "v6rp") or V7       # "v6r" and "v6rp" = v6's rear strut (p = the piston accumulator)
REAR = VERSION in ("v6r", "v6rp", "v7r", "v8r")
PISTON_ACC = VERSION in ("v6p", "v6rp")
V2 = ROOT / ("v8" if V8 else "v7" if V7 else "v6" if V6 else VERSION)
SUFFIX = {"v4": "", "v5": "-pro", "v6": "-v6", "v6p": "-v6-piston",        # web/model/strut-pro.glb, parts-pro.json
          "v6r": "-v6-rear", "v6rp": "-v6-rear-piston", "v7": "-v7", "v7r": "-v7-rear", "v8": "-v8", "v8r": "-v8-rear"}[VERSION]
OUT = ROOT / "web" / "model"
FOLDER = {"v6": "front strut", "v6p": "front strut piston accumulator", "v6r": "rear strut",
          "v6rp": "rear strut piston accumulator", "v7": "front strut", "v7r": "rear strut",
          "v8": "front strut", "v8r": "rear strut"}.get(VERSION, "remote reservoir")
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
    "zinc plate": ((0.72, 0.75, 0.79), 1.0, 0.36, "Zinc-plated steel"),
    "urethane red": ((0.62, 0.05, 0.04), 0.0, 0.4, "Polyurethane"),
    "gold foil": ((0.86, 0.66, 0.24), 1.0, 0.3, "Reflective heat shield"),
    "webbing black": ((0.03, 0.03, 0.032), 0.0, 0.8, "Nylon webbing"),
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
# v6: the rows that differ from the Basic and the Pro. The longest matching start of the name wins (info_for).
INFO_V6 = [
    ("top stem", "Top stem", "Steel stem that screws into the top of the hollow rod and passes up through the turret. It is drilled through, and its tip is cut as a 37 degree flare (JIC -6), so the steel hose end seals on it metal to metal. Its M16 thread only clamps the mount.", "Make: turned from 4140 steel"),
    ("rod wear ring", "Rod wear ring", "Nylon band that guides the rod in the seal head.", "Buy: CRC 612-150-050-SC"),
    ("buffer seal energiser", "Seal O-ring", "The rubber ring behind the buffer seal.", "Buy: comes with the CRC KR-12502 seal"),
    ("buffer seal", "Buffer seal", "The first of two PTFE seals on the rod. It takes the pressure spikes, so the rod seal behind it holds a steadier pressure.", "Buy: CRC KR-12502"),
    ("rod seal energiser", "Seal O-ring", "The nitrile O-ring under the rod seal.", "Buy: comes with McMaster-Carr 1396N3"),
    ("rod seal", "Rod seal", "Bronze-filled PTFE seal sold as a rod seal for a 1-1/4 in rod and rated 5,000 psi. It holds the charge. The drag of the two seals is assumed at 90 N and has to be measured on the shaft in hand.", "Buy: McMaster-Carr 1396N3"),
    ("rod wiper", "Rod wiper", "Keeps grit off the seals.", "Buy: CRC ST-125-XL"),
    ("rod", "Hollow chrome rod", "Gas pressure on the rod's 7.79 cm2 section pushes the corner up, 2.4 mm for every bar, and the oil the rod displaces is what squeezes the gas. The oil leaves through its bore.", "Buy: Fox 2.0 air shock shaft, 1.240 in OD, unwelded"),
    ("top-out bumper", "Top-out bumper", "A 12 mm urethane ring under the seal head that cushions the piston at full droop. A limit strap is meant to go tight before the strut gets here.", "Make or buy: urethane ring"),
    ("top-out washer", "Top-out washer", "Steel washer that spreads the bumper's load.", "Make: steel washer"),
    ("piston stem", "Piston stem", "Plugs the bottom of the hollow rod and carries the piston. A 7.5 mm hole through it opens the rod's bore under the piston, so the oil for the accumulator leaves from the side the piston pushes on.", "Make: turned from 4140 steel, welded into the shaft"),
    ("piston", "Damping piston with bleed jets", "Fox's 2.0 piston with two 0.070 in bleed holes. The jets let small quick movements pass without lifting the shims, which is what softens washboard, and they work at any ride height.", "Buy: Fox 222-07-001-A"),
    ("body tube", "Body tube", "Steel tube, 2.250 x 0.250 in DOM bored to 1.834 in. There are no grooves in it: the wall is 5.3 mm, 3.6 mm under the end threads.", "Make: DOM tube bored, honed and threaded"),
    ("end cap", "End cap and lower pin", "One steel part. It closes the bottom of the body, and its stem is the pin through the axle bracket.", "Make: turned from 4140 steel"),
    ("seal head", "Seal head", "35 mm long, screwed into the top of the body. It carries the wear ring, the buffer seal, the rod seal and the wiper, with the top-out bumper under it.", "Make: turned"),
    ("stem hose end", "Hose end, strut side", "Steel JIC -6 swivel elbow crimped on the hose. It seals on the top stem's flare.", "Buy: part of the hose assembly"),
    ("block hose end", "Hose end, block side", "Steel JIC -6 swivel crimped on the hose.", "Buy: part of the hose assembly"),
    ("hose", "Hydraulic hose", "3/8 in two-wire hose, SAE 100R16, rated 4,800 psi. It carries oil, not gas. It leaves each crimp straight and bends at 117 mm radius; the hose's minimum is 64.", "Buy: 3/8 in R16 hose assembly with JIC -6 swivel ends"),
    ("block elbow", "Block elbow", "Steel 90 degree adapter from the block's port to the hose's JIC -6 cone.", "Buy: steel JIC to O-ring boss elbow"),
    ("valve block", "Valve block", "A flat aluminium slab, 122 x 66 x 44 mm, held to a panel by two M6 screws. All three Sun cartridges screw into one face, and four drillings join them.", "Make: milled from aluminium bar, cavities to Sun's drawings"),
    ("needle cartridge", "Needle valve", "Sets how hard the strut resists a big hit. Oil going to the accumulator passes the needle; oil coming back lifts its check.", "Buy: Sun NCCB-LCN"),
    ("needle knob", "Needle valve knob", "Turn it to set the needle.", "Part of the needle valve"),
    ("relief cartridge", "Relief valve", "Opens when the pressure across the valves reaches 80 bar and lets the oil round the needle, so a sharp hit cannot drive the strut past its design pressure of 150 bar.", "Buy: Sun RDDA-LAN"),
    ("relief adjuster", "Relief valve adjuster", "Sets the opening pressure. It is set on a bench before fitting.", "Part of the relief valve"),
    ("orifice check cartridge", "Fixed orifice with check", "A 3 mm hole that always stays open beside the needle, so closing the knob cannot lock the strut solid. Its check gives returning oil a second way back.", "Buy: Sun CNCC-XFN with a 0.118 in orifice"),
    ("block plug", "Drilling plug", "Closes the end of one of the block's four drillings.", "Buy: hollow hex plug"),
    ("block screw", "Block screw", "One of two that hold the block to the panel.", "Buy: M6 x 60"),
    ("block spacer", "Block spacer", "Stands the block 12 mm off the panel, so its lower port lines up with the accumulator's hose.", "Make or buy: 12 mm spacer"),
    ("accumulator port adapter", "Accumulator port adapter", "Steel adapter from the block's lower port to the second hose's JIC -8 cone.", "Buy: steel SAE-8 to JIC -8 adapter"),
    ("accumulator hose end", "Hose end", "Steel JIC -8 swivel crimped on the accumulator's hose.", "Buy: part of the hose assembly"),
    ("accumulator hose", "Accumulator hose", "1/2 in two-wire hose from the block to the accumulator. It is downstream of the valves, so it only ever sees the gas pressure.", "Buy: 1/2 in R16 hose assembly with JIC -8 swivel ends"),
    ("valve union", "Accumulator adapter", "Stands the hose's cone on the accumulator's oil port.", "Buy: steel SAE-8 to JIC -8 adapter"),
    ("accumulator heat shield", "Heat shield", "Reflective sheet on whichever side faces the heat.", "Buy: DEI 010392, cut to shape"),
    ("accumulator diaphragm", "Diaphragm", "Rubber wall between the oil and the nitrogen, in HYDAC's ECO compound rated to 121 C.", "Part of the accumulator"),
    ("accumulator clamp ring", "Diaphragm clamp ring", "Holds the edge of the diaphragm inside the shell (drawn from HYDAC's cutaway picture).", "Part of the accumulator"),
    ("accumulator valve plate", "Valve plate", "Metal button that closes the oil port if the accumulator empties.", "Part of the accumulator"),
    ("accumulator clamp", "Accumulator clamp", "Band clamp that holds the shell to its bracket.", "Buy: HYDAC clamp for the 0.5 l shell"),
    ("accumulator bracket", "Accumulator bracket", "Plate that carries the clamp. Where it bolts to the car is not decided.", "Make: 4 mm steel plate"),
    ("accumulator", "Diaphragm accumulator", "The gas spring's air volume: 0.5 l, rated 210 bar, welded shell. It holds 230 cc of nitrogen at 15 bar with the car standing.", "Buy: HYDAC SBO210-0.5E4/113S-210CK"),
    ("coil spring", "Coil spring", "The car's own coil. It goes on carrying the car; the gas adds about 36 mm of lift at 15 bar.", "On the car"),
    # the piston accumulator option
    ("accumulator tube", "Accumulator tube", "Honed steel cylinder tube, 2.000 in bore and 60 mm outside. It is sized for the strut's 150 bar design pressure; in normal use it sees 11 to 29 bar.", "Make: CRC HT-2375X2000 cut to length, two ring grooves"),
    ("accumulator gas plug o-ring", "Plug O-ring", "Static seal on the gas end plug.", "Buy: AS568-224 nitrile O-ring"),
    ("accumulator oil plug o-ring", "Plug O-ring", "Static seal on the oil end plug.", "Buy: AS568-224 nitrile O-ring"),
    ("accumulator gas plug", "Gas end plug", "Closes the gas end and carries the charging valve. Pressure pushes it onto its retaining ring.", "Make: turned steel"),
    ("accumulator oil plug", "Oil end plug", "Closes the oil end. The hose adapter screws into it.", "Make: turned steel"),
    ("accumulator piston o-ring", "Piston O-ring", "The one sliding seal between the oil and the nitrogen.", "Buy: AS568-224 nitrile O-ring"),
    ("accumulator piston band", "Piston wear band", "PTFE band the piston slides on.", "Buy: PTFE wear-ring strip, 3/8 x 1/8 in"),
    ("accumulator piston", "Floating piston", "Keeps the nitrogen and the oil apart, and slides as the rod pushes oil in and out: 83 mm over the wheel's whole travel.", "Make: turned 6061"),
    ("accumulator retaining ring", "Retaining ring", "Internal ring in a groove that holds an end plug.", "Buy: Rotor Clip HO-200"),
    ("accumulator gas valve cap", "Gas valve cap", "Screws over the gas valve to keep dirt out.", "Part of the gas valve"),
    ("accumulator gas valve", "Gas valve", "Aircraft strut valve with a tyre-type core, rated 3,000 psi. A nitrogen shock chuck screws onto it.", "Buy: AN6287-1"),
    ("accumulator oil port adapter", "Oil port adapter", "Steel adapter from the oil end plug to the hose's JIC -8 cone.", "Buy: steel SAE-8 to JIC -8 adapter"),
    ("accumulator clamp base", "Clamp base", "Half of a split clamp, fixed to the panel.", "Make, or a reservoir clamp kit"),
    ("accumulator clamp cap", "Clamp cap", "The other half of the split clamp.", "Make, or a reservoir clamp kit"),
    ("accumulator clamp screw", "Clamp screw", "Closes the split clamp.", "Buy: socket screw"),
]
# v6's rear strut: the rows that differ from the front's. The rest come from INFO_V6 and INFO.
INFO_REAR = [
    ("eye cap o-ring", "Eye cap O-ring", "Static seal between the eye cap and the top of the body.", "Buy: standard O-ring"),
    ("eye cap", "Eye cap", "The rear's one new made part, in 4140 steel. It closes the top of the body, carries the eye that hangs on the chassis pin, and has the oil port in its side: two 10 mm drillings lead from the port down into the body. A Fox 2.0 body cap with an eye and a port is a bought lead, not yet proven for this pressure.", "Make: turned and milled from 4140 steel"),
    ("eye bush", "Eye bush", "Rubber bush in the eye, on the chassis's 19 mm pin. Its width and size are assumed.", "Buy: shock eye bush"),
    ("lower stem", "Lower stem", "Screws into the bottom of the rod and is the pin through the axle bracket. It is solid: at the rear the rod carries no oil.", "Make: turned from 4140 steel"),
    ("rod", "Chrome rod", "The same hollow rod as the front, plugged at both ends and dry inside. Gas pressure on its 7.79 cm2 section pushes the corner up, 2.0 mm for every bar on the rear coil.", "Buy: Fox 2.0 air shock shaft, 1-1/4 in"),
    ("piston stem", "Piston stem", "Plugs the top of the rod and carries the piston and both shim stacks. It is not drilled: the oil leaves through the eye cap.", "Make: turned from 4140 steel"),
    ("body tube", "Body tube", "The front's steel tube, 288 mm long, hung upside down: the eye cap closes its top and the seal head its bottom. Oil fills it above the piston, so the oil for the accumulator leaves from the right side of the piston without passing through the rod.", "Make: DOM tube bored, honed and threaded"),
    ("seal head o-ring", "Seal head O-ring", "Static seal at the bottom of the body.", "Buy: standard O-ring"),
    ("seal head", "Seal head", "The front's seal head, screwed into the bottom of the body. It carries the wear ring, the buffer seal, the rod seal and the wiper, with the top-out bumper above it.", "Make: turned"),
    ("top-out bumper", "Top-out bumper", "A 12 mm urethane ring above the seal head that cushions the piston at full droop. In the model the rear uses all of its droop on sharp speed bumps, so a strap or a longer stroke is still to settle.", "Make or buy: urethane ring"),
    ("bottom-out cushion", "Bottom-out cushion", "Cellular urethane bump rubber on the rod's lower end, for the last of the bump stroke.", "Buy: shock bump rubber"),
    ("cap port adapter", "Port adapter", "Steel adapter from the eye cap's O-ring port to the hose's JIC -8 cone.", "Buy: steel SAE-8 to JIC -8 adapter"),
    ("cap hose end", "Hose end, strut side", "Steel JIC -8 swivel crimped on the hose.", "Buy: part of the hose assembly"),
    ("block hose end", "Hose end, block side", "Steel JIC -8 swivel crimped on the hose.", "Buy: part of the hose assembly"),
    ("hose", "Hydraulic hose", "1/2 in two-wire hose, SAE 100R16, one size up from the front's. The rear's body cap can take a bigger port than the front's rod can, and the model's worst pressure falls from 149 to 133 bar with it. It bends at 122 mm radius; the hose's minimum is 89.", "Buy: 1/2 in R16 hose assembly with JIC -8 ends"),
    ("block elbow", "Block elbow", "Steel 90 degree adapter from the block's port to the hose's JIC -8 cone.", "Buy: steel JIC to O-ring boss elbow"),
    ("accumulator tube", "Accumulator tube", "Honed steel cylinder tube, 2.000 in bore and 60 mm outside, sized for the strut's 150 bar design pressure.", "Make: CRC HT-2375X2000 honed tube"),
    ("accumulator piston", "Floating piston", "Keeps the nitrogen and the oil apart, and slides as the rod pushes oil in and out.", "Make: turned 6061"),
    ("accumulator", "Diaphragm accumulator", "The gas spring's air volume: 0.5 l, rated 210 bar, welded shell. The rear rides at 18.5 bar.", "Buy: HYDAC SBO210-0.5E4/113S-210CK"),
    ("top mount washer", "Pin washer", "Holds the eye on the chassis pin.", "On the car"),
    ("top mount nut", "Pin nut", "Nut on the chassis pin.", "On the car"),
    ("top mount", "Chassis mount", "Stand-in for the lowered rear top mount: a plate with the 19 mm pin the eye hangs on. It is not a copy of the car's part.", "On the car"),
    ("axle shock bracket", "Axle bracket", "Stand-in for the bracket on the axle that takes the lower stem.", "On the car"),
    ("axle spring seat", "Axle spring seat", "Stand-in for the coil's seat on the axle.", "On the car"),
    ("chassis spring seat", "Chassis spring seat", "Stand-in for the coil's seat on the chassis.", "On the car"),
    ("spring isolator", "Spring isolator", "Rubber ring between the coil and its seat.", "On the car"),
    ("dislocation cone", "Dislocation cone", "Guides the coil back onto its seat after full droop.", "On the car"),
    ("coil spring", "Coil spring", "The car's own rear coil, beside the strut and not round it. It goes on carrying the car; the gas adds about 37 mm of lift at 18.5 bar.", "On the car"),
]
# v7: the gas bottle and what is in it. The rest come from INFO_REAR, INFO_V6 and INFO.
INFO_V7 = [
    ("top stem", "Top stem", "Steel stem that screws into the top of the hollow rod and passes up through the turret. Its M16 thread clamps the mount and goes on above the top nut to carry the gas bottle, and it is drilled through, so the oil from the rod rises into the bottle.", "Make: turned from 4140 steel"),
    ("spigot o-ring", "Spigot O-ring", "Static seal between the top stem's spigot and the bottle's floor.", "Buy: standard O-ring"),
    ("gas bottle", "Gas bottle", "The gas spring's volume: a 6061 aluminium can, 88 mm across with a 6 mm wall, hard anodised. Nitrogen sits on top of the oil with nothing between them, so it must stand upright. On the front it screws onto the top stem; on the rear it stands on its own bracket and takes the hose in a port in its foot.", "Make: turned 6061, hard anodised"),
    ("valve plate retaining ring", "Valve plate retaining ring", "Holds the valve plate in its 2.000 in pocket in the bottle's floor.", "Buy: Rotor Clip HO-200"),
    ("valve plate", "Valve plate", "The damper's gas-side valve in the bottle's floor: six ports for the pressure limit, six for the free return, and the bleed jet.", "Make: turned steel"),
    ("bleed shim", "Bleed shim", "A 0.5 mm shim with six slots, equal to a 4.9 mm jet. It bleeds oil out sideways under the oil's surface, not up into the gas.", "Make: laser-cut shim steel"),
    ("blow-off disc", "Blow-off disc", "Lifts against the disc springs above 80 bar, so the oil pressure has a ceiling.", "Make: ground steel"),
    ("disc spring", "Disc spring", "Three disc springs load the blow-off disc. Their size is drawn, not yet calculated.", "Buy: DIN 2093 disc spring"),
    ("valve bolt", "Valve bolt", "M10 bolt that holds the valve stack on the plate.", "Buy: M10 bolt"),
    ("return check ring", "Return check ring", "Shuts the return ports when oil goes up, opens them freely when the gas pushes oil back down.", "Make: shim steel"),
    ("return check spring", "Return check spring", "Light spring under the return check ring.", "Buy: stainless compression spring"),
    ("bottle cap o-ring", "Cap O-ring", "Static seal under the bottle's cap.", "Buy: standard O-ring"),
    ("bottle cap", "Bottle cap", "M80 x 2 screwed cap that closes the bottle and carries the charging valve.", "Make: turned 6061, hard anodised"),
    ("charging valve", "Charging valve", "Aircraft strut valve with a tyre-type core, rated 5,000 psi. A nitrogen shock chuck screws onto it.", "Buy: MS28889-2"),
    ("bottle port adapter", "Port adapter", "Steel adapter from the bottle's O-ring port to the hose's JIC -8 cone.", "Buy: steel SAE-8 to JIC -8 adapter"),
    ("bottle hose end", "Hose end, bottle side", "Steel JIC -8 swivel crimped on the hose.", "Buy: part of the hose assembly"),
    ("bottle bracket", "Bottle bracket", "Stand-in for the bracket that holds the bottle upright on the car; where it goes is not chosen.", "Make: steel plate"),
    ("bottle screw", "Bottle screw", "Fixes the bottle to its bracket.", "Buy: M8 socket screw"),
    ("hose", "Hydraulic hose", "1/2 in two-wire hose, SAE 100R16, from the eye cap to the bottle. It bends at 122 mm radius against an 89 mm minimum.", "Buy: made-to-length hose assembly"),
    ("top mount", "Chassis mount", "The car's Terrafirma TF512 lowered rear top mount, drawn from the maker's photo: a yellow-zinc plate with a welded collar and the 19 mm pin the eye hangs on. Its sizes are estimates.", "On the car: Terrafirma TF512"),
]
# v8: what changed inside the bottle. The rest come from INFO_V7 and on down.
INFO_V8 = [
    ("gas bottle", "Gas bottle", "The gas spring's volume: a 6061 aluminium can, 3.000 in bore and 88 mm across, hard anodised. A floating piston keeps the nitrogen above it and the oil below. On the front it screws onto the top stem; on the rear it stands on a bracket at the end of the hose.", "Make: turned 6061, hard anodised"),
    ("floating piston o-ring", "Floating piston O-ring", "The seal between gas and oil, sliding in the bottle's bore.", "Buy: AS568-232 O-ring"),
    ("floating piston band", "Floating piston wear band", "Keeps the piston off the bottle's wall.", "Buy: 3/8 x 1/8 in bronze-filled PTFE strip"),
    ("floating piston bleed screw", "Bleed screw", "Taken out while the piston is pushed down onto the oil, so the air under it can leave.", "Buy: M6 socket screw"),
    ("floating piston bleed washer", "Bleed screw washer", "Seals the bleed screw.", "Buy: copper washer"),
    ("floating piston", "Floating piston", "Keeps the gas out of the oil, which version 7 did not. It moves 0.17 mm for every mm the wheel moves.", "Make: turned 6061"),
    ("base valve piston", "Base valve piston", "A second Fox 2.0 piston, the same part the strut has. Oil going up opens the shims on top of it; oil coming back opens the one underneath.", "Buy: Fox 2.0 piston"),
    ("base valve band", "Base valve band", "The Fox piston's own band. It does not move here.", "Buy: Fox 2.0 piston band"),
    ("base compression shim", "Compression shim", "One of five 0.015 in spring-steel shims. They bend open gradually and so limit the oil pressure. The stack is calculated; a shock dyno has to confirm it.", "Buy: Fox 2.0 valving shims"),
    ("base return shim", "Return shim", "One light 0.006 in shim over the return ports: shut on the way up, open on the way back.", "Buy: Fox 2.0 valving shim"),
    ("base compression clamp washer", "Shim clamp washer", "The shims bend over its edge.", "Buy or make: steel washer"),
    ("base return clamp washer", "Shim clamp washer", "Clamps the return shim.", "Buy or make: steel washer"),
    ("base valve bolt", "Base valve bolt", "Clamps the shims to the piston. The hole down its middle is the bleed that small bumps use: 5.6 mm at the front, 5.0 at the rear. A smaller hole makes the ride firmer.", "Make: 1/2-20 bolt, drilled"),
    ("base valve nut", "Base valve nut", "1/2-20 jam nut, to be locked.", "Buy: 1/2-20 jam nut"),
    ("base valve spacer", "Spacer", "Passes the ring's hold to the piston's rim, clear of the shims.", "Make: turned steel"),
    ("base valve retaining ring", "Retaining ring", "Holds the base valve down in its pocket.", "Buy: Rotor Clip HO-200"),
    ("top mount", "Chassis mount", "The car's Terrafirma TF512 lowered rear top mount, drawn from the maker's photo. Its sizes are estimates.", "On the car: Terrafirma TF512"),
]
BASE_V8 = (["base valve bolt", "base return clamp washer", "base return shim 1", "base valve piston", "base valve band"] +
           [f"base compression shim {i}" for i in range(1, 6)] + ["base compression clamp washer", "base valve nut", "base valve spacer",
            "base valve retaining ring", "floating piston band", "floating piston", "floating piston o-ring", "floating piston bleed washer",
            "floating piston bleed screw"])
BOTTLE_V7 = ("gas bottle", "spigot o-ring", "return check spring", "return check ring", "valve plate", "bleed shim", "blow-off disc",
             "disc spring", "valve bolt", "bottle cap", "charging valve", "bottle port adapter", "bottle hose end",
             "bottle bracket", "bottle screw") + (("base ", "floating piston") if V8 else ())
# v7 rear: the bottle stands where it is in the exploded view, its cap and fittings drawn out of it (dx, dy, dz in mm)
OUT_V7R = {"bottle cap o-ring": (0, 0, 40), "bottle cap": (0, 0, 70), "charging valve": (0, 0, 115), "bottle bracket": (0, 0, -70),
           "bottle screw": (0, 0, -100), "bottle port adapter": (-45, 0, 0), "bottle hose end": (-80, 0, 0),
           "base ": (0, 0, 175), "floating piston": (0, 0, 215)}         # v8's: up out of the bottle, under its cap
GAS_V6 = ("hose", "stem hose end", "block", "valve block", "needle", "relief", "orifice", "accumulator", "gas valve", "clamp",
          "bracket bolt", "valve union")
# v6's gas side stays where it is in the exploded view, apart from these (dx, dy, dz in mm)
OUT_V6 = {"needle cartridge": (0, -70, 0), "needle knob": (0, -70, 0), "relief cartridge": (0, -70, 0), "relief adjuster": (0, -70, 0),
          "orifice check cartridge": (0, -70, 0), "block screw": (60, 0, 0), "block spacer": (-8, 0, 0),
          "accumulator valve plate": (0, 0, -45), "accumulator diaphragm": (0, 0, -75), "accumulator clamp ring": (0, 0, -105),
          "gas valve cap": (0, 0, -185), "gas valve": (0, 0, -150), "accumulator bracket": (-50, 0, 0), "bracket bolt": (-75, 0, 0),
          "accumulator heat shield": (0, 60, 0), "accumulator clamp cap": (50, 0, 0), "accumulator clamp screw": (80, 0, 0),
          "accumulator gas valve cap": (0, 0, -55), "accumulator gas valve": (0, 0, -30)}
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
if V6:
    GAS = GAS_V6
    i, j = EXPLODE_ORDER.index("top-out spacer"), EXPLODE_ORDER.index("rod top adapter")
    EXPLODE_ORDER = (EXPLODE_ORDER[:i] + ["top-out washer", "top-out bumper", "seal head o-ring", "seal head", "rod wear ring",
                     "buffer seal energiser", "buffer seal", "rod seal energiser", "rod seal", "rod wiper", "bottom-out cushion", "top stem"] +
                     [n for n in EXPLODE_ORDER[j + 1:] if not n.startswith("banjo")] + ["stem hose end"])
    RIDES_WITH = {}
if V7 and not REAR:      # no hose: the bottle's stack goes on above the top nut
    GAS = BOTTLE_V7
    EXPLODE_ORDER = [n for n in EXPLODE_ORDER if n != "stem hose end"] + [
        "spigot o-ring", "gas bottle", "return check spring", "return check ring", "valve plate", "bleed shim", "blow-off disc",
        "disc spring 1", "disc spring 2", "disc spring 3", "valve bolt", "valve plate retaining ring", "bottle cap o-ring", "bottle cap",
        "charging valve"]
    if V8:
        i, j = EXPLODE_ORDER.index("return check spring"), EXPLODE_ORDER.index("bottle cap o-ring")
        EXPLODE_ORDER[i:j] = BASE_V8
if REAR:
    CAR = ("top mount", "axle shock bracket", "axle spring seat", "coil spring", "spring isolator", "chassis spring seat", "dislocation cone")
    # bottom to top, as in blender/photo_scene.py: the axle's bushes, the lower stem, the seal head's stack, the rod,
    # the piston's stack, the tube, the eye cap
    EXPLODE_ORDER = (
        ["lower nut", "lower cup washer 2", "lower bush 2", "lower isolation washer", "lower bush 1", "lower cup washer 1",
         "lower stem", "bottom-out cushion", "rod wiper", "rod seal", "rod seal energiser", "buffer seal", "buffer seal energiser",
         "seal head", "seal head o-ring", "rod wear ring", "top-out bumper", "top-out washer", "rod", "piston stem",
         "compression clamp washer"] + SHIMS_C + ["piston", "piston wear band"] + SHIMS_R +
        ["rebound clamp washer", "piston nut", "body tube", "eye cap o-ring", "eye cap"])
    RIDES_WITH = {n: "eye cap" for n in ("eye bush", "cap port adapter", "cap hose end")}
    if V7:
        GAS = ("hose",) + BOTTLE_V7


def info_for(name):
    """The row that describes a part: the longest matching start of its name, v6's own rows first on a tie."""
    rows = [r for r in (INFO_V8 if V8 else []) + (INFO_V7 if V7 else []) + (INFO_REAR if REAR else []) + (INFO_V6 if V6 else []) + INFO if name.startswith(r[0])]
    return max(rows, key=lambda r: len(r[0])) if rows else None


def first(table, name, col=1):
    return next((row[col] if col is not None else row for row in table if name.startswith(row[0])), None)


def main():
    layout = json.loads((V2 / ("layout_rear.json" if REAR and not V7 else "layout.json")).read_text())
    front = layout["rear"] if REAR else layout["front"]
    if V7 and REAR:                           # v7's rear strut is v6's: v6's figures, v7's own parts
        front = {**json.loads((ROOT / "v6" / "layout_rear.json").read_text())["rear"], **front}
    if REAR:                                  # the rear's groups are listed with each folder; its rod is the front's
        front = {**front, "rod_group": layout[FOLDER]["rod_group"], "body_group": layout[FOLDER]["body_group"],
                 "ROD_OD": front["front_frame_ROD_OD"]}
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
        info = (info_for(name) if V6 else first(INFO, name, None)) or (name, name.capitalize(), "", "")
        group = ("car" if name.startswith(CAR) else "gas" if name.startswith(GAS) else "rod" if name in front["rod_group"]
                 else "body" if name in front["body_group"] else "mount")
        parts.append({"name": name, "title": info[1], "what": info[2], "source": info[3], "finish": label, "group": group,
                      # what rides with the axle: the front's body, the rear's rod (its body hangs from the chassis)
                      "moves": name in front["rod_group" if REAR else "body_group"] or name.startswith(LOWER), "centre": [round(float(c), 2) for c in centre],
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
    if V7 and not REAR:
        pass                                  # the bottle's stack is in EXPLODE_ORDER
    elif V7:                                  # the hose and the bottle ride up with the eye cap; the cap and fittings come out
        up = shift["eye cap"]
        for q in parts:
            if q["group"] == "gas":
                dx, dy, dz = max(((k, v) for k, v in OUT_V7R.items() if q["name"].startswith(k)), key=lambda kv: len(kv[0]), default=("", (0, 0, 0)))[1]
                q["explode"] = [dx, dy, round(up + dz, 1)]
    elif V6:                                  # the gas side rides up with the hose end; a few pieces come out of it
        up = shift["eye cap" if REAR else "stem hose end"]
        for q in parts:
            if q["group"] == "gas" and q["name"] != "stem hose end":
                dx, dy, dz = max(((k, v) for k, v in OUT_V6.items() if q["name"].startswith(k)), key=lambda kv: len(kv[0]), default=("", (0, 0, 0)))[1]
                q["explode"] = [dx, dy, round(up + dz, 1)]
    elif VERSION == "v4":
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
    gas = None if PISTON_ACC or V7 else {**layout[FOLDER]["marks"]["accumulator gas"], "rod_area_mm2": round(math.pi / 4 * front["ROD_OD"] ** 2, 1)}
    if REAR:
        # the coil stands beside the strut, so the viewer squashes the drawn one between its seats; the cushion rides up
        # on the rod and squashes against the wiper; the view is wider and starts above Z = 0
        cz, wz = zr["bottom-out cushion"], zr["rod wiper"]
        x0, x1 = (f(q["centre"][0] + k * q["size"][0] / 2 for q in parts) for f, k in ((min, -1), (max, 1)))
        z0, z1 = min(v[0] for v in zr.values()), max(v[1] for v in zr.values())
        meta = {"units": "mm", "frame": "Z up, strut axis at X = Y = 0, body up: the eye hangs on the chassis pin",
                "travel": {"bump": round(front["BUMP"], 1), "droop": round(front["DROOP"], 1),
                           "spring_top": front["Z_SPRING_TOP"], "spring_length": round(front["Z_SPRING_TOP"] - front["Z_SPRING_SEAT"], 1)},
                "spring": None,
                "cushion": {"bottom": round(cz[0], 1), "free": round(cz[1] - cz[0], 1), "meets_at": round(wz[0] - cz[1], 1)},
                "view": {"x": round((x0 + x1) / 2000, 3), "y": round(z0 / 1000, 3), "height": round((z1 - z0) / 1000 + 0.02, 3),
                         "width": round((x1 - x0) / 1000 + 0.04, 3)},
                "gas": gas, "exploded_height": round(cursor, 1), "parts": parts}
    else:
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
                "gas": gas,
                "exploded_height": round(cursor, 1), "parts": parts}
        if V7:                                # the bottle stands on top: a taller view, centred on the strut
            z1 = max(v[1] for v in zr.values())
            meta["view"] = {"x": 0.0, "y": 0.0, "height": round(z1 / 1000 + 0.02, 3), "width": 0.42}
    if PISTON_ACC:                            # the floating piston moves towards the gas end (down) as oil comes in
        for q in parts:
            if q["name"].startswith("accumulator piston"):
                q["slide"] = round(-(front["ROD_OD"] / 50.8) ** 2, 4)       # mm per mm of wheel travel: rod area over bore area
    if V8:                                    # oil coming in lifts the floating piston: rod area over bore area
        for q in parts:
            if q["name"].startswith("floating piston"):
                q["slide"] = round((front["ROD_OD"] / 76.2) ** 2, 4)
            if REAR and q["name"].startswith(("bottle cap", "charging valve")):
                q["explode"][2] += 215        # clear of what is drawn out above the bottle
    (OUT / f"parts{SUFFIX}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    tris = sum(len(g.faces) for g in scene.geometry.values())
    print(f"{len(parts)} parts, {tris} triangles, {glb.stat().st_size / 1e6:.2f} MB -> {glb}")
    missing = [p["name"] for p in parts if not p["what"]]
    if missing:
        print("PROBLEM no description for:", missing)


if __name__ == "__main__":
    main()
