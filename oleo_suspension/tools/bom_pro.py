"""Write the Pro's parts list, web/data/bom-pro.json, from the Basic's (web/data/bom.json).

    python oleo_suspension/tools/bom_pro.py

The Pro is the Basic strut with the single HYDAC valve replaced by a made valve block holding two Sun
cartridges and a floating ball, so every other row is taken from the Basic's list unchanged.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
GBP = 1.292042          # US dollars per pound on 14 December 2026 (open.er-api.com)

BLOCK_ROWS = [
    {"part": "Valve block: 6061-T6 aluminium bar, 2 x 4 in, a 4.5 in piece", "kind": "made", "number": "46 x 95 x 104 mm when finished",
     "qty": 1, "each": 39.2, "basis": "bar stock, listed by the inch ($8.71); the machining is not in this price",
     "seller": "Speedy Metals", "url": "https://speedymetals.com/p-2366-2-x-4-6061-t6511-aluminum-extruded.aspx",
     "note": "The Pro's one new made part. Milled square, then two SAE-8 ports in line, the ball's bore reamed from the bottom with a "
             "spring pocket above it, a Sun T-13A cavity in one long side and a T-10A in the other, one 13.49 mm drilling joining their ends, and three 8 mm "
             "drillings. The two cavities need Sun's form drill and reamer or careful boring to Sun's cavity drawings, which are "
             "free on its site as PDF, DXF and STEP.",
     "icon": "valve-block", "model": ["damping block"]},
    {"part": "Option: have a shop machine the block", "kind": "made", "number": "one-off, about ten bored and tapped features",
     "qty": 0, "each": 100, "basis": "rough guide from a general pricing article ($50 to $120 for one piece), not a quote",
     "seller": "any machine shop", "url": "https://rjcmold.com/how-much-does-cnc-machining-cost/",
     "note": "Not counted in the totals. No online service publishes a price for a block like this; ask for a quote with the drawing.",
     "icon": "valve-block", "model": ["damping block"]},
    {"part": "Needle valve with return check, hand knob: the damping adjuster", "kind": "bought", "number": "Sun NCCB-KCN (cavity T-13A)",
     "qty": 1, "each": 61.0, "basis": "listed (none in stock when checked)", "seller": "Hydrotech",
     "url": "https://www.hydrotech.com/product/sun/nccbkcn",
     "note": "Screws into the block. Oil going to the accumulator passes the needle; oil coming back lifts the check once it passes 2 bar. 350 bar, "
             "five turns, rated 28 l/min. The knob stands 63.5 mm off the block and a knurled ring locks it. The same valve with a "
             "screw instead of a knob is NCCB-LCN.",
     "icon": "needle-valve", "model": ["needle cartridge", "needle knob"]},
    {"part": "Relief valve, direct acting: the blow-off round the needle", "kind": "bought", "number": "Sun RDDA-LBN (cavity T-10A)",
     "qty": 1, "each": 51.3, "basis": "listed", "seller": "Hydrotech", "url": "https://www.hydrotech.com/product/sun/rddalbn",
     "note": "Opens a way round the needle when the pressure across it reaches the setting, 20 to 105 bar, in about two "
             "thousandths of a second. 350 bar, 95 l/min. It arrives set at 70 bar; this design uses 50, about one and a half turns "
             "out. Sun says to set it only with the pressure off, so let the nitrogen out first: a 5/32 in key in the screw, "
             "a 9/16 in lock nut.",
     "icon": "relief-valve", "model": ["relief cartridge", "relief adjuster"]},
    {"part": "Floating ball, 16 mm chrome steel", "kind": "bought", "number": "16 mm bearing ball, grade 25 or better",
     "qty": 1, "each": 3, "basis": "estimate (a common size; no seller checked)", "seller": "any bearing supplier", "url": "",
     "note": "Slides 15 mm each way in the block's bore, which is reamed a little over 16 mm so it runs free. It lets 3 cc cross "
             "each way without passing the needle.",
     "icon": "float-ball", "model": ["float ball"]},
    {"part": "Centring springs for the ball, two per corner", "kind": "bought", "number": "SPEC C04800351000M",
     "qty": 2, "each": round(32.29 / 10 * GBP, 2),
     "basis": "UK price seen in a search result (GBP 32.29 for 10, inc VAT), converted; no US price found",
     "seller": "Raptor Supplies", "url": "https://www.raptorsupplies.co.uk/pd/spec/c04800351000m",
     "note": "12.2 mm outside, 0.89 mm wire, 25.4 mm long, 1.26 N/mm, solid at 8.9 mm. The upper one sits in the block's pocket, "
             "the lower one on the end of the union.",
     "icon": "float-springs", "model": ["float spring upper", "float spring lower"]},
    {"part": "Spiral retaining ring for a 16 mm bore: the ball's bottom stop", "kind": "bought", "number": "a spiral (lug-free) internal ring, Smalley VHM-16 class",
     "qty": 1, "each": 2, "basis": "estimate (part number not confirmed)", "seller": "any fastener supplier", "url": "",
     "note": "It has to be the spiral kind: the lower spring passes through it, and the lugs of an ordinary internal circlip would be in the way.",
     "icon": "float-ring", "model": ["float retaining ring"]},
    {"part": "Hollow hex plugs, 7/16-20 O-ring boss, three per corner", "kind": "bought", "number": "6408-H04-O",
     "qty": 3, "each": 1.08, "basis": "listed", "seller": "Teco Technology",
     "url": "https://tecotechnology.com/products/hydraulic-04morb-hollow-hex-plug-6408-h04-o",
     "note": "Close the ends of the block's three drillings. The seller's page gives no pressure rating; the same plug from Dixon is listed at 5,000 psi.",
     "icon": "block-plugs", "model": ["block plug 1", "block plug 2", "block plug 3"]},
]
DROP = ("HYDAC DRV-12", )                       # the Basic's valve
DROP_PARTS = ("Option: blow-off valve", )       # the Basic's optional relief valve: the Pro has one built in


def main():
    bom = json.loads((ROOT / "web" / "data" / "bom.json").read_text(encoding="utf-8"))
    bom["product"] = "pro"
    bom["kinds"]["made"] = "Made on a lathe or a mill"
    for group in bom["groups"]:
        if group["name"] != "Gas side":
            continue
        items = []
        for it in group["items"]:
            if it.get("number", "").startswith(DROP):
                items += BLOCK_ROWS
            elif not it["part"].startswith(DROP_PARTS):
                items.append(it)
        group["items"] = items
    out = ROOT / "web" / "data" / "bom-pro.json"
    out.write_text(json.dumps(bom, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    corner = sum(i["each"] * i["qty"] for g in bom["groups"] if g["per"] == "corner" for i in g["items"])
    car = sum(i["each"] * i["qty"] for g in bom["groups"] if g["per"] == "car" for i in g["items"])
    print(f"Pro: {corner:.2f} a corner, {4 * corner:.2f} for four, {4 * corner + car:.2f} for the car -> {out}")


if __name__ == "__main__":
    main()
