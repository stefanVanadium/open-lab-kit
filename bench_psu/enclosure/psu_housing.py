"""bench_psu housing v0.3 (MECH-2): 2-unit module, base + lid, front panel, air duct, posts. build123d.

Reuses ../../module_housing/housing.py (shell, sites, caps) and screens.py (front-panel layout B).
Run:  python -B psu_housing.py [--stl DIR]    -> STEP files in out/psu_*_v0.3.step (+ STL meshes in DIR for the renders)
Checks: python -B psu_housing_check.py

Frames. Module coordinates (mm): X width 0..219, Y depth 0 (front) .. 230 (fan), Z height 0..89.
Board: KiCad (x, y) -> module (BX + 160 - x, BY + y), turned 180 deg, bottom face at z = BZ (fit/fit.py).
Sizes marked ASSUMPTION are not from a datasheet.
"""
import sys
import json
import math
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "module_housing"))

import housing as h  # noqa: E402
import screens as sc  # noqa: E402
from build123d import (Align, Axis, Box, Color, Compound, Cone, Cylinder, FontStyle, Location, Plane, Pos, RectangleRounded, Rot,
                       Text, extrude, export_step, export_stl, fillet, loft)  # noqa: E402
from build123d import BuildSketch  # noqa: E402

OUT = HERE / "out"
W, D, H = h.module_dims(2)            # 219 x 230 x 89
WALL = h.WALL

# ---------------------------------------------------------------- parameters
# board placement (fit/fit.py)
BX, BY, BZ = 42.5, 23.0, 38.0         # X: 40 mm left for the XT60 plugs, the whole heatsink clears the R-site boss (x >= 196.5)
BT = 1.6
SPACER, HS_H, HS_BASE, HS_W = 5.0, 21.0, 2.8, 60.0     # Wakefield SKV606021-AL, spacers 5.0 (bench_psu.md)
HS_FIN_T, HS_FINS = 1.0, 22                           # ASSUMPTION: fin thickness and count (datasheet gives neither), fins run along Y

# front panel
FRONT_T = 4.5                         # front wall of the base: 2.5 behind a 2.0 mm pocket for the plate
PLATE_T = 2.0                         # ASSUMPTION: 2 mm anodised aluminium plate, bonded (VHB) into the pocket
PLATE_X = (3.0, 216.0)
PLATE_Z = (3.0, 86.0)
POCKET_CLEAR = 0.2
DISPLAY_WIN = 74.0                    # window in a 77 x 80 outline, active area 72 x 72 (screens.py), square
D_ENC_HOLE, D_POST_HOLE, D_TOGGLE_HOLE = 7.5, 9.6, 6.2     # ASSUMPTION: EC11 M7 bushing, 4 mm binding post, M6 toggle bushing
KEY_HOLE = (12.4, 8.4)
TOGGLE_XZ = (196.0, 52.0)             # ASSUMPTION: layout B has no output toggle, bench_psu.md asks for one; z keeps its body above the board edge
SLOT = dict(x0=152.0, n=11, w=3.2, pitch=5.5, z0=5.0, z1=27.0)     # intake slots, bottom right of the panel
DEPTH = {"glass": 3.5, "knob": 15.0, "jack": 28.6, "key": 5.0, "toggle": 20.0}   # behind the wall (fit.py), toggle ASSUMPTION
LABEL_DEPTH, LABEL_FONT = 0.25, "DejaVu Sans"

# lid
LID_SCREWS = [(8, 15), (135, 15), (211, 15), (8, 118), (211, 118), (8, 222), (109.5, 222)]
LID_CLEAR = 0.2
LEDGE = dict(z0=83.0)                                 # lid rests on 3 mm wide ledges, z 83 .. 86.5 (H - WALL)
LEDGE_W = 3.0
POST_R_LID, INSERT_D, INSERT_DEPTH = 4.5, 4.2, 8.0   # M3 brass insert (OD 4.6, ASSUMPTION), hole 4.2 for heat set
CSK_D, CSK_HOLE = 6.4, 3.4

# posts under the board
HS_HOLES_KICAD = [(12.5, 97.2), (12.5, 44.2), (65.5, 44.2), (65.5, 97.2)]
HS_POST_R, HS_SCREW_PILOT, HS_PILOT_DEPTH = 3.4, 2.7, 12.0     # M3 thread-forming screw M3x18 from the heatsink side (ASSUMPTION)
SUPPORT_KICAD = [(123.0, 22.0), (123.0, 70.0)]                  # x = 120..126 strip, +48V pour, no back-side part there
SUPPORT_W, SUPPORT_L, SUPPORT_PAD = 5.0, 8.0, 1.0              # printed post 5 x 8 mm (3.0 mm from J10), 1.0 mm silicone pad (ASSUMPTION)

# duct (module coordinates): collar over the heatsink, S-curve between the coupling bosses, short bell to the fan.
# Held by the 4 fan screws and the collar. The B boss top is z 22.5, the T boss underside z 66.5, the R boss x 196.5.
DUCT_WALL = 1.8                       # offset in X / Z, so the wall normal to the sloped floor stays >= 1.5
DUCT_X = (BX + 160 - 69.0 + 0.3, BX + 160 - 9.0 - 0.3)     # inner width at the heatsink (60 mm wide, centred on KiCad x = 39)
DUCT_Y0 = 124.2                       # heatsink rear face 123.7 + 0.5 mm (foam strip seals)
DUCT_Y1 = 198.2                       # end of the S-curve, just behind the T/B boss rear faces (197.3)
DUCT_END = dict(x0=150.0, z0=25.3, z1=63.6, r=18.0)        # inner section at DUCT_Y1 (right side stays at DUCT_X[1])
FAN_Y0 = D - WALL - 25.0              # 202.5
FLANGE_T = 2.2
COLLAR_L, COLLAR_CLEAR, COLLAR_WALL = 10.0, 0.25, 1.4      # slides over the last 10 mm of the heatsink

FEET = [(14.0, 14.0), (205.0, 14.0), (14.0, 216.0), (205.0, 216.0)]
FOOT_D, FOOT_T = 12.0, 0.5            # ASSUMPTION: 0.5 mm adhesive pads, inside the 0.5 mm grid gap per side


# ---------------------------------------------------------------- helpers
MIN3, C3, CCM = h.MIN3, h.C3, h.CCM


def X(x0, y0, z0, x1, y1, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=MIN3)


def ycyl(x, z, d, y0, y1):
    return Pos(x, (y0 + y1) / 2, z) * Rot(X=90) * Cylinder(d / 2, y1 - y0, align=C3)


def zcyl(x, y, d, z0, z1):
    return Pos(x, y, z0) * Cylinder(d / 2, z1 - z0, align=CCM)


def mx(kx):
    return BX + 160.0 - kx


def my(ky):
    return BY + ky


def fan_centre():
    return W - h.FAN_X_FROM_RIGHT, h.FAN_Z


def heatsink_box():
    cx = sum(p[0] for p in HS_HOLES_KICAD) / 4
    cy = sum(p[1] for p in HS_HOLES_KICAD) / 4
    x, y = mx(cx), my(cy)
    z0 = BZ + BT + SPACER
    return (x - HS_W / 2, y - HS_W / 2, z0), (x + HS_W / 2, y + HS_W / 2, z0 + HS_H)


def panel_items():
    """screens.py layout B, 2 units: list of dict(kind, box=(x0, z0, x1, z1)), toggle added."""
    _, items = sc.layout("B", 2)
    items = [dict(it) for it in items]
    tx, tz = TOGGLE_XZ
    items.append(dict(kind="toggle", box=(tx - 6, tz - 6, tx + 6, tz + 6)))
    return items


# ---------------------------------------------------------------- front panel cut-outs
def panel_holes(grow=0.0):
    """Through holes (y -1 .. FRONT_T + 0.1) for the plate and the front wall; grow adds clearance for the wall."""
    y0, y1 = -1.0, FRONT_T + 0.1
    hs = []
    for it in panel_items():
        x0, z0, x1, z1 = it["box"]
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        k = it["kind"]
        if k == "glass":
            hs.append(X(cx - DISPLAY_WIN / 2, y0, cz - DISPLAY_WIN / 2 + 0.0, cx + DISPLAY_WIN / 2, y1, cz + DISPLAY_WIN / 2))
        elif k == "knob":
            hs.append(ycyl(cx, cz, D_ENC_HOLE + grow, y0, y1))
        elif k == "key":
            hs.append(X(cx - KEY_HOLE[0] / 2 - grow / 2, y0, cz - KEY_HOLE[1] / 2 - grow / 2,
                        cx + KEY_HOLE[0] / 2 + grow / 2, y1, cz + KEY_HOLE[1] / 2 + grow / 2))
        elif k == "jack":
            hs.append(ycyl(cx, cz, D_POST_HOLE + grow, y0, y1))
        elif k == "toggle":
            hs.append(ycyl(cx, cz, D_TOGGLE_HOLE + grow, y0, y1))
    s = SLOT
    for i in range(s["n"]):
        xs = s["x0"] + i * s["pitch"]
        hs.append(X(xs, y0, s["z0"], xs + s["w"], y1, s["z1"]))
    return hs


def label_specs():
    """(text, x, z, size, bold) engraved in the plate."""
    out = [("VOLTAGE", 94.0, 62.0, 3.0), ("CURRENT", 116.0, 62.0, 3.0)]
    for i, t in enumerate(["ON/OFF", "LOCK", "PRESET 1", "PRESET 2", "PRESET 3", "MENU"]):
        out.append((t, 93.0 + 15 * i, 31.5, 2.0))
    out.append(("OUTPUT", TOGGLE_XZ[0], TOGGLE_XZ[1] + 10.5, 3.0))
    out.append(("ON", TOGGLE_XZ[0] + 9.5, TOGGLE_XZ[1] + 0.0, 2.2))
    out.append(("OFF", TOGGLE_XZ[0] - 9.5, TOGGLE_XZ[1] + 0.0, 2.2))
    for i, t in enumerate(["+OUT", "-OUT", "+SENSE", "-SENSE"]):
        out.append((t, 93.0 + 16 * i, 25.0, 2.6))
    out.append(("BENCH PSU 0-60 V 10 A", 183.0, 79.0, 3.2))
    out.append(("OPEN LAB KIT", 183.0, 73.0, 2.6))
    return out


def make_labels():
    pl_loc = lambda x, z: Plane(origin=(x, 0, z), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location
    parts = []
    for t, x, z, sz in label_specs():
        with BuildSketch() as sk:
            Text(t, sz, font=LABEL_FONT, font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER))
        s = extrude(sk.sketch, amount=-LABEL_DEPTH)       # towards +Y, into the plate
        parts.append(pl_loc(x, z) * s)
    # separator between the output pair and the sense pair, engraved line
    parts.append(X(117.0 - 0.2, 0.0, 6.0, 117.0 + 0.2, LABEL_DEPTH, 29.0))
    out = parts[0]
    for p in parts[1:]:
        out = out + p
    return out


def make_plate(labels):
    p = X(PLATE_X[0], 0.0, PLATE_Z[0], PLATE_X[1], PLATE_T, PLATE_Z[1])
    for hole in panel_holes():
        p = p - hole
    return p - labels


# ---------------------------------------------------------------- base + lid
def region_lid():
    """Top wall inside the rim plus the two T-site bosses (region that becomes the lid)."""
    reg = X(WALL, FRONT_T, H - WALL, W - WALL, D - WALL, H + 0.5)
    for s in h.module_sites(2):
        if s.face == "T":
            reg = reg + s.loc * h.site_boss()
    return reg


def build_shell_parts():
    sh = h.shell(2)
    sh = sh + X(0, 0, 0, W, FRONT_T, H)                                   # solid front wall (fills the generic window and slots)
    sh = sh - X(PLATE_X[0] - POCKET_CLEAR, -0.1, PLATE_Z[0] - POCKET_CLEAR, PLATE_X[1] + POCKET_CLEAR, PLATE_T, PLATE_Z[1] + POCKET_CLEAR)
    for hole in panel_holes(grow=0.4):
        sh = sh - hole
    reg = region_lid()
    for s in h.module_sites(2):
        if s.face in "LRB":                       # the L / R / B bosses stay whole in the base, the lid is notched around them
            reg = reg - s.loc * h.site_boss()
    base = sh - reg
    lid = sh & reg
    # lid keeps LID_CLEAR to the base walls and ledges, and clears the L/R boss material that overlaps the T bosses
    lid = lid & X(WALL + LID_CLEAR, FRONT_T + LID_CLEAR, H - WALL - 0.01, W - WALL - LID_CLEAR, D - WALL - LID_CLEAR, H + 0.01).fuse(
        *[s.loc * Pos(0, h.PLATE_VC, -h.BOSS_D) * Box(h.BOSS_U, h.BOSS_V, h.BOSS_D, align=CCM) for s in h.module_sites(2) if s.face == "T"])
    for s in h.module_sites(2):
        if s.face in "LRB":
            lid = lid - s.loc * Pos(0, h.PLATE_VC, -h.BOSS_D - LID_CLEAR) * Box(h.BOSS_U + 2 * LID_CLEAR, h.BOSS_V + 2 * LID_CLEAR, h.BOSS_D + LID_CLEAR, align=CCM)
    return base, lid


def add_base_features(base):
    z_top = H - WALL
    # lid ledges (not at the front: the display and the knobs are 2 mm below)
    base = base + X(WALL, 10.0, LEDGE["z0"], WALL + LEDGE_W, D - WALL - LEDGE_W, z_top)
    base = base + X(W - WALL - LEDGE_W, 10.0, LEDGE["z0"], W - WALL, D - WALL - LEDGE_W, z_top)
    base = base + X(WALL + LEDGE_W, D - WALL - LEDGE_W, LEDGE["z0"], W - WALL - LEDGE_W, D - WALL, z_top)
    # lid screw posts with M3 insert holes
    for (px, py) in LID_SCREWS:
        base = base + zcyl(px, py, 2 * POST_R_LID, 60.0, z_top)
        if px < 20:
            base = base + X(WALL, py - 1.5, 60.0, px, py + 1.5, z_top)
        elif px > W - 20:
            base = base + X(px, py - 1.5, 60.0, W - WALL, py + 1.5, z_top)
        elif py < 30:
            base = base + X(px - 1.5, FRONT_T, 60.0, px + 1.5, py, z_top)
        else:
            base = base + X(px - 1.5, py, 60.0, px + 1.5, D - WALL, z_top)
    for (px, py) in LID_SCREWS:
        base = base - zcyl(px, py, INSERT_D, z_top - INSERT_DEPTH, z_top + 0.1)
    # heatsink standoffs: the board hangs from these, M3 from the heatsink side
    for (kx, ky) in HS_HOLES_KICAD:
        x, y = mx(kx), my(ky)
        base = base + zcyl(x, y, 2 * HS_POST_R, WALL - 0.5, BZ)
        base = base - zcyl(x, y, HS_SCREW_PILOT, BZ - HS_PILOT_DEPTH, BZ + 0.1)
    # two support posts under the +48V strip, silicone pad on top
    for (kx, ky) in SUPPORT_KICAD:
        base = base + X(mx(kx) - SUPPORT_W / 2, my(ky) - SUPPORT_L / 2, WALL - 0.5, mx(kx) + SUPPORT_W / 2, my(ky) + SUPPORT_L / 2, BZ - SUPPORT_PAD)
    # rear grille in the fan opening
    fx, fz = fan_centre()
    gy0, gy1 = D - WALL, D - 0.6
    gr = None
    for r in (9.0, 18.0, 26.5):
        ring = ycyl(fx, fz, 2 * r + 1.2, gy0, gy1) - ycyl(fx, fz, 2 * r - 1.2, gy0 - 0.1, gy1 + 0.1)
        gr = ring if gr is None else gr + ring
    gr = gr + X(fx - 28.5, gy0, fz - 0.6, fx + 28.5, gy1, fz + 0.6) + X(fx - 0.6, gy0, fz - 28.5, fx + 0.6, gy1, fz + 28.5)
    base = base + (gr & ycyl(fx, fz, 57.0, gy0 - 0.1, gy1 + 0.1))
    return base


def add_lid_holes(lid):
    for (px, py) in LID_SCREWS:
        lid = lid - zcyl(px, py, CSK_HOLE, H - WALL - 0.1, H + 0.1)
        lid = lid - Pos(px, py, H - 1.6) * Cone(CSK_HOLE / 2, CSK_D / 2 + 0.05, 1.6 + 0.05, align=CCM)
    return lid


# ---------------------------------------------------------------- duct
def duct_sections():
    """Inner sections (y, x0, x1, z0, z1, corner radius) from the fin outlet to DUCT_Y1, smooth S-curve."""
    z_fin = heatsink_box()[0][2] + HS_BASE
    e = DUCT_END
    out = []
    for i in range(9):
        t = i / 8
        s = t ** 3 * (t * (6 * t - 15) + 10)
        out.append((DUCT_Y0 + (DUCT_Y1 - DUCT_Y0) * t, DUCT_X[0] + (e["x0"] - DUCT_X[0]) * s, DUCT_X[1],
                    z_fin + (e["z0"] - z_fin) * s, e["z1"], 2.0 + (e["r"] - 2.0) * s))
    return out


def duct_face(sec, grow=0.0):
    y, x0, x1, z0, z1, r = sec
    w, t = x1 - x0 + 2 * grow, z1 - z0 + 2 * grow
    return Plane(origin=((x0 + x1) / 2, y, (z0 + z1) / 2), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * RectangleRounded(w, t, min(r + grow, min(w, t) / 2 - 0.02))


def make_duct():
    fx, fz = fan_centre()
    secs = duct_sections()
    bell = (FAN_Y0 - 0.3, fx - 28, fx + 28, fz - 28, fz + 28, 28.0)

    def solid(grow):
        return loft([duct_face(s, grow) for s in secs]) + loft([duct_face(secs[-1], grow), duct_face(bell, grow)])

    flange = X(fx - 30, FAN_Y0 - FLANGE_T, fz - 30, fx + 30, FAN_Y0, fz + 30)
    flange = fillet(flange.edges().filter_by(Axis.Y), 4.0)
    duct = solid(DUCT_WALL) + flange - solid(0.0) - ycyl(fx, fz, 56.0, FAN_Y0 - 0.5, FAN_Y0 + 0.1)
    (hx0, _, hz0), (hx1, hy1, hz1) = heatsink_box()
    c, w = COLLAR_CLEAR, COLLAR_WALL
    collar = X(hx0 - c - w, hy1 - COLLAR_L, hz0 + HS_BASE, hx1 + c + w, DUCT_Y0 + 1.2, hz1 + c + w)
    collar = collar - X(hx0 - c, hy1 - COLLAR_L - 1, hz0 - 1, hx1 + c, DUCT_Y0, hz1 + c)
    collar = collar - X(DUCT_X[0], hy1, secs[0][3], DUCT_X[1], hy1 + 5, secs[0][4])
    duct = duct + collar
    for a in (-25, 25):
        for b in (-25, 25):
            duct = duct - ycyl(fx + a, fz + b, 3.4, FAN_Y0 - 8, FAN_Y0 + 0.1)
    return duct


# ---------------------------------------------------------------- other parts
def make_feet():
    return Compound(children=[Pos(x, y, -FOOT_T) * Cylinder(FOOT_D / 2, FOOT_T, align=CCM) for (x, y) in FEET], label="feet")


def make_support_pads():
    return Compound(children=[X(mx(kx) - SUPPORT_W / 2, my(ky) - SUPPORT_L / 2, BZ - SUPPORT_PAD, mx(kx) + SUPPORT_W / 2, my(ky) + SUPPORT_L / 2, BZ)
                              for (kx, ky) in SUPPORT_KICAD], label="support_pads")


def make_caps():
    return [(s.name, s.loc * h.cap()) for s in h.module_sites(2)]


def make_heatsink():
    (x0, y0, z0), (x1, y1, z1) = heatsink_box()
    parts = [X(x0, y0, z0, x1, y1, z0 + HS_BASE)]
    pitch = (HS_W - HS_FIN_T) / (HS_FINS - 1)
    for i in range(HS_FINS):
        xs = x0 + i * pitch
        parts.append(X(xs, y0, z0 + HS_BASE, xs + HS_FIN_T, y1, z1))
    return Compound(children=parts, label="heatsink")


def make_fan():
    fx, fz = fan_centre()
    fr = X(fx - 30, FAN_Y0, fz - 30, fx + 30, D - WALL, fz + 30) - ycyl(fx, fz, 57.0, FAN_Y0 - 0.1, D)
    hub = ycyl(fx, fz, 26.0, FAN_Y0 + 3.0, D - WALL - 3.0)
    return Compound(children=[fr, hub], label="fan")


def board_parts():
    """Boxes (name, group, lo, hi) of the board in module coordinates, from fit/board_parts.json."""
    B = json.loads((HERE / "fit" / "board_parts.json").read_text())
    out = [("mainboard", (BX, BY, BZ), (BX + 160, BY + 100, BZ + BT))]
    for p in B["parts"]:
        b = p["box"]
        x0, x1, y0, y1 = mx(b[2]), mx(b[0]), my(b[1]), my(b[3])
        if p["side"] == "F":
            z0, z1 = BZ + BT, BZ + BT + p["h"]
        else:
            z0, z1 = BZ - p["h"], BZ
        out.append((p["ref"], (x0, y0, z0), (x1, y1, z1)))
    hl, hh = heatsink_box()
    out.append(("heatsink", hl, hh))
    return out


def front_items():
    """Parts behind the panel (fit.py DEPTH), starting at the wall inner face."""
    out = []
    for i, it in enumerate(panel_items()):
        if it["kind"] == "active":
            continue
        x0, z0, x1, z1 = it["box"]
        out.append((f"panel {it['kind']} {i}", (x0, FRONT_T, z0), (x1, FRONT_T + DEPTH[it["kind"]], z1)))
    return out


def fan_keepouts():
    fx, fz = fan_centre()
    return [("fan", (fx - 30, FAN_Y0, fz - 30), (fx + 30, D - WALL, fz + 30)),
            ("usb", (h.USB_X - 7, D - WALL - 14, h.USB_Z - 7), (h.USB_X + 7, D - WALL, h.USB_Z + 7))]


# ---------------------------------------------------------------- build all
_CACHE = {}


def build():
    if _CACHE:
        return _CACHE
    base, lid = build_shell_parts()
    base = add_base_features(base)
    lid = add_lid_holes(lid)
    labels = make_labels()
    plate = make_plate(labels)
    _CACHE.update(base=base, lid=lid, plate=plate, labels=labels, duct=make_duct(), feet=make_feet(), pads=make_support_pads(),
                  caps=make_caps(), heatsink=make_heatsink(), fan=make_fan())
    return _CACHE


COL = {"base": (0.16, 0.17, 0.19), "lid": (0.16, 0.17, 0.19), "plate": (0.10, 0.10, 0.11), "labels": (0.92, 0.92, 0.9),
       "duct": (0.30, 0.55, 0.85), "feet": (0.05, 0.05, 0.05), "pads": (0.8, 0.5, 0.4), "caps": (0.25, 0.27, 0.32),
       "heatsink": (0.65, 0.66, 0.7), "fan": (0.12, 0.12, 0.13), "board": (0.1, 0.45, 0.22)}


def colored(shape, name):
    shape = shape.moved(Location())
    shape.label = name
    shape.color = Color(*COL[name.split(":")[0]])
    return shape


def panel_parts_solids():
    """Parts of the front panel (not printed): glass, encoders with knobs, keys, binding posts, toggle. For STEP and renders."""
    out = {"glass": [], "knob": [], "key": [], "post_red": [], "post_black": [], "toggle": []}
    for it in panel_items():
        x0, z0, x1, z1 = it["box"]
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        k = it["kind"]
        if k == "glass":
            out["glass"].append(X(x0, FRONT_T, z0, x1, FRONT_T + DEPTH["glass"], z1))
        elif k == "knob":
            out["knob"].append(ycyl(cx, cz, 14.0, -15.0, 0.0) + ycyl(cx, cz, 6.0, 0.0, FRONT_T))
        elif k == "key":
            out["key"].append(X(cx - 6, -3.0, cz - 4, cx + 6, FRONT_T, cz + 4))
        elif k == "jack":
            i = round((cx - 93.0) / 16)
            red = i in (0, 2)
            sol = ycyl(cx, cz, 12.0, -10.0, 0.0) + ycyl(cx, cz, 8.0, 0.0, FRONT_T + 8.0)
            out["post_red" if red else "post_black"].append(sol)
        elif k == "toggle":
            out["toggle"].append(ycyl(cx, cz, 6.0, -1.0, FRONT_T) + ycyl(cx, cz, 2.0, -12.0, -1.0))
    return out


def export_all(stl_dir=None, step=True):
    OUT.mkdir(exist_ok=True)
    b = build()
    named = {
        "base": colored(b["base"], "base"), "lid": colored(b["lid"], "lid"), "front_plate": colored(b["plate"], "plate"),
        "front_labels": colored(b["labels"], "labels"), "duct": colored(b["duct"], "duct"),
        "feet": colored(b["feet"], "feet"), "support_pads": colored(b["pads"], "pads"),
    }
    caps = Compound(children=[colored(s, f"caps:{n}") for n, s in b["caps"]], label="caps")
    if step:
        for n, s in named.items():
            export_step(s, str(OUT / f"psu_{n}_v0.3.step"))
        export_step(caps, str(OUT / "psu_caps_v0.3.step"))
    # not printed, for the assembly
    pp = panel_parts_solids()
    panel = Compound(children=[s.moved(Location()) for v in pp.values() for s in v] + [b["heatsink"], b["fan"]], label="bought_parts")
    board = Compound(children=[Pos(*lo) * Box(*(hi[i] - lo[i] for i in range(3)), align=MIN3)
                               for n, lo, hi in board_parts() if n != "heatsink"], label="board_envelope")
    asm = Compound(children=list(named.values()) + [caps, panel, colored(board, "board")], label="bench_psu_housing_v0.3")
    if step:
        export_step(asm, str(OUT / "psu_assembly_v0.3.step"))
    if stl_dir:
        d = Path(stl_dir)
        d.mkdir(parents=True, exist_ok=True)
        meshes = dict(named)
        for n, s in b["caps"]:
            meshes["caps_" + n] = colored(s, f"caps:{n}")
        meshes["heatsink"] = b["heatsink"]
        meshes["fan"] = b["fan"]
        for k, v in pp.items():
            meshes["panel_" + k] = Compound(children=v, label=k)
        for n, s in meshes.items():
            export_stl(s, str(d / f"{n}.stl"), tolerance=0.03, angular_tolerance=0.15)
        (d / "board_parts.json").write_text((HERE / "fit" / "board_parts.json").read_text())
    return named


if __name__ == "__main__":
    stl = sys.argv[sys.argv.index("--stl") + 1] if "--stl" in sys.argv else None
    export_all(stl, step="--no-step" not in sys.argv)
    print("exported to", OUT if "--no-step" not in sys.argv else stl)
