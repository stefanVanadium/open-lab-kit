"""bench_psu housing renders in Blender 4.5 (Cycles).

blender -b -P blender_psu.py -- BOARD.glb STL_DIR UI.png OUT_DIR [--samples N] [--res WxH] [--only hero,front,...]
Normally started by render_psu.sh (kicad-cli glb export, STL export from build123d, UI image).
Module coordinates are millimetres, the scene is in metres.
"""
import bpy
import bmesh
import math
import sys
import json
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, STL_DIR, UI_PNG, OUT_DIR = argv[:4]
opt = argv[4:]
SAMPLES = int(opt[opt.index("--samples") + 1]) if "--samples" in opt else 128
RES = tuple(int(v) for v in opt[opt.index("--res") + 1].split("x")) if "--res" in opt else (2400, 1500)
ONLY = opt[opt.index("--only") + 1].split(",") if "--only" in opt else ["hero", "front", "rear", "open", "exploded", "xray"]
MM = 0.001
BX, BY, BZ, BT = 42.5, 23.0, 38.0, 1.6
W, D, H = 219.0, 230.0, 89.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------------------------------------------------------------- helpers
def mat(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, coat_rough=0.1, emit=None, emit_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = emit_strength
    b.inputs["Alpha"].default_value = alpha
    return m


def assign(obj, m):
    obj.data.materials.clear()
    obj.data.materials.append(m)


def smooth(obj, angle=35):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.shade_auto_smooth(use_auto_smooth=True, angle=math.radians(angle))
    except Exception:
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
        except Exception:
            bpy.ops.object.shade_smooth()


def bevel(obj, w=0.4, seg=2):
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = w * MM
    mod.segments = seg
    mod.limit_method = "ANGLE"


def stl(name, m=None, sm=True, bev=None):
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=str(Path(STL_DIR) / f"{name}.stl"), global_scale=MM)
    new = [o for o in bpy.data.objects if o not in before]
    obj = new[0]
    obj.name = name
    if m:
        assign(obj, m)
    if sm:
        smooth(obj)
    if bev:
        bevel(obj, bev)
    return obj


def box(name, lo, hi, m, bev=0.4):
    bpy.ops.mesh.primitive_cube_add()
    o = bpy.context.active_object
    o.name = name
    o.scale = [(hi[i] - lo[i]) * MM / 2 for i in range(3)]
    o.location = [(hi[i] + lo[i]) * MM / 2 for i in range(3)]
    bpy.ops.object.transform_apply(scale=True)
    assign(o, m)
    if bev:
        bevel(o, bev)
    return o


def cyl_y(name, x, z, r, y0, y1, m, verts=64):
    """cylinder along Y from y0 to y1 (mm), centre (x, z)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r * MM, depth=abs(y1 - y0) * MM)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = (x * MM, (y0 + y1) / 2 * MM, z * MM)
    assign(o, m)
    smooth(o)
    return o


def cyl_z(name, x, y, r, z0, z1, m, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r * MM, depth=abs(z1 - z0) * MM)
    o = bpy.context.active_object
    o.name = name
    o.location = (x * MM, y * MM, (z0 + z1) / 2 * MM)
    assign(o, m)
    smooth(o)
    return o


def group(name, objs, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    for o in objs:
        o.parent = e
    return e


# ---------------------------------------------------------------- materials
M = {
    "shell": mat("shell", (0.012, 0.013, 0.015), rough=0.75, spec=0.15),
    "cap": mat("cap", (0.014, 0.015, 0.017), rough=0.75, spec=0.15),
    "plate": mat("anodised", (0.020, 0.021, 0.024), rough=0.30, metal=1.0, spec=0.6),
    "label": mat("label", (0.80, 0.80, 0.78), rough=0.45),
    "knob": mat("knob", (0.010, 0.010, 0.012), rough=0.28, metal=1.0),
    "accent": mat("accent", (0.95, 0.65, 0.05), rough=0.35, metal=0.0, coat=0.5),
    "white": mat("white", (0.85, 0.85, 0.85), rough=0.4),
    "key": mat("key", (0.16, 0.16, 0.17), rough=0.4, spec=0.5),
    "red": mat("red", (0.35, 0.008, 0.008), rough=0.25, coat=0.6, coat_rough=0.05),
    "black": mat("blackp", (0.012, 0.012, 0.013), rough=0.22, coat=0.6, coat_rough=0.05),
    "brass": mat("brass", (0.80, 0.55, 0.18), rough=0.25, metal=1.0),
    "steel": mat("steel", (0.60, 0.61, 0.64), rough=0.3, metal=1.0),
    "alu": mat("alu", (0.70, 0.72, 0.76), rough=0.42, metal=1.0),
    "duct": mat("duct", (0.015, 0.05, 0.16), rough=0.5, spec=0.4),
    "fan": mat("fan", (0.02, 0.02, 0.022), rough=0.4),
    "rubber": mat("rubber", (0.01, 0.01, 0.01), rough=0.8),
    "pad": mat("pad", (0.7, 0.35, 0.3), rough=0.7),
    "nylon": mat("nylon", (0.88, 0.86, 0.80), rough=0.5),
    "ps1": mat("ps1", (0.025, 0.027, 0.030), rough=0.45, metal=0.6),
    "ps2": mat("ps2", (0.05, 0.10, 0.07), rough=0.55),
    "ps2label": mat("ps2label", (0.80, 0.80, 0.80), rough=0.6),
    "glass": mat("glass", (1, 1, 1), rough=0.02, spec=0.8),
    "dglass": mat("dglass", (0.005, 0.005, 0.006), rough=0.15),
    "floor": mat("floor", (0.035, 0.035, 0.04), rough=0.5, spec=0.2),
}
g = M["glass"]
g.node_tree.nodes.clear()
out_n = g.node_tree.nodes.new("ShaderNodeOutputMaterial")
gl = g.node_tree.nodes.new("ShaderNodeBsdfGlass")
gl.inputs["Roughness"].default_value = 0.02
gl.inputs["IOR"].default_value = 1.45
g.node_tree.links.new(gl.outputs[0], out_n.inputs[0])
# screen: emission from the UI image
sm = bpy.data.materials.new("screen")
sm.use_nodes = True
nt = sm.node_tree
nt.nodes.clear()
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(UI_PNG)
tex.interpolation = "Cubic"
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 0.9
o_n = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tex.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs[0], o_n.inputs[0])
M["screen"] = sm

# ---------------------------------------------------------------- parts from the STL export
parts = {}
parts["base"] = stl("base", M["shell"], sm=False)
parts["lid"] = stl("lid", M["shell"], sm=False)
parts["plate"] = stl("front_plate", M["plate"], sm=False)
parts["labels"] = stl("front_labels", M["label"], sm=False)
SITES = ("L", "R", "T0", "T1", "B0", "B1")
caps = {s: stl("caps_" + s, M["cap"], sm=False) for s in SITES}
parts["duct"] = stl("duct", M["duct"], sm=False)
parts["feet"] = stl("feet", M["rubber"])
parts["pads"] = stl("support_pads", M["pad"])
parts["heatsink"] = stl("heatsink", M["alu"], sm=False, bev=0.15)
parts["fan_frame"] = stl("fan", M["fan"], sm=False)
for k in ("base", "lid", "duct", "plate"):
    smooth(parts[k], 50 if k == "duct" else 30)
for o_ in caps.values():
    smooth(o_, 30)

# front panel parts
parts["glassbox"] = stl("panel_glass", M["dglass"], sm=False)
keys = stl("panel_key", M["key"], sm=False, bev=0.6)
posts_r = stl("panel_post_red", M["red"])
posts_b = stl("panel_post_black", M["black"])
panel_parts = [parts["glassbox"], keys, posts_r, posts_b]

# knobs (knurled, procedural), brass post tips, toggle
KNOBS = [(94.0, 74.0), (116.0, 74.0)]
JACKS = [(93.0 + 16 * i, 14.0, i in (0, 2)) for i in range(4)]
TOGGLE = (196.0, 52.0)


def knurled_knob(x, z):
    n = 72
    r_o, r_i = 6.9, 6.5
    bm = bmesh.new()
    ring = []
    for i in range(n * 2):
        a = math.pi * i / n
        r = r_o if i % 2 == 0 else r_i
        ring.append((r * math.cos(a), r * math.sin(a)))
    L = 13.0
    v0 = [bm.verts.new((px * MM, py * MM, 0.0)) for px, py in ring]
    v1 = [bm.verts.new((px * MM, py * MM, L * MM)) for px, py in ring]
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(v1)
    bm.faces.new(list(reversed(v0)))
    me = bpy.data.meshes.new("knob")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("knob", me)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.pi / 2, 0, 0)       # local +z -> module -y (out of the panel)
    o.location = ((x) * MM, -1.6 * MM, z * MM)
    assign(o, M["knob"])
    smooth(o, 50)
    ring_o = cyl_y("knob_ring", x, z, 7.2, -1.6, 0.0, M["accent"])
    cap = cyl_y("knob_cap", x, z, 6.0, -14.6, -15.1, M["knob"])
    ind = box("knob_mark", (x - 0.5, -15.3, z + 1.5), (x + 0.5, -15.0, z + 6.0), M["white"], bev=0)
    return [o, ring_o, cap, ind]


knob_objs = []
for (x, z) in KNOBS:
    knob_objs += knurled_knob(x, z)
post_extra = []
for i, (x, z, red) in enumerate(JACKS):
    post_extra.append(cyl_y(f"post_tip{i}", x, z, 3.4, -11.2, -10.0, M["brass"]))
    post_extra.append(cyl_y(f"post_hole{i}", x, z, 1.1, -11.3, -10.9, M["black"], verts=24))
    post_extra.append(cyl_y(f"post_nut{i}", x, z, 5.0, -10.0, -7.5, M["red"] if red else M["black"]))
tx, tz = TOGGLE
tog = [cyl_y("tog_nut", tx, tz, 4.2, -2.5, 0.0, M["steel"], verts=6), cyl_y("tog_bush", tx, tz, 3.0, -7.0, -2.5, M["steel"])]
pivot = bpy.data.objects.new("tog_pivot", None)
bpy.context.collection.objects.link(pivot)
pivot.location = (tx * MM, -7.0 * MM, tz * MM)
pivot.rotation_euler = (0, math.radians(22), 0)     # lever tilted towards ON (+x)
lev = cyl_y("tog_lever", 0, 0, 1.3, -6.5, 6.5, M["steel"], verts=24)
tip = cyl_y("tog_tip", 0, 0, 2.6, -1.0, 0.0, M["steel"], verts=24)
for o_, yy in ((lev, -6.5 * MM), (tip, -13.5 * MM)):
    o_.parent = pivot
    o_.location = (0, yy, 0)
tog += [pivot, lev, tip]

# display: UI plane in the window, glass in front
dx, dz = 42.5, 44.5
bpy.ops.mesh.primitive_plane_add(size=1)
ui = bpy.context.active_object
ui.name = "ui"
ui.rotation_euler = (math.pi / 2, 0, 0)       # image x -> module x, image up -> module z, normal -> -y (to the viewer)
ui.scale = (72 * MM, 72 * MM, 1)
ui.location = (dx * MM, 4.3 * MM, dz * MM)
ui.data.materials.append(M["screen"])
bpy.ops.mesh.primitive_plane_add(size=1)
gp = bpy.context.active_object
gp.name = "ui_glass"
gp.rotation_euler = (math.pi / 2, 0, 0)
gp.scale = (74 * MM, 74 * MM, 1)
gp.location = (dx * MM, 0.8 * MM, dz * MM)
gp.data.materials.append(M["glass"])
display = [ui, gp]

# rubber foot colour etc, heatsink spacers and screws
spacers = []
HS = [(12.5, 97.2), (12.5, 44.2), (65.5, 44.2), (65.5, 97.2)]
for i, (kx, ky) in enumerate(HS):
    x, y = BX + 160 - kx, BY + ky
    spacers.append(cyl_z(f"spacer{i}", x, y, 3.0, BZ + BT, BZ + BT + 5.0, M["nylon"]))

# fan blades
fx, fz = W - 41.0, 49.0
fan_parts = []
for i in range(9):
    a = 2 * math.pi * i / 9
    bpy.ops.mesh.primitive_cube_add()
    bl_ = bpy.context.active_object
    bl_.name = f"blade{i}"
    bl_.scale = (6.0 * MM, 0.5 * MM, 7.0 * MM)
    bl_.location = (0, 0, 0)
    bpy.ops.object.transform_apply(scale=True)
    bl_.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 21.0 * MM)))
    pivot_b = bpy.data.objects.new(f"bpiv{i}", None)
    bpy.context.collection.objects.link(pivot_b)
    bl_.parent = pivot_b
    bl_.rotation_euler = (0, math.radians(32), 0)      # pitch about the radial axis
    pivot_b.location = (fx * MM, 215.0 * MM, fz * MM)
    pivot_b.rotation_euler = (0, a, 0)
    assign(bl_, M["fan"])
    bevel(bl_, 0.3)
    fan_parts.append(pivot_b)
    fan_parts.append(bl_)

# power supplies without a 3D model
bj = json.loads(Path(STL_DIR, "board_parts.json").read_text())
bp = {p["ref"]: p for p in bj["parts"]}


def mod_box(p, z0):
    b = p["box"]
    return (BX + 160 - b[2], BY + b[1], z0), (BX + 160 - b[0], BY + b[3], z0 + p["h"])


ps_objs = []
lo, hi = mod_box(bp["PS1"], BZ + BT)
ps1 = box("PS1", lo, hi, M["ps1"], bev=0.8)
ps_objs.append(ps1)
# PS1 label: a lighter rectangle on top
ps_objs.append(box("PS1_label", (lo[0] + 8, lo[1] + 8, hi[2]), (hi[0] - 8, hi[1] - 8, hi[2] + 0.1), M["ps2label"], bev=0))
lo, hi = mod_box(bp["PS2"], BZ + BT)
ps_objs.append(box("PS2", lo, hi, M["ps2"], bev=0.6))
ps_objs.append(box("PS2_label", (lo[0] + 4, lo[1] + 6, hi[2]), (hi[0] - 4, hi[1] - 6, hi[2] + 0.1), M["ps2label"], bev=0))

# ---------------------------------------------------------------- the board (GLB from kicad-cli)
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
board_objs = [o for o in bpy.data.objects if o not in before]
roots = [o for o in board_objs if o.parent is None]
brd = bpy.data.objects.new("board_root", None)
bpy.context.collection.objects.link(brd)
for r in roots:
    r.parent = brd
brd.rotation_euler = (0, 0, math.pi)
brd.location = ((BX + 160) * MM, BY * MM, (BZ + 0.08) * MM)       # GLB board underside is at z = -0.08 mm
for o in board_objs:
    if o.type == "MESH":
        for m_ in o.data.materials:
            if m_ and m_.use_nodes:
                b_ = m_.node_tree.nodes.get("Principled BSDF")
                if b_:
                    b_.inputs["Roughness"].default_value = max(0.25, b_.inputs["Roughness"].default_value)

# parts the GLB has no 3D model for: simple boxes of the real size (heights from fit/board_parts.json)
bpy.context.view_layer.update()
mesh_boxes = []
for o in board_objs:
    if o.type == "MESH":
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mesh_boxes.append(([min(p[i] for p in pts) / MM for i in range(3)], [max(p[i] for p in pts) / MM for i in range(3)]))
missing = []
yellow = mat("xt60", (0.80, 0.62, 0.03), rough=0.4, coat=0.3)
graym = mat("grayp", (0.08, 0.08, 0.09), rough=0.5)
for p in bj["parts"]:
    if p["ref"] in ("PS1", "PS2") or "ASSUMPTION" in p["src"] or p["h"] < 8:
        continue
    b0 = p["box"]
    x0, x1, y0, y1 = BX + 160 - b0[2], BX + 160 - b0[0], BY + b0[1], BY + b0[3]
    top_z = BZ + BT + p["h"] if p["side"] == "F" else BZ
    found = False
    for lo_, hi_ in mesh_boxes:
        if hi_[0] > x0 and lo_[0] < x1 and hi_[1] > y0 and lo_[1] < y1:
            h_ = (hi_[2] - (BZ + BT)) if p["side"] == "F" else (BZ - lo_[2])
            if h_ >= 0.6 * p["h"]:
                found = True
                break
    if not found:
        missing.append(p["ref"])
        z0, z1 = (BZ + BT, BZ + BT + p["h"]) if p["side"] == "F" else (BZ - p["h"], BZ)
        ps_objs.append(box("miss_" + p["ref"], (x0, y0, z0), (x1, y1, z1), yellow if p["ref"].startswith("J") and p["h"] == 8.4 else graym, bev=0.5))
print("MODEL MISSING in GLB, replaced by boxes:", missing)

# ---------------------------------------------------------------- groups
G = {}
G["plate"] = [parts["plate"], parts["labels"]]
G["front_parts"] = panel_parts + knob_objs + post_extra + tog + display
G["board"] = [brd, parts["heatsink"]] + ps_objs + spacers
G["duct"] = [parts["duct"]]
G["fan"] = [parts["fan_frame"]] + fan_parts
G["lid"] = [parts["lid"], caps["T0"], caps["T1"]]
G["base"] = [parts["base"], parts["pads"]]
G["feet"] = [parts["feet"]]
G["capL"] = [caps["L"]]
G["capR"] = [caps["R"]]
G["capB"] = [caps["B0"], caps["B1"]]
for k in ("base", "lid", "plate"):
    pass
# make the exploded offsets work on groups: parent everything to one empty per group
EMP = {}
for k, objs in G.items():
    e = bpy.data.objects.new("grp_" + k, None)
    bpy.context.collection.objects.link(e)
    EMP[k] = e
    for o in objs:
        if o.parent is None:
            o.parent = e
        elif o.parent.parent is None and o.parent not in objs and o.type != "EMPTY":
            pass
    # empties used as pivots (blades, lever) keep their children; parent the pivots
bpy.context.view_layer.update()

# ---------------------------------------------------------------- stage: floor, world, lights, camera
bpy.ops.mesh.primitive_plane_add(size=6.0)
floor = bpy.context.active_object
floor.name = "floor"
floor.location = (0.11, 0.115, -0.0005)
assign(floor, M["floor"])

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
bg = wn["Background"]
bg.inputs["Color"].default_value = (0.30, 0.32, 0.36, 1)
bg.inputs["Strength"].default_value = 0.12


def area(name, loc, target, size, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.size = size
    d.color = color
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    direction = Vector(target) - Vector(loc)
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return o


C = Vector((0.1095, 0.115, 0.045))
key = area("key", (-0.45, -0.55, 0.65), C, 0.8, 40)
fill = area("fill", (0.75, -0.45, 0.35), C, 1.0, 20, (0.9, 0.95, 1.0))
rim = area("rim", (0.30, 0.75, 0.55), C, 0.6, 40)
top = area("top", (0.11, 0.10, 0.90), C, 0.9, 4)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam)
scene.camera = cam


def look(loc, target, lens=70):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    cam_d.sensor_width = 36


# cycles / output
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples = SAMPLES
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
cy.max_bounces = 6
cy.use_adaptive_sampling = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type != "CPU"
                cy.device = "GPU"
                print("RENDER DEVICE", t, [d.name for d in gpus])
                break
        except Exception as e:
            print("device", t, e)
except Exception as e:
    print("no gpu", e)
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
scene.view_settings.exposure = 0.0
scene.render.film_transparent = False
try:
    cy.tile_size = 1024
except Exception:
    pass


def reset():
    for e in EMP.values():
        e.location = (0, 0, 0)
    for o in bpy.data.objects:
        o.hide_render = False
        o.hide_viewport = False


def shoot(name):
    scene.render.filepath = str(Path(OUT_DIR) / f"housing_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath, flush=True)


CX, CY_, CZ = 0.1095, 0.115, 0.0445
if "hero" in ONLY:
    reset()
    look((0.52, -0.47, 0.27), (0.108, 0.085, 0.040), 66)
    shoot("hero")
if "front" in ONLY:
    reset()
    look((0.1095, -0.95, 0.050), (0.1095, 0.0, 0.0445), 135)
    shoot("front")
if "rear" in ONLY:
    reset()
    look((0.62, 0.78, 0.30), (0.100, 0.150, 0.040), 62)
    shoot("rear")
if "open" in ONLY:
    reset()
    EMP["lid"].hide_render = True
    for o in EMP["lid"].children_recursive:
        o.hide_render = True
    look((0.18, -0.38, 0.52), (0.110, 0.125, 0.035), 55)
    shoot("open")
if "exploded" in ONLY:
    reset()
    EMP["lid"].location = (0, 0, 0.125)
    EMP["board"].location = (0, 0, 0.060)
    EMP["duct"].location = (0, 0.040, 0.028)
    EMP["fan"].location = (0, 0.055, 0.0)
    EMP["plate"].location = (0, -0.050, 0)
    EMP["front_parts"].location = (0, -0.050, 0)
    EMP["feet"].location = (0, 0, -0.030)
    EMP["capL"].location = (-0.040, 0, 0)
    EMP["capR"].location = (0.040, 0, 0)
    EMP["capB"].location = (0, 0, -0.030)
    look((0.62, -0.70, 0.46), (0.108, 0.105, 0.080), 62)
    shoot("exploded")
if "xray" in ONLY:                      # last: it replaces the shell material
    reset()
    cy.transparent_max_bounces = 64
    scene.view_settings.exposure = -0.7
    ghost = mat("ghost", (0.45, 0.60, 0.75), rough=0.4, spec=0.3, alpha=0.035)
    for o in [parts["base"], parts["lid"]] + list(caps.values()):
        assign(o, ghost)
    look((1.15, 0.115, 0.0445), (0.1095, 0.115, 0.0445), 125)
    shoot("xray")
