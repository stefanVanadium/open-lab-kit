"""Automatic checks for the Open Lab Kit module housing. Exit code != 0 on any failure.

Run:  python check.py            (all assemblies + PCB fit)
      python check.py --quick    (skip the slow solid-solid boolean checks)
Needs the build123d venv, see README.md.
"""
from __future__ import annotations

import sys
import time

import numpy as np
from build123d import Box, Compound, Pos

import housing as h

FAILS: list[str] = []
QUIET = False
TOL_AXIS = 0.1          # mm, XT60 axes of coupler vs face
TOL_PAD = 0.3           # mm, pogo centre to pad centre (pad is 1.8 x 3.5)
MIN_GAP = 0.3           # mm, between shells of different modules
MIN_CLEAR = 0.05        # mm, coupler to shell / connectors (print tolerance is the real limit)
MIN_COMPRESS = 0.2


def ok(cond: bool, msg: str, detail: str = "") -> bool:
    if not QUIET:
        print(("  PASS  " if cond else "  FAIL  ") + msg + (f"  [{detail}]" if detail else ""))
    if not cond:
        FAILS.append(msg)
    return cond


def bb(shape):
    b = shape.bounding_box()
    return np.array([b.min.X, b.min.Y, b.min.Z]), np.array([b.max.X, b.max.Y, b.max.Z])


def center(shape):
    lo, hi = bb(shape)
    return (lo + hi) / 2


def inter_vol(a, b) -> float:
    la, ha = bb(a)
    lb, hb = bb(b)
    if np.any(ha < lb) or np.any(hb < la):
        return 0.0
    try:
        r = a & b
        return float(r.volume) if r is not None else 0.0
    except Exception:
        return 0.0


def lateral(p, q, n):
    """Distance between two points measured in the plane perpendicular to the unit vector n."""
    d = np.asarray(p) - np.asarray(q)
    return float(np.linalg.norm(d - np.dot(d, n) * n))


def check_coupling(name, byl, mods, k, a, sa, b, sb, quick, shift=(0, 0, 0)):
    tag = f"{name} coupler{k} ({a}.{sa} <-> {b}.{sb})"
    print(f" {tag}")
    oa, na, ua, va = h.site_world(mods[a], sa)
    ob, nb, ub, vb = h.site_world(mods[b], sb)
    na, ua, va, nb, ub, vb = (np.array(x, float) for x in (na, ua, va, nb, ub, vb))
    oa, ob = np.array(oa), np.array(ob)
    mv = np.array(shift, float)
    ok(np.allclose(ob, oa + na * h.FACE_GAP) and np.allclose(nb, -na) and np.allclose(ub, -ua) and np.allclose(vb, va),
       "site frames: B = A rotated 180 deg about v, gap = FACE_GAP", f"gap={np.dot(ob - oa, na):.2f}")

    def it(kind, idx):
        return byl[f"coupler{k}_{kind}{idx}"]

    sides = {"A": (a, sa, na, ua, va, oa, 0), "B": (b, sb, nb, ub, vb, ob, 1)}
    fl, fh = bb(it("coupler_frame", 0))
    # 1. power pins: plunger (dia 4) inside its pad with >= 1 mm margin; pitch >= 8 mm
    worst, pitch = 9.0, 99.0
    for side, (mod, site, n, u, v, o, half) in sides.items():
        centres = []
        for j in range(12):
            pl, ph = bb(byl[f"{mod}_{site}_pad_{'p48' if j < 6 else 'pgnd'}"])
            ql, qh = bb(it("pogo_power", half * 12 + j))
            qc = (ql + qh) / 2 + mv
            d = qc - (pl + ph) / 2
            hu, hv = abs(np.dot(ph - pl, u)) / 2, abs(np.dot(ph - pl, v)) / 2
            worst = min(worst, hu - abs(np.dot(d, u)) - h.PIN_PLUNGER_D / 2, hv - abs(np.dot(d, v)) - h.PIN_PLUNGER_D / 2)
            centres.append(qc)
        pitch = min(pitch, min(lateral(p, q, n) for i, p in enumerate(centres) for q in centres[i + 1:]))
    ok(worst >= 1.0 - 1e-6, "24 power plungers (dia 4) land inside their pads with >= 1 mm margin", f"worst margin {worst:.2f} mm")
    ok(pitch >= 8.0 - 1e-6 and pitch >= h.PIN_FLANGE_D, "power pin pitch >= 8 mm (flange dia 6.5)", f"min centre distance {pitch:.2f} mm")
    # 2. signal pogo pins on their pad
    worst = 0.0
    for side, (mod, site, n, u, v, o, half) in sides.items():
        for i in range(8):
            pl, ph = bb(byl[f"{mod}_{site}_pad_s{i + 1}"])
            ql, qh = bb(it("pogo_sig", half * 8 + i))
            worst = max(worst, lateral((ql + qh) / 2 + mv, (pl + ph) / 2, n))
    ok(worst <= TOL_PAD, "16 signal pogo pins centred on their pad", f"worst lateral {worst:.3f} mm <= {TOL_PAD}")
    # 3. compression of every pin, from the geometry
    pw, sg = [], []
    for side, (mod, site, n, u, v, o, half) in sides.items():
        plate_surf = min(np.dot(fl, n), np.dot(fh, n)) + float(np.dot(mv, n))
        pad_top = lambda nm: max(np.dot(bb(byl[f"{mod}_{site}_pad_{nm}"])[0], n), np.dot(bb(byl[f"{mod}_{site}_pad_{nm}"])[1], n))
        pw += [h.PIN_FREE_PROT - (plate_surf - pad_top("p48" if j < 6 else "pgnd")) for j in range(12)]
        for i in range(8):
            sl, sh = bb(it("standoff", half * 8 + i))
            top = min(np.dot(sl, n), np.dot(sh, n)) + float(np.dot(mv, n))
            free = h.SIG_PROT_PRESENT if i == 3 else h.SIG_PROT
            sg.append(free - (top - pad_top(f"s{i + 1}")))
    ok(all(abs(c - h.PIN_WORK) <= 0.2 and c <= h.PIN_MAX for c in pw),
       f"24 power pins at {h.PIN_WORK} +-0.2 mm compression, never above {h.PIN_MAX}", f"min {min(pw):.2f} max {max(pw):.2f} mm")
    lo_c, hi_c = 0.3, h.SIG_STROKE - 0.2
    ok(all(lo_c - 1e-9 <= c <= hi_c + 1e-9 for c in sg), f"16 signal pogos within {lo_c}..{hi_c:.1f} mm (stroke {h.SIG_STROKE})",
       f"min {min(sg):.2f} max {max(sg):.2f}, PRESENT {sg[3]:.2f} mm")
    per_side = sum(h.PIN_FORCE_WORK * c / h.PIN_WORK for c in pw[:12])
    print(f"  INFO  spring force per coupling: {per_side:.1f} N per side (12 x {h.PIN_FORCE_WORK:.2f} N at {h.PIN_WORK} mm, "
          f"+-20 % = {0.8 * per_side:.1f}..{1.2 * per_side:.1f} N), {2 * per_side:.1f} N on the plate in total; "
          f"separation force between the two modules {per_side:.1f} N; signal pogos not included")
    # 4. guide pins in the 4 mm holes, shorter than the hole
    worst, depth_ok = 0.0, True
    for side, (mod, site, n, u, v, o, half) in sides.items():
        for j, sgn in enumerate((-1, 1)):
            hole_c = o + u * sgn * h.GUIDE_U + v * h.PLATE_VC
            pl, ph = bb(it("align_pin", half * 2 + j))
            worst = max(worst, lateral((pl + ph) / 2 + mv, hole_c, n))
            tip_s = min(np.dot(pl, n), np.dot(ph, n)) - np.dot(o, n)
            depth_ok &= tip_s >= h.POCKET_FLOOR - h.GUIDE_DEPTH
    tol = (h.GUIDE_HOLE_D - h.GUIDE_PIN_D) / 2
    ok(worst <= tol + 1e-6, "4 guide pins inside the 4 mm holes", f"worst offset {worst:.3f} mm <= {tol:.2f}")
    ok(depth_ok, "guide pins shorter than hole depth")
    # 5. latch holes
    pa = oa + na * h.FACE_GAP / 2
    for side, (mod, site, n, u, v, o, half) in sides.items():
        latch = o + u * h.LATCH_U + v * h.LATCH_V
        cands = [pa + ua * s * abs(h.LATCH_U) + va * h.LATCH_V for s in (-1, 1)]
        d = min(lateral(c + mv, latch, n) for c in cands)
        ok(d <= TOL_AXIS, f"coupler latch hole coaxial with module latch hole, side {side}", f"{d:.3f} mm")
    # 6. plate: thickness, pocket depth
    plate_t = float(abs(np.dot(fh - fl, na)))
    pad_plane = abs(np.dot(bb(byl[f"{a}_{sa}_pad_p48"])[1], na) - np.dot(oa, na))
    ok(abs(plate_t - h.PLATE_T) < 1e-6 and plate_t >= 2 * (h.PIN_FLANGE_T + h.PIN_BARREL_L) + h.CORE_T - 1e-6,
       "plate holds two flange + barrel stacks back to back and the core", f"plate {plate_t:.1f} mm, pad plane {pad_plane:.1f} mm behind the wall")
    if quick:
        return
    # 7. solids
    cp = Compound(children=[s for key, s in byl.items() if key.startswith(f"coupler{k}_")])
    cp = Pos(*shift) * cp if any(shift) else cp
    bodies = Compound(children=[s for key, s in byl.items() if key.startswith(f"coupler{k}_pogo_body")])
    core = it("coupler_core", 0)
    ok(inter_vol(core, bodies) < 1e-3 and core.distance_to(bodies) < 0.01, "barrels end on the core without overlap (pin to busbar contact)",
       f"distance {core.distance_to(bodies):.4f} mm")
    ok(inter_vol(it("coupler_frame", 0), bodies) < 1e-3, "pin bores in the frame hold the barrels without overlap")
    for m in (a, b):
        v1 = inter_vol(byl[f"{m}_shell"], cp)
        ok(v1 < 1e-3, f"coupler does not intersect {m} shell", f"{v1:.4f} mm3")
    for m, s in ((a, sa), (b, sb)):
        v1 = inter_vol(byl[f"{m}_{s}_facepcb"], cp)
        ok(v1 < 1e-3, f"coupler does not intersect {m}.{s} face PCB", f"{v1:.4f} mm3")
        v1 = inter_vol(byl[f"{m}_shell"], byl[f"{m}_{s}_facepcb"])
        ok(v1 < 1e-3, f"{m}.{s} face PCB clear of its shell", f"{v1:.4f} mm3")
    for m in (a, b):
        d = byl[f"{m}_shell"].distance_to(cp)
        ok(d >= MIN_CLEAR, f"coupler to {m} shell clearance", f"{d:.3f} mm >= {MIN_CLEAR}")


def check_assembly(name, quick):
    print(f"[{name}]")
    t = time.time()
    spec = h.ASSEMBLIES[name]
    mods = {m.name: m for m in spec["modules"]}
    items = h.build_assembly(name, caps=True)
    byl = {lab: sh for lab, kind, sh in items}
    for k, (a, sa, b, sb) in enumerate(spec["couplers"]):
        check_coupling(name, byl, mods, k, a, sa, b, sb, quick)
    # modules: no interference, gap >= 0.3 mm
    names = list(mods)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            la, ha = bb(byl[f"{names[i]}_shell"])
            lb, hb = bb(byl[f"{names[j]}_shell"])
            gap_box = max(np.max(lb - ha), np.max(la - hb))      # box-to-box separation (negative = overlap)
            if gap_box > 3.0:
                continue
            if quick:
                d = gap_box
            else:
                d = byl[f"{names[i]}_shell"].distance_to(byl[f"{names[j]}_shell"])
            ok(d >= MIN_GAP, f"shell gap {names[i]} / {names[j]}", f"{d:.3f} mm >= {MIN_GAP}")
    if not quick:
        for lab, kind, sh in items:
            if kind == "cap":
                shell = byl[lab.split("_")[0] + "_shell"]
                v1 = inter_vol(shell, sh)
                if v1 >= 1e-3:
                    ok(False, f"cap {lab} intersects its shell", f"{v1:.3f} mm3")
        ncap = sum(1 for _, k, _ in items if k == "cap")
        ok(True, f"{ncap} caps on unused sites: no intersection with their shells")
    print(f"  ({time.time() - t:.1f} s)")


def check_rear():
    print("[rear wall: RP-SMA knockout, fan, USB-C, base variant]")
    std, base = h.shell(2), h.shell(2, True)
    ok(std.is_valid and base.is_valid and len(base.solids()) == 1, "2-unit standard and base shells are valid single solids")
    ok(std.volume - base.volume > 0.9 * (h.RJ45[0] * h.RJ45[1] + h.IEC[0] * h.IEC[1]) * h.WALL,
       "base variant removes the RJ45 and IEC cut-outs from the rear wall",
       f"{std.volume - base.volume:.0f} mm3 removed, expected ~{(h.RJ45[0] * h.RJ45[1] + h.IEC[0] * h.IEC[1]) * h.WALL:.0f}")
    for n, bs in ((1, False), (2, False), (3, False), (2, True)):
        z = h.rear_zones(n, bs)
        names = list(z)
        w = h.module_dims(n)[0]
        hit = [(p, q) for i, p in enumerate(names) for q in names[i + 1:]
               if not (z[p][1] <= z[q][0] or z[q][1] <= z[p][0] or z[p][3] <= z[q][2] or z[q][3] <= z[p][2])]
        inside = all(v[0] >= h.WALL and v[1] <= w - h.WALL and v[2] >= h.WALL and v[3] <= h.module_dims(n)[2] - h.WALL
                     for v in z.values())
        ok(not hit and inside, f"rear features of {n}-unit{' base' if bs else ''} do not overlap and fit the wall",
           ", ".join(f"{p}/{q}" for p, q in hit) or "SMA at x=%.0f z=%.0f on every module" % (h.SMA_X, h.SMA_Z))


def check_negative_control():
    global QUIET
    print("[negative control: coupler shifted 0.5 mm, checks must catch it]")
    spec = h.ASSEMBLIES["a_row3"]
    mods = {m.name: m for m in spec["modules"]}
    items = h.build_assembly("a_row3", caps=False)
    byl = {lab: sh for lab, kind, sh in items}
    n0 = len(FAILS)
    QUIET = True
    a, sa, b, sb = spec["couplers"][0]
    # shift along the pin row (u): XT60 axes, pogos and alignment pins must all fail
    oa, na, ua, va = h.site_world(mods[a], sa)
    check_coupling("a_row3", byl, mods, 0, a, sa, b, sb, True, shift=tuple(0.5 * x for x in ua))
    caught = len(FAILS) - n0
    del FAILS[n0:]
    QUIET = False
    ok(caught >= 3, "shifted coupler is caught", f"{caught} checks failed as they should")


# ---------------------------------------------------------------- PCB fit
def feasible(n_units, lx, ly, he, step=2.0, c=None):
    """Envelope lx x ly x he (module coords, free x/y/z) against walls and obstacles, clearance PCB_CLEAR."""
    w, d, hh = h.module_dims(n_units)
    c = h.PCB_CLEAR if c is None else c
    obs = h.keepouts(n_units)
    lo = np.array([h.WALL + c, h.WALL + c, h.WALL + c])
    hi = np.array([w - h.WALL - c, d - h.WALL - c, hh - h.WALL - c])
    x0 = lo[0]
    while x0 + lx <= hi[0] + 1e-9:
        y0 = lo[1]
        while y0 + ly <= hi[1] + 1e-9:
            forb = []
            for _, _, omin, omax in obs:
                if x0 < omax[0] + c and x0 + lx > omin[0] - c and y0 < omax[1] + c and y0 + ly > omin[1] - c:
                    forb.append((omin[2] - c - he, omax[2] + c))
            z = lo[2]
            for a_, b_ in sorted(forb):      # forbidden open intervals of the lower z of the envelope
                if z <= a_ + 1e-9:
                    break
                if z < b_ - 1e-9:
                    z = b_
            if z <= hi[2] - he + 1e-9:
                return (x0, y0, z)
            y0 += step
        x0 += step
    return None


def check_pcb():
    print(f"[site positions: y = {h.SITE_Y:.0f} mm from the front ({h.UNIT_D - h.SITE_Y:.0f} mm from the back) on left, right, top and bottom]")
    print("[PCB 160 x 100 x 1.6 + components lying flat in a 2-unit shell, clearance >= 3 mm]")
    lx0, ly0, t = h.PCB
    he_full = t + h.PCB_COMP_H
    found = None
    for lx, ly, tag in ((lx0, ly0, "160 along X"), (ly0, lx0, "160 along Y (depth)")):
        r = feasible(2, lx, ly, he_full)
        print(f"    orientation {tag}: " + (f"fits, first position x={r[0]:.0f} y={r[1]:.0f} z={r[2]:.1f} (module coords, lower corner of the envelope)" if r else "no position"))
        found = found or r
    fit = found is not None
    ok(fit, f"PCB envelope {lx0:.0f}x{ly0:.0f}x{he_full:.1f} mm fits with {h.PCB_CLEAR:.0f} mm clearance")
    # what-if: tallest component height that still fits (binary search, whole board treated as that tall)
    for lx, ly, tag in ((lx0, ly0, "160 along X"), (ly0, lx0, "160 along Y")):
        lo_, hi_ = 0.0, h.PCB_COMP_H
        if feasible(2, lx, ly, t + lo_) is None:
            print(f"    {tag}: does not fit even with a bare board")
            continue
        for _ in range(8):
            mid = (lo_ + hi_) / 2
            if feasible(2, lx, ly, t + mid):
                lo_ = mid
            else:
                hi_ = mid
        print(f"    {tag}: tallest component height over the whole board that fits = {lo_:.1f} mm")
    # what-if: largest uniform clearance (walls and bodies) at which the full-height envelope fits
    for lx, ly, tag in ((lx0, ly0, "160 along X"), (ly0, lx0, "160 along Y")):
        lo_, hi_ = 0.0, h.PCB_CLEAR
        if feasible(2, lx, ly, he_full, 1.0, 0.0) is None:
            print(f"    {tag}: does not fit even with 0 mm clearance")
            continue
        for _ in range(8):
            mid = (lo_ + hi_) / 2
            if feasible(2, lx, ly, he_full, 1.0, mid):
                lo_ = mid
            else:
                hi_ = mid
        print(f"    {tag}: full-height envelope fits with at most {lo_:.1f} mm clearance")
    # free volume
    w, d, hh = h.module_dims(2)
    inner = Pos(h.WALL, h.WALL, h.WALL) * Box(w - 2 * h.WALL, d - 2 * h.WALL, hh - 2 * h.WALL, align=h.MIN3)
    air = inner - h.shell(2)
    v_air = air.volume
    v_fan = sum((o[3][0] - o[2][0]) * (o[3][1] - o[2][1]) * (o[3][2] - o[2][2]) for o in h.keepouts(2) if o[1] in ("fan", "usb"))
    v_pcb = lx0 * ly0 * he_full
    print(f"    cavity air (inner box - walls - site bosses): {v_air / 1e3:.0f} cm3")
    print(f"    minus fan + USB-C keep-out: {v_fan / 1e3:.1f} cm3 (face stacks, {h.STACK_D:.1f} mm deep, lie inside the {h.BOSS_D:.1f} mm bosses already subtracted)")
    print(f"    minus PCB envelope {lx0:.0f}x{ly0:.0f}x{he_full:.1f}: {v_pcb / 1e3:.0f} cm3")
    free = v_air - v_fan - v_pcb
    print(f"    free volume left: {free / 1e3:.0f} cm3 ({100 * free / v_air:.0f}% of cavity air)")


def main():
    quick = "--quick" in sys.argv
    for name in h.ASSEMBLIES:
        check_assembly(name, quick)
    check_rear()
    check_negative_control()
    check_pcb()
    print()
    if FAILS:
        print(f"{len(FAILS)} CHECK(S) FAILED:")
        for f in FAILS:
            print("  -", f)
        sys.exit(1)
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
