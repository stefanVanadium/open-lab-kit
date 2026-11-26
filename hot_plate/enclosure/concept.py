"""Estimated v0.1 3D concept model for hot-plate (150x150 mm aluminum reflow plate + slanted UI).

Run: python concept.py -> out/hot_plate_v0.1.step
"""
import math
from pathlib import Path
from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Circle, Compound, Cylinder, extrude,
    Locations, Plane, Polygon, Rectangle, chamfer, export_step, fillet,
)

W, D, H = 185.0, 215.0, 68.0
HERO_DX = 152.0
HERO_CAM_Y = -780.0


def build():
    parts = []
    # Lower base chassis + angled front UI console
    pts = [(0.0, 4.0), (D, 4.0), (D, 48.0), (52.0, 48.0), (14.0, 56.0)]
    with BuildPart() as body_bp:
        with BuildSketch(Plane.YZ):
            Polygon(*pts, align=None)
        extrude(amount=W / 2, both=True)
        fillet(body_bp.edges().filter_by(Axis.X), radius=3.0)
    parts.append((body_bp.part, "body", (0.19, 0.21, 0.24)))

    # Rubber feet
    with BuildPart() as feet_bp:
        with Locations([(-W/2+16, 20, 0), (W/2-16, 20, 0), (-W/2+16, D-18, 0), (W/2-16, D-18, 0)]):
            Cylinder(radius=8.0, height=4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    parts.append((feet_bp.part, "feet", (0.08, 0.08, 0.09)))

    # 4 ceramic standoffs + 150x150x10 mm brushed aluminum hot plate
    px_cy = 130.0
    with BuildPart() as st_bp:
        with Locations([(-58, px_cy-58, 48), (58, px_cy-58, 48), (-58, px_cy+58, 48), (58, px_cy+58, 48)]):
            Cylinder(radius=5.0, height=10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    parts.append((st_bp.part, "standoffs", (0.86, 0.84, 0.80)))

    with BuildPart() as plate_bp:
        with Locations([(0, px_cy, 58.0)]):
            Box(150.0, 150.0, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
            chamfer(plate_bp.edges().filter_by(Axis.Z), length=2.0)
    parts.append((plate_bp.part, "plate_alu", (0.76, 0.78, 0.82)))

    # Stainless thermal baffle between hot plate and front TFT
    with BuildPart() as baf_bp:
        with Locations([(0, 50.0, 48.0)]):
            Box(162.0, 2.0, 18.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    parts.append((baf_bp.part, "steel_baffle", (0.65, 0.68, 0.72)))

    # Slanted front panel (TFT + 1x EC11 + 4 keys)
    ang = math.degrees(math.atan2(14.0, 52.0))
    fp = Plane(origin=(0, 7.0, 30.0), x_dir=(1, 0, 0),
               z_dir=(0, -math.cos(math.radians(ang)), math.sin(math.radians(ang))))
    with BuildPart() as bezel_bp:
        with BuildSketch(fp):
            Rectangle(168.0, 46.0)
        extrude(amount=1.6)
    with BuildPart() as glass_bp:
        with BuildSketch(fp.offset(1.6)):
            with Locations([(-32.0, 0.0)]):
                Rectangle(80.0, 42.0)
        extrude(amount=1.4)
    with BuildPart() as lcd_bp:
        with BuildSketch(fp.offset(3.05)):
            with Locations([(-32.0, 0.0)]):
                Rectangle(70.0, 36.0)
        extrude(amount=0.4)
    parts.append((bezel_bp.part, "bezel", (0.26, 0.29, 0.34)))
    parts.append((glass_bp.part, "tft_glass", (0.06, 0.07, 0.09)))
    parts.append((lcd_bp.part, "tft_active", (0.28, 0.14, 0.10)))

    with BuildPart() as kb:
        with BuildSketch(fp.offset(1.6)):
            with Locations([(36.0, 4.0)]):
                Circle(9.0)
        extrude(amount=12.0)
    parts.append((kb.part, "knob_0", (0.76, 0.79, 0.83)))

    for idx, kx in enumerate([24.0, 40.0, 56.0, 70.0]):
        col = (0.85, 0.32, 0.18) if idx == 3 else (0.38, 0.42, 0.47)
        with BuildPart() as key_bp:
            with BuildSketch(fp.offset(1.6)):
                with Locations([(kx, -14.0)]):
                    Rectangle(10.0, 6.0)
            extrude(amount=3.0)
        parts.append((key_bp.part, f"key_{idx}", col))

    # Rear IEC C14 + PE + fan + isolated USB-C
    rp = Plane(origin=(0, D, 26.0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    with BuildPart() as iec_bp:
        with BuildSketch(rp):
            with Locations([(-56.0, -2.0)]):
                Rectangle(30.0, 22.0)
        extrude(amount=4.0)
    with BuildPart() as pe_bp:
        with BuildSketch(rp):
            with Locations([(-56.0, 14.0)]):
                Circle(4.0)
        extrude(amount=7.0)
    with BuildPart() as rusb_bp:
        with BuildSketch(rp):
            with Locations([(56.0, -4.0)]):
                Rectangle(10.0, 4.2)
        extrude(amount=2.5)
    parts.append((iec_bp.part, "rear_iec", (0.10, 0.11, 0.13)))
    parts.append((pe_bp.part, "rear_pe", (0.85, 0.70, 0.20)))
    parts.append((rusb_bp.part, "rear_usbc", (0.72, 0.75, 0.78)))
    return parts


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent / "out"
    out_dir.mkdir(exist_ok=True)
    parts = build()
    export_step(Compound(children=[p[0] for p in parts]), str(out_dir / "hot_plate_v0.1.step"))
    print("Exported", out_dir / "hot_plate_v0.1.step")
