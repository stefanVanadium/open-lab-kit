"""Multimeter module housing, v0.2 (2 units), from the shared module housing model.

Run: enclosure/.venv/bin/python concept.py
Out: out/multimeter_v0.2.step

The shell, the coupling sites, the rear fan/USB-C/RP-SMA and the air slots come from
`module_housing/housing.py`; this file only adds the multimeter front panel:
4.0" 480x480 display window, 2 x EC11, 8 keys, 4 x 4 mm jacks (lay-out from
`module_housing/screens.py`, display choice B, 2 units).
"""
from __future__ import annotations

import sys
from pathlib import Path

from build123d import Box, Cylinder, Pos, Rot, Compound, export_step

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "module_housing"))
import housing as h  # noqa: E402

OUT = HERE / "out"

# Front-panel layout, mm from the left edge and from the floor (panel 219 x 89).
DISPLAY = (4.0, 81.0, 4.5, 84.5)          # x0, x1, z0, z1 (77 x 80 window, 4.0" 480x480)
KNOBS = ((94.0, 74.0), (116.0, 74.0))     # EC11 shaft centres, 14 mm hole
KEYS_X0, KEY_W, KEY_H, KEY_Z = 87.0, 12.0, 8.0, 36.0
KEYS_PITCH, KEYS = 15.0, 8
JACKS_X0, JACK_PITCH, JACK_Z, JACK_D = 93.0, 19.05, 14.0, 12.0


def cyl_y(x: float, z: float, d: float):
    """Cylinder through the front wall (wall: y 0..WALL), axis along Y."""
    return Pos(x, h.WALL / 2, z) * Rot(X=90) * Cylinder(d / 2, h.WALL + 1.0)


def box_y(x0: float, x1: float, z0: float, z1: float):
    return Pos((x0 + x1) / 2, h.WALL / 2, (z0 + z1) / 2) * Box(x1 - x0, h.WALL + 1.0, z1 - z0)


def build():
    body = h.shell(2, front_window=DISPLAY, slot_z=(4.0, 7.0))  # slots below the 4 mm jack row (jacks at y=14)
    for x, z in KNOBS:
        body -= cyl_y(x, z, 14.0)
    for i in range(KEYS):
        x = KEYS_X0 + i * KEYS_PITCH
        body -= box_y(x, x + KEY_W, KEY_Z, KEY_Z + KEY_H)
    for i in range(4):
        body -= cyl_y(JACKS_X0 + i * JACK_PITCH, JACK_Z, JACK_D)
    return body


def main():
    OUT.mkdir(exist_ok=True)
    shell = build()
    export_step(Compound(children=[shell], label="multimeter_2u_shell"), str(OUT / "multimeter_v0.2.step"))
    bb = shell.bounding_box()
    print(f"multimeter v0.2: {bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm, "
          f"volume {shell.volume / 1e3:.0f} cm3")
    print(f"wrote {OUT / 'multimeter_v0.2.step'}")


if __name__ == "__main__":
    main()
