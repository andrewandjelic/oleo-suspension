"""Copy the renders into the page as WebP at the widths the page asks for.

    python oleo_suspension/tools/web_images.py            every picture
    python oleo_suspension/tools/web_images.py v6r        only the pictures whose page name starts with "v6r"

Reads renders/<shot>.png (blender/photo_scene.py), writes web/img/<name>-<width>.webp, and the parts
list's pictures renders/icons/<part>.png as web/img/icons/<part>-128.webp, -256.webp and -1080.webp (the enlarged view).
"""
import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = {"hero front": "hero", "strut front": "strut", "top mount": "top-mount", "seal head": "seal-head",
         "accumulator": "accumulator", "cutaway": "cutaway", "cutaway piston": "cutaway-piston",
         "cutaway seal head": "cutaway-seal-head", "cutaway accumulator": "cutaway-accumulator", "exploded": "exploded",
         "exploded piston": "exploded-piston", "flat lay": "flat-lay", "gas in rod top": "gas-in-rod"}
WIDTHS = {"exploded": (800, 1600, 3200), "pro-exploded": (800, 1600, 3200), "v6-exploded": (800, 1600, 3200),
          "v6r-exploded": (800, 1600, 3200),
          "v7-exploded": (800, 1600, 3200), "v7r-exploded": (800, 1600, 3200),
          "v8-exploded": (800, 1600, 3200), "v8r-exploded": (800, 1600, 3200)}
# version 6's shots, from "renders v6" and, for the piston accumulator, "renders v6 piston accumulator"
V6_SHOTS = {"hero front": "v6-hero", "cutaway": "v6-cutaway", "exploded": "v6-exploded", "valve block": "v6-valve-block",
            "cutaway block": "v6-cutaway-block", "exploded block": "v6-exploded-block", "cutaway seal head": "v6-cutaway-seal-head",
            "cutaway piston": "v6-cutaway-piston", "top mount": "v6-top-mount", "accumulator": "v6-accumulator"}
V6P_SHOTS = {"cutaway accumulator": "v6p-cutaway-accumulator"}
# version 6's rear strut, from "renders v6 rear" and "renders v6 rear piston accumulator" (photo_scene.py -- --version v6 --rear)
V6R_SHOTS = {"hero rear": "v6r-hero", "strut rear": "v6r-strut", "top mount": "v6r-top-mount", "eye cap": "v6r-eye-cap",
             "cutaway": "v6r-cutaway", "cutaway eye cap": "v6r-cutaway-eye-cap", "cutaway piston": "v6r-cutaway-piston",
             "cutaway seal head": "v6r-cutaway-seal-head", "exploded": "v6r-exploded"}
V6RP_SHOTS = {"hero rear": "v6rp-hero"}
# version 7, front and rear (photo_scene.py -- --version v7 [--rear])
V7_SHOTS = {"hero front": "v7-hero", "strut front": "v7-strut", "top mount": "v7-top-mount", "bottle": "v7-bottle",
            "cutaway": "v7-cutaway", "cutaway bottle": "v7-cutaway-bottle", "cutaway valve": "v7-cutaway-valve", "exploded": "v7-exploded"}
# version 8, front and rear: the same shots as version 7
V8_SHOTS = {k: v.replace("v7-", "v8-") for k, v in V7_SHOTS.items()}
V7R_SHOTS = {"hero rear": "v7r-hero", "strut rear": "v7r-strut", "top mount": "v7r-top-mount", "bottle": "v7r-bottle",
             "cutaway": "v7r-cutaway", "cutaway bottle": "v7r-cutaway-bottle", "exploded": "v7r-exploded"}
# the Pro's own shots, from "renders v5" (blender/photo_scene.py -- --version v5)
PRO_SHOTS = {"hero front": "pro-hero", "strut front": "pro-strut", "valve block": "pro-valve-block", "cutaway block": "pro-cutaway-block",
             "exploded block": "pro-exploded-block", "cutaway": "pro-cutaway", "exploded": "pro-exploded"}


ONLY = sys.argv[1] if len(sys.argv) > 1 else ""      # a page-name prefix: convert only those pictures, and no icons


def main():
    out = ROOT / "web" / "img"
    out.mkdir(parents=True, exist_ok=True)
    for folder, shot, name in [("renders", k, v) for k, v in SHOTS.items()] + [("renders v5", k, v) for k, v in PRO_SHOTS.items()] + \
            [("renders v6", k, v) for k, v in V6_SHOTS.items()] + [("renders v6 piston accumulator", k, v) for k, v in V6P_SHOTS.items()] + \
            [("renders v6 rear", k, v) for k, v in V6R_SHOTS.items()] + \
            [("renders v6 rear piston accumulator", k, v) for k, v in V6RP_SHOTS.items()] + \
            [("renders v8", k, v) for k, v in V8_SHOTS.items()] + [("renders v8 rear", k, v.replace("v7r-", "v8r-")) for k, v in V7R_SHOTS.items()] + \
            [("renders v7", k, v) for k, v in V7_SHOTS.items()] + [("renders v7 rear", k, v) for k, v in V7R_SHOTS.items()] + \
            [("renders v3", "hero front", "v3-hero")]:      # the timeline's picture of version 3
        if ONLY and not name.startswith(ONLY):
            continue
        src = ROOT / folder / f"{shot}.png"
        if not src.exists():
            print("missing", folder, src.name)
            continue
        im = Image.open(src).convert("RGB")
        for w in WIDTHS.get(name, (800, 1600)):
            w2 = min(w, im.width)
            im.resize((w2, round(im.height * w2 / im.width)), Image.LANCZOS).save(out / f"{name}-{w}.webp", quality=84, method=6)
        print(f"{name}: {im.width} x {im.height}")
    if ONLY:
        return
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
