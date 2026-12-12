"""Metric hardware numbers, so nobody types them from memory again. All in mm.

    from partlib import hardware
    m8 = hardware.metric("M8")
    m8.clearance("medium")   # 9.0
    m8.minor_d               # 6.647  (external thread root)

Sources: ISO 4017 (hex bolt), ISO 4032 (hex nut), ISO 273 (clearance holes),
ISO 261/724 (coarse pitch, basic profile).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Metric:
    name: str
    d: float            # nominal (major) diameter
    pitch: float        # coarse pitch
    hex_af: float       # hex across flats, bolt head and nut
    head_k: float       # bolt head height
    nut_m: float        # nut height
    clr_close: float    # clearance hole, close fit (ISO 273 fine)
    clr_medium: float   # clearance hole, medium fit
    clr_coarse: float   # clearance hole, coarse fit

    @property
    def minor_d(self):
        """Root diameter of the external thread: d - 1.0825 * pitch."""
        return round(self.d - 1.082532 * self.pitch, 3)

    @property
    def pitch_d(self):
        return round(self.d - 0.649519 * self.pitch, 3)

    @property
    def hex_ac(self):
        """Hex across corners."""
        return round(self.hex_af / 0.8660254, 3)

    def clearance(self, fit="medium"):
        return {"close": self.clr_close, "medium": self.clr_medium, "coarse": self.clr_coarse}[fit]


_TABLE = {
    #        d    pitch  AF    k     m    close medium coarse
    "M3":  (3.0,  0.5,   5.5,  2.0,  2.4,  3.2,  3.4,  3.6),
    "M4":  (4.0,  0.7,   7.0,  2.8,  3.2,  4.3,  4.5,  4.8),
    "M5":  (5.0,  0.8,   8.0,  3.5,  4.7,  5.3,  5.5,  5.8),
    "M6":  (6.0,  1.0,  10.0,  4.0,  5.2,  6.4,  6.6,  7.0),
    "M8":  (8.0,  1.25, 13.0,  5.3,  6.8,  8.4,  9.0, 10.0),
    "M10": (10.0, 1.5,  16.0,  6.4,  8.4, 10.5, 11.0, 12.0),
    "M12": (12.0, 1.75, 18.0,  7.5, 10.8, 13.0, 13.5, 14.5),
    "M14": (14.0, 2.0,  21.0,  8.8, 12.8, 15.0, 15.5, 16.5),
    "M16": (16.0, 2.0,  24.0, 10.0, 14.8, 17.0, 17.5, 18.5),
    "M20": (20.0, 2.5,  30.0, 12.5, 18.0, 21.0, 22.0, 24.0),
}


def metric(name):
    """metric("M8") -> Metric. Raises KeyError with the known sizes if it is not in the table."""
    key = name.upper().replace(" ", "")
    if key not in _TABLE:
        raise KeyError(f"{name!r} is not in partlib.hardware; known sizes: {', '.join(_TABLE)}. "
                       "Add the row from the ISO tables rather than guessing.")
    return Metric(key, *_TABLE[key])


# What this user's printer (Bambu P1S, 0.28 mm draft) does to drawn sizes. See LESSONS.md.
PRINT_HOLE_SHRINK = 0.27     # holes and pockets come out about this much smaller in diameter
PRINT_PEG_GROWTH = 0.05      # pegs come out about this much bigger
PRINT_FIT_PER_SIDE = 0.225   # starting clearance per side for a long slide-in or plug fit


def printed_hole(d):
    """Diameter to draw so a printed hole measures about `d`."""
    return round(d + PRINT_HOLE_SHRINK, 3)
