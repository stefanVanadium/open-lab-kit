"""Exterior study with simplified controls. From enclosure/v04, run

    python -B model.py /tmp/olk04
    blender -b -P studio.py -- /tmp/olk04 1800 16

Use the v0.3 build123d environment and Blender 4.5 with Lato installed.
The STEP omits electronics, harnesses and control bodies behind the panel.
Blender adds legends, turned details, display artwork and lighting.
"""
import sys
from pathlib import Path
from math import pi
from build123d import Axis, Compound, export_step, export_stl, fillet, chamfer
from unittest.mock import patch

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import psu_housing as p

knobs = [101, 133]
keys = [94 + 16*i for i in range(6)]
posts = [94, 113, 132, 144]
button = 198


def rounded(x, z, width, height, radius, y0, y1):
    b = p.X(x-width/2, y0, z-height/2, x+width/2, y1, z+height/2)
    return fillet(b.edges().filter_by(Axis.Y), radius)


def holes(grow=0):
    cuts = [p.X(5.5, -1, 7.5, 79.5, 5, 81.5)]
    cuts += [p.ycyl(x, 67, 7.5+grow, -1, 5) for x in knobs]
    cuts += [p.ycyl(x, 15, (9.6 if x < 120 else 6.2)+grow, -1, 5) for x in posts]
    cuts += [rounded(x, 41, 13+grow, 9+grow, 1.6, -1, 5) for x in keys]
    cuts += [p.ycyl(button, 41, 16.2+grow, -1, 5)]
    cuts += [rounded(154+i*5.5, 16.5, 3.2, 23, 1.59, -1, 5) for i in range(11)]
    return cuts


def generate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    with patch.object(p, 'panel_holes', holes):
        base, lid = p.build_shell_parts()
    plate = p.X(3, 0, 3, 216, 2, 86)
    plate = chamfer(plate.faces().sort_by(Axis.Y)[0].edges(), .65)
    plate = plate.cut(*holes())
    parts = dict(shell=p.add_base_features(base), lid=p.add_lid_holes(lid), plate=plate,
                 duct=p.make_duct(), feet=p.make_feet(), pads=p.make_support_pads(),
                 caps=Compound(children=[s for _,s in p.make_caps()]),
                 glass=rounded(42.5,44.5,78,80,2,-.85,0))
    for x in keys:
        parts[f'key{x}'] = rounded(x,41,12.4,8.4,1.4,-2.4,2)
    for x in knobs:
        parts[f'dial{x}'] = p.ycyl(x,67,21,-15,-1).fuse(p.ycyl(x,67,6,-1,4))
    for x in posts:
        big = x < 120
        parts[f'post{x}'] = p.ycyl(x,15,13 if big else 9,-13 if big else -7,0).cut(
            p.ycyl(x,15,4 if big else 2,-14,1))
    parts['output'] = p.ycyl(button,41,18,-2,0).fuse(p.ycyl(button,41,15,0,4))
    for name, part in parts.items():
        assert part.is_valid and part.volume > 0, name
        part.label = name
        export_stl(part, str(folder / (name+'.stl')), tolerance=.025)
    overlap = plate & parts['shell']
    assert not overlap or overlap.volume < 1e-5
    export_step(Compound(children=list(parts.values())), str(here/'housing_v0.4.step'))
    print('Valid parts:',len(parts),'Intake mm2:', round(11*(3.2*23-(4-pi)*1.59**2),1))


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
