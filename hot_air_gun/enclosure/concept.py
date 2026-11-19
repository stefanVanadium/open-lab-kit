"""Estimated v0.1 3D concept model for hot-air-gun (station + side magnetic cradle + 858D wand).

Run: python concept.py -> out/hot_air_gun_v0.1.step
"""
import math
from pathlib import Path
from build123d import (
    Align, Axis, Box, BuildPart, BuildSketch, Circle, Compound, Cylinder, extrude,
    Locations, Plane, Polygon, Rectangle, chamfer, export_step, fillet,
)

W, D, H = 185.0, 165.0, 88.0
SLANT_DX = 18.0
HERO_DX = 165.0
HERO_CAM_Y = -820.0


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
    parts.append((lcd_bp.part, "tft_active", (0.30, 0.16, 0.10)))

    for idx, (kx, ky) in enumerate([(34.0, 18.0), (64.0, 18.0)]):
        with BuildPart() as kb:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(kx, ky)]):
                    Circle(9.5)
            extrude(amount=14.0)
        parts.append((kb.part, f"knob_{idx}", (0.76, 0.79, 0.83)))

    for idx, kx in enumerate([24.0, 40.0, 56.0, 70.0]):
        with BuildPart() as key_bp:
            with BuildSketch(fp.offset(1.8)):
                with Locations([(kx, -8.0)]):
                    Rectangle(10.5, 6.5)
            extrude(amount=3.5)
        parts.append((key_bp.part, f"key_{idx}", (0.38, 0.42, 0.47)))

    # GX16-8 metallic aviation socket on front right
    with BuildPart() as gx_bp:
        with BuildSketch(fp.offset(1.8)):
            with Locations([(50.0, -25.0)]):
                Circle(9.0)
        extrude(amount=12.0)
    parts.append((gx_bp.part, "gx16", (0.78, 0.80, 0.84)))

    # Side magnetic wand cradle + stylized 858D hot air wand
    with BuildPart() as cr_bp:
        with Locations([(W / 2 + 16.0, 75.0, 48.0)]):
            Box(34.0, 38.0, 14.0)
    parts.append((cr_bp.part, "cradle", (0.24, 0.27, 0.31)))

    wand_p = Plane(origin=(W / 2 + 22.0, 75.0, 56.0), x_dir=(1, 0, 0), z_dir=(0, -0.35, 0.936))
    with BuildPart() as wh_bp:
        with BuildSketch(wand_p):
            Circle(14.5)
        extrude(amount=110.0)
    with BuildPart() as wb_bp:
        with BuildSketch(wand_p.offset(110.0)):
            Circle(10.0)
        extrude(amount=58.0)
    with BuildPart() as wn_bp:
        with BuildSketch(wand_p.offset(168.0)):
            Circle(5.0)
        extrude(amount=14.0)
    parts.append((wh_bp.part, "wand_handle", (0.14, 0.16, 0.19)))
    parts.append((wb_bp.part, "wand_barrel", (0.76, 0.79, 0.83)))
    parts.append((wn_bp.part, "wand_barrel_nozzle", (0.68, 0.71, 0.76)))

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
    with BuildPart() as rusb_bp:
        with BuildSketch(rp):
            with Locations([(56.0, -12.0)]):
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
    export_step(Compound(children=[p[0] for p in parts]), str(out_dir / "hot_air_gun_v0.1.step"))
    print("Exported", out_dir / "hot_air_gun_v0.1.step")
