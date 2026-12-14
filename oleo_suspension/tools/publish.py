"""Copy the project into its GitHub repo folder and, when asked, commit and push it.

    python oleo_suspension/tools/publish.py                    # copy only: nothing is committed or pushed
    python oleo_suspension/tools/publish.py --push -m "what changed"

The repo folder ($OLEO_REPO, default D:/Coding Projects/oleo-suspension) is a published copy of this folder.
GitHub Pages serves its web/ folder; andrewandjelic.com/oleo/ would show that through a Netlify proxy rule,
like the 300Tdi page.

This script owns three folders of the repo and makes them match this project exactly:
    oleo_suspension/   the generators, layout and finish tables, Blender scene, label textures, notes
    partlib/           the shared part library the generators use
    web/               the page: viewer, calculator, bench, parts list, model and pictures
Everything else in the repo (README.md, LICENSE, media/, .github/, requirements.txt) is edited in the repo.

Left out: model files (STL, STEP; rebuilt by running the generators), full-size renders, the .blend,
the owner's reference photos and pictures saved from other sites (oleo_suspension/reference/photos), caches.
"""
import argparse
import fnmatch
import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECT = ROOT.parent
REPO = pathlib.Path(os.environ.get("OLEO_REPO", "D:/Coding Projects/oleo-suspension"))
KEEP = ["*.py", "*.md", "*.json", "*.txt", "*.csv", "*.mjs"]
SKIP_DIRS = {"__pycache__", "photos", "renders", "web", ".pytest_cache", "inbox", "sim", "v6", "drafts"}
# sim (the deeper model) and v6 (the corrected design) are not published yet; drafts holds private writing
TEXTURES = ROOT / "blender" / "textures"
# Words that must never reach a public repo (personal details, local paths): the 300Tdi project's list.
PRIVATE_FILE = PROJECT / "engine_300tdi" / "tools" / ".private_words"
TEXT = {".py", ".md", ".json", ".txt", ".csv", ".html", ".js", ".mjs", ".css", ".yml"}


def mirror(src, dst, wanted):
    """Make dst hold exactly the wanted files of src. Returns (copied, removed)."""
    want = {f.relative_to(src) for f in src.rglob("*") if f.is_file() and wanted(f.relative_to(src))}
    copied = removed = 0
    for rel in sorted(want):
        a, b = src / rel, dst / rel
        if not b.exists() or a.stat().st_size != b.stat().st_size or a.read_bytes() != b.read_bytes():
            b.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(a, b)
            copied += 1
    if dst.exists():
        for f in sorted(dst.rglob("*"), reverse=True):
            if f.is_file() and f.relative_to(dst) not in want:
                f.unlink()
                removed += 1
            elif f.is_dir() and not any(f.iterdir()):
                f.rmdir()
    return copied, removed


def code(rel):
    if rel.parts[:2] == ("blender", "textures") and " v6" in rel.stem:
        return False                                  # v6's labels wait with v6
    if any(p in SKIP_DIRS or p.startswith("renders") for p in rel.parts[:-1]):
        return rel.parts[:2] == ("blender", "textures") and rel.suffix == ".png"
    return any(fnmatch.fnmatch(rel.name, k) for k in KEEP) or (rel.parts[:2] == ("blender", "textures") and rel.suffix == ".png")


def check_private(folders):
    if not PRIVATE_FILE.exists():
        sys.exit(f"{PRIVATE_FILE} is missing: make it (one private word per line) before publishing")
    words = [w.strip() for w in PRIVATE_FILE.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")]
    bad = []
    for folder in folders:
        for f in ([folder] if folder.is_file() else folder.rglob("*")):
            if f.is_file() and f.suffix in TEXT and "lib" not in f.parts[len(folder.parts):]:
                text = f.read_text(encoding="utf-8", errors="ignore")
                bad += [f"{f}: a private word" for w in words if w in text]
    return bad


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=check).stdout.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true", help="commit and push after copying")
    ap.add_argument("-m", "--message")
    args = ap.parse_args()
    if not REPO.exists():
        sys.exit(f"{REPO} does not exist")
    for name, src, wanted in (("oleo_suspension", ROOT, code),
                              ("partlib", PROJECT / "partlib", lambda rel: "__pycache__" not in rel.parts and rel.suffix in {".py", ".md"}),
                              ("web", ROOT / "web", lambda rel: "__pycache__" not in rel.parts)):
        copied, removed = mirror(src, REPO / name, wanted)
        print(f"{name}: {copied} copied, {removed} removed")
    bad = check_private([REPO / "oleo_suspension", REPO / "partlib", REPO / "web"] + [f for f in [REPO / "README.md"] if f.exists()])
    if bad:
        print("\n".join(sorted(set(bad))))
        sys.exit("PROBLEM private words found: nothing committed")
    print("private-word check: clean")
    if not args.push:
        print("copied only (no --push): nothing committed, nothing pushed")
        return
    if not args.message:
        sys.exit("--push needs -m")
    git("add", "-A")
    if not git("status", "--porcelain"):
        print("nothing changed")
        return
    git("commit", "-m", args.message + "\n\nCo-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>")
    git("push")
    print("pushed", git("rev-parse", "--short", "HEAD"))


if __name__ == "__main__":
    main()
