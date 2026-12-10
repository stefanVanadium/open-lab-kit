"""Front-panel layouts for the display choice (A 3.5", B 4.0" square, C 4.3"): flat-colour straight-on views.

Not part of the housing build; run: DISPLAY=:1 python screens.py
Panel = module front face (UNIT_W x UNIT_H minus the GAP per side, from housing.py). Display sizes are typical
datasheet values (outline and active area), not a specific part; active area is centred in the outline.
Overlap / margin checks use bounding boxes (circles count as their bounding square): shortcut, slightly pessimistic
at the corners of knobs and jacks.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from housing import GAP, UNIT_H, UNIT_W  # noqa: E402

OUT = Path(__file__).resolve().parent / "render" / "screens"
PXMM = 8                  # pixels per mm in every image
MARGIN = 4.0              # required panel edge margin, mm
BORDER = 6.0              # empty canvas around the panel, mm
H = UNIT_H - 2 * GAP
KNOB_D, KNOB_H, KEY, JACK_D = 14.0, 20.0, (12.0, 8.0), 12.0

DISPLAYS = {  # name: (label, outline w, h, active w, h)
    "A": ('3.5" 480x320 IPS', 85.0, 55.0, 73.4, 49.0),
    "B": ('4.0" 480x480 IPS square', 77.0, 80.0, 72.0, 72.0),
    "C": ('4.3" 800x480 IPS', 105.0, 67.0, 95.0, 54.0),
}

PANEL, GLASS, ACTIVE = (0.72, 0.74, 0.76), (0.04, 0.04, 0.05), (0.04, 0.10, 0.35)
KNOB, KNOB_TOP, KEYC, JACKC, HOLE, RED = (0.18, 0.18, 0.2), (0.85, 0.85, 0.85), (0.93, 0.93, 0.9), (0.85, 0.7, 0.2), (0.05, 0.05, 0.05), (0.9, 0.05, 0.05)


def rect(x0, y0, x1, y1, kind):
    return dict(kind=kind, box=(x0, y0, x1, y1))


def circ(cx, cy, d, kind):
    return dict(kind=kind, box=(cx - d / 2, cy - d / 2, cx + d / 2, cy + d / 2))


def key(x0, y0, rotated=False):
    w, h = KEY[::-1] if rotated else KEY
    return rect(x0, y0, x0 + w, y0 + h, "key")


def layout(disp, n_units):
    _, dw, dh, aw, ah = DISPLAYS[disp]
    W = n_units * UNIT_W - 2 * GAP
    if n_units == 1:
        if disp == "A":
            d = (4, 30, 4 + dw, 30 + dh)
            items = [circ(98, 78, KNOB_D, "knob"), circ(98, 57, KNOB_D, "knob"), circ(98, 36, JACK_D, "jack"), circ(98, 20, JACK_D, "jack")]
            items += [key(4 + 14 * i, 4) for i in range(4)]
        elif disp == "B":
            d = (4, 4.5, 4 + dw, 4.5 + dh)
            items = [circ(94, 78, KNOB_D, "knob"), circ(94, 62, KNOB_D, "knob"), circ(94, 47, JACK_D, "jack"), circ(94, 33, JACK_D, "jack")]
            items += [key(84 + 10 * i, 13 - 12 * j, True) for j in range(2) for i in range(2)]
        else:
            d = (2, 19, 2 + dw, 19 + dh)
            items = [circ(11, 11, KNOB_D, "knob"), circ(29, 11, KNOB_D, "knob"), circ(97, 10, JACK_D, "jack"), circ(110, 10, JACK_D, "jack")]
            items += [key(38 + 13 * i, 4) for i in range(4)]
    else:
        y0 = (H - dh) / 2
        d = (4, y0, 4 + dw, y0 + dh)
        x0 = 4 + dw + 6
        items = [circ(x0 + 7, 74, KNOB_D, "knob"), circ(x0 + 7 + 22, 74, KNOB_D, "knob")]
        items += [key(x0 + 15 * i, 36) for i in range(6)]
        items += [circ(x0 + 6 + 16 * i, 14, JACK_D, "jack") for i in range(4)]
    ax, ay = (d[0] + d[2]) / 2, (d[1] + d[3]) / 2
    act = (ax - aw / 2, ay - ah / 2, ax + aw / 2, ay + ah / 2)
    return W, [rect(*d, "glass"), rect(*act, "active")] + items


def inter(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return (x0, y0, x1, y1) if x1 > x0 + 1e-6 and y1 > y0 + 1e-6 else None


def conflicts(W, items):
    """Red regions (bounding boxes): parts overlapping each other, parts inside the 4 mm edge band or off the panel."""
    parts = [it for it in items if it["kind"] != "active"]
    red = []
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            r = inter(a["box"], b["box"])
            if r:
                red.append(r)
        for band in ((-50, -50, MARGIN, H + 50), (W - MARGIN, -50, W + 50, H + 50), (-50, -50, W + 50, MARGIN), (-50, H - MARGIN, W + 50, H + 50)):
            r = inter(a["box"], band)
            if r:
                red.append(r)
    return red


def min_gap(items):
    parts = [it["box"] for it in items if it["kind"] != "active"]
    g = 1e9
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            dx = max(a[0] - b[2], b[0] - a[2], 0)
            dy = max(a[1] - b[3], b[1] - a[3], 0)
            g = min(g, (dx * dx + dy * dy) ** 0.5)
    return g


def flat(pl, mesh, color, opacity=1.0):
    pl.add_mesh(mesh, color=color, lighting=False, opacity=opacity)


def box3(x0, y0, x1, y1, z0, z1):
    return pv.Cube(center=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), x_length=x1 - x0, y_length=y1 - y0, z_length=z1 - z0)


def cyl3(cx, cy, r, z0, z1):
    return pv.Cylinder(center=(cx, cy, (z0 + z1) / 2), direction=(0, 0, 1), radius=r, height=z1 - z0, resolution=96)


def render_panel(W, items, red, path):
    pv.OFF_SCREEN = True
    size = (round((W + 2 * BORDER) * PXMM), round((H + 2 * BORDER) * PXMM))
    pl = pv.Plotter(off_screen=True, window_size=list(size))
    pl.set_background("white")
    flat(pl, box3(0, 0, W, H, -1, 0), PANEL)
    for it in items:
        x0, y0, x1, y1 = it["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        k = it["kind"]
        if k == "glass":
            flat(pl, box3(x0, y0, x1, y1, 0, 1), GLASS)
        elif k == "active":
            flat(pl, box3(x0, y0, x1, y1, 1, 1.2), ACTIVE)
        elif k == "knob":
            flat(pl, cyl3(cx, cy, KNOB_D / 2, 0, KNOB_H), KNOB)
            flat(pl, box3(cx - 0.6, cy + 1.5, cx + 0.6, cy + 6, KNOB_H, KNOB_H + 0.1), KNOB_TOP)
        elif k == "key":
            flat(pl, box3(x0, y0, x1, y1, 0, 3), KEYC)
        elif k == "jack":
            flat(pl, cyl3(cx, cy, JACK_D / 2, 0, 8), JACKC)
            flat(pl, cyl3(cx, cy, 3.0, 8, 8.1), HOLE)
    for r in red:
        flat(pl, box3(*r, 30, 30.1), RED, 0.6)
    pl.camera_position = [(W / 2, H / 2, 300), (W / 2, H / 2, 0), (0, 1, 0)]
    pl.camera.parallel_projection = True
    pl.camera.parallel_scale = (H + 2 * BORDER) / 2
    pl.screenshot(str(path))
    pl.close()


def font(size):
    for f in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def titled(img, text, h=44):
    out = Image.new("RGB", (img.width, img.height + h), "white")
    out.paste(img, (0, h))
    ImageDraw.Draw(out).text((12, 6), text, fill="black", font=font(26))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    imgs, report = {}, []
    for d in DISPLAYS:
        for n in (1, 2):
            W, items = layout(d, n)
            red = conflicts(W, items)
            p = OUT / f"{d}_{n}u.png"
            render_panel(W, items, red, p)
            img = Image.open(p).convert("RGB")
            imgs[d, n] = img
            lab = DISPLAYS[d][0]
            status = "FITS" if not red else "DOES NOT FIT (red)"
            report.append(f"{d} {n}u {lab}: {status}, panel {W:.0f} x {H:.0f} mm, min part gap {min_gap(items):.1f} mm")
            titled(img, f"{d}  {lab}  -  {n}u ({W:.0f} x {H:.0f} mm)  -  {status}").save(p)
    # combined: rows A/B/C, columns 1u / 2u, same scale, 50 mm scale bar at the bottom
    pad, head, lab_w = 20, 44, 0
    col = [max(imgs[d, n].width for d in DISPLAYS) for n in (1, 2)]
    rowh = max(i.height for i in imgs.values()) + head
    total_w = col[0] + col[1] + 3 * pad
    total_h = 3 * (rowh + pad) + 120
    sheet = Image.new("RGB", (total_w, total_h), "white")
    dr = ImageDraw.Draw(sheet)
    for r, d in enumerate(DISPLAYS):
        for c, n in enumerate((1, 2)):
            x = pad + (0 if c == 0 else col[0] + pad)
            y = pad + r * (rowh + pad)
            dr.text((x, y), f"{d}  {DISPLAYS[d][0]}  {n}u" + ("" if not conflicts(*layout(d, n)) else "  - does not fit"), fill="black", font=font(26))
            sheet.paste(imgs[d, n], (x, y + head))
    y = total_h - 80
    x = pad
    dr.rectangle([x, y, x + 50 * PXMM, y + 10], fill="black")
    dr.text((x + 50 * PXMM + 20, y - 8), "50 mm scale bar (8 px/mm, all panels at the same scale). Display sizes are typical datasheet values.", fill="black", font=font(26))
    sheet.save(OUT / "comparison.png")
    print("\n".join(report))


if __name__ == "__main__":
    main()
