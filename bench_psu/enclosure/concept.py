"""Estimated v0.1 3D concept model for bench-psu (shared bench instrument family).

Run from enclosure/:
  /path/to/.venv/bin/python concept.py
Exports: out/bench_psu_v0.1.step
"""
from pathlib import Path
from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Circle, Cylinder, extrude,
    Locations, Mode, Plane, Polygon, Rectangle, chamfer, export_step, fillet,
)

W, D, H = 185.0, 210.0, 88.0
SLANT_DX = 18.0  # ~15 deg front bezel lean


def _base_shell(w=W, d=D, h=H, lean=SLANT_DX):
    """Create the angled desktop enclosure shell centered in X, Y from 0..d, Z from 0..h."""
    # Side profile in YZ plane extruded along X: front face tilts back by `lean` mm
    pts = [(0.0, 4.0), (d, 4.0), (d, h), (lean, h)]
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ):
            Polygon(*pts, align=None)
        extrude(amount=w / 2, both=True)
        fillet(bp.edges().filter_by(Axis.X), radius=3.5)
        chamfer(bp.edges().filter_by(Axis.Z), length=1.5)
    return bp.part


def _bezel_plane(d=D, h=H, lean=SLANT_DX):
    """Plane flush with the slanted front face, origin at front-bottom-center."""
    import math
    ang = math.degrees(math.atan2(lean, h - 4.0))
    # Normal pointing out-front (-Y, +Z tilted)
    p = Plane(origin=(0, lean / 2, (h + 4.0) / 2), x_dir=(1, 0, 0),
              z_dir=(0, -math.cos(math.radians(ang)), math.sin(math.radians(ang))))
    return p


def build():
    parts = []
    body = _base_shell()

    # Recessed front panel insert
    fp = _bezel_plane()
    with BuildPart() as bezel_bp:
        with BuildSketch(fp):
            Rectangle(170.0, 74.0)
        extrude(amount=1.8)
    parts.append((body, "body", (0.19, 0.21, 0.24)))
    parts.append((bezel_bp.part, "bezel", (0.26, 0.29, 0.34)))

    # Rubber feet (4 corners)
    with BuildPart() as feet_bp:
        with Locations([(-W/2+16, 20, 0), (W/2-16, 20, 0), (-W/2+16, D-18, 0), (W/2-16, D-18, 0)]):
            Cylinder(radius=8.0, height=4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    parts.append((feet_bp.part, "feet", (0.08, 0.08, 0.09)))

    # Shared 3.5" 480x320 IPS TFT (left-upper on bezel)
    with BuildPart() as glass_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(-33.0, 6.0)]):
                Rectangle(85.0, 55.5)
        extrude(amount=1.5)
    parts.append((glass_bp.part, "tft_glass", (0.06, 0.07, 0.09)))

    with BuildPart() as lcd_bp:
        with BuildSketch(fp.offset(3.35)):
            with Locations([(-33.0, 6.0)]):
                Rectangle(73.4, 49.0)
        extrude(amount=0.4)
    parts.append((lcd_bp.part, "tft_active", (0.10, 0.24, 0.38)))

    # Dual EC11 aluminum knobs (right side)
    for idx, (kx, ky) in enumerate([(34.0, 18.0), (64.0, 18.0)]):
        with BuildPart() as knob_bp:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(kx, ky)]):
                    Circle(9.5)
            extrude(amount=14.0)
            chamfer(knob_bp.edges().sort_by(Axis.Z)[-1:], length=1.2)
        parts.append((knob_bp.part, f"knob_{idx}", (0.76, 0.79, 0.83)))

    # 6 tactile keys (3 below TFT/knobs, 3 beside)
    key_locs = [(26.0, -3.0), (43.0, -3.0), (60.0, -3.0), (26.0, -15.0), (43.0, -15.0), (60.0, -15.0)]
    for idx, (kx, ky) in enumerate(key_locs):
        col = (0.85, 0.32, 0.18) if idx == 5 else (0.38, 0.42, 0.47)
        with BuildPart() as key_bp:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(kx, ky)]):
                    Rectangle(11.0, 7.0)
            extrude(amount=3.5)
        parts.append((key_bp.part, f"key_{idx}", col))

    # 4x 4mm banana jacks (19.05 mm pitch, bottom-left/center) + USB-C PD 140W port
    jack_specs = [(-58.0, -28.0, (0.82, 0.16, 0.16)), (-38.95, -28.0, (0.12, 0.12, 0.14)),
                  (-19.9, -28.0, (0.85, 0.68, 0.14)), (-0.85, -28.0, (0.16, 0.45, 0.82))]
    for idx, (jx, jy, jcol) in enumerate(jack_specs):
        with BuildPart() as j_bp:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(jx, jy)]):
                    Circle(5.8)
            extrude(amount=11.0)
        parts.append((j_bp.part, f"banana_{idx}", jcol))

    # Front USB-C PD 140W socket
    with BuildPart() as pd_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(22.0, -28.0)]):
                Rectangle(9.6, 4.0)
        extrude(amount=2.2)
    parts.append((pd_bp.part, "usbc_pd", (0.72, 0.75, 0.78)))

    # Rear panel features (IEC C14, switch, fan grille, isolated USB-C, PE lug)
    rp = Plane(origin=(0, D, H / 2 + 2), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    with BuildPart() as iec_bp:
        with BuildSketch(rp):
            with Locations([(-58.0, -10.0)]):
                Rectangle(30.0, 22.0)
        extrude(amount=4.0)
    parts.append((iec_bp.part, "rear_iec", (0.10, 0.11, 0.13)))

    with BuildPart() as fan_bp:
        with BuildSketch(rp):
            with Locations([(10.0, 0.0)]):
                Circle(27.0)
        extrude(amount=2.0)
    parts.append((fan_bp.part, "rear_fan", (0.13, 0.14, 0.16)))

    with BuildPart() as r_usb_bp:
        with BuildSketch(rp):
            with Locations([(58.0, -12.0)]):
                Rectangle(10.0, 4.2)
        extrude(amount=2.5)
    parts.append((r_usb_bp.part, "rear_usbc", (0.72, 0.75, 0.78)))

    with BuildPart() as pe_bp:
        with BuildSketch(rp):
            with Locations([(-58.0, 14.0)]):
                Circle(4.5)
        extrude(amount=8.0)
    parts.append((pe_bp.part, "rear_pe", (0.85, 0.70, 0.20)))

    return parts


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent / "out"
    out_dir.mkdir(exist_ok=True)
    parts = build()
    from build123d import Compound
    comp = Compound(children=[p[0] for p in parts])
    export_step(comp, str(out_dir / "bench_psu_v0.1.step"))
    print("Exported", out_dir / "bench_psu_v0.1.step")
