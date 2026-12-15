"""Copy the renders into the page as WebP at the widths the page asks for.

    python oleo_suspension/tools/web_images.py

Reads renders/<shot>.png (blender/photo_scene.py), writes web/img/<name>-<width>.webp, and the parts
list's pictures renders/icons/<part>.png as web/img/icons/<part>-128.webp, -256.webp and -1080.webp (the enlarged view).
"""
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = {"hero front": "hero", "strut front": "strut", "top mount": "top-mount", "seal head": "seal-head",
         "accumulator": "accumulator", "cutaway": "cutaway", "cutaway piston": "cutaway-piston",
         "cutaway seal head": "cutaway-seal-head", "cutaway accumulator": "cutaway-accumulator", "exploded": "exploded",
         "exploded piston": "exploded-piston", "flat lay": "flat-lay", "gas in rod top": "gas-in-rod"}
WIDTHS = {"exploded": (800, 1600, 3200), "pro-exploded": (800, 1600, 3200), "v6-exploded": (800, 1600, 3200)}
# version 6's shots, from "renders v6" and, for the piston accumulator, "renders v6 piston accumulator"
V6_SHOTS = {"hero front": "v6-hero", "cutaway": "v6-cutaway", "exploded": "v6-exploded", "valve block": "v6-valve-block",
            "cutaway block": "v6-cutaway-block", "exploded block": "v6-exploded-block", "cutaway seal head": "v6-cutaway-seal-head",
            "cutaway piston": "v6-cutaway-piston", "top mount": "v6-top-mount", "accumulator": "v6-accumulator"}
V6P_SHOTS = {"cutaway accumulator": "v6p-cutaway-accumulator"}
# the Pro's own shots, from "renders v5" (blender/photo_scene.py -- --version v5)
PRO_SHOTS = {"hero front": "pro-hero", "strut front": "pro-strut", "valve block": "pro-valve-block", "cutaway block": "pro-cutaway-block",
             "exploded block": "pro-exploded-block", "cutaway": "pro-cutaway", "exploded": "pro-exploded"}


def main():
    out = ROOT / "web" / "img"
    out.mkdir(parents=True, exist_ok=True)
    for folder, shot, name in [("renders", k, v) for k, v in SHOTS.items()] + [("renders v5", k, v) for k, v in PRO_SHOTS.items()] + \
            [("renders v6", k, v) for k, v in V6_SHOTS.items()] + [("renders v6 piston accumulator", k, v) for k, v in V6P_SHOTS.items()] + \
            [("renders v3", "hero front", "v3-hero")]:      # the timeline's picture of version 3
        src = ROOT / folder / f"{shot}.png"
        if not src.exists():
            print("missing", folder, src.name)
            continue
        im = Image.open(src).convert("RGB")
        for w in WIDTHS.get(name, (800, 1600)):
            w2 = min(w, im.width)
            im.resize((w2, round(im.height * w2 / im.width)), Image.LANCZOS).save(out / f"{name}-{w}.webp", quality=84, method=6)
        print(f"{name}: {im.width} x {im.height}")
    # the parts list's small pictures
    icons = sorted((ROOT / "renders" / "icons").glob("*.png")) + sorted((ROOT / "renders v5" / "icons").glob("*.png"))
    (out / "icons").mkdir(exist_ok=True)
    for src in icons:
        im = Image.open(src).convert("RGB")
        for target in (128, 256, 1080):                             # 1080 = the enlarged view
            w = min(target, im.width)
            im.resize((w, w), Image.LANCZOS).save(out / "icons" / f"{src.stem}-{target}.webp", quality=86, method=6)
    print(f"icons: {len(icons)}")


if __name__ == "__main__":
    main()
