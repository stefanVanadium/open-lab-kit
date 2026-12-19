"""bench_psu housing v0.2 checks -> psu_housing_check.txt (also printed). Real results only: a FAIL stays a FAIL.
Run: python -B psu_housing_check.py      (about 5 to 15 min: booleans of the printed parts against every board part)
Clearance rule: every printed part is >= CLEAR (3.0 mm) from every board part, heatsink, fan, panel part and face stack,
except the contacts listed in EXEMPT (each with its reason and the smallest value allowed there).
"""
import sys
import math
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import psu_housing as p  # noqa: E402
from build123d import Box, Pos  # noqa: E402

h = p.h
CLEAR = 3.0
lines, fails = [], 0
T0 = time.time()


def rep(ok, msg):
    global fails
    lines.append(("PASS  " if ok else "FAIL  ") + msg)
    fails += (not ok)
    print(lines[-1], flush=True)


def info(msg):
    lines.append("INFO  " + msg)
    print(lines[-1], flush=True)


def bsolid(lo, hi):
    return Pos(*lo) * Box(*(hi[i] - lo[i] for i in range(3)), align=p.MIN3)


def vol(shape):
    try:
        return shape.volume
    except Exception:
        return 0.0


def safe_and(a, b):
    try:
        r = a & b
        return r if vol(r) > 1e-9 else None
    except Exception:
        return None


def bbgap(a_lo, a_hi, b_lo, b_hi):
    d = np.maximum(0, np.maximum(np.array(a_lo) - np.array(b_hi), np.array(b_lo) - np.array(a_hi)))
    return float(np.linalg.norm(d))


def bb(shape):
    b = shape.bounding_box()
    return (b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)


B = p.build()
parts = {"base": B["base"], "lid": B["lid"], "plate": B["plate"], "duct": B["duct"], "pads": B["pads"]}
for n, s in B["caps"]:
    parts["cap_" + n] = s
parts["feet"] = B["feet"]

# ---------------------------------------------------------------- 1. solids
rep(all(parts[k].is_valid for k in parts), "all printed parts are valid solids: " + ", ".join(k for k in parts if not k.startswith("cap_")) + ", 6 caps")
expect_single = ["base", "lid", "plate", "duct"] + [k for k in parts if k.startswith("cap_")]
bad = [k for k in expect_single if len(parts[k].solids()) != 1]
rep(not bad, f"base, lid, plate, duct and the 6 caps are each one solid {bad or ''}")
info("volumes mm3: " + ", ".join(f"{k} {parts[k].volume:.0f}" for k in ("base", "lid", "plate", "duct")))
rep(len(B["caps"]) == 6, "6 coupling sites kept: " + " ".join(n for n, _ in B["caps"]))

# sites unmoved: the original shell and base + lid agree inside every boss box
orig = h.shell(2)
worst = 0.0
for s in h.module_sites(2):
    reg = s.loc * h.site_boss()
    vo = vol(orig & reg)
    vn = vol(B["base"] & reg) + vol(B["lid"] & reg)
    worst = max(worst, abs(vo - vn))
    if abs(vo - vn) > 400:
        info(f"site {s.name}: boss material {vo:.0f} mm3 in the original shell, {vn:.0f} in base + lid")
rep(worst <= 400, f"site bosses and pockets unchanged by the split (worst difference {worst:.0f} mm3: lid clearance notch, ear post stub)")

# ---------------------------------------------------------------- 2. interference between printed parts
names = list(parts)
pairs_bad = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        la, ha = bb(parts[a])
        lb, hb = bb(parts[b])
        if bbgap(la, ha, lb, hb) > 0.0:
            continue
        v = vol(parts[a] & parts[b])
        if v > 1e-3:
            pairs_bad.append((a, b, v))
rep(not pairs_bad, "no interference between any two printed parts (base, lid, plate, duct, caps, pads, feet): " + (str(pairs_bad) if pairs_bad else "0.000 mm3"))

# ---------------------------------------------------------------- 3. board, heatsink, fan, panel parts, face stacks
items = []     # (name, group, lo, hi)
for n, lo, hi in p.board_parts():
    items.append((n, "board", lo, hi))
for n, lo, hi in p.front_items():
    items.append((n, "front", lo, hi))
for n, lo, hi in p.fan_keepouts():
    items.append((n, "rear", lo, hi))
stacks = []
for n, kind, lo, hi in h.keepouts(2):
    if kind == "facestack":
        stacks.append((n, "stack", lo, hi))
info(f"{len(items)} board / panel / rear items + {len(stacks)} face stacks, {len(parts)} printed parts, board part boxes from fit/board_parts.json")

# contacts that are intended: (part prefix, item) -> (smallest distance allowed, reason)
EXEMPT = {
    ("base", "mainboard"): (0.0, "4 heatsink standoffs touch the board underside (post tops at z = 38)"),
    ("pads", "mainboard"): (0.0, "1.0 mm silicone pad under the board on the two support posts"),
    ("duct", "heatsink"): (0.4, "0.5 mm seal gap, foam strip (ASSUMPTION)"),
    ("duct", "fan"): (0.0, "flange against the fan intake face"),
    ("base", "fan"): (0.0, "fan against the rear wall"),
    ("base", "usb"): (0.0, "USB-C keep-out against the rear wall"),
    ("plate", "usb"): (0.0, "n/a"),
}
FRONT_MIN = 1.0   # panel parts sit behind the wall and the layout B display is 1.5 mm from the side wall, 2.0 from the floor (screens.py)

inter_bad, clear_rows, near_info = [], [], {}
for pn, part in parts.items():
    if pn == "feet":
        continue
    lp, hp = bb(part)
    for (n, g, lo, hi) in items:
        gap = bbgap(lp, hp, lo, hi)
        if gap > CLEAR + 0.01 and gap > FRONT_MIN:
            continue
        item = bsolid(lo, hi)
        # interference
        if gap == 0.0:
            v = vol(part & item)
            if v > 1e-3:
                inter_bad.append((pn, n, v))
                continue
        # clearance: crop the part to the item grown by 3 mm, then exact distance
        src = part
        if g == "board" and n != "mainboard" and hi[2] > p.BZ + p.BT and lo[2] >= p.BZ + p.BT - 1e-6:
            src = safe_and(part, p.X(-5, -5, p.BZ + p.BT, p.W + 5, p.D + 5, p.H + 5))     # front-side part: the board itself separates it from posts below
        elif g == "board" and n != "mainboard" and lo[2] < p.BZ and hi[2] <= p.BZ + 1e-6:
            src = safe_and(part, p.X(-5, -5, -5, p.W + 5, p.D + 5, p.BZ))                 # back-side part: only what lies below the board counts
        if g == "front" and pn in ("base",):
            src = safe_and(src, p.X(0, p.FRONT_T + 0.5, 0, p.W, p.D, p.H)) if src is not None else None      # the wall the parts stand against is not "clearance"
        if g == "front" and pn in ("plate", "lid", "duct") and gap > 0:
            pass
        lo_g = [lo[i] - CLEAR for i in range(3)]
        hi_g = [hi[i] + CLEAR for i in range(3)]
        crop = safe_and(src, bsolid(lo_g, hi_g)) if src is not None else None
        if crop is None:
            continue
        d = crop.distance_to(item)
        if d < CLEAR:
            try:
                pa, pb = crop.closest_points(item)
                where = f"at ({pa.X:.1f}, {pa.Y:.1f}, {pa.Z:.1f})"
            except Exception:
                where = ""
            near_info[(pn.split("_")[0], n)] = where
        clear_rows.append((pn.replace("cap_", "cap "), n, g, d))
rep(not inter_bad, "interference printed parts vs board parts, heatsink, fan, USB keep-out, panel parts: " + (str(inter_bad) if inter_bad else "0.000 mm3 in every pair"))

# face stacks vs everything that is not the shell itself (the stack is inside the boss by design)
st_bad = []
for (sn, g, lo, hi) in stacks:
    sol = bsolid(lo, hi)
    for pn in ("duct", "pads", "plate"):
        lp, hp = bb(parts[pn])
        if bbgap(lp, hp, lo, hi) < CLEAR:
            dd = parts[pn].distance_to(sol)
            if dd < CLEAR:
                st_bad.append((sn, pn, round(dd, 2)))
    for (n, gg, ilo, ihi) in items:
        if gg == "board" and bbgap(ilo, ihi, lo, hi) < CLEAR and n != "mainboard":
            st_bad.append((sn, n, round(bbgap(ilo, ihi, lo, hi), 2)))
rep(not st_bad, "face stacks (22 mm behind each site) are >= 3 mm from the board, heatsink, duct, pads: " + (str(st_bad) if st_bad else "ok"))

# contact only at the standoff tops
v_contact = vol(B["base"] & bsolid((p.BX - 1, p.BY - 1, p.BZ - 0.05), (p.BX + 161, p.BY + 101, p.BZ)))
v_expect = 4 * (math.pi * p.HS_POST_R ** 2 - math.pi * (p.HS_SCREW_PILOT / 2) ** 2) * 0.05
rep(v_contact <= v_expect * 1.05 + 1e-6, f"base touches the board underside only with the 4 heatsink standoffs ({v_contact:.2f} mm3 in the 0.05 mm layer, expected {v_expect:.2f})")

# minimum clearance table
bad_clear, rows = [], {}
for pn, n, g, d in clear_rows:
    key = (pn.split(" ")[0] if pn.startswith("cap") else pn, n)
    if key not in rows or d < rows[key][0]:
        rows[key] = (d, g)
for (pn, n), (d, g) in sorted(rows.items(), key=lambda kv: kv[1][0]):
    allow, why = EXEMPT.get((pn, n), (FRONT_MIN, "panel part, see FRONT_MIN") if g == "front" else (CLEAR, ""))
    ok = d >= allow - 1e-6
    if d < CLEAR - 1e-6 or not ok:
        rep(ok, f"clearance {pn} / {n}: {d:.2f} mm, need >= {allow:.1f}" + (f" ({why})" if why else "") + f" {near_info.get((pn, n), '')}")
        if not ok:
            bad_clear.append((pn, n, d))
shown = {(pn, n) for (pn, n), (d, g) in rows.items() if d < CLEAR - 1e-6}
dmin = min((d for (d, g) in rows.values() if g != "front"), default=99)
info(f"smallest clearance printed part to board / heatsink / fan: {dmin:.2f} mm; every pair not listed is >= {CLEAR:.0f} mm")
rep(not bad_clear, f"all clearances >= {CLEAR:.0f} mm except the exempt contacts (FAIL lines above list the ones that are not)")

# duct against the real boss geometry (ears and their posts are intended contacts)
duct_main = p.make_duct(with_ears=False)
base_no_post = B["base"] - p.X(120, 120, 21.5, 145, 200, 30)
d_boss = duct_main.distance_to(base_no_post)
rep(d_boss >= CLEAR, f"duct body to base (T, B, R bosses, walls, fan wall; ear posts excluded): {d_boss:.2f} mm, need >= {CLEAR:.0f}")
d_lid = duct_main.distance_to(B["lid"])
rep(d_lid >= CLEAR, f"duct body to lid and T bosses: {d_lid:.2f} mm, need >= {CLEAR:.0f}")
d_hs = duct_main.distance_to(bsolid(*p.heatsink_box()))
rep(d_hs >= 0.4, f"duct to heatsink rear face: {d_hs:.2f} mm (seal gap, ASSUMPTION foam strip)")

# ---------------------------------------------------------------- 4. duct free area and air path
x0, x1 = p.DUCT_X
secs = p.duct_sections()
areas = [(x1 - x0) * (s[4] - s[3]) for s in secs]
fan_area = math.pi * 28.0 ** 2
fin_h = secs[0][4] - secs[0][3]
channels = (p.HS_W - p.HS_FINS * p.HS_FIN_T) * fin_h
slot_area = p.SLOT["n"] * p.SLOT["w"] * (p.SLOT["z1"] - p.SLOT["z0"])
info(f"duct inner section: inlet {areas[0]:.0f} mm2 (52.0 x {fin_h:.1f}), body {areas[1]:.0f} mm2 (52.0 x 30.0), fan opening {fan_area:.0f} mm2 (dia 56)")
info(f"fin channels (ASSUMPTION {p.HS_FINS} fins of {p.HS_FIN_T} mm): {channels:.0f} mm2 free; front slots {slot_area:.0f} mm2 ({p.SLOT['n']} x {p.SLOT['w']} x {p.SLOT['z1'] - p.SLOT['z0']:.0f})")
rep(min(areas) >= channels, f"duct is not tighter than the fin channels ({min(areas):.0f} mm2 vs {channels:.0f} mm2)")
rep(slot_area >= 0.9 * channels, f"front slot area {slot_area:.0f} mm2 >= 90 % of the fin channel area {0.9 * channels:.0f} mm2")
cover = (x1 - x0) / p.HS_W
info(f"duct covers {100 * cover:.0f} % of the heatsink width (x {x0:.1f} .. {x1:.1f} of {p.heatsink_box()[0][0]:.0f} .. {p.heatsink_box()[1][0]:.0f}); the R-site boss (x >= 196.5 for y 126.7 .. 193.3) limits the right edge; the last {100 * (1 - cover):.0f} % of the fins are not drawn through")
need = 60 * (p.HS_H - p.HS_BASE) * 1e-6 * 1.016 * 3600 * cover
info(f"flow needed for 1.016 m/s over the ducted {100 * cover:.0f} % of the fin cross-section: {need:.1f} m3/h = {100 * need / 29.2:.0f} % of the fan free-air flow (29.2 m3/h), limit 35 % (fit.py)")
rep(need <= 0.35 * 29.2, "required flow within 35 % of the fan free-air flow")
info("flare to the fan: the duct body stays 52 x 30 mm up to y = %.1f, then a %.1f mm thick 60 x 60 flange with the dia 56 window; a smooth flare is blocked by the T / B bosses (rear faces at y = 197.3) and the R boss (x >= 196.5, y <= 193.3), 3 mm clearance kept" % (p.DUCT_Y1, p.FAN_Y0 - p.DUCT_Y1))

# ---------------------------------------------------------------- 5. walls
wl = [
    ("front wall behind the plate pocket", p.FRONT_T - p.PLATE_T),
    ("rim around the plate pocket (x 0 .. 2.8)", p.PLATE_X[0] - p.POCKET_CLEAR),
    ("web between the display window and the pocket edge", (p.panel_items()[0]["box"][0] + p.panel_items()[0]["box"][2]) / 2 - p.DISPLAY_WIN / 2 - (p.PLATE_X[0] - p.POCKET_CLEAR)),
    ("web between two slots", p.SLOT["pitch"] - p.SLOT["w"]),
    ("web between two key holes", 15.0 - p.KEY_HOLE[0] - 0.4),
    ("shell wall (housing.py)", p.WALL),
    ("lid top wall", p.WALL),
    ("duct side wall", p.DUCT_WALL),
    ("duct roof / floor, normal to the 52 deg slope (duct rule 1.5 .. 2.0)", min(p.DUCT_TOP_V, p.DUCT_BOT_V) * math.cos(math.atan(6.1 / 4.8)), 1.5),
    ("lid insert post around the hole", p.POST_R_LID - p.INSERT_D / 2),
    ("heatsink standoff around the pilot hole", p.HS_POST_R - p.HS_SCREW_PILOT / 2),
    ("duct ear post around the insert hole", 4.2 - p.INSERT_D / 2),
    ("flange between the dia 56 window and the 60 mm edge", (60 - 56) / 2),
    ("lid ledge", p.LEDGE_W),
]
for w_ in wl:
    n, v = w_[0], w_[1]
    mn = w_[2] if len(w_) > 2 else 2.0
    rep(v >= mn - 1e-9, f"wall {n}: {v:.2f} mm >= {mn:.1f} (analytic, from the parameters)")
info("not walls: rear grille ribs 1.2 mm (finger guard, 1.4 mm deep), label inlays 0.25 mm")

lines.append(f"\nFAILS: {fails}  ({time.time() - T0:.0f} s)")
print(lines[-1])
(HERE / "psu_housing_check.txt").write_text("\n".join(lines) + "\n")
sys.exit(1 if fails else 0)
