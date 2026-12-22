"""Label, etch and braid textures for the photoreal renders, written to oleo_suspension/blender/textures/.

    python oleo_suspension/blender/make_textures.py

- hydac label.png      the accumulator's data label, redrawn from HYDAC's catalogue data (3.100): it is a
                       recreation of the kind of label the part carries, not a scan of one
- strut label.png      our own data and warning label on the strut body
- seal head etch.png   laser-etched ring text on the seal head (white = etched, on transparent)
- bolt 8.8.png, bolt 12.9.png   property-class marks for bolt heads
- valve mark.png      the stamped marks on the damping valve's body, after the photograph in HYDAC's DV/DRV
                       catalogue sheet (maker, pressure, the valve symbol between A and B, the type code)
- braid height.png, braid colour.png   tileable stainless braid for the hose
"""
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parent / "textures"
PX = 40                      # pixels per mm for the labels
FONTS = pathlib.Path("C:/Windows/Fonts")


def font(name, mm):
    return ImageFont.truetype(str(FONTS / name), int(round(mm * PX)))


def warning_triangle(d, x, y, h):
    """Yellow warning triangle with its top at (x + h * 0.58, y), height h (pixels)."""
    w = h * 1.155
    pts = [(x + w / 2, y), (x + w, y + h), (x, y + h)]
    d.polygon(pts, fill=(250, 205, 20), outline=(15, 15, 15), width=max(2, int(h * 0.07)))
    f = ImageFont.truetype(str(FONTS / "arialbd.ttf"), int(h * 0.62))
    d.text((x + w / 2, y + h * 0.62), "!", font=f, fill=(15, 15, 15), anchor="mm")
    return w


def hydac_label(code="SBO210-0,32E4/112S-210CK", vol="0,32 l", ts="-15 / +82 °C", name="hydac label"):
    W, H = 70 * PX, 17 * PX
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(1.2 * PX)
    d.rounded_rectangle((0, 0, W - 1, H - 1), r, fill=(236, 238, 240, 255), outline=(20, 20, 20, 255), width=int(0.15 * PX))
    blue = (0, 58, 112)
    # maker block
    d.rectangle((int(1.2 * PX), int(1.2 * PX), int(20.5 * PX), int(15.8 * PX)), fill=blue)
    d.text((int(10.85 * PX), int(6.4 * PX)), "HYDAC", font=font("arialbi.ttf", 5.2), fill=(255, 255, 255), anchor="mm")
    d.text((int(10.85 * PX), int(11.6 * PX)), "INTERNATIONAL", font=font("arialbd.ttf", 1.75), fill=(255, 255, 255), anchor="mm")
    # data
    x = int(22.0 * PX)
    black = (18, 18, 18)
    d.text((x, int(1.3 * PX)), "Membranspeicher / Diaphragm accumulator", font=font("arial.ttf", 1.7), fill=black)
    d.text((x, int(3.55 * PX)), "Typ / Type", font=font("arial.ttf", 1.5), fill=black)
    d.text((x + int(8.3 * PX), int(3.25 * PX)), code, font=font("arialbd.ttf", 2.2), fill=black)
    d.line((x, int(6.2 * PX), W - int(1.4 * PX), int(6.2 * PX)), fill=black, width=int(0.1 * PX))
    cells = [("V", vol), ("PS", "210 bar"), ("TS", ts), ("Gas", "N2")]
    cx = x
    for k, v in cells:
        d.text((cx, int(6.7 * PX)), k, font=font("arial.ttf", 1.45), fill=black)
        d.text((cx, int(8.4 * PX)), v, font=font("arialbd.ttf", 2.0), fill=black)
        cx += int((11.5 if k != "TS" else 15.5) * PX)
    d.line((x, int(11.2 * PX), W - int(1.4 * PX), int(11.2 * PX)), fill=black, width=int(0.1 * PX))
    w = warning_triangle(d, x, int(11.9 * PX), int(3.9 * PX))
    d.text((x + int(w) + int(1.0 * PX), int(11.7 * PX)), "Achtung! Nur mit Stickstoff füllen. Vor Demontage drucklos machen.",
           font=font("arial.ttf", 1.22), fill=black)
    d.text((x + int(w) + int(1.0 * PX), int(13.6 * PX)), "Warning! Charge with nitrogen only. Release pressure before removal.",
           font=font("arial.ttf", 1.22), fill=black)
    im.save(OUT / f"{name}.png")


def strut_label(rows=None, name="strut label", title="OLEO-PNEUMATIC STRUT", side="FRONT"):
    W, H = 62 * PX, 30 * PX
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    silver, black = (205, 208, 212), (14, 14, 15)
    d.rounded_rectangle((0, 0, W - 1, H - 1), int(1.5 * PX), fill=black + (255,), outline=silver + (255,), width=int(0.25 * PX))
    d.text((int(3 * PX), int(2.2 * PX)), title, font=font("bahnschrift.ttf", 4.0), fill=silver)
    d.text((W - int(3 * PX), int(2.9 * PX)), side, font=font("bahnschrift.ttf", 2.6), fill=silver, anchor="ra")
    d.line((int(3 * PX), int(7.6 * PX), W - int(3 * PX), int(7.6 * PX)), fill=silver, width=int(0.15 * PX))
    rows = rows or [("ROD", "31.5 mm"), ("STROKE", "220 mm"), ("CLOSED / OPEN", "330 / 550 mm"), ("GAS", "dry nitrogen only"),
                    ("RIDE PRESSURE", "25 bar  (360 psi)")]
    y = 8.6
    for k, v in rows:
        d.text((int(3 * PX), int(y * PX)), k, font=font("bahnschrift.ttf", 1.7), fill=(150, 153, 158))
        d.text((int(24 * PX), int((y - 0.15) * PX)), v, font=font("bahnschrift.ttf", 2.0), fill=silver)
        y += 2.75
    d.rectangle((int(3 * PX), int(23.1 * PX), W - int(3 * PX), int(28.0 * PX)), fill=(250, 205, 20))
    w = warning_triangle(d, int(3.8 * PX), int(23.6 * PX), int(3.9 * PX))
    d.text((int(3.8 * PX) + int(w) + int(1.2 * PX), int(25.55 * PX)), "STORED ENERGY.  VENT GAS BEFORE OPENING.",
           font=font("bahnschrift.ttf", 2.05), fill=black, anchor="lm")
    im.save(OUT / f"{name}.png")


def seal_head_etch(r_in=20.9, r_out=25.1, texts=None, name="seal head etch"):
    """A strip that wraps once round the ring: x = angle, y = radius (top = outside)."""
    r_mid = (r_in + r_out) / 2
    W, H = int(2 * math.pi * r_mid * PX), int((r_out - r_in) * PX)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font("bahnschrift.ttf", 2.55)
    half = W // 2
    for i, text in enumerate(texts or ("N2 ONLY  \u2022  RIDE 25 BAR  \u2022  \u00d831.5 ROD",
                                       "VENT GAS BEFORE OPENING  \u2022  OLEO STRUT V4")):
        d.text((i * half + half // 2, H // 2), text, font=f, fill=(255, 255, 255, 255), anchor="mm")
    im.save(OUT / f"{name}.png")
    return W / H


def bolt_mark(text):
    S = 512
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(str(FONTS / "arialbd.ttf"), 120)
    d.text((S // 2, int(S * 0.30)), text, font=f, fill=(255, 255, 255, 255), anchor="mm")
    d.text((S // 2, int(S * 0.74)), "JD", font=ImageFont.truetype(str(FONTS / "arialbd.ttf"), 96), fill=(255, 255, 255, 255), anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(2.0))
    im.save(OUT / f"bolt {text}.png")


def braid(n=1024, cells=8, wires=6):
    """Two families of flat strands crossing at 45 degrees, over two under two. Tiles in x and y."""
    y, x = np.mgrid[0:n, 0:n] / n
    a = (x + y) * cells
    b = (x - y) * cells
    fa, fb = a - np.floor(a), b - np.floor(b)
    ia, ib = np.floor(a).astype(int), np.floor(b).astype(int)
    over_a = ((ia + ib) // 1 % 2) == 0                       # which family is on top in this cell
    prof = lambda f: np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1))
    wire = lambda f: 0.82 + 0.18 * np.abs(np.sin(f * math.pi * wires))
    ha, hb = prof(fb) * wire(fb), prof(fa) * wire(fa)        # a-strands vary across b, and the other way round
    h = np.where(over_a, 0.55 + 0.45 * ha, 0.55 + 0.45 * hb)
    under = np.where(over_a, hb, ha)
    h = np.maximum(h * (np.where(over_a, prof(fb), prof(fa)) > 0.25), 0.45 * under)
    img = (np.clip(h, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(img, "L").filter(ImageFilter.GaussianBlur(0.8)).save(OUT / "braid height.png")
    shade = 0.55 + 0.45 * np.clip(h, 0, 1)
    tone = np.where(over_a, 1.0, 0.93)
    col = np.stack([shade * tone * 205, shade * tone * 208, shade * tone * 214], -1).astype(np.uint8)
    Image.fromarray(col, "RGB").save(OUT / "braid colour.png")


def valve_mark(w_mm=18.0, h_mm=64.0):
    """Stamped marks for one flat of the valve body, drawn to be read with the body upright: A (inlet)
    at the top, B at the bottom. The picture is w_mm x h_mm."""
    W, H = int(h_mm * PX), int(w_mm * PX)            # drawn lying down, turned at the end
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white = (255, 255, 255, 255)
    d.text((int(3 * PX), int(5.2 * PX)), "HYDAC", font=font("arialbi.ttf", 4.6), fill=white, anchor="lm")
    d.text((int(26 * PX), int(5.2 * PX)), "5000 psi", font=font("arial.ttf", 3.6), fill=white, anchor="lm")
    d.text((int(3 * PX), int(12.6 * PX)), "DRV-12-01.X/12", font=font("arial.ttf", 3.9), fill=white, anchor="lm")
    # the symbol: a box with a throttle and a check valve, A on its left and B on its right
    x0, y0, x1, y1 = int(46 * PX), int(2.5 * PX), int(56 * PX), int(15.5 * PX)
    lw = int(0.35 * PX)
    d.rectangle((x0, y0, x1, y1), outline=white, width=lw)
    ym, yc = int(6.2 * PX), int(12.2 * PX)
    d.line((x0, ym, x1, ym), fill=white, width=lw)
    d.arc((x0 + int(2.5 * PX), ym - int(4.2 * PX), x1 - int(2.5 * PX), ym - int(0.6 * PX)), 20, 160, fill=white, width=lw)
    d.arc((x0 + int(2.5 * PX), ym + int(0.6 * PX), x1 - int(2.5 * PX), ym + int(4.2 * PX)), 200, 340, fill=white, width=lw)
    d.line((x0, yc, x0 + int(3.6 * PX), yc), fill=white, width=lw)
    d.line((x1 - int(3.2 * PX), yc, x1, yc), fill=white, width=lw)
    d.ellipse((x0 + int(4.2 * PX), yc - int(1.0 * PX), x0 + int(6.2 * PX), yc + int(1.0 * PX)), outline=white, width=lw)
    d.line((x0 + int(3.6 * PX), yc - int(1.6 * PX), x0 + int(5.4 * PX), yc, x0 + int(3.6 * PX), yc + int(1.6 * PX)), fill=white, width=lw)
    d.text((x0 - int(3.2 * PX), int(9 * PX)), "A", font=font("arial.ttf", 4.4), fill=white, anchor="mm")
    d.text((x1 + int(3.2 * PX), int(9 * PX)), "B", font=font("arial.ttf", 4.4), fill=white, anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(1.2)).rotate(-90, expand=True)
    im.save(OUT / "valve mark.png")


def sun_mark(code, sub, name, w_mm=10.3, h_mm=11.0, date="2611"):
    """Marks for one flat of a Sun cartridge's hexagon: the maker's name, the model code and a date stamp.
    Sun's sheets say the cartridges are date stamped; where the model code sits was not found, so the layout
    here is drawn the way these valves are usually marked."""
    W, H = int(w_mm * PX), int(h_mm * PX)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white = (255, 255, 255, 255)
    d.text((W // 2, int(2.0 * PX)), "sun", font=font("arialbi.ttf", 3.4), fill=white, anchor="mm")
    d.text((W // 2, int(5.3 * PX)), code, font=font("arialbd.ttf", 2.5), fill=white, anchor="mm")
    d.text((W // 2, int(7.9 * PX)), sub, font=font("arialbd.ttf", 2.5), fill=white, anchor="mm")
    d.text((W // 2, int(10.0 * PX)), date, font=font("arial.ttf", 1.5), fill=white, anchor="mm")
    im.filter(ImageFilter.GaussianBlur(1.0)).save(OUT / f"{name}.png")


def block_mark(w_mm=86.85, h_mm=94.0, axis_from_top=18.5):
    """Engraving for the big face of the Pro's valve block, seen square on: needle valve on the left, relief valve
    on the right, strut port up, accumulator port down."""
    px = 24
    W, H = int(w_mm * px), int(h_mm * px)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white = (255, 255, 255, 255)
    f = lambda mm, name="bahnschrift.ttf": ImageFont.truetype(str(FONTS / name), int(round(mm * px)))   # noqa: E731
    d.text((W // 2, int(3.5 * px)), "STRUT", font=f(4.0), fill=white, anchor="mm")
    d.text((W // 2, H - int(3.5 * px)), "ACCUMULATOR", font=f(4.0), fill=white, anchor="mm")
    y = int((axis_from_top + 15.5) * px)
    d.text((int(3 * px), y), "NEEDLE", font=f(3.6), fill=white, anchor="lm")
    d.text((int(3 * px), y + int(4.6 * px)), "T-13A", font=f(2.6), fill=white, anchor="lm")
    d.text((W - int(3 * px), y), "RELIEF", font=f(3.6), fill=white, anchor="rm")
    d.text((W - int(3 * px), y + int(4.6 * px)), "T-10A  20-105 BAR", font=f(2.6), fill=white, anchor="rm")
    d.text((W // 2, int(H * 0.60)), "6061-T6   210 BAR MAX   N2 ONLY", font=f(2.6), fill=white, anchor="mm")
    im.filter(ImageFilter.GaussianBlur(0.8)).save(OUT / "block mark.png")


def block_mark_v6(w_mm=66.0, h_mm=122.0):
    """Engraving for the v6 flat block's plugged face (the one that looks away from the panel), seen square on:
    the valves come out of its left edge (needle, relief, orifice from the top down), the strut port is in the
    top end and the accumulator port in the bottom end. Three plugs (17 to 21 from the left; 24, 58 and 92 from
    the top) and two screw heads (39.5 from the left; 41 and 75 from the top) are in this face: the text keeps off them."""
    px = 24
    W, H = int(w_mm * px), int(h_mm * px)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white = (255, 255, 255, 255)
    f = lambda mm, name="bahnschrift.ttf": ImageFont.truetype(str(FONTS / name), int(round(mm * px)))   # noqa: E731
    d.text((int(48 * px), int(6.0 * px)), "STRUT", font=f(4.0), fill=white, anchor="mm")
    for z, name, sub in ((24.0, "NEEDLE", "T-13A"), (58.0, "RELIEF", "T-10A  80 BAR"), (92.0, "ORIFICE 3.0", "+ CHECK  T-13A")):
        d.text((int(31.5 * px), int((z - 2.0) * px)), name, font=f(3.4), fill=white, anchor="lm")
        d.text((int(31.5 * px), int((z + 2.6) * px)), sub, font=f(2.4), fill=white, anchor="lm")
    d.text((W - int(3 * px), int(105.5 * px)), "150 BAR MAX", font=f(3.0), fill=white, anchor="rm")
    d.text((W - int(3 * px), int(109.6 * px)), "6061-T6   OIL ONLY", font=f(2.4), fill=white, anchor="rm")
    d.text((int(33 * px), H - int(5.0 * px)), "ACCUMULATOR", font=f(4.0), fill=white, anchor="mm")
    im.filter(ImageFilter.GaussianBlur(0.8)).save(OUT / "block mark v6.png")


def hose_layline(text, name, cap_mm=3.3, gap_mm=42.0):
    """The white line of print along a hydraulic hose: size, working pressure, the standards it meets and a
    date code, then a gap before it repeats. No maker's name, because no hose maker is chosen: the wording is
    the kind every two-wire hose carries, and the figures are the standards' own for that size."""
    import random
    f = font("bahnschrift.ttf", cap_mm * 1.38)
    w = int(f.getlength(text))
    W, H = w + int(gap_mm * PX), int(cap_mm * 1.9 * PX)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((int(2 * PX), H // 2), text, font=f, fill=(255, 255, 255, 235), anchor="lm")
    rnd, wear = random.Random(7), Image.new("L", (W // 6, H // 6), 255)
    px = wear.load()
    for _ in range(W * H // 900):                       # print that has rubbed thin in spots
        px[rnd.randrange(W // 6), rnd.randrange(H // 6)] = rnd.randrange(60, 200)
    wear = wear.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.0))
    r, g, b, al = im.filter(ImageFilter.GaussianBlur(0.9)).split()
    from PIL import ImageChops
    Image.merge("RGBA", (r, g, b, ImageChops.multiply(al, wear))).save(OUT / f"{name}.png")
    return W / PX


def v6_textures():
    """Version 6: the 0.5 litre accumulator with the high-temperature diaphragm, the strut's own label, three Sun
    cartridges (the orifice size is stamped on a flat, as Sun's sheet says) and the block's engraving."""
    hydac_label("SBO210-0,5E4/113S-210CK", "0,5 l", "-29 / +121 °C", "hydac label v6")
    strut_label([("STROKE", "215 mm"), ("CLOSED / OPEN", "330 / 545 mm"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "15 bar  (218 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "strut label v6")
    strut_label([("BORE", "50.8 mm"), ("GAS AT RIDE HEIGHT", "230 cc"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "15 bar  (218 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "accumulator tube label v6",
                title="PISTON ACCUMULATOR")
    seal_head_etch(texts=("N2 ONLY  \u2022  RIDE 15 BAR  \u2022  \u00d831.5 ROD", "VENT GAS BEFORE OPENING  \u2022  OLEO STRUT V6"),
                   name="seal head etch v6")
    sun_mark("NCCB", "LCN", "sun needle mark v6")
    sun_mark("RDDA", "LAN", "sun relief mark v6")
    sun_mark("CNCC", "XFN", "sun orifice mark v6", date=".118")
    block_mark_v6()
    rear_textures()


def rear_textures():
    """Version 6, rear strut: its own label (200 mm of stroke, 18.5 bar) and the piston accumulator's at that pressure."""
    strut_label([("STROKE", "200 mm"), ("CLOSED / OPEN", "358 / 558 mm"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "18.5 bar  (268 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "strut label v6 rear", side="REAR")
    strut_label([("BORE", "50.8 mm"), ("GAS AT RIDE HEIGHT", "230 cc"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "18.5 bar  (268 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "accumulator tube label v6 rear",
                title="PISTON ACCUMULATOR", side="REAR")


def v7_textures():
    """Version 7: v6's struts with the gas in a bottle (front: on the top stud; rear: on its own bracket). The struts'
    labels as v6's; the bottle carries its own."""
    strut_label([("STROKE", "215 mm"), ("CLOSED / OPEN", "330 / 545 mm"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "15 bar  (218 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "strut label v7")
    strut_label([("STROKE", "200 mm"), ("CLOSED / OPEN", "358 / 558 mm"), ("GAS", "dry nitrogen only"),
                 ("RIDE PRESSURE", "18.5 bar  (268 psi)"), ("DESIGN / TEST", "150 / 225 bar")], "strut label v7 rear", side="REAR")
    for side, bar, psi, sfx in (("FRONT", "15", "218", ""), ("REAR", "18.5", "268", " rear")):
        strut_label([("GAS AT RIDE HEIGHT", "230 cc"), ("GAS", "dry nitrogen only"), ("RIDE PRESSURE", f"{bar} bar  ({psi} psi)"),
                     ("DESIGN / TEST", "150 / 225 bar"), ("MOUNT", "upright, port down")], f"bottle label v7{sfx}",
                    title="GAS BOTTLE", side=side)
    seal_head_etch(texts=("N2 ONLY  \u2022  RIDE 15 BAR  \u2022  \u00d831.5 ROD", "VENT GAS BEFORE OPENING  \u2022  OLEO STRUT V7"),
                   name="seal head etch v7")


def v8_textures():
    """Version 8: v7's labels with v8's own name, and the base valve's bleed on the bottle's."""
    for side, stroke, length, bar, psi, bleed, sfx in (("FRONT", "215", "330 / 545", "15", "218", "5.6", ""), ("REAR", "200", "358 / 558", "18.5", "268", "5.0", " rear")):
        strut_label([("STROKE", f"{stroke} mm"), ("CLOSED / OPEN", f"{length} mm"), ("GAS", "dry nitrogen only"),
                     ("RIDE PRESSURE", f"{bar} bar  ({psi} psi)"), ("DESIGN / TEST", "150 / 225 bar")], f"strut label v8{sfx}", side=side)
        strut_label([("GAS AT RIDE HEIGHT", "230 cc"), ("GAS", "dry nitrogen only"), ("RIDE PRESSURE", f"{bar} bar  ({psi} psi)"),
                     ("DESIGN / TEST", "150 / 225 bar"), ("VALVE BLEED", f"{bleed} mm")], f"bottle label v8{sfx}", title="GAS BOTTLE", side=side)
    seal_head_etch(texts=("N2 ONLY  \u2022  RIDE 15 BAR  \u2022  \u00d831.5 ROD", "VENT GAS BEFORE OPENING  \u2022  OLEO STRUT V8"),
                   name="seal head etch v8")


def main():
    OUT.mkdir(exist_ok=True)
    v8_textures()
    v7_textures()
    hose_layline('3/8" (10 mm)   33.0 MPa (4800 PSI)   EN 857 2SC   SAE 100R16   HYDRAULIC HOSE   4Q26', "hose layline 6")
    hose_layline('1/2" (12 mm)   27.5 MPa (4000 PSI)   EN 857 2SC   SAE 100R16   HYDRAULIC HOSE   4Q26', "hose layline 8")
    v6_textures()
    valve_mark()
    sun_mark("NCCB", "KCN", "sun needle mark")
    sun_mark("RDDA", "LBN", "sun relief mark")
    block_mark()
    hydac_label()
    strut_label()
    aspect = seal_head_etch()
    bolt_mark("8.8")
    bolt_mark("12.9")
    braid()
    for f in sorted(OUT.glob("*.png")):
        print(f.name, Image.open(f).size)
    print(f"seal head etch strip aspect {aspect:.1f}")


if __name__ == "__main__":
    main()
