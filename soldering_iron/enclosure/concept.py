"""Estimated v0.1 3D concept model for soldering-iron (station + sleep stand + C245 handpiece).

Run: python concept.py -> out/soldering_iron_v0.1.step
"""
import math
from pathlib import Path
from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Circle, Compound, Cylinder, extrude,
    Locations, Plane, Polygon, Rectangle, chamfer, export_step, fillet,
)

W, D, H = 185.0, 165.0, 88.0
SLANT_DX = 18.0
HERO_DX = 168.0
HERO_CAM_Y = -830.0


def _bezel_plane():
    ang = math.degrees(math.atan2(SLANT_DX, H - 4.0))
    return Plane(origin=(0, SLANT_DX / 2, (H + 4.0) / 2), x_dir=(1, 0, 0),
                 z_dir=(0, -math.cos(math.radians(ang)), math.sin(math.radians(ang))))


def build():
    parts = []
    pts = [(0.0, 4.0), (D, 4.0), (D, H), (SLANT_DX, H)]
    with BuildPart() as body_bp:
        with BuildSketch(Plane.YZ):
            Polygon(*pts, align=None)
        extrude(amount=W / 2, both=True)
        fillet(body_bp.edges().filter_by(Axis.X), radius=3.5)
        chamfer(body_bp.edges().filter_by(Axis.Z), length=1.5)
    parts.append((body_bp.part, "body", (0.19, 0.21, 0.24)))

    fp = _bezel_plane()
    with BuildPart() as bezel_bp:
        with BuildSketch(fp):
            Rectangle(170.0, 74.0)
        extrude(amount=1.8)
    with BuildPart() as glass_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(-33.0, 6.5)]):
                Rectangle(85.0, 55.5)
        extrude(amount=1.5)
    with BuildPart() as lcd_bp:
        with BuildSketch(fp.offset(3.35)):
            with Locations([(-33.0, 6.5)]):
                Rectangle(73.4, 49.0)
        extrude(amount=0.4)
    parts.append((bezel_bp.part, "bezel", (0.26, 0.29, 0.34)))
    parts.append((glass_bp.part, "tft_glass", (0.06, 0.07, 0.09)))
    parts.append((lcd_bp.part, "tft_active", (0.10, 0.26, 0.32)))

    with BuildPart() as kb:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(48.0, 18.0)]):
                Circle(10.5)
        extrude(amount=14.0)
    parts.append((kb.part, "knob_0", (0.76, 0.79, 0.83)))

    for idx, kx in enumerate([24.0, 40.0, 56.0, 70.0]):
        col = (0.85, 0.32, 0.18) if idx == 3 else (0.38, 0.42, 0.47)
        with BuildPart() as key_bp:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(kx, -6.0)]):
                    Rectangle(10.5, 6.5)
            extrude(amount=3.5)
        parts.append((key_bp.part, f"key_{idx}", col))

    # GX12-5 socket + 3.5mm sleep jack + green 4mm ESD jack
    with BuildPart() as gx_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(32.0, -25.0)]):
                Circle(7.5)
        extrude(amount=10.0)
    with BuildPart() as sl_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(52.0, -25.0)]):
                Circle(3.5)
        extrude(amount=4.0)
    with BuildPart() as esd_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(68.0, -25.0)]):
                Circle(5.5)
        extrude(amount=10.0)
    parts.append((gx_bp.part, "gx12", (0.78, 0.80, 0.84)))
    parts.append((sl_bp.part, "sleep_jack", (0.14, 0.15, 0.18)))
    parts.append((esd_bp.part, "esd_jack", (0.18, 0.65, 0.32)))

    # Side compact sleep stand + stylized C245 handpiece
    sx = W / 2 + 42.0
    with BuildPart() as st_bp:
        with Locations([(sx, 75.0, 0.0)]):
            Box(58.0, 88.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as cup_bp:
        with Locations([(sx, 68.0, 12.0)]):
            Cylinder(radius=14.0, height=28.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    parts.append((st_bp.part, "stand_base", (0.19, 0.21, 0.24)))
    parts.append((cup_bp.part, "stand_cup", (0.76, 0.79, 0.83)))

    iron_p = Plane(origin=(sx, 68.0, 32.0), x_dir=(1, 0, 0), z_dir=(0, -0.45, 0.893))
    with BuildPart() as ih_bp:
        with BuildSketch(iron_p.offset(24.0)):
            Circle(6.2)
        extrude(amount=96.0)
    with BuildPart() as it_bp:
        with BuildSketch(iron_p):
            Circle(2.6)
        extrude(amount=26.0)
    parts.append((ih_bp.part, "iron_handle", (0.14, 0.28, 0.44)))
    parts.append((it_bp.part, "iron_tip", (0.80, 0.82, 0.86)))

    rp = Plane(origin=(0, D, H / 2 + 2), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    with BuildPart() as iec_bp:
        with BuildSketch(rp):
            with Locations([(-56.0, -10.0)]):
                Rectangle(30.0, 22.0)
        extrude(amount=4.0)
    with BuildPart() as pe_bp:
        with BuildSketch(rp):
            with Locations([(-56.0, 14.0)]):
                Circle(4.5)
        extrude(amount=8.0)
    with BuildPart() as pd_bp:
        with BuildSketch(rp):
            with Locations([(38.0, -12.0)]):
                Rectangle(10.0, 4.2)
        extrude(amount=2.5)
    with BuildPart() as rusb_bp:
        with BuildSketch(rp):
            with Locations([(58.0, -12.0)]):
                Rectangle(10.0, 4.2)
        extrude(amount=2.5)
    parts.append((iec_bp.part, "rear_iec", (0.10, 0.11, 0.13)))
    parts.append((pe_bp.part, "rear_pe", (0.85, 0.70, 0.20)))
    parts.append((pd_bp.part, "rear_pd", (0.72, 0.75, 0.78)))
    parts.append((rusb_bp.part, "rear_usbc", (0.72, 0.75, 0.78)))
    return parts


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent / "out"
    out_dir.mkdir(exist_ok=True)
    parts = build()
    export_step(Compound(children=[p[0] for p in parts]), str(out_dir / "soldering_iron_v0.1.step"))
    print("Exported", out_dir / "soldering_iron_v0.1.step")
