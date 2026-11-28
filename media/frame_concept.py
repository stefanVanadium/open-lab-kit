"""Open Lab Frame concept model, v0.2 (2026-11-28), from FRAME.md.

Desktop mainframe with two 3U / 84 HP rows, 8 plug-in modules in the FRAME.md slot map,
a header bar with E-stop + master switch, a fan tray under the lower row and fold-out
front feet (~10 deg). A second image shows bench_psu on its own: the 100 x 160 mm Eurocard,
the isolated brick, the heatsink and the DIN 41612 type F connector.

Concept only: sizes follow FRAME.md (3U = 133.35 mm row, 128.4 mm panel, 1 HP = 5.08 mm),
front-panel details are placeholders until each module's panel is drawn.

Run:  <venv with build123d + pyvista>/bin/python media/frame_concept.py [--shelf]
      --shelf renders the single-row "bookshelf" variant (1 x 168 HP + 10 HP control end).
Writes media/open_lab_frame_v0.2.png, media/open_lab_frame_module_v0.2.png and
media/open_lab_frame_v0.2.step
"""
import math
import sys
from pathlib import Path

import numpy as np
from build123d import Box, Compound, Cylinder, Pos, Rot, export_step

HERE = Path(__file__).resolve().parent
HP = 5.08
U3 = 133.35
PANEL_H = 128.4
ROW_W = 84 * HP                     # 426.72 mm
SIDE = 14.0                         # side cheek thickness
FAN_H = 40.0                        # fan tray under the lower row
HEADER_H = 52.0                     # E-stop / master switch bar on top
BASE_T = 3.0
DEPTH = 340.0
PANEL_T = 2.5
TILT_DEG = 10.0

# colours
BLACK_AL = (0.10, 0.105, 0.115)
DARK = (0.06, 0.06, 0.07)
ALU = (0.72, 0.74, 0.77)
ALU_DARK = (0.45, 0.47, 0.50)
GLASS = (0.05, 0.08, 0.12)
SCREEN = (0.09, 0.16, 0.24)
PCB = (0.07, 0.36, 0.20)
PCB_FP = (0.05, 0.22, 0.14)
CONN = (0.78, 0.76, 0.70)
RED = (0.80, 0.08, 0.07)
YEL_SAFETY = (0.96, 0.78, 0.05)
ACCENT = {
    "yellow": (0.98, 0.78, 0.10),
    "cyan": (0.10, 0.75, 0.85),
    "green": (0.25, 0.80, 0.35),
    "white": (0.93, 0.93, 0.93),
}

# FRAME.md slot map (row, module, width HP, accent, front layout)
SLOTS = [
    ("top", "oscilloscope", 28, "cyan", "scope"),
    ("top", "multimeter", 21, "green", "dmm"),
    ("top", "signal_generator", 21, "cyan", "siggen"),
    ("top", "lab_hub", 14, "white", "hub"),
    ("bottom", "bench_psu", 21, "yellow", "psu"),
    ("bottom", "electronic_load", 21, "yellow", "load"),
    ("bottom", "battery_tester", 21, "yellow", "battery"),
    ("bottom", "component_tester", 21, "green", "ctester"),
]

parts = []      # (shape, colour, kind, group)


def add(shape, colour, kind="matte", group="frame"):
    parts.append((shape, colour, kind, group))


def box(x0, x1, y0, y1, z0, z1, colour, kind="matte", group="frame"):
    add(Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0),
        colour, kind, group)


def cyl_y(x, y_front, z, r, length, colour, kind="matte", group="frame"):
    """Cylinder whose axis runs along Y, front face at y_front, extending to +Y by -length (out of the panel)."""
    c = Pos(x, y_front - length / 2, z) * Rot(90, 0, 0) * Cylinder(r, length)
    add(c, colour, kind, group)


def cyl_z(x, y, z0, r, h, colour, kind="matte", group="frame"):
    add(Pos(x, y, z0 + h / 2) * Cylinder(r, h), colour, kind, group)


# ---------------------------------------------------------------- frame
LAYOUT = "stack"                   # "stack": 2 rows x 84 HP (FRAME.md); "shelf": 1 row x 168 HP + 10 HP control end
CTRL_HP = 10


def layout_dims(layout):
    if layout == "shelf":
        w = (168 + CTRL_HP) * HP
        return -w / 2, w / 2, 1
    return -ROW_W / 2, ROW_W / 2, 2


def build_frame(layout):
    global X0, X1, Z_BOT, Z_MID, Z_TOP, Z_HDR, Z_LID
    X0, X1, nrows = layout_dims(layout)
    Z_BOT = BASE_T + FAN_H
    Z_MID = Z_BOT + U3
    Z_TOP = Z_BOT + nrows * U3
    Z_HDR = Z_TOP + (HEADER_H if layout == "stack" else 2.6)
    Z_LID = Z_HDR + 3.0

    box(X0 - SIDE, X1 + SIDE, -4, DEPTH, 0, BASE_T, BLACK_AL)                  # base plate
    box(X0 - SIDE, X1 + SIDE, -4, DEPTH, Z_HDR, Z_LID, BLACK_AL)               # lid
    for xa, xb in ((X0 - SIDE, X0), (X1, X1 + SIDE)):                          # side cheeks
        box(xa, xb, -6, DEPTH, 0, Z_LID, ALU_DARK, "metal")
        box(xa + 2, xb - 2, -7, -6, 6, Z_LID - 6, ALU, "metal")               # polished front edge
    box(X0, X1, DEPTH - 3, DEPTH, BASE_T, Z_HDR, BLACK_AL)                      # rear wall

    # subrack front rails (visible as thin aluminium strips between rows)
    for z in [Z_BOT + k * U3 for k in range(nrows + 1)]:
        box(X0, X1, 2.6, 14, z - 2.6, z + 2.6, ALU, "metal")
        # hole strip look: tiny dark dots every 1 HP
        for i in range(int(round((X1 - X0) / HP)) + 1):
            x = X0 + i * HP
            box(x - 0.6, x + 0.6, 2.5, 2.7, z - 0.6, z + 0.6, DARK)

    # fan tray grille
    box(X0, X1, 0, 3, BASE_T, Z_BOT - 2.6, DARK)
    for k in range(7):
        z = BASE_T + 6 + k * 4.6
        box(X0 + 12, X1 - 12, -0.4, 0.0, z, z + 2.2, (0.16, 0.16, 0.18))

    # E-stop, master switch, power LED (FRAME.md: they sit on the frame, not on a module)
    if layout == "stack":                       # header bar above the two rows
        box(X0, X1, -1.5, 3, Z_TOP + 2.6, Z_HDR, (0.14, 0.145, 0.16))
        box(X0, X1, -1.7, -1.5, Z_HDR - 3, Z_HDR - 1, ACCENT["white"])         # thin top strip
        ex, ez = X1 - 40, Z_TOP + HEADER_H / 2 + 1
        sx, sz, lx, lz = ex - 62, ez, ex - 94, ez
    else:                                       # 10 HP control end panel at the right of the row
        cxl = X1 - CTRL_HP * HP + 0.15
        zb = Z_BOT + (U3 - PANEL_H) / 2
        box(cxl, X1 - 0.15, 0, PANEL_T, zb, zb + PANEL_H, (0.14, 0.145, 0.16), "anod")
        box(cxl + 3, X1 - 3, -0.15, 0, zb + PANEL_H - 6.5, zb + PANEL_H - 4.0, ACCENT["white"], "gloss")
        ex, ez = (cxl + X1) / 2, zb + PANEL_H - 36
        sx, sz, lx, lz = ex, zb + 40, ex, zb + 18
    box(ex - 24, ex + 24, -3.5, -1.5, ez - 22, ez + 22, YEL_SAFETY)            # E-stop yellow plate
    cyl_y(ex, -3.5, ez, 12, 10, (0.15, 0.15, 0.15))                            # collar
    cyl_y(ex, -13.5, ez, 18, 9, RED, "gloss")                                  # mushroom
    box(sx - 15, sx + 15, -4.0, -1.5, sz - 10, sz + 10, DARK)                  # master switch bezel
    box(sx - 12, sx + 1, -7.5, -4.0, sz - 7, sz + 7, (0.22, 0.22, 0.24))       # rocker O side
    box(sx + 1, sx + 12, -9.0, -4.0, sz - 7, sz + 7, RED, "gloss")             # rocker I side (pressed out)
    cyl_y(lx, -1.5, lz, 2.6, 1.6, (0.2, 0.9, 0.3), "gloss")                    # power LED
    # vent slots on the lid
    for k in range(int((X1 - X0 - 80) // 25) + 1):
        x = X0 + 40 + k * 25
        box(x, x + 14, 60, 250, Z_LID, Z_LID + 0.3, DARK)

    # fold-out front feet + rear rubber pads (feet drawn before tilt, sized to land on the ground)
    for x in (X0 + 30, X1 - 30):
        foot_len = (DEPTH - 15) * math.tan(math.radians(TILT_DEG))
        box(x - 4, x + 4, 14, 22, -foot_len, 0, ALU_DARK, "metal")            # fold-out bail arm
        box(x - 12, x + 12, DEPTH - 30, DEPTH - 6, -3, 0, (0.03, 0.03, 0.03))
    foot_len = (DEPTH - 15) * math.tan(math.radians(TILT_DEG))
    box(X0 + 26, X1 - 26, 14, 22, -foot_len - 2, -foot_len + 6, ALU_DARK, "metal")   # bail cross bar
    box(X0 + 40, X1 - 40, 12, 24, -foot_len - 4, -foot_len - 2, (0.03, 0.03, 0.03))  # rubber strip

    # backplanes (one per row)
    for z in [Z_BOT + k * U3 for k in range(nrows)]:
        box(X0 + 2, X1 - 2, 2.6 + 160 + 6, 2.6 + 160 + 8, z + 4, z + U3 - 4, PCB)



# ---------------------------------------------------------------- modules
def module(x_left, hp, z_row, accent, layout, group):
    w = hp * HP - 0.3
    xl, xr = x_left + 0.15, x_left + 0.15 + w
    xc = (xl + xr) / 2
    zb = z_row + (U3 - PANEL_H) / 2
    zt = zb + PANEL_H
    a = ACCENT[accent]
    box(xl, xr, 0, PANEL_T, zb, zt, BLACK_AL, "anod", group)                 # front panel
    box(xl + 3, xr - 3, -0.15, 0, zt - 6.5, zt - 4.0, a, "gloss", group)     # accent strip
    for zz in (zb + 4.0, zt - 2.6):                                         # captive screws
        for xx in (xl + 5.0, xr - 5.0):
            cyl_y(xx, 0, zz, 1.7, 1.2, ALU, "metal", group)

    # card + rear connector + front-panel PCB (hidden unless pulled out)
    card_x = xl + min(w * 0.55, 60.0)
    zc0 = z_row + (U3 - 100) / 2
    box(card_x, card_x + 1.6, PANEL_T + 2, PANEL_T + 2 + 160, zc0, zc0 + 100, PCB, "pcb", group)
    box(card_x - 9, card_x, PANEL_T + 150, PANEL_T + 162, zc0 + 9, zc0 + 91, CONN, "matte", group)
    box(xl + 4, xr - 4, PANEL_T + 8, PANEL_T + 9.6, zb + 10, zt - 10, PCB_FP, "pcb", group)

    def tft(x0, ztop, ww=86.0, hh=56.0):
        box(x0, x0 + ww, -0.8, 0, ztop - hh, ztop, DARK, "matte", group)
        box(x0 + 4, x0 + ww - 4, -1.0, -0.8, ztop - hh + 4, ztop - 4, SCREEN, "gloss", group)

    def knob(x, z, r=10.0):
        cyl_y(x, 0, z, r + 2.2, 1.0, a, "gloss", group)                       # accent ring
        cyl_y(x, -1.0, z, r, 14, (0.17, 0.17, 0.19), "matte", group)
        cyl_y(x, -15.0, z, r * 0.78, 1.2, ALU, "metal", group)

    def key(x, z, s=7.0, col=(0.30, 0.31, 0.33)):
        box(x - s / 2, x + s / 2, -3.0, 0, z - s / 2, z + s / 2, col, "matte", group)

    def banana(x, z, col):
        cyl_y(x, 0, z, 6.2, 2.0, ALU, "metal", group)
        cyl_y(x, -2.0, z, 5.4, 15, col, "gloss", group)
        cyl_y(x, -17.0, z, 2.1, 0.4, (0.02, 0.02, 0.02), "matte", group)

    def bnc(x, z):
        cyl_y(x, 0, z, 7.5, 3.0, ALU, "metal", group)
        cyl_y(x, -3.0, z, 4.8, 12, (0.82, 0.83, 0.85), "metal", group)
        cyl_y(x, -15.0, z, 1.6, 0.3, (0.02, 0.02, 0.02), "matte", group)

    def usbc(x, z):
        box(x - 5, x + 5, -0.4, 0, z - 2, z + 2, (0.55, 0.56, 0.58), "metal", group)
        box(x - 4, x + 4, -0.5, -0.4, z - 1.2, z + 1.2, (0.02, 0.02, 0.02), "matte", group)

    jz = zb + 17.0          # common jack row height (FRAME.md panel grid)
    if layout == "scope":
        tft(xl + 8, zt - 12)
        for i, z in enumerate((zt - 26, zt - 54, zt - 82)):
            knob(xr - 22, z, 9.0 if i else 11.0)
        for i in range(4):
            key(xl + 14 + i * 12, zt - 82)
        for x in (xl + 22, xl + 52, xl + 82):
            bnc(x, jz)
        box(xr - 44, xr - 14, -1.0, 0, jz - 4, jz + 4, DARK, "matte", group)   # MSO header
    elif layout == "hub":
        box(xl + 8, xr - 8, -0.8, 0, zt - 52, zt - 14, DARK, "matte", group)
        box(xl + 11, xr - 11, -1.0, -0.8, zt - 49, zt - 17, SCREEN, "gloss", group)
        for i in range(4):
            cyl_y(xl + 14 + i * 13.5, 0, zt - 60, 1.6, 1.2, (0.2, 0.85, 0.35), "gloss", group)
        cyl_y(xc, 0, zb + 50, 11, 2.5, (0.20, 0.20, 0.20), "matte", group)     # Rework Kill
        cyl_y(xc, -2.5, zb + 50, 9, 6, (0.95, 0.45, 0.08), "gloss", group)
        usbc(xc - 14, jz)
        box(xc + 4, xc + 20, -0.5, 0, jz - 7, jz + 7, (0.55, 0.56, 0.58), "metal", group)   # RJ45
        box(xc + 6, xc + 18, -0.7, -0.5, jz - 5, jz + 5, (0.02, 0.02, 0.02), "matte", group)
    else:
        tft(xc - 43, zt - 12)
        knob(xl + 24, zt - 86)
        knob(xr - 24, zt - 86)
        rows = 4 if layout == "dmm" else 3                                     # 8 keys on the DMM, 6 elsewhere
        for i in range(rows):
            for dx in (-5.0, 5.0):
                key(xc + dx, zt - 70 - i * 9.0, 7.0)
        if layout == "psu":
            usbc(xc, zt - 99)                                                   # USB-C PD, clear of the jacks
            cols = (RED, DARK, RED, DARK)
            for i, c in enumerate(cols):
                banana(xc - 28.6 + i * 19.05, jz, c)
        elif layout == "load":
            for i, c in enumerate((RED, DARK, RED, DARK)):
                banana(xc - 28.6 + i * 19.05, jz, c)
        elif layout == "battery":
            for i, c in enumerate((RED, DARK, RED, DARK)):
                banana(xl + 14 + i * 15.5, jz, c)
            box(xr - 32, xr - 10, -6, 0, jz - 4.5, jz + 4.5, YEL_SAFETY, "matte", group)   # XT60
            box(xr - 33, xr - 9, -5, 0, jz + 9, jz + 15, (0.93, 0.92, 0.88), "matte", group)  # JST-XH 7P balance
        elif layout == "dmm":
            for i, c in enumerate((RED, DARK, RED, RED)):
                cyl_y(xc - 28.6 + i * 19.05, 0, jz, 7.0, 3.0, (0.12, 0.12, 0.13), "matte", group)
                banana(xc - 28.6 + i * 19.05, jz - 0.0, c)
        elif layout == "siggen":
            for x in (xc - 30, xc, xc + 30):
                bnc(x, jz)
        elif layout == "ctester":
            box(xl + 10, xl + 44, -7, 0, jz - 8, jz + 8, (0.12, 0.30, 0.65), "gloss", group)   # ZIF
            for i, c in enumerate((RED, DARK, (0.85, 0.85, 0.2))):
                banana(xl + 60 + i * 15.0, jz, c)
    # pull-out handles (top and bottom)
    for zz, dz in ((zt - 1.0, -1), (zb + 1.0, 1)):
        pass


SHELF_ORDER = ["bench_psu", "electronic_load", "battery_tester", "component_tester",
               "multimeter", "oscilloscope", "signal_generator", "lab_hub"]


def build(layout="stack"):
    parts.clear()
    build_frame(layout)
    if layout == "shelf":
        by_name = {s[1]: s for s in SLOTS}
        x = X0
        for name in SHELF_ORDER:
            _, _, hp, acc, lay = by_name[name]
            module(x, hp, Z_BOT, acc, lay, "pulled" if name == "bench_psu" else "frame")
            x += hp * HP
    else:
        for row in ("top", "bottom"):
            z_row = Z_MID if row == "top" else Z_BOT
            x = X0
            for r, name, hp, acc, lay in SLOTS:
                if r != row:
                    continue
                module(x, hp, z_row, acc, lay, "pulled" if name == "bench_psu" else "frame")
                x += hp * HP
    # bench_psu internals that only show when it is pulled out: isolated brick + heatsink
    xl = X0 + 0.15
    card_x = xl + min((21 * HP - 0.3) * 0.55, 60.0)
    zc0 = Z_BOT + (U3 - 100) / 2
    box(card_x - 13, card_x, 60, 118, zc0 + 30, zc0 + 67, (0.80, 0.81, 0.83), "metal", "pulled")   # brick
    for k in range(9):
        y = 20 + k * 4.2
        box(card_x - 30, card_x, y, y + 1.6, zc0 + 8, zc0 + 92, ALU, "metal", "pulled")        # heatsink fins
    box(card_x - 6, card_x, 125, 140, zc0 + 72, zc0 + 92, (0.12, 0.12, 0.12), "matte", "pulled")  # LM5177 stage


def tessellate_all(only=None, tilt=True, pull=0.0):
    out = []
    th = math.radians(TILT_DEG if tilt else 0.0)
    for shape, colour, kind, group in parts:
        if only and group != only:
            continue
        verts, tris = shape.tessellate(0.05, 0.3)
        P = np.array([[v.X, v.Y, v.Z] for v in verts])
        if group == "pulled":
            P[:, 1] -= pull
        # tilt about the rear-bottom edge so the front rises ~10 deg
        y, z = P[:, 1] - DEPTH, P[:, 2]
        P[:, 1] = DEPTH + y * math.cos(th) + z * math.sin(th)
        P[:, 2] = -y * math.sin(th) + z * math.cos(th)
        out.append((P, np.array(tris), colour, kind))
    return out


def render(meshes, path, cam_pos, focal, view_angle, size=(2600, 1700)):
    import matplotlib.image
    import pyvista as pv
    p = pv.Plotter(off_screen=True, window_size=size)
    p.enable_anti_aliasing("ssaa")
    p.set_background("white")
    p.remove_all_lights()
    p.add_light(pv.Light(position=(-500, -700, 900), intensity=0.85, light_type="scene light"))
    p.add_light(pv.Light(position=(700, -400, 400), intensity=0.45, light_type="scene light"))
    p.add_light(pv.Light(position=(0, 900, 600), intensity=0.30, light_type="scene light"))
    p.add_light(pv.Light(position=(0, -900, -200), intensity=0.15, light_type="scene light"))
    look = {
        "matte": dict(specular=0.15, specular_power=8, ambient=0.25, diffuse=0.8),
        "anod": dict(specular=0.35, specular_power=20, ambient=0.22, diffuse=0.75),
        "metal": dict(specular=0.8, specular_power=35, ambient=0.25, diffuse=0.7),
        "gloss": dict(specular=0.9, specular_power=60, ambient=0.25, diffuse=0.75),
        "pcb": dict(specular=0.3, specular_power=15, ambient=0.25, diffuse=0.8),
    }
    for P, T, colour, kind in meshes:
        mesh = pv.PolyData(P, np.hstack([np.full((len(T), 1), 3), T]).ravel())
        mesh = mesh.compute_normals(split_vertices=True, feature_angle=35)
        p.add_mesh(mesh, color=colour, smooth_shading=True, **look[kind])
    # soft ground shadow plane
    p.camera.position = cam_pos
    p.camera.focal_point = focal
    p.camera.up = (0, 0, 1)
    p.camera.view_angle = view_angle
    img = p.screenshot(return_img=True)
    # crop to the object (anything that is not the plain background), keep a margin
    bg = np.array([255, 255, 255])
    mask = np.abs(img[:, :, :3].astype(int) - bg).sum(2) > 30
    rows, cols = np.where(mask.any(1))[0], np.where(mask.any(0))[0]
    m = 40
    img = img[max(rows[0] - m, 0):rows[-1] + m, max(cols[0] - m, 0):cols[-1] + m]
    matplotlib.image.imsave(path, img)
    print("wrote", path)


if __name__ == "__main__":
    if "--shelf" in sys.argv:
        build("shelf")
        meshes = tessellate_all()
        render(meshes, HERE / "open_lab_frame_shelf_v0.2.png",
               cam_pos=(-700, -1250, 520), focal=(60, 80, 110), view_angle=34, size=(3000, 1500))
        sys.exit(0)
    build()
    meshes = tessellate_all()              # hero: every module seated in its slot
    export_step(Compound([s for s, *_ in parts]), str(HERE / "open_lab_frame_v0.2.step"))
    zc = Z_HDR / 2 + 40
    render(meshes, HERE / "open_lab_frame_v0.2.png",
           cam_pos=(-560, -1150, 520), focal=(0, 80, zc), view_angle=28)
    # bench_psu on its own: 21 HP panel, 100 x 160 mm card, isolated brick, heatsink, DIN 41612 F
    mod = tessellate_all(only="pulled", tilt=False)
    cx = X0 + 50
    render(mod, HERE / "open_lab_frame_module_v0.2.png",
           cam_pos=(cx - 430, 300, Z_BOT + 330), focal=(cx, -20, Z_BOT + 60), view_angle=30,
           size=(2200, 1700))
