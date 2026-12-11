"""bench_psu enclosure fit check: Mainboard + tall parts + front panel + 6 face stacks in the 2-unit shell.
Run: DISPLAY=:1 /path/to/venv/python fit.py   (needs build123d for housing.py, pyvista for renders)
Sizes marked ASSUMPTION are not from a datasheet: replace them when the real part is chosen.
"""
import sys, itertools, math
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
# ---- Mainboard (outline 160 x 100 read from bench_psu.kicad_pcb Edge.Cuts, 1.6 mm) ----
BX, BY, BZ = 30.0, 24.0, 25.5         # board lower corner in module coords: above the bottom site bosses (top z 22.5) + 3 mm, on standoffs
bt = 1.6
items.append(box("mainboard", "board", BX, BY, BZ, 160, 100, bt, "bench_psu.kicad_pcb outline"))
def on_board(name, x, y, dx, dy, dz, note):
    items.append(box(name, "board", BX + x, BY + y, BZ + bt, dx, dy, dz, note))
on_board("brick CHS400", 8, 8, 58.9, 37.3, 12.7, "CHS4004848 baseplate option: 58.9 x 37.3 x 12.7, 90 g max (DS p.19); standard 58.4 x 36.8 x 9.5, 60 g")
for i in range(3):
    on_board(f"electrolytic {i+1}", 74 + 14 * i, 10, 10, 10, 20, "NXA100V100M10*20 (LCSC C371307): D10 x L20; 100 uF 100 V does not exist in 10 x 16 (DS p.3)")
on_board("inductor L4", 74, 20.2, 27.9, 19.8, 17.78, "MTP2918E-100M-H (C20069087): 27.9 x 19.8 x 17.78 max (COILMX DS); position is a placeholder until PCB placement")
on_board("SKM10C-12", 118, 6, 25.4, 25.4, 10.2, "25.4 x 25.4 x 10.2 (Mean Well DS); mass not in DS")
on_board("heatsink", 80, 40, 70, 50, 35, "ASSUMPTION: 70 x 50 x 35 extruded Al for 2 x IPP075 + LM5177, fins along Y to the fan")
for i in range(6):
    on_board(f"XT60PW {i+1}", 6 + 25 * (i % 3), 52 + 22 * (i // 3), 8.4, 18.2, 15.5, "Amass XT60PW-M spec: 18.2 x 8.4 x 15.5")
# ---- 6 face stacks and bosses, fan, USB-C from housing.py ----
for n, kind, lo, hi in h.keepouts(2):
    items.append(dict(name=n, group="shell", lo=np.array(lo, float), hi=np.array(hi, float), note=kind))
# ---- front panel (screens.py layout B, 2 units) ----
Wp, panel = sc.layout("B", 2)
DEPTH = {"glass": 3.5, "knob": 15.0, "jack": 28.6, "key": 5.0}   # glass: DM-TFT40-389 3.5 mm (DS); jack: Cliff CL1450 28.6 mm (reseller, worst of 23 / 28.6); knob, key: ASSUMPTION (no MPN yet)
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
# airflow: free gap between heatsink rear face and fan keep-out
hs = next(i for i in items if i["name"] == "heatsink"); fan = next(i for i in items if i["name"] == "fan")
rep(fan["lo"][1] - hs["hi"][1] >= C, f"heatsink to fan keep-out gap {fan['lo'][1] - hs['hi'][1]:.1f} mm")
out = HERE / "fit_report.txt"
out.write_text("\n".join(lines) + "\n")
print("\n".join(lines)); print("FAILS:", fails)

# ---- renders ----
import pyvista as pv
COL = {"board": (0.1, 0.5, 0.25), "shell": (0.85, 0.35, 0.1), "front": (0.2, 0.3, 0.8)}
def scene(view, path):
    pl = pv.Plotter(off_screen=True, window_size=(1600, 1000))
    pl.set_background("white")
    pl.add_mesh(pv.Box(bounds=(0, W, 0, D, 0, H)), style="wireframe", color="black", line_width=1.5)
    for it in items:
        b = (it["lo"][0], it["hi"][0], it["lo"][1], it["hi"][1], it["lo"][2], it["hi"][2])
        c = COL[it["group"]]
        if it["name"].startswith("heatsink"): c = (0.6, 0.6, 0.65)
        if it["name"].startswith("brick"): c = (0.2, 0.2, 0.2)
        if it["name"].startswith("electro"): c = (0.1, 0.1, 0.6)
        if it["note"] == "boss": pl.add_mesh(pv.Box(bounds=b), color=c, opacity=0.12); continue
        pl.add_mesh(pv.Box(bounds=b), color=c, opacity=0.9 if it["group"] != "shell" else 0.45, show_edges=True)
    cx, cy, cz = W / 2, D / 2, H / 2
    if view == "iso": pl.camera_position = [(cx - 330, cy - 420, cz + 300), (cx, cy, cz), (0, 0, 1)]
    elif view == "front": pl.camera_position = [(cx, -500, cz), (cx, cy, cz), (0, 0, 1)]
    else: pl.camera_position = [(cx, cy, 620), (cx, cy, 0), (0, 1, 0)]
    pl.screenshot(str(path)); pl.close()
for v in ("iso", "front", "top"):
    scene(v, HERE / f"fit_{v}.png")
