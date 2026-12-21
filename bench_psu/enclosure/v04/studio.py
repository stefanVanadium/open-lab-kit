"""Blender 4.5 -b -P studio.py -- MESH_DIR [width] [samples]"""
import bpy
import sys
from pathlib import Path
from math import sin, cos, pi
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:]
root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = int(args[2]) if len(args)>2 else 24
s.cycles.max_bounces = 4
s.cycles.use_denoising = True
s.render.resolution_x = int(args[1]) if len(args)>1 else 1800
s.render.resolution_percentage = 100
s.world = bpy.data.worlds.new('Studio')
s.world.color = (.23,.27,.34)
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'


def material(name, rgb, rough=.42, metal=0, glow=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb,1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*rgb,1)
    b.inputs['Emission Strength'].default_value = glow
    return m


shell = material('Slate',(.05,.073,.105),.43,.28)
plate = material('Ink',(.019,.028,.042),.38,.48)
glass = material('Glass',(.003,.007,.015),.15,.22)
black = material('Rubber',(.009,.013,.019))
key = material('Key',(.066,.085,.112))
silver = material('Turned alloy',(.55,.63,.7),.26,.84)
dial = material('Gunmetal',(.054,.075,.096),.32,.7)
red = material('Red',(.55,.015,.013))
gold = material('Contact',(.72,.39,.09),.24,.8)
white = material('Print',(.83,.9,.98),glow=.18)
muted = material('Secondary',(.41,.54,.67),glow=.28)
mint = material('Voltage',(.025,.82,.49),glow=1.1)
amber = material('Current',(1,.46,.046),glow=.9)
blue = material('Mark',(.04,.44,.87),glow=.5)


def finish(o,m,edge=0):
    o.data.materials.append(m)
    if edge:
        mod=o.modifiers.new('Edge','BEVEL')
        mod.width=edge
        mod.segments=4
        mod.harden_normals=True
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o


def rect(x,y,z,w,d,h,m,edge=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
    o=bpy.context.object
    o.dimensions=(w,d,h)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,m,edge)


def disc(x,y,z,r,d,m,edge=.1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=d,location=(x,y,z),rotation=(pi/2,0,0))
    return finish(bpy.context.object,m,edge)


def ring(x,y,z,r,t,m):
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=96,minor_segments=12,
                                   location=(x,y,z),rotation=(pi/2,0,0))
    finish(bpy.context.object,m)


fonts = {k:bpy.data.fonts.load('/usr/share/fonts/truetype/lato/Lato-'+k+'.ttf') for k in ('Bold','Heavy','Regular')}
def label(x,z,txt,size,m=white,y=-.06,font='Bold',align='CENTER'):
    c=bpy.data.curves.new(txt,'FONT')
    c.body=txt
    c.align_x=align
    c.align_y='CENTER'
    c.font=fonts[font]
    c.size=size
    o=bpy.data.objects.new(txt,c)
    s.collection.objects.link(o)
    o.location=(x,y,z)
    o.rotation_euler.x=pi/2
    finish(o,m)


for name,m in [('shell',shell),('lid',shell),('plate',plate),('caps',shell),('glass',glass),
               ('duct',black),('feet',black),('output',black)] + [('key'+str(x),key) for x in range(94,175,16)]:
    bpy.ops.wm.stl_import(filepath=str(Path(args[0])/(name+'.stl')))
    finish(bpy.context.object,m,.32 if name.startswith('key') else 0)
rect(181,9,16,63,1,27,black)
for x,y in [(8,15),(135,15),(211,15),(8,118),(211,118),(8,222),(109.5,222)]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=2.7,depth=.6,location=(x,y,88.65))
    finish(bpy.context.object,dial,.12)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=1.05,depth=.06,location=(x,y,88.96))
    finish(bpy.context.object,black)

for x,m,name in [(101,mint,'VOLTAGE'),(133,amber,'CURRENT')]:
    disc(x,-.56,67,11.3,1.1,black)
    ring(x,-1,67,10.94,.34,m)
    disc(x,-8,67,10.5,14,dial,.55)
    for i in range(68):
        a=2*pi*i/68
        o=rect(x+10.55*sin(a),-7.9,67+10.55*cos(a),.46,11,.4,dial,.14)
        o.rotation_euler.y=a
    disc(x,-15.08,67,9.95,.36,silver,.13)
    disc(x,-15.34,67,9.52,.34,dial,.12)
    rect(x,-15.55,74,.68,.12,3.8,white)
    label(x,52.8,name,3.2)
for x,name in zip(range(94,175,16),['STBY','LOCK','M1','M2','M3','MENU']):
    label(x,41,name,2.95,white,-2.46)
disc(198,-2.15,41,7.85,.85,key,.3)
ring(198,-2.5,41,7.48,.5,mint)
label(198,41,'OUT',3.65,white,-2.63,'Heavy')
for i in range(3):
    rect(154+i*2.15,-.09,72,1.4,.15,4+i*2,blue)
label(161,72,'OPEN LAB',6,white,-.1,'Heavy','LEFT')
label(153,63.8,'PSU-6010',4,white,-.1,'Bold','LEFT')
label(153,58.4,'60 V    /    10 A    /    300 W',3.1,muted,-.1,'Bold','LEFT')
for x,r,d,m in [(94,6.6,13,red),(113,6.6,13,black),(132,4.4,7,red),(144,4.4,7,black)]:
    disc(x,-.7,15,r+.55,1.4,dial)
    disc(x,-d/2,15,r,d,m,.5)
    ring(x,-d+.3,15,r-.49,.4,m)
    disc(x,-d-.1,15,r*.53,.32,gold,.12)
    disc(x,-d-.31,15,r*.35,.17,black,.06)
    label(x,24.5,'+' if m==red else '−',4.4)
label(103.5,29.3,'OUTPUT',3.3)
label(138,29.3,'SENSE',3.3)
rect(123,-.05,18,.24,.08,23,muted)
# Screen artwork is geometry so it remains sharp in the close-up.
def ui(x,z,t,size,m=white,font='Bold'):
    label(x,z,t,size,m,-.92,font,'LEFT')
ui(10,77,'CH 1',3.15)
ui(54,77,'LOCAL   •   CV',2.85,mint)
for z in [73,49.5,26]:
    rect(42.5,-.9,z,65,.04,.16,key)
for z,title,value,unit,limit,m in [(69,'VOLTAGE','30.00','V','SET   30.00 V',mint),(45.5,'CURRENT','5.000','A','LIM   10.00 A',amber)]:
    ui(10,z,title,3.1,muted)
    ui(55,z,limit,2.95,muted)
    ui(9,z-10.2,value,18.3,m,'Heavy')
    ui(66,z-11.2,unit,9,m)
ui(10,21.5,'POWER',2.95,muted)
ui(10,14.4,'150.0 W',8)
disc(51,-.95,15.4,1.15,.1,mint,0)
ui(54,15.4,'OUT ON',4.45,mint)
floor = rect(110,120,-1.51,20000,20000,2,material('Paper',(.56,.61,.68),.68))
for loc,size,power,col in [((-320,-370,470),530,5000000,(1,.96,.91)),((490,-250,215),400,2200000,(.78,.88,1)),((140,450,400),350,5700000,(.8,.89,1))]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object
    o.data.energy=power
    o.data.size=size
    o.data.color=col
    o.rotation_euler=(Vector((110,90,40))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.clip_end=30000
for name,loc,target,lens,ratio in [('hero',(446,-607,203),(107,91,39),77,.63),
                                   ('detail',(317,-302,140),(140,0,45),78,.58),
                                   ('front',(109.5,-570,45),(109.5,0,44.5),82,.49)]:
    cam.location=loc
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    if name == 'front':
        cam.data.type = 'ORTHO'
        floor.visible_camera = False
        cam.data.ortho_scale = 251
        rect(110,350,48,1000,4,500,bpy.data.materials['Paper'])
    s.render.resolution_y=round(s.render.resolution_x*ratio)
    s.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
