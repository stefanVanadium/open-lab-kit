"""Open Lab Kit module housing: parametric CAD (build123d) of the module shell, the flat coupling
faces, the coupler plate and the cap, plus the four reference assemblies. Interface draft v0.2.

Spec: ../MODULE_INTERFACE.md (section 3 Mechanics, section 4.1 contact system).
Run:  python housing.py          -> STEP files in out/, PNG renders in render/
      python check.py            -> automatic checks (exit code != 0 on failure)

Coordinates. Module frame: X width, Y depth (front panel at Y=0, fan at Y=D), Z height.
Site frame (one per coupling site): origin at the site centre on the wall surface, +z = outward
normal, x = u, y = v, u x v = n. The wall surface is s=0, the module interior is s<0.
Coupler frame: origin at the middle of the gap, +t from module A to module B.
"""
from __future__ import annotations

import math
import tempfile
from dataclasses import dataclass
from pathlib import Path

from build123d import (Align, Box, Color, Compound, Cylinder, Location, Plane, Pos, Rot,
                       RectangleRounded, export_step, export_stl, extrude)

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RENDER = HERE / "render"

# ---------------------------------------------------------------- parameters (mm)
UNIT_W = 110.0          # grid cell width
UNIT_H = 90.0           # grid cell height
UNIT_D = 230.0          # module depth
WALL = 2.5
GAP = 0.5               # per side, so neighbouring shells are FACE_GAP apart
FACE_GAP = 2 * GAP
SITE_Y = UNIT_D - 70.0  # all sites (left, right, top, bottom) sit 70 mm from the back wall (160 from the front)

# front panel / rear (placeholders)
WIN_MARGIN_X = 15.0
WIN_Z = (38.0, 76.0)    # display + controls window, z range on the panel
SLOT_W, SLOT_PITCH, SLOT_Z = 3.0, 6.0, (8.0, 20.0)  # default intake slots; a module can pass its own slot_z to shell()
FAN = 60.0              # 60 mm fan: opening dia 56, holes on 50 mm square
FAN_OPEN_D, FAN_HOLE_PITCH, FAN_HOLE_D, FAN_DEPTH = 56.0, 50.0, 3.4, 25.0
FAN_Z = 49.0
FAN_X_FROM_RIGHT = 41.0
USB_C = (10.0, 4.0)     # cut-out w x h
USB_X, USB_Z = 14.0, 12.0
SMA_X, SMA_Z = 22.0, 72.0                  # RP-SMA knockout, same on every module (from the left side)
SMA_HOLE_D, SMA_FLAT_D, SMA_SKIN = 6.5, 16.0, 0.4   # blind dia 6.5 pocket, 0.4 mm skin to punch out
RJ45 = (16.0, 14.0, 50.0, 20.0)            # base module only: w, h, x, z
IEC = (28.0, 20.0, 95.0, 45.0)             # base module only, generic C14 inlet: w, h, x, z

# CFE BP38111 power pogo pin (datasheets/CFE_BP38111.pdf): single ended, plunger on one side only
PIN_PLUNGER_D, PIN_SHOULDER_D = 4.0, 5.0
PIN_FLANGE_D, PIN_FLANGE_T = 6.5, 2.0
PIN_BARREL_D, PIN_BARREL_L = 5.0, 9.5
PIN_TIP_TO_FLANGE_BACK = 7.5
PIN_FREE_PROT = PIN_TIP_TO_FLANGE_BACK - PIN_FLANGE_T     # 5.5 free beyond the flange front face (plate surface)
PIN_WORK, PIN_MAX = 2.1, 2.5                              # working and maximum stroke
PIN_FORCE_WORK = 0.200 * 9.81                             # N at working stroke (200 g +-20 %), linear below

# Coupler plate: flange front faces flush with the plate surface, barrels back to back on a 2 mm busbar / PCB core
CORE_T = 2.0
PLATE_T = 2 * (PIN_FLANGE_T + PIN_BARREL_L) + CORE_T      # 25.0
PIN_LOADED = PIN_FREE_PROT - PIN_WORK                     # 3.4: plate surface to pad surface
PLATE_HALF = PLATE_T / 2
PLATE_U, PLATE_V, PLATE_VC = 60.0, 64.0, 2.0              # printed block, centred on v = 2
PLATE_CLEAR = 0.3
PLATE_FLOOR_CLEAR = 0.2

# Face (flat contact face), site frame, s = 0 is the wall surface
PAD_T = 0.05
S_PLATE = FACE_GAP / 2 - PLATE_HALF                       # plate surface seen from the face (-12.0)
S_PAD_TOP = S_PLATE - PIN_LOADED                          # pad surface (-15.4)
FACE_PCB_T = 1.6
FACE_PCB_U, FACE_PCB_V, FACE_PCB_VC = 32.0, 58.0, 2.0
FACE_PCB_CLEAR = 0.3
POCKET_FLOOR = S_PLATE - PLATE_FLOOR_CLEAR                # -12.2, floor of the plate pocket
S_PCB_TOP = S_PAD_TOP - PAD_T
S_PCB_BOT = S_PCB_TOP - FACE_PCB_T
WIRING = 5.0                                              # wiring allowance behind the face PCB
STACK_D = -S_PCB_BOT + WIRING                             # 22.05
BOSS_U, BOSS_V, BOSS_D = PLATE_U + 6.6, PLATE_V + 6.6, 22.5   # wall around the plate pocket, solid below the floor
CAP_LEDGE_POCKET = 0.3                                    # shallow ledge for the flush cap lid
PWR_PAD = (14.0, 22.0)                                    # pad size: tip dia 4 + 1 mm margin on every side of 2 x 3 pins at 8 mm
PWR_PAD_V = {"p48": 10.0, "pgnd": -14.0}
PWR_PITCH, PWR_COLS, PWR_ROWS = 8.0, 2, 3                 # pin pitch >= 8 (flange 6.5): 6 pins per pole per side
SIG_PITCH, SIG_V, SIG_PAD = 2.54, 27.0, (1.8, 3.5)
SIG_PIN_D, SIG_STANDOFF_D = 1.0, 2.5
SIG_STROKE, SIG_WORK, PRESENT_SHORT = 1.5, 1.0, 0.5       # signal pogo (LCSC C5280862 type, placeholder)
SIG_LOADED = 0.15                                         # standoff top to pad surface
SIG_PROT = SIG_LOADED + SIG_WORK                          # free protrusion beyond the standoff top
SIG_PROT_PRESENT = SIG_PROT - PRESENT_SHORT
CORE_U, CORE_V, CORE_VC = 24.0, 58.0, 2.0
GUIDE_U, GUIDE_HOLE_D, GUIDE_PIN_D, GUIDE_DEPTH, GUIDE_PIN_TIP = 24.0, 4.0, 3.8, 6.0, 5.0
LATCH_U, LATCH_V = -24.0, -22.0
LATCH_HOLE_D, LATCH_DEPTH, LATCH_PLATE_D = 3.3, 6.0, 4.5
CAM_D, CAM_DEPTH = 12.0, 3.0                              # placeholder cam-latch pocket
FRAME_U, FRAME_V = PLATE_U + 4.0, PLATE_V + 4.0           # cap lid outline

PCB = (160.0, 100.0, 1.6)   # bench_psu Mainboard outline
PCB_COMP_H = 40.0
PCB_CLEAR = 3.0

C3 = (Align.CENTER, Align.CENTER, Align.CENTER)
CCM = (Align.CENTER, Align.CENTER, Align.MIN)
MIN3 = (Align.MIN, Align.MIN, Align.MIN)

FACES = {  # face: (outward normal n, u, v), u x v = n, seen from outside, v is up / towards the back
    "L": ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
    "R": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "T": ((0, 0, 1), (1, 0, 0), (0, 1, 0)),
    "B": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)),
}


# ---------------------------------------------------------------- sites
@dataclass(frozen=True)
class Site:
    name: str
    face: str
    origin: tuple   # module coordinates
    n: tuple
    u: tuple
    v: tuple

    @property
    def plane(self) -> Plane:
        return Plane(origin=self.origin, x_dir=self.u, z_dir=self.n)

    @property
    def loc(self) -> Location:
        return self.plane.location


def module_dims(n_units: int):
    return n_units * UNIT_W - 2 * GAP, UNIT_D, UNIT_H - 2 * GAP


def module_sites(n_units: int) -> list[Site]:
    w, d, h = module_dims(n_units)
    out = []
    for face in "LRTB":
        n, u, v = FACES[face]
        if face in "LR":
            out.append(Site(face, face, (0.0 if face == "L" else w, SITE_Y, h / 2), n, u, v))
        else:
            for k in range(n_units):
                xc = (k + 0.5) * UNIT_W - GAP
                out.append(Site(f"{face}{k}", face, (xc, SITE_Y, h if face == "T" else 0.0), n, u, v))
    return out


def vadd(a, b, k=1.0):
    return tuple(x + k * y for x, y in zip(a, b))


def cyl(d, s0, s1, u=0.0, v=0.0):
    return Pos(u, v, s0) * Cylinder(d / 2, s1 - s0, align=CCM)


# ---------------------------------------------------------------- face layout (site frame)
def sig_u(i):  # i = 0..7 -> pad S(i+1)
    return (i - 3.5) * SIG_PITCH


def pwr_pin_positions(pole):
    """6 power pin positions on a pad (2 columns x 3 rows, 8 mm pitch)."""
    cv = PWR_PAD_V[pole]
    return [((c - (PWR_COLS - 1) / 2) * PWR_PITCH, cv + (r - (PWR_ROWS - 1) / 2) * PWR_PITCH)
            for r in range(PWR_ROWS) for c in range(PWR_COLS)]


PADS = {  # name -> (u, v, size_u, size_v)
    "p48": (0.0, PWR_PAD_V["p48"], *PWR_PAD),
    "pgnd": (0.0, PWR_PAD_V["pgnd"], *PWR_PAD),
    **{f"s{i + 1}": (sig_u(i), SIG_V, *SIG_PAD) for i in range(8)},
}


def site_boss():
    return Pos(0, PLATE_VC, -BOSS_D) * Box(BOSS_U, BOSS_V, BOSS_D, align=CCM)


def site_cut():
    c = Pos(0, PLATE_VC, POCKET_FLOOR) * Box(PLATE_U + 2 * PLATE_CLEAR, PLATE_V + 2 * PLATE_CLEAR, -POCKET_FLOOR + 0.1, align=CCM)
    c += Pos(0, PLATE_VC, -CAP_LEDGE_POCKET) * Box(FRAME_U + 0.6, FRAME_V + 0.6, CAP_LEDGE_POCKET + 0.1, align=CCM)
    c += Pos(0, FACE_PCB_VC, S_PCB_BOT) * Box(FACE_PCB_U + 2 * FACE_PCB_CLEAR, FACE_PCB_V + 2 * FACE_PCB_CLEAR,
                                              POCKET_FLOOR - S_PCB_BOT + 0.1, align=CCM)
    for sgn in (-1, 1):
        c += cyl(GUIDE_HOLE_D, POCKET_FLOOR - GUIDE_DEPTH, POCKET_FLOOR + 0.1, sgn * GUIDE_U, PLATE_VC)
    c += cyl(LATCH_HOLE_D, POCKET_FLOOR - LATCH_DEPTH, POCKET_FLOOR + 0.1, LATCH_U, LATCH_V)
    c += cyl(CAM_D, POCKET_FLOOR - CAM_DEPTH, POCKET_FLOOR + 0.1, LATCH_U, LATCH_V)      # cam-latch pocket (placeholder)
    return c


def face_pcb():
    return Pos(0, FACE_PCB_VC, S_PCB_BOT) * Box(FACE_PCB_U, FACE_PCB_V, FACE_PCB_T, align=CCM)


def site_pads():
    """list of (name, solid) in the site frame, on the face PCB surface."""
    return [(n, Pos(u, v, S_PCB_TOP) * Box(su, sv, PAD_T, align=CCM)) for n, (u, v, su, sv) in PADS.items()]


# ---------------------------------------------------------------- module shell
def rear_zones(n_units: int, base: bool = False):
    """Rear-wall features as x/z rectangles (xmin, xmax, zmin, zmax); the SMA zone is the 8 mm flat area."""
    w, d, h = module_dims(n_units)
    fx = w - FAN_X_FROM_RIGHT
    z = {"fan": (fx - FAN / 2, fx + FAN / 2, FAN_Z - FAN / 2, FAN_Z + FAN / 2),
         "usb": (USB_X - USB_C[0] / 2, USB_X + USB_C[0] / 2, USB_Z - USB_C[1] / 2, USB_Z + USB_C[1] / 2),
         "sma": (SMA_X - SMA_FLAT_D / 2, SMA_X + SMA_FLAT_D / 2, SMA_Z - SMA_FLAT_D / 2, SMA_Z + SMA_FLAT_D / 2)}
    if base:
        z["rj45"] = (RJ45[2] - RJ45[0] / 2, RJ45[2] + RJ45[0] / 2, RJ45[3] - RJ45[1] / 2, RJ45[3] + RJ45[1] / 2)
        z["iec"] = (IEC[2] - IEC[0] / 2, IEC[2] + IEC[0] / 2, IEC[3] - IEC[1] / 2, IEC[3] + IEC[1] / 2)
    return z


def shell(n_units: int, base: bool = False, front_window=None, slot_z=None):
    """Shell of one module. ``front_window`` = (x0, x1, z0, z1) in mm from the left/floor;
    default is the generic display + controls window (WIN_MARGIN_X, WIN_Z).
    ``slot_z`` = (z0, z1) of the front air intake slots; default SLOT_Z."""
    w, d, h = module_dims(n_units)
    body = Box(w, d, h, align=MIN3) - Pos(WALL, WALL, WALL) * Box(w - 2 * WALL, d - 2 * WALL, h - 2 * WALL, align=MIN3)
    sites = module_sites(n_units)
    for s in sites:
        body += s.loc * site_boss()
    # front panel: display + controls window, air intake slots
    fx0, fx1, fz0, fz1 = front_window if front_window else (WIN_MARGIN_X, w - WIN_MARGIN_X, WIN_Z[0], WIN_Z[1])
    body -= Pos(fx0, -0.1, fz0) * Box(fx1 - fx0, WALL + 0.2, fz1 - fz0, align=MIN3)
    sz = slot_z if slot_z else SLOT_Z
    nslot = int((w - 24) // SLOT_PITCH)
    x0 = (w - (nslot - 1) * SLOT_PITCH - SLOT_W) / 2
    for i in range(nslot):
        body -= Pos(x0 + i * SLOT_PITCH, -0.1, sz[0]) * Box(SLOT_W, WALL + 0.2, sz[1] - sz[0], align=MIN3)
    # rear: fan opening + holes, USB-C, RP-SMA knockout (closed by a thin skin)
    fx = w - FAN_X_FROM_RIGHT
    body -= Pos(fx, d - WALL / 2, FAN_Z) * Rot(X=90) * Cylinder(FAN_OPEN_D / 2, WALL + 0.2, align=C3)
    for a in (-1, 1):
        for b in (-1, 1):
            body -= Pos(fx + a * FAN_HOLE_PITCH / 2, d - WALL / 2, FAN_Z + b * FAN_HOLE_PITCH / 2) * Rot(X=90) * Cylinder(FAN_HOLE_D / 2, WALL + 0.2, align=C3)
    body -= Pos(USB_X, d - WALL / 2, USB_Z) * Box(USB_C[0], WALL + 0.2, USB_C[1], align=C3)
    skin_len = WALL - SMA_SKIN + 0.1       # blind from outside, the skin stays on the inside
    body -= Pos(SMA_X, d - skin_len / 2 + 0.1, SMA_Z) * Rot(X=90) * Cylinder(SMA_HOLE_D / 2, skin_len, align=C3)
    if base:
        body -= Pos(RJ45[2], d - WALL / 2, RJ45[3]) * Box(RJ45[0], WALL + 0.2, RJ45[1], align=C3)
        body -= Pos(IEC[2], d - WALL / 2, IEC[3]) * Box(IEC[0], WALL + 0.2, IEC[1], align=C3)
    # coupling sites
    for s in sites:
        body -= s.loc * site_cut()
    return body


# ---------------------------------------------------------------- coupler and cap
def coupler_half():
    """Contacts and guide pins of one side, in the site frame of the face they enter (plate surface at S_PLATE,
    core surface at S_PLATE + 11.5). Power pins are drawn loaded: plunger tip on the pad surface."""
    core_s = S_PLATE + PIN_FLANGE_T + PIN_BARREL_L
    plunger, body, sig, stand, guides = [], [], [], [], []
    for pole in ("p48", "pgnd"):
        for (u, v) in pwr_pin_positions(pole):
            plunger.append(cyl(PIN_PLUNGER_D, S_PAD_TOP, S_PLATE, u, v))
            body.append(cyl(PIN_FLANGE_D, S_PLATE, S_PLATE + PIN_FLANGE_T, u, v) + cyl(PIN_BARREL_D, S_PLATE + PIN_FLANGE_T, core_s, u, v))
    for i in range(8):
        top = S_PAD_TOP + SIG_LOADED
        stand.append(cyl(SIG_STANDOFF_D, top, S_PLATE, sig_u(i), SIG_V))
        sig.append(cyl(SIG_PIN_D, S_PAD_TOP, top + 1.0, sig_u(i), SIG_V))
    for sgn in (-1, 1):
        guides.append(cyl(GUIDE_PIN_D, S_PLATE - GUIDE_PIN_TIP, S_PLATE + 4.0, sgn * GUIDE_U, PLATE_VC))
    return {"pogo_power": plunger, "pogo_body": body, "pogo_sig": sig, "standoff": stand, "align_pin": guides}


# coupler frame <-> site frame: A half: (u,v,s) -> (u, v, s-0.5); B half: (u,v,s) -> (-u, v, 0.5-s)
def half_a_loc():
    return Pos(0, 0, -FACE_GAP / 2)


def half_b_loc():
    return Pos(0, 0, FACE_GAP / 2) * Rot(Y=180)


def coupler():
    """Returns dict kind -> list of solids in the coupler frame (origin in the middle of the core)."""
    frame = Pos(0, PLATE_VC, -PLATE_HALF) * extrude(RectangleRounded(PLATE_U, PLATE_V, 4.0), amount=PLATE_T)
    frame -= Pos(0, CORE_VC, 0) * Box(CORE_U, CORE_V, CORE_T, align=C3)
    for loc in (half_a_loc(), half_b_loc()):
        for pole in ("p48", "pgnd"):
            for (u, v) in pwr_pin_positions(pole):     # counterbore for the flange, bore for the barrel
                frame -= loc * (cyl(PIN_FLANGE_D, S_PLATE - 0.1, S_PLATE + PIN_FLANGE_T, u, v)
                                + cyl(PIN_BARREL_D, S_PLATE, S_PLATE + PIN_FLANGE_T + PIN_BARREL_L, u, v))
    for sgn in (-1, 1):
        frame -= Pos(sgn * -LATCH_U, LATCH_V, 0) * Cylinder(LATCH_PLATE_D / 2, PLATE_T + 1, align=C3)
    core = Pos(0, CORE_VC, 0) * Box(CORE_U, CORE_V, CORE_T, align=C3)
    out = {"coupler_frame": [frame], "coupler_core": [core], "pogo_power": [], "pogo_body": [], "pogo_sig": [], "standoff": [],
           "align_pin": []}
    for loc in (half_a_loc(), half_b_loc()):
        for k, v in coupler_half().items():
            out[k] += [loc * s for s in v]
    return out


def coupler_compound():
    parts = coupler()
    return Compound(children=[s for v in parts.values() for s in v], label="coupler")


def rounded_plate(t):
    return extrude(RectangleRounded(FRAME_U, FRAME_V, 4.0), amount=t)


def cap():
    """Cap for one site, in the site frame: flush lid in the ledge, two pegs into the guide holes, one latch hole."""
    plate = Pos(0, PLATE_VC, -CAP_LEDGE_POCKET) * rounded_plate(CAP_LEDGE_POCKET)
    plate -= cyl(LATCH_PLATE_D, -1.0, 0.1, LATCH_U, LATCH_V)
    for s in (-1, 1):
        plate += cyl(GUIDE_PIN_D, POCKET_FLOOR - GUIDE_PIN_TIP, -CAP_LEDGE_POCKET + 0.01, s * GUIDE_U, PLATE_VC)
    return plate


# ---------------------------------------------------------------- assemblies
@dataclass
class Placed:
    name: str
    n_units: int
    cell: tuple         # lower-left-front corner of the grid cell (mm)
    base: bool = False

    @property
    def offset(self):
        return (self.cell[0] + GAP, self.cell[1], self.cell[2] + GAP)


def _site(mod: Placed, name: str) -> Site:
    return next(s for s in module_sites(mod.n_units) if s.name == name)


def site_world(mod: Placed, name: str):
    """(origin, n, u, v) in world coordinates."""
    s = _site(mod, name)
    return vadd(s.origin, mod.offset), s.n, s.u, s.v


ASSEMBLIES = {
    "a_row3": dict(
        modules=[Placed("m0", 1, (0, 0, 0)), Placed("m1", 1, (UNIT_W, 0, 0)), Placed("m2", 1, (2 * UNIT_W, 0, 0))],
        couplers=[("m0", "R", "m1", "L"), ("m1", "R", "m2", "L")]),
    "b_tower2": dict(
        modules=[Placed("m0", 1, (0, 0, 0)), Placed("m1", 1, (0, 0, UNIT_H))],
        couplers=[("m0", "T0", "m1", "B0")]),
    "c_two_on_top": dict(
        modules=[Placed("base", 2, (0, 0, 0), base=True), Placed("top0", 1, (0, 0, UNIT_H)), Placed("top1", 1, (UNIT_W, 0, UNIT_H))],
        couplers=[("base", "T0", "top0", "B0"), ("base", "T1", "top1", "B0")]),
    "d_wide_next_to_narrow": dict(
        modules=[Placed("wide", 2, (0, 0, 0)), Placed("narrow", 1, (2 * UNIT_W, 0, 0))],
        couplers=[("wide", "R", "narrow", "L")]),
}


def coupler_frame_world(a: Placed, sa: str):
    o, n, u, v = site_world(a, sa)
    return Plane(origin=vadd(o, n, FACE_GAP / 2), x_dir=u, z_dir=n)


def build_assembly(name: str, caps: bool = True):
    """Returns list of (label, kind, shape) in world coordinates."""
    spec = ASSEMBLIES[name]
    mods = {m.name: m for m in spec["modules"]}
    cache = {}
    items = []
    used = set()
    for a, sa, b, sb in spec["couplers"]:
        used.add((a, sa))
        used.add((b, sb))
    for m in mods.values():
        key = (m.n_units, m.base)
        if key not in cache:
            cache[key] = shell(m.n_units, m.base)
        off = Location(m.offset)
        items.append((f"{m.name}_shell", "shell", off * cache[key]))
        for s in module_sites(m.n_units):
            items.append((f"{m.name}_{s.name}_facepcb", "facepcb", off * s.loc * face_pcb()))
            for pname, p in site_pads():
                items.append((f"{m.name}_{s.name}_pad_{pname}", "pad", off * s.loc * p))
            if caps and (m.name, s.name) not in used:
                items.append((f"{m.name}_{s.name}_cap", "cap", off * s.loc * cap()))
    for k, (a, sa, b, sb) in enumerate(spec["couplers"]):
        loc = coupler_frame_world(mods[a], sa).location
        for kind, solids in coupler().items():
            for i, sh in enumerate(solids):
                items.append((f"coupler{k}_{kind}{i}", kind, loc * sh))
    return items


# ---------------------------------------------------------------- PCB-fit keep-outs
def site_box(site: Site, u0, u1, v0, v1, s0, s1):
    """Axis-aligned bounding box (module coords) of a box given in the site frame."""
    pts = []
    for u in (u0, u1):
        for v in (v0, v1):
            for s in (s0, s1):
                pts.append(tuple(site.origin[i] + u * site.u[i] + v * site.v[i] + s * site.n[i] for i in range(3)))
    return tuple(min(p[i] for p in pts) for i in range(3)), tuple(max(p[i] for p in pts) for i in range(3))


def keepouts(n_units: int):
    """Obstacles inside the cavity, module coords: list of (name, kind, (min), (max))."""
    out = []
    w, d, h = module_dims(n_units)
    for s in module_sites(n_units):
        out.append((f"{s.name}_boss", "boss", *site_box(s, -BOSS_U / 2, BOSS_U / 2, PLATE_VC - BOSS_V / 2, PLATE_VC + BOSS_V / 2, -BOSS_D, 0)))
        out.append((f"{s.name}_facestack", "facestack", *site_box(s, -FACE_PCB_U / 2, FACE_PCB_U / 2, FACE_PCB_VC - FACE_PCB_V / 2,
                                                                   FACE_PCB_VC + FACE_PCB_V / 2, -STACK_D, 0)))
    z = rear_zones(n_units)
    f, u_ = z["fan"], z["usb"]
    out.append(("fan", "fan", (f[0], d - WALL - FAN_DEPTH, f[2]), (f[1], d - WALL, f[3])))
    out.append(("usb", "usb", (USB_X - 7, d - WALL - 14, USB_Z - 7), (USB_X + 7, d - WALL, USB_Z + 7)))
    return out


# ---------------------------------------------------------------- export + render
COLORS = {
    "shell": (0.78, 0.80, 0.84), "facepcb": (0.10, 0.45, 0.22), "pad": (0.85, 0.65, 0.13), "cap": (0.25, 0.27, 0.32),
    "coupler_frame": (0.95, 0.40, 0.08), "coupler_core": (0.80, 0.45, 0.20), "pogo_power": (0.95, 0.80, 0.20),
    "pogo_body": (0.55, 0.60, 0.70), "pogo_sig": (0.95, 0.80, 0.20), "standoff": (0.95, 0.60, 0.30),
    "align_pin": (0.50, 0.50, 0.55),
}


def _colored(shape, kind, label):
    shape = shape.moved(Location())  # copy
    shape.label = label
    shape.color = Color(*COLORS[kind])
    return shape


def export_parts():
    OUT.mkdir(exist_ok=True)
    for n in (1, 2, 3):
        export_step(_colored(shell(n), "shell", f"module_{n}u_shell"), str(OUT / f"module_{n}u_shell.step"))
    export_step(_colored(shell(2, base=True), "shell", "module_2u_base_shell"), str(OUT / "module_2u_base_shell.step"))
    fp = [_colored(face_pcb(), "facepcb", "face_pcb")] + [_colored(p, "pad", n) for n, p in site_pads()]
    export_step(Compound(children=fp, label="face_pcb"), str(OUT / "face_pcb.step"))
    parts = coupler()
    export_step(Compound(children=[_colored(s, k, k) for k, v in parts.items() for s in v], label="coupler"),
                str(OUT / "coupler.step"))
    export_step(_colored(cap(), "cap", "cap"), str(OUT / "cap.step"))


def export_assembly(name, items):
    OUT.mkdir(exist_ok=True)
    export_step(Compound(children=[_colored(s, k, lab) for lab, k, s in items], label=name), str(OUT / f"assembly_{name}.step"))


def render(items, path, camera, roi=None, size=(1800, 1100), exclude=(), up=(0, 0, 1), scale=None):
    """items: (label, kind, shape). camera: (position, focal). roi: (min, max) world box, every part is
    intersected with it (exact sections for the close-ups). scale: parallel-projection half-height in mm."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, window_size=list(size))
    pl.set_background("white")
    box = None
    if roi:
        lo, hi = roi
        box = Pos(*[(lo[i] + hi[i]) / 2 for i in range(3)]) * Box(*[hi[i] - lo[i] for i in range(3)], align=C3)
    with tempfile.TemporaryDirectory() as td:
        for i, (lab, kind, shape) in enumerate(items):
            if kind in exclude:
                continue
            if box is not None:
                try:
                    shape = shape & box
                    if shape is None or shape.volume < 1e-6:
                        continue
                except Exception:
                    continue
            f = Path(td) / f"{i}.stl"
            export_stl(shape, str(f), tolerance=0.05, angular_tolerance=0.2)
            pl.add_mesh(pv.read(str(f)), color=COLORS[kind], smooth_shading=False, show_edges=False,
                        specular=0.2, ambient=0.25)
    pl.camera_position = [camera[0], camera[1], up]
    if scale:
        pl.camera.parallel_projection = True
        pl.camera.parallel_scale = scale
    pl.screenshot(str(path))
    pl.close()


def _iso_camera(centre, extent, direction):
    diag = math.sqrt(sum(e * e for e in extent))
    k = 1.9 * diag / math.sqrt(sum(x * x for x in direction))
    return tuple(centre[i] + k * direction[i] for i in range(3)), centre


def main():
    RENDER.mkdir(exist_ok=True)
    export_parts()
    for name, spec in ASSEMBLIES.items():
        items = build_assembly(name)
        export_assembly(name, items)
        wmax = max(m.cell[0] + m.n_units * UNIT_W for m in spec["modules"])
        hmax = max(m.cell[2] for m in spec["modules"]) + UNIT_H
        c = (wmax / 2, UNIT_D / 2, hmax / 2)
        render(items, RENDER / f"{name}_iso.png", _iso_camera(c, (wmax, UNIT_D, hmax), (-0.55, -0.85, 0.55)))
        print("rendered", name)
    # rear views: standard 1-unit module (SMA knockout, fan, USB-C) and the 2-unit base variant
    for label, n, base in (("module_1u_rear", 1, False), ("module_2u_base_rear", 2, True)):
        w = module_dims(n)[0]
        render([(label, "shell", shell(n, base))], RENDER / f"{label}.png",
               _iso_camera((w / 2, UNIT_D / 2, UNIT_H / 2), (w, UNIT_D, UNIT_H), (0.45, 0.9, 0.35)))
    # close-ups: sections through the first coupled site of the row (m0.R <-> m1.L)
    items = build_assembly("a_row3")
    mods = {m.name: m for m in ASSEMBLIES["a_row3"]["modules"]}
    o, n, u, v = site_world(mods["m0"], "R")
    c = vadd(o, n, FACE_GAP / 2)
    r = 70.0
    # horizontal section through the middle row of the +48V pins (v = 10) and the guide pins (v = 2) is not one plane:
    # cut at v = 2 (guide pins, bottom row of the +48V pins), seen from above
    r = 60.0
    cv = c[2] + PLATE_VC
    render(items, RENDER / "closeup_site_section_guides.png", ((c[0], c[1], cv + 400), (c[0], c[1], cv)),
           roi=((c[0] - 40, c[1] - r, cv - 20), (c[0] + 40, c[1] + r, cv)), up=(0, 1, 0), scale=48)
    # vertical section through one pin column (u = +4): +48V and GND pins with flange, barrel, core and pads, from the front
    y_cut = c[1] + u[1] * PWR_PITCH / 2
    cz = c[2] + (PWR_PAD_V["p48"] + PWR_PAD_V["pgnd"]) / 2
    render(items, RENDER / "closeup_site_section_pogo.png", ((c[0], c[1] - 400, cz), (c[0], c[1], cz)),
           roi=((c[0] - 40, y_cut, cz - 40), (c[0] + 40, y_cut + 30, cz + 40)), scale=38)
    print("done")


if __name__ == "__main__":
    main()
