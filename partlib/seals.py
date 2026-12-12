"""Standard elastomer seals, modelled at nominal uncompressed size.

The torus is centred on the origin with its axis along Z. ID and cord section
are the supplier's standard designation, in mm.
"""
from build123d import Torus


def o_ring(inner_diameter, cord_section):
    """Return a standard O-ring; origin at its centre, axis Z, dimensions mm."""
    if inner_diameter <= 0 or cord_section <= 0:
        raise ValueError("O-ring dimensions must be positive")
    return Torus((inner_diameter + cord_section) / 2, cord_section / 2)
