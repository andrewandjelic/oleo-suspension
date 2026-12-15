"""Latest render of every view as a full-size JPEG in "renders share", named and dated so a photo album
shows them in order (Basic, Pro, version 6, version 6 with the piston tube).

    python tools/share_export.py ["folder/shot|folder/shot"]   # optional: views to hold back

Only pictures newer than their last export are written, so a second run lists just what to add to the album."""
import pathlib, sys, datetime
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "renders share"; OUT.mkdir(exist_ok=True)
SETS = [
 ("Basic", "renders", ["hero front", "strut front", "cutaway", "exploded", "top mount", "accumulator", "cutaway accumulator",
                       "seal head", "cutaway seal head", "cutaway piston", "exploded piston", "flat lay", "gas in rod top"]),
 ("Pro", "renders v5", ["hero front", "strut front", "cutaway", "exploded", "top mount", "accumulator", "valve block", "cutaway block", "exploded block"]),
 ("Version 6", "renders v6", ["hero front", "strut front", "cutaway", "exploded", "top mount", "valve block", "cutaway block", "cutaway block top",
                              "exploded block", "accumulator", "cutaway accumulator", "seal head", "cutaway seal head", "cutaway piston",
                              "exploded piston", "flat lay"]),
 ("Version 6 piston tube", "renders v6 piston accumulator", ["hero front", "strut front", "cutaway", "exploded", "accumulator", "cutaway accumulator"]),
]
HOLD = set(sys.argv[1].split("|")) if len(sys.argv) > 1 and sys.argv[1] else set()   # "folder/shot" still showing the old hoses
t0 = datetime.datetime(2026, 12, 14, 12, 0, 0); k = 0; made = []
for label, folder, shots in SETS:
    for i, shot in enumerate(shots, 1):
        k += 1
        src = ROOT / folder / f"{shot}.png"
        dst = OUT / f"{label} {i:02d} {shot}.jpg"
        if f"{folder}/{shot}" in HOLD or not src.exists():
            continue
        if dst.exists() and dst.stat().st_mtime > src.stat().st_mtime:
            continue
        im = Image.open(src).convert("RGB")
        ex = Image.Exif(); stamp = (t0 + datetime.timedelta(minutes=k)).strftime("%Y:%m:%d %H:%M:%S")
        ex[0x0132] = stamp; ex[0x010E] = f"Oleo-pneumatic strut, {label}: {shot}"
        ifd = ex.get_ifd(0x8769); ifd[0x9003] = stamp; ifd[0x9004] = stamp
        im.save(dst, quality=92, subsampling=0, exif=ex)
        made.append(dst.name)
print(len(made), "written"); [print(" ", m) for m in made]
