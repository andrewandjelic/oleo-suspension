"""partlib: the shared building blocks for Python-generated parts in this project.

Read partlib/README.md before writing a part generator, and partlib/LESSONS.md before designing
anything that will be printed. Reuse what is here; when you write something reusable that is not
here yet, add it (with a docstring and a line in the README) instead of leaving it in one script.

Use from a generator script anywhere in the project:

    import pathlib, sys
    sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
    from build123d import *
    from partlib import export, fasteners, features, hardware
"""
from . import hardware  # noqa: F401  (no heavy imports)

__all__ = ["cad", "export", "fasteners", "features", "hardware"]


def __getattr__(name):
    # cad and export need gmsh; load them only when asked for
    if name in ("cad", "export", "fasteners", "features"):
        import importlib
        return importlib.import_module("." + name, __name__)
    raise AttributeError(name)
