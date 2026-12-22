"""Metric hardware numbers, so nobody types them from memory again. All in mm.

    from partlib import hardware
    m8 = hardware.metric("M8")
    m8.clearance("medium")   # 9.0
    m8.minor_d               # 6.647  (external thread root)

    half = hardware.unified("1/2-20")   # inch size: 19.05 across flats, 14.29 normal clearance hole

Sources: ISO 4017 (hex bolt), ISO 4032 (hex nut), ISO 273 (clearance holes),
ISO 261/724 (coarse pitch, basic profile). Inch sizes: ASME B18.2.1 (hex cap screw),
B18.2.2 (nuts), B18.2.8 (clearance holes), SAE flat washers.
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
    "M18": (18.0, 2.5,  27.0, 11.5, 15.8, 19.0, 20.0, 21.0),
    "M20": (20.0, 2.5,  30.0, 12.5, 18.0, 21.0, 22.0, 24.0),
    "M24": (24.0, 3.0,  36.0, 15.0, 21.5, 25.0, 26.0, 28.0),
}


def metric(name):
    """metric("M8") -> Metric. Raises KeyError with the known sizes if it is not in the table."""
    key = name.upper().replace(" ", "")
    if key not in _TABLE:
        raise KeyError(f"{name!r} is not in partlib.hardware; known sizes: {', '.join(_TABLE)}. "
                       "Add the row from the ISO tables rather than guessing.")
    return Metric(key, *_TABLE[key])


@dataclass(frozen=True)
class Unified:
    """Inch (Unified) hex hardware, in mm."""
    name: str
    d: float            # nominal (major) diameter
    tpi: float          # threads per inch
    hex_af: float       # hex across flats, cap screw head and nut (ASME B18.2.1 / B18.2.2)
    head_k: float       # hex cap screw head height
    nut_m: float        # finished hex nut height
    jam_m: float        # hex jam nut height
    lock_m: float       # nylon insert lock nut height (typical; makers differ a little)
    clr_close: float    # clearance hole, close fit (ASME B18.2.8)
    clr_normal: float   # clearance hole, normal fit
    washer_id: float    # SAE flat washer
    washer_od: float
    washer_t: float
    stress_mm2: float   # tensile stress area

    @property
    def pitch(self):
        return round(25.4 / self.tpi, 4)

    @property
    def hex_ac(self):
        return round(self.hex_af / 0.8660254, 3)


_UNIFIED = {
    #           d      tpi  AF      k      m       jam    lock   close  normal  washer id / od / t      As
    "1/2-20": (12.7,  20,  19.05,  7.94,  11.11,  7.94,  15.1,  13.49, 14.29,  13.49, 26.99, 2.41,  103.2),
}


def unified(name):
    """unified("1/2-20") -> Unified (inch hex cap screw, nuts and SAE washer, in mm)."""
    key = name.replace(" ", "").upper().replace("UNF", "").replace("UNC", "").strip("-")
    if key not in _UNIFIED:
        raise KeyError(f"{name!r} is not in partlib.hardware; known inch sizes: {', '.join(_UNIFIED)}. "
                       "Add the row from the ASME tables rather than guessing.")
    return Unified(key, *_UNIFIED[key])


@dataclass(frozen=True)
class ORing:
    """AS568 O-ring and the glands it goes in, in mm."""
    dash: str
    id: float           # inside diameter, free
    cs: float           # cross-section
    depth_dynamic: float    # radial gland depth for a sliding seal (Parker O-Ring Handbook; from memory, check before cutting)
    depth_static: float     # radial gland depth for a static radial seal (same source, same caution)
    groove_w: float     # groove width without back-up rings


_AS568 = {
    #        ID      CS    dynamic static width
    "224": (44.04, 3.53, 3.10,  2.84,  4.80),
    "232": (69.44, 3.53, 3.10,  2.84,  4.80),     # 2.734 x 0.139 in (size read on two makers' listings, 2026-12-22): 3.000 in bore
}


def o_ring(dash):
    """o_ring("224") -> ORing (AS568 size and gland figures, in mm)."""
    key = str(dash).replace("AS568", "").strip("- ")
    if key not in _AS568:
        raise KeyError(f"AS568-{key} is not in partlib.hardware; known: {', '.join(_AS568)}. Add the row from the standard.")
    return ORing(key, *_AS568[key])


@dataclass(frozen=True)
class InternalRing:
    """Internal (housing) retaining ring, basic tapered-section type with two lugs, in mm."""
    name: str
    housing_d: float    # the bore it goes in
    groove_d: float
    groove_w: float
    thickness: float
    free_d: float       # outside diameter before fitting
    lug_clear_d: float  # clear diameter inside the lugs when seated in the groove
    ring_load_n: float      # maker's allowable thrust on the ring itself (their safety factor included)
    groove_load_n: float    # maker's allowable thrust on a cold-rolled steel groove (their safety factor included)


_INTERNAL_RINGS = {
    # Rotor Clip HO series, from the G.L. Huyett specification sheet's row (inch figures x 25.4, lb x 4.448)
    #           bore   groove d  groove w  t      free d  lug clear  ring N   groove N
    "HO-200": (50.8,  53.90,    1.73,     1.575, 56.13,  41.66,     79010,   45815),
}


def internal_ring(name):
    """internal_ring("HO-200") -> InternalRing."""
    key = name.upper().strip()
    if key not in _INTERNAL_RINGS:
        raise KeyError(f"{name!r} is not in partlib.hardware; known: {', '.join(_INTERNAL_RINGS)}. Add the row from the maker's sheet.")
    return InternalRing(key, *_INTERNAL_RINGS[key])


# What this user's printer (Bambu P1S, 0.28 mm draft) does to drawn sizes. See LESSONS.md.
PRINT_HOLE_SHRINK = 0.27     # holes and pockets come out about this much smaller in diameter
PRINT_PEG_GROWTH = 0.05      # pegs come out about this much bigger
PRINT_FIT_PER_SIDE = 0.225   # starting clearance per side for a long slide-in or plug fit


def printed_hole(d):
    """Diameter to draw so a printed hole measures about `d`."""
    return round(d + PRINT_HOLE_SHRINK, 3)


@dataclass(frozen=True)
class Npt:
    """American taper pipe thread (NPT, ASME B1.20.1), in mm. Taper 1 in 16 on the diameter.
    Entered from memory (2026-12-17, the 3/4 row checked against a caliper reading of 26 mm OD):
    check against the standard before making anything that must seal at pressure."""
    name: str
    od: float           # D: outside diameter of the pipe
    tpi: float          # threads per inch
    e0: float           # pitch diameter at the small end of the male thread
    l1: float           # hand-tight engagement length
    l2: float           # effective thread length of the male thread

    @property
    def pitch(self):
        return 25.4 / self.tpi

    @property
    def thread_h(self):
        """Thread height (crest to root), 0.8 x pitch."""
        return 0.8 * self.pitch

    @property
    def e1(self):
        """Pitch diameter at the hand-tight plane (L1 from the male's small end)."""
        return self.e0 + self.l1 / 16

    def pitch_d_at(self, z):
        """Male pitch diameter z mm from its small end."""
        return self.e0 + z / 16


_NPT = {
    #        D       TPI    E0        L1       L2      (inches)
    "1/8": (0.405, 27,   0.36351, 0.1615, 0.2639),
    "1/4": (0.540, 18,   0.47739, 0.2278, 0.4018),
    "3/8": (0.675, 18,   0.61201, 0.2400, 0.4078),
    "1/2": (0.840, 14,   0.75843, 0.3200, 0.5337),
    "3/4": (1.050, 14,   0.96768, 0.3390, 0.5457),
    "1":   (1.315, 11.5, 1.21363, 0.4000, 0.6828),
}


def npt(name):
    """npt("3/4") -> Npt (taper pipe thread sizes in mm)."""
    key = name.replace(" ", "").upper().replace("NPT", "").strip("-")
    if key not in _NPT:
        raise KeyError(f"{name!r} is not in partlib.hardware; known NPT sizes: {', '.join(_NPT)}.")
    d, tpi, e0, l1, l2 = _NPT[key]
    return Npt(key, d * 25.4, tpi, e0 * 25.4, l1 * 25.4, l2 * 25.4)
