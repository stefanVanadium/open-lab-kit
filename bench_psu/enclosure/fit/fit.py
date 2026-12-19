"""bench_psu enclosure fit check: Mainboard + tall parts + front panel + 6 face stacks in the 2-unit shell.
Run: DISPLAY=:1 /path/to/venv/python fit.py   (needs build123d for housing.py, pyvista for renders)
Sizes marked ASSUMPTION are not from a datasheet: replace them when the real part is chosen.
"""
import json, sys, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
HOUSING = HERE.parents[2] / "module_housing"
sys.path.insert(0, str(HOUSING))
import housing as h
import screens as sc

W, D, H = h.module_dims(2)           # 219 x 230 x 89
IN = (h.WALL, h.WALL, h.WALL), (W - h.WALL, D - h.WALL, H - h.WALL)
C = 3.0                              # required clearance, mm

def box(name, group, x, y, z, dx, dy, dz, note=""):
    return dict(name=name, group=group, lo=np.array([x, y, z], float), hi=np.array([x + dx, y + dy, z + dz], float), note=note)

items = []
# ---- Mainboard: real parts from board_parts.json. The board is turned 180 deg: XT60 to the left wall, heatsink in
# front of the fan, output lugs and panel header to the front right. KiCad (x, y) -> module (BX + 160 - x, BY + y).
BX, BY, BZ = 42.5, 23.0, 38.0         # BZ: the 14.5 mm capacitors on the back clear the panel jacks (z 20)
bt, SPACER, HS_H, HS_BASE = 1.6, 5.0, 21.0, 2.8   # heatsink spacers 5.0 mm, Wakefield SKV606021-AL 60 x 60 x 21, base 2.8
B = json.loads((HERE / "board_parts.json").read_text())
items.append(box("mainboard", "board", BX, BY, BZ, 160, 100, bt, "bench_psu.kicad_pcb outline"))
def on_board(name, b, z0, dz, side, note):
    z = BZ + bt + z0 if side == "F" else BZ - z0 - dz
    items.append(box(name, "board", BX + 160 - b[2], BY + b[1], z, b[2] - b[0], b[3] - b[1], dz, note))
for p in B["parts"]:
    on_board(p["ref"], p["box"], 0, p["h"], p["side"], p["src"])
hx = [p[0] for p in B["heatsink_holes"]]; hy = [p[1] for p in B["heatsink_holes"]]
cx, cy = (min(hx) + max(hx)) / 2, (min(hy) + max(hy)) / 2
on_board("heatsink", (cx - 30, cy - 30, cx + 30, cy + 30), SPACER, HS_H, "F", "Wakefield SKV606021-AL")
XT = [i for i in items if i["name"] in ("J1", "J3", "J5", "J7", "J9", "J11")]
PLUG = 40.0                           # ASSUMPTION: XT60 plug body outside the board edge + 12 AWG bend
# ---- 6 face stacks and bosses, fan, USB-C from housing.py ----
for n, kind, lo, hi in h.keepouts(2):
    items.append(dict(name=n, group="shell", lo=np.array(lo, float), hi=np.array(hi, float), note=kind))
# ---- front panel (screens.py layout B, 2 units) ----
Wp, panel = sc.layout("B", 2)
panel.append(dict(kind="toggle", box=(190.0, 46.0, 202.0, 58.0)))      # TOGGLE_XZ in psu_housing.py
DEPTH = {"glass": 3.5, "knob": 15.0, "jack": 28.6, "key": 5.0, "toggle": 20.0}   # glass: DM-TFT40-389 3.5 mm (DS); jack: Cliff CL1450 28.6 mm (reseller, worst of 23 / 28.6); knob, key, toggle: ASSUMPTION (no MPN yet)
for i, it in enumerate(panel):
    if it["kind"] == "active":
        continue
    x0, z0, x1, z1 = it["box"]
    items.append(box(f"panel {it['kind']} {i}", "front", x0, h.WALL, z0, x1 - x0, DEPTH[it["kind"]], z1 - z0, "screens.py layout B 2u"))

def dist(a, b):
    d = np.maximum(0, np.maximum(a["lo"] - b["hi"], b["lo"] - a["hi"]))
    return float(np.linalg.norm(d))
def overlap(a, b):
    return bool(np.all(a["lo"] < b["hi"] - 1e-9) and np.all(b["lo"] < a["hi"] - 1e-9))

lines = []
fails = 0
def rep(ok, msg):
    global fails
    lines.append(("PASS  " if ok else "FAIL  ") + msg)
    fails += (not ok)
# walls
for it in items:
    if it["group"] in ("shell",) and it["note"] in ("fan", "usb"):
        pass
    m = min(*(it["lo"] - np.array(IN[0])), *(np.array(IN[1]) - it["hi"]))
    if it["group"] != "shell" and it["name"] != "mainboard":
        pass
# clearance of each board part and board to every non-board item, and front items to board parts
worst = {}
near = []
for a in items:
    for b in items:
        if a is b or id(a) > id(b):
            continue
        ga, gb = a["group"], b["group"]
        if ga == gb and ga != "board":
            continue
        if ga == "shell" and gb == "shell":
            continue
        if ga == "board" and gb == "board":
            if a["name"] == "mainboard" or b["name"] == "mainboard":
                continue
            if overlap(a, b):
                rep(False, f"parts overlap on the board: {a['name']} / {b['name']}")
            elif "heatsink" in (a["name"], b["name"]) and not {a["name"], b["name"]} & {"Q52", "Q53"} and (a["hi"][2] > BZ + bt and b["hi"][2] > BZ + bt):
                near.append((dist(a, b), a["name"], b["name"]))
            continue
        d = dist(a, b)
        key = (ga, gb)
        if key not in worst or d < worst[key][0]:
            worst[key] = (d, a["name"], b["name"])
for (ga, gb), (d, na, nb) in sorted(worst.items()):
    rep(d >= C, f"{ga} vs {gb}: min clearance {d:.1f} mm ({na} / {nb}), need >= {C:.0f}")
# walls: every board and front item inside the inner box with margin
for g in ("board", "front"):
    ms = []
    for it in items:
        if it["group"] != g:
            continue
        lo_m = it["lo"] - np.array(IN[0]); hi_m = np.array(IN[1]) - it["hi"]
        ms.append((min(lo_m.min(), hi_m.min()), it["name"]))
    m, n = min(ms)
    # the front items touch the panel wall by design (y min): ignore that axis
    if g == "front":
        ms = [(min((it["lo"] - np.array(IN[0]))[[0, 2]].min(), (np.array(IN[1]) - it["hi"]).min()), it["name"]) for it in items if it["group"] == "front"]
        m, n = min(ms)
    rep(m >= C or g == "front" and m >= 0, f"{g} items vs inner walls: min margin {m:.1f} mm ({n})")
# board parts vs each other: report the tallest envelope
top = max(it["hi"][2] for it in items if it["group"] == "board")
rep(top <= H - h.WALL - C, f"tallest part top z = {top:.1f} mm, ceiling inner face at {H - h.WALL:.1f}, margin {H - h.WALL - top:.1f} mm")
hs = next(i for i in items if i["name"] == "heatsink"); fan = next(i for i in items if i["name"] == "fan")
d, na, nb = min(near)
rep(d >= 0.7, f"heatsink to the nearest tall part on the board: {d:.2f} mm ({na} / {nb}), need >= 0.7 (hole slop + placement)")
gap = SPACER - 4.57, SPACER - 4.30    # TO-220 height 4.30-4.57 mm (Infineon PG-TO220-3, dimension A)
rep(0.40 <= gap[0] and gap[1] <= 0.75, f"gap FET tab to heatsink {gap[0]:.2f}-{gap[1]:.2f} mm for a 1.0 mm soft gap pad ({100 * (1 - gap[1]):.0f}-{100 * (1 - gap[0]):.0f} % compression)")
left = min(i["lo"][0] for i in XT) - h.WALL
rep(left >= PLUG, f"room for the XT60 plugs and wire bend: {left:.1f} mm, need >= {PLUG:.0f}")
rep(abs(max(i["lo"][0] for i in XT) - BX) < 0.2, "XT60 mating faces at the board edge")
# airflow
ov = min(hs["hi"][0], fan["hi"][0]) - max(hs["lo"][0], fan["lo"][0])
rep(ov >= 45, f"heatsink and fan overlap {ov:.0f} of 60 mm in width")
rep(fan["lo"][2] <= hs["lo"][2] and fan["hi"][2] >= hs["hi"][2], "heatsink fins inside the height of the fan")
rep(fan["lo"][1] - hs["hi"][1] >= C, f"heatsink to fan keep-out gap {fan['lo'][1] - hs['hi'][1]:.1f} mm")
QF, V = 29.2 / 3600, 1.016            # NF-A6x25 free-air flow (m3/s); 200 LFM of the heatsink rating (m/s)
v_open = QF / ((W - 2 * h.WALL) * (H - 2 * h.WALL) * 1e-6)
need = 60 * (HS_H - HS_BASE) * 1e-6 * V
lines.append(f"INFO  no duct: {v_open:.2f} m/s average in the empty box even at free-air flow, below the {V:.2f} m/s of the 0.90 K/W rating -> a duct from heatsink to fan is REQUIRED")
rep(need <= 0.35 * QF, f"with a duct the heatsink needs {need * 3600:.1f} m3/h, {100 * need / QF:.0f} % of the fan free-air flow (limit 35 %, the real operating point is not known)")
duct = box("duct", "duct", hs["lo"][0], hs["hi"][1], hs["lo"][2] + HS_BASE, 193.0 - hs["lo"][0], fan["lo"][1] - hs["hi"][1], hs["hi"][2] - hs["lo"][2] - HS_BASE)
hit = [i["name"] for i in items if overlap(duct, i)]
rep(not hit, f"straight duct {duct['hi'][0] - duct['lo'][0]:.0f} x {duct['hi'][2] - duct['lo'][2]:.0f} mm from heatsink to fan is free {hit or ''}")
items.append(duct)
out = HERE / "fit_report.txt"
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines)); print("FAILS:", fails)

# ---- renders ----
import pyvista as pv
COL = {"duct": (0.3, 0.7, 0.95), "board": (0.1, 0.5, 0.25), "shell": (0.85, 0.35, 0.1), "front": (0.2, 0.3, 0.8)}
def scene(view, path):
    pl = pv.Plotter(off_screen=True, window_size=(1600, 1000))
    pl.set_background("white")
    pl.add_mesh(pv.Box(bounds=(0, W, 0, D, 0, H)), style="wireframe", color="black", line_width=1.5)
    for it in items:
        b = (it["lo"][0], it["hi"][0], it["lo"][1], it["hi"][1], it["lo"][2], it["hi"][2])
        c = COL[it["group"]]
        if it["name"].startswith("heatsink"): c = (0.6, 0.6, 0.65)
        if it["name"].startswith("PS"): c = (0.2, 0.2, 0.2)
        if it["name"] in ("L4", "C89"): c = (0.1, 0.1, 0.6)
        if it["note"] == "boss": pl.add_mesh(pv.Box(bounds=b), color=c, opacity=0.12); continue
        pl.add_mesh(pv.Box(bounds=b), color=c, opacity=0.35 if it["group"] == "duct" else 0.9 if it["group"] != "shell" else 0.45, show_edges=True)
    cx, cy, cz = W / 2, D / 2, H / 2
    if view == "iso": pl.camera_position = [(cx - 330, cy - 420, cz + 300), (cx, cy, cz), (0, 0, 1)]
    elif view == "front": pl.camera_position = [(cx, -500, cz), (cx, cy, cz), (0, 0, 1)]
    else: pl.camera_position = [(cx, cy, 620), (cx, cy, 0), (0, 1, 0)]
    pl.screenshot(str(path)); pl.close()
for v in ("iso", "front", "top"):
    scene(v, HERE / f"fit_{v}.png")
