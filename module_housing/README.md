# Open Lab Kit module housing (CAD v0.2)

Parametric CAD (build123d) of the module shell (1, 2, 3 units and a 2-unit base variant), the flat coupling faces, the coupler plate and the cap, built from [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) draft v0.2 (section 3 mechanics, section 4.1 contact system). It exists to check that the grid, the faces and the coupler fit together **before** any board is routed. Everything is a **v0.2 placeholder** for printing a first prototype, not a product drawing.

## Run

```bash
pip install build123d pyvista            # build123d 0.13, pyvista 0.49 were used
python housing.py                        # STEP files -> out/, renders -> render/  (renders need a display: DISPLAY=:1)
python check.py                          # all checks, exit code != 0 on failure (about 35 s); --quick skips the booleans
```

All parameters are at the top of `housing.py`; `check.py` imports them, so a changed parameter is checked again.

## Files

| Path | What |
|---|---|
| `housing.py` | parts, assemblies, STEP export, renders |
| `check.py` | automatic checks |
| `check_output.txt` | output of the last full `check.py` run |
| `datasheets/` | Amass XT60PW-F / -M datasheets from v0.1 (the connector is no longer used, kept as the reason for the change) |
| `out/` | `module_{1,2,3}u_shell.step`, `module_2u_base_shell.step`, `face_pcb.step`, `coupler.step`, `cap.step`, `assembly_{a_row3,b_tower2,c_two_on_top,d_wide_next_to_narrow}.step` |
| `render/` | `*_iso.png` of each assembly, `closeup_site_section_guides.png` and `closeup_site_section_pogo.png` (sections through the coupled site between modules 0 and 1 of the row), `module_1u_rear.png`, `module_2u_base_rear.png` |

## What changed from v0.1, and why

| | v0.1 | v0.2 |
|---|---|---|
| Face | XT60PW-F in a 10.4 mm deep pocket, F body 28 mm into the module | **flat**: face PCB 1.6 mm in a 2.1 mm pocket, surface 0.5 mm below the wall; two power pads and 8 signal pads; 8 mm solid boss behind it |
| Coupler | web with two XT60PW-M bodies back to back | PCB 1.6 mm + 0.9 mm printed frame, **pogo pins on both sides** |
| Site position | y = 115 (half depth) | **y = 170** (60 mm from the back) on all four faces |
| PCB 160 x 100 x 41.6 | did not fit (26.8 mm band between the top and bottom F bodies) | fits, 3 mm clearance |
| Rear | fan, USB-C | + RP-SMA knockout on every module; base variant with RJ45 and IEC cut-outs |

Why: the v0.1 CAD check found the 10.4 mm recess, the 28 mm deep bodies (they split the cavity), right-angle parts that cannot be soldered back to back and a riser board for every top/bottom face. A flat face removes all four problems. The latch is now a placeholder cam-latch pocket plus M4 hole per site.

## Geometry (site frame: wall surface s = 0, interior s < 0)

- Shell outer size: `n * 110 - 1` x 230 x 89 mm (0.5 mm gap per side, so neighbouring shells are 1.0 mm apart). Wall 2.5 mm. Front window and air slots, rear fan opening (56 mm, 4 holes on 50 mm) and USB-C unchanged.
- **Face PCB** 52 x 30 x 1.6 mm, surface at s = -0.5, in a pocket 52.6 x 30.6 x 2.1 mm. Pads (gold, 0.05 mm): `+48V` 13 x 8 mm at (u, v) = (0, 0) and `GND` 13 x 8 mm at (0, -10), each sized for 8 pogo pins (4 x 2 at 3 mm); signal pads S1..S8, 1.8 x 3.5 mm, 2.54 mm pitch, at v = +11.
- Around it: a 0.3 mm pocket 84.6 x 44.6 mm (the printed frame of the coupler or the flush cap sits in it), two dia 4 mm guide holes at (+-30, 0), 6 mm deep, and one latch point at (-33, -18): M4 hole (dia 3.3, 6 mm) with a dia 12 x 3 mm cam-latch pocket. Everything sits in a solid 92 x 52 x 8 mm boss fused to the wall. The face-PCB stack (PCB + 5 mm wiring) is 7.1 mm deep, so it lies inside the boss.
- **Coupler**: PCB 32 x 29 x 1.6 mm, frame 84 x 44 x 0.9 mm around it with two dia 4.5 latch holes at (+-33, -18), per side 6 power pogo pins per pole (dia 2.5, 3 x 2 at 3 mm pitch), 8 signal pogo pins (dia 1.0), 2 guide pins (dia 3.8). **Cap**: 0.3 mm plate flush in the frame pocket, two pegs, one latch hole.
- Pogo placeholder (CFE BP38111 drawing pending): free length 6, stroke 1.5, working compression 1.0, PRESENT pin 0.5 mm shorter. The pad surface is 0.15 mm from the coupler PCB surface, so free protrusion is 1.15 mm (power, signals), 0.65 mm for PRESENT, giving compression 1.0 and 0.5 mm.
- **Rear** (same on every module): RP-SMA knockout at x = 22, z = 72 from the left side and the floor: dia 6.5 blind pocket from outside with a 0.4 mm skin, 16 mm flat area around it (checked against the fan, USB-C and the base cut-outs). **Base variant of the 2-unit shell**: RJ45 cut-out 16 x 14 mm at x = 50, z = 20; IEC C14 cut-out 28 x 20 mm (generic) at x = 95, z = 45.

## Chosen site positions

| Face | Position (module coordinates, mm) |
|---|---|
| left | x = 0, y = 170, z = 44.5 |
| right | x = W, y = 170, z = 44.5 |
| top / bottom | x = centre of each unit ((k + 0.5) x 110 - 0.5), y = 170, z = 89 / 0 |

Face-to-face gap 1.0 mm. 170 mm from the front leaves a 144 mm deep front zone free of bosses, and keeps the bosses (y 144 to 196) clear of the fan (y from 202.5).

## Face and coupler orientation rule (kept, with one change)

Every face has the **same** pattern, in a frame seen from outside the module: origin at the site centre, **u** to the right, **v** up (side faces) or towards the back (top and bottom faces), **n** outward, `u x v = n`.

| Face | n | u | v |
|---|---|---|---|
| left | -X | -Y | +Z |
| right | +X | +Y | +Z |
| top | +Z | +X | +Y |
| bottom | -Z | -X | +Y |

Two facing faces have opposite normals and mirrored u: the neighbour's frame is the first one rotated 180 deg about v (checked in `check.py`). The coupler has the same `coupler_half()` on both sides, one rotated 180 deg about v against the other, so **one coupler design fits left-right, right-left, top-bottom and bottom-top**, either way round.

The change: the two power pads are centred on u = 0, so they are mirror-invariant and the plate carries power straight through (no crossing of 30 A). Guide holes at u = +-30 are symmetric. The latch point at u = -33 is not: face A uses the plate hole at -33, face B (mirrored) the one at +33. Only the **8 signal pads** are mirrored, so the coupler PCB must cross them (pogo i on side A to pogo i on side B at the mirrored position): a low-current routing job on the plate, not a CAD problem.

## Check results (`python check.py`, exit code 0)

116 PASS lines in `check_output.txt`, 7 WARN (the pin body, one per coupling; see below). Per coupled site, for the four assemblies (row of three 1-unit modules, tower of two, 2-unit base with two 1-unit on top, 2-unit next to 1-unit): site frames, 24 power pogo pins inside their pads, 16 signal pins on their pads (0.000 mm), compression of every pin within 0.3 to 1.3 mm (min 0.50, max 1.00), 4 guide pins in the holes, latch holes coaxial, no solid-solid interference coupler / shells / face PCBs, coupler to shell clearance 0.100 mm, shell gap 1.000 mm, caps on every unused site fit. A shifted coupler makes 4 checks fail (negative control).

The zero offsets are by construction; the checks verify the frames, the 180 deg rule, the clearances and the interference, not manufacturing tolerance.

```
[rear wall: RP-SMA knockout, fan, USB-C, base variant]
  PASS  2-unit standard and base shells are valid single solids
  PASS  base variant removes the RJ45 and IEC cut-outs from the rear wall  [1960 mm3 removed, expected ~1960]
  PASS  rear features of 1-unit do not overlap and fit the wall  [SMA at x=22 z=72 on every module]
  PASS  rear features of 2-unit do not overlap and fit the wall  [SMA at x=22 z=72 on every module]
  PASS  rear features of 3-unit do not overlap and fit the wall  [SMA at x=22 z=72 on every module]
  PASS  rear features of 2-unit base do not overlap and fit the wall  [SMA at x=22 z=72 on every module]
[negative control: coupler shifted 0.5 mm, checks must catch it]
 a_row3 coupler0 (m0.R <-> m1.L)
  WARN  pin body 4.85 mm (free length 6.0 - protrusion 1.15) is thicker than the coupler PCB (1.6 mm): the real pin needs 5.0 mm of plate or deeper face pockets
  PASS  shifted coupler is caught  [4 checks failed as they should]
[site positions: y = 170 mm from the front (60 mm from the back) on left, right, top and bottom]
[PCB 160 x 100 x 1.6 + components lying flat in a 2-unit shell, clearance >= 3 mm]
    orientation 160 along X: fits, first position x=6 y=6 z=5.5 (module coords, lower corner of the envelope)
    orientation 160 along Y (depth): fits, first position x=12 y=6 z=11.0 (module coords, lower corner of the envelope)
  PASS  PCB envelope 160x100x41.6 mm fits with 3 mm clearance
    160 along X: tallest component height over the whole board that fits = 39.8 mm
    160 along Y: tallest component height over the whole board that fits = 39.8 mm
    160 along X: full-height envelope fits with at most 3.0 mm clearance
    160 along Y: full-height envelope fits with at most 3.0 mm clearance
    cavity air (inner box - walls - site bosses): 3888 cm3
    minus fan + USB-C keep-out: 92.7 cm3 (face stacks, 7.1 mm deep, lie inside the 8 mm bosses already subtracted)
    minus PCB envelope 160x100x41.6: 666 cm3
    free volume left: 3130 cm3 (80% of cavity air)

ALL CHECKS PASSED
```

The PCB fit uses the whole 160 x 100 board as 41.6 mm tall (worst case) and treats the bosses (which contain the face stacks), the fan and the USB-C as obstacles.

## Remaining problems

1. **The 6 mm pogo does not fit a flat face.** Pad surface to pad surface is only 2.0 mm (1.0 gap + 2 x 0.5 recess) and the coupler PCB takes 1.6 of it. With the 0.15 mm left per side the pin protrudes 1.15 mm, which leaves 4.85 mm of pin body that has nowhere to go: a 1.6 mm PCB cannot hold it. Either the real pin has a plunger that sticks out about 1.5 mm (then it needs a printed frame about 5 mm thick, which has to sit in pockets 2 to 3 mm deep in each face, so the face PCB surface moves deeper than 0.5 mm), or the face recess grows to about 5.3 mm for SMD pins on the coupler PCB. The CAD models the pin as protrusion only (`check.py` prints a WARN for it), so the compression checks pass but say nothing about the body. Settle it with the BP38111 drawing.
2. **Power through the face PCB**: 30 A through two 13 x 8 mm pads and the coupler PCB needs thick copper (the plate and the face PCB must be 2 oz or more, with several layers in parallel); not checked here.
3. **The signal crossing on the coupler PCB** (see the rule above) must be in its design.
4. The 8 mm boss behind each face takes space at the rear (y 144 to 196): modules with deep boards must keep their parts out of it. The PCB check only covers the 160 x 100 board.
5. Still open from v0.1: the latch mechanism (cam latch pocket and M4 hole are placeholders, no mechanism is modelled), and the 100-cycle rating of the old XT60PW-M is gone with the connector, but the new contact pairs have no life figure yet.

## What is placeholder

- Front window, air slots, fan, USB-C, RP-SMA, RJ45 and IEC: positions and sizes are guesses (the IEC cut-out is generic).
- Face PCB, pads, coupler PCB, frame: plain boxes. Pogo pins: cylinders from the plate to the pad (see problem 1).
- Latch, no screws, nuts or cam hardware. No caps retention. No PCB mounting posts, no corner radii, no front panel parts.
