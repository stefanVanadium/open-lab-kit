# Open Lab Kit module housing (CAD v0.2, CFE BP38111 pins)

Parametric CAD (build123d) of the module shell (1, 2, 3 units and a 2-unit base variant), the flat coupling faces, the coupler plate and the cap, built from [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) draft v0.2 (section 3 mechanics, section 4.1 contact system). It exists to check that the grid, the faces and the coupler fit together **before** any board is routed. Everything is a placeholder for printing a first prototype, not a product drawing.

## Run

```bash
pip install build123d pyvista            # build123d 0.13, pyvista 0.49 were used
python housing.py                        # STEP files -> out/, renders -> render/  (renders need a display: DISPLAY=:1)
python check.py                          # all checks, exit code != 0 on failure (about 80 s); --quick skips the booleans
```

All parameters are at the top of `housing.py`; `check.py` imports them, so a changed parameter is checked again.

## Files

| Path | What |
|---|---|
| `housing.py` | parts, assemblies, STEP export, renders |
| `check.py` | automatic checks |
| `check_output.txt` | output of the last full `check.py` run |
| `datasheets/` | `CFE_BP38111.pdf` (power pogo pin); Amass XT60PW-F / -M from v0.1 (connector no longer used) |
| `out/` | `module_{1,2,3}u_shell.step`, `module_2u_base_shell.step`, `face_pcb.step`, `coupler.step`, `cap.step`, `assembly_{a_row3,b_tower2,c_two_on_top,d_wide_next_to_narrow}.step` |
| `render/` | `*_iso.png` of each assembly, `closeup_site_section_pogo.png` (section through one pin column: pins, flanges, barrels, core, pads) and `closeup_site_section_guides.png` of the coupled site between modules 0 and 1 of the row, `module_1u_rear.png`, `module_2u_base_rear.png` |

## What changed

**v0.1 to v0.2 (flat faces).** v0.1 used XT60PW-F in a 10.4 mm recess: bodies 28 mm deep split the cavity, right-angle parts cannot be soldered back to back, top/bottom faces needed riser boards, and the 160 x 100 board did not fit. v0.2 faces are flat contact pads.

**Placeholder pogo to the real BP38111 (this revision).** The 6 mm placeholder pin had no room in a 2 mm pad gap (4.85 mm of body had nowhere to go). With the real drawing: plunger dia 4.0 (R5 tip), shoulder dia 5.0, flange dia 6.5 x 2.0, barrel dia 5.0 x 9.5, tip to flange back 7.50, working stroke 2.1, max 2.5, 2 N at working stroke, **single ended**.

| | placeholder | BP38111 |
|---|---|---|
| Power pin | dia 2.5 cylinder, 1.15 mm protrusion | plunger dia 4, free protrusion 5.5 mm beyond the flange front, loaded 3.4 mm (compression 2.1) |
| Coupler | PCB 1.6 + 0.9 mm frame | **plate 25.0 mm**: two flange + barrel stacks (2 x 11.5 mm) back to back on a 2 mm busbar / PCB core |
| Pad plane | 0.5 mm below the wall | **15.4 mm behind the wall** |
| Pins per pole per side | 6 (3 x 2, 3 mm) | 6 (2 x 3, **8 mm pitch**, flange 6.5) |
| Power pad | 13 x 8 mm | 14 x 22 mm each (tip dia 4 with 1 mm margin on every side) |
| Signal pogos | on the plate PCB, 1.15 mm | dia 1.0 on dia 2.5 **standoffs** from the plate surface, 0.15 mm gap, compression 1.0 (PRESENT 0.5) |
| Site y | 170 | **160** (70 mm from the back): the bigger boss (66.6 x 70.6 x 22.5 mm) would otherwise reach the fan |

## Geometry (site frame: wall surface s = 0, interior s < 0)

- Shell outer size: `n * 110 - 1` x 230 x 89 mm (0.5 mm gap per side, neighbouring shells 1.0 mm apart). Wall 2.5 mm. Front window, air slots, fan opening and USB-C unchanged. Rear: RP-SMA knockout (dia 6.5 blind pocket, 0.4 mm skin, 16 mm flat area) at x = 22, z = 72 on every module; base variant of the 2-unit shell adds RJ45 16 x 14 mm (x = 50, z = 20) and IEC C14 28 x 20 mm (generic, x = 95, z = 45).
- **Coupler plate**: printed block 60 x 64 x 25.0 mm, flange front faces flush with the plate surface (flange in a counterbore, barrel in a bore), barrels ending on a 24 x 58 x 2 mm copper core that joins the A and B pins of the same pole. Per side 12 power pins (6 per pole), 8 signal pogos on standoffs, 2 guide pins (dia 3.8). Plate holes dia 4.5 at (+-24, -22) for the latch.
- **Face**: plate pocket 60.6 x 64.6 mm, floor 12.2 mm behind the wall (plate surface at 12.0, so the plate sits 12 mm inside each module and 1 mm of it shows in the gap); face PCB 32 x 58 x 1.6 mm in a window down to 17.05 mm, pad surface at 15.4 mm. Pads: +48V 14 x 22 mm at v = 10, GND 14 x 22 mm at v = -14 (u = 0), signal pads S1..S8 at 2.54 mm pitch, v = 27. Two dia 4 guide holes at (+-24, 2), 6 mm deep from the floor; latch point at (-24, -22): M4 hole with a dia 12 x 3 cam-latch pocket (placeholder). A 0.3 mm ledge takes the flush cap lid. All in a solid boss 66.6 x 70.6 x 22.5 mm around the pocket; the face stack (PCB + 5 mm wiring) is 22.05 mm deep, so it lies in the boss.
- **Cap**: 0.3 mm lid flush in the ledge, two pegs into the guide holes, one latch hole.

## Chosen site positions

| Face | Position (module coordinates, mm) |
|---|---|
| left | x = 0, y = 160, z = 44.5 |
| right | x = W, y = 160, z = 44.5 |
| top / bottom | x = centre of each unit ((k + 0.5) x 110 - 0.5), y = 160, z = 89 / 0 |

## Face and coupler orientation rule

Every face has the **same** pattern, in a frame seen from outside the module: origin at the site centre, **u** right, **v** up (side faces) or towards the back (top and bottom faces), **n** outward, `u x v = n`.

| Face | n | u | v |
|---|---|---|---|
| left | -X | -Y | +Z |
| right | +X | +Y | +Z |
| top | +Z | +X | +Y |
| bottom | -Z | -X | +Y |

Two facing faces have opposite normals and mirrored u: the neighbour's frame is the first one rotated 180 deg about v (checked). The coupler has the same `coupler_half()` on both sides, one rotated 180 deg about v against the other, so it is invariant under that rotation and **one coupler design fits left-right, right-left, top-bottom and bottom-top**, either way round. The power pads and pins are symmetric in u (pins at u = +-4), so power goes **straight through** the core; the guide holes (u = +-24) are symmetric; the latch point (u = -24) is not, so face A uses the plate hole at -24 and face B the one at +24. Only the 8 signal pads are mirrored: the core must cross them (a low-current routing job).

## Check results (`python check.py`, exit code 0)

146 PASS lines in `check_output.txt`, no WARN. One coupled site (the others, in all four assemblies, give the same numbers):

```
 a_row3 coupler0 (m0.R <-> m1.L)
  PASS  site frames: B = A rotated 180 deg about v, gap = FACE_GAP  [gap=1.00]
  PASS  24 power plungers (dia 4) land inside their pads with >= 1 mm margin  [worst margin 1.00 mm]
  PASS  power pin pitch >= 8 mm (flange dia 6.5)  [min centre distance 8.00 mm]
  PASS  16 signal pogo pins centred on their pad  [worst lateral 0.000 mm <= 0.3]
  PASS  24 power pins at 2.1 +-0.2 mm compression, never above 2.5  [min 2.10 max 2.10 mm]
  PASS  16 signal pogos within 0.3..1.3 mm (stroke 1.5)  [min 0.50 max 1.00, PRESENT 0.50 mm]
  INFO  spring force per coupling: 23.5 N per side (12 x 1.96 N at 2.1 mm, +-20 % = 18.8..28.3 N), 47.1 N on the plate in total; separation force between the two modules 23.5 N; signal pogos not included
  PASS  4 guide pins inside the 4 mm holes  [worst offset 0.000 mm <= 0.10]
  PASS  guide pins shorter than hole depth
  PASS  coupler latch hole coaxial with module latch hole, side A  [0.000 mm]
  PASS  coupler latch hole coaxial with module latch hole, side B  [0.000 mm]
  PASS  plate holds two flange + barrel stacks back to back and the core  [plate 25.0 mm, pad plane 15.4 mm behind the wall]
  PASS  barrels end on the core without overlap (pin to busbar contact)  [distance 0.0000 mm]
  PASS  pin bores in the frame hold the barrels without overlap
  PASS  coupler does not intersect m0 shell  [0.0000 mm3]
  PASS  coupler does not intersect m1 shell  [0.0000 mm3]
  PASS  coupler does not intersect m0.R face PCB  [0.0000 mm3]
  PASS  m0.R face PCB clear of its shell  [0.0000 mm3]
  PASS  coupler does not intersect m1.L face PCB  [0.0000 mm3]
  PASS  m1.L face PCB clear of its shell  [0.0000 mm3]
  PASS  coupler to m0 shell clearance  [0.100 mm >= 0.05]
  PASS  coupler to m1 shell clearance  [0.100 mm >= 0.05]
```

All four assemblies pass (row of three, tower of two, 2-unit base with two 1-unit on top, 2-unit next to 1-unit): shell gap 1.000 mm, caps on every unused site fit. The zero offsets are by construction; the checks verify the frames, the 180 deg rule, the pin compression, the clearances and the interference, not manufacturing tolerance.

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
  INFO  spring force per coupling: 23.5 N per side (12 x 1.96 N at 2.1 mm, +-20 % = 18.8..28.3 N), 47.1 N on the plate in total; separation force between the two modules 23.5 N; signal pogos not included
  PASS  shifted coupler is caught  [5 checks failed as they should]
[site positions: y = 160 mm from the front (70 mm from the back) on left, right, top and bottom]
[PCB 160 x 100 x 1.6 + components lying flat in a 2-unit shell, clearance >= 3 mm]
    orientation 160 along X: fits, first position x=6 y=6 z=5.5 (module coords, lower corner of the envelope)
    orientation 160 along Y (depth): no position
  PASS  PCB envelope 160x100x41.6 mm fits with 3 mm clearance
    160 along X: tallest component height over the whole board that fits = 39.8 mm
    160 along Y: tallest component height over the whole board that fits = 36.2 mm
    160 along X: full-height envelope fits with at most 3.0 mm clearance
    160 along Y: full-height envelope fits with at most 1.2 mm clearance
    cavity air (inner box - walls - site bosses): 3771 cm3
    minus fan + USB-C keep-out: 92.7 cm3 (face stacks, 22.1 mm deep, lie inside the 22.5 mm bosses already subtracted)
    minus PCB envelope 160x100x41.6: 666 cm3
    free volume left: 3013 cm3 (80% of cavity air)

ALL CHECKS PASSED
```

The PCB fit treats the whole 160 x 100 board as 41.6 mm tall (worst case); bosses (which contain the face stacks), fan and USB-C are obstacles.

## Numbers asked for

- **Plate thickness**: 25.0 mm (2 x (2.0 flange + 9.5 barrel) + 2.0 core).
- **Pocket depth**: pocket floor 12.2 mm behind the wall (plate surface 12.0), pad surface 15.4 mm behind the wall, face PCB bottom 17.05 mm; boss 22.5 mm. The shell gap stays 1.0 mm.
- **Force**: 1.96 N per pin at 2.1 mm (200 g, linear below, +-20 %), 12 pins per side: **23.5 N per side** (18.8 to 28.3 N), 47.1 N on the plate in total; the modules are pushed apart with 23.5 N per coupling, which the latch must hold. Signal pogo force is not included.

## Remaining problems

1. **The deep pockets.** 12 mm of plate in each module means a 66.6 x 70.6 x 22.5 mm boss and a pad plane 15.4 mm inside; modules lose that volume at four faces (the 160 x 100 board still fits, and so does a 160 along Y orientation only with 1.2 mm clearance, not 3). A shorter plate needs a staggered layout (A and B barrels side by side, overlapping in depth) instead of back to back: pitch 8 mm allows it, plate about 15 mm; not done because the mirrored layout would put A and B pins on the same positions.
2. **Latch force**: 23.5 N separation per coupling (28 N worst) against a placeholder cam latch and M4 hole. The latch must be designed for this, plus the tower weight.
3. **Current**: 30 A over 12 pins per pole is 2.5 A per pin (limit 30 A each), but the 2 mm core and the pad copper must carry 30 A; the core is a plain block here.
4. Signal crossing on the core, and the signal pogo (placeholder, standoff geometry) are not defined.
5. Contact life: BP38111 is rated 20 000 cycles; the face pads (hard gold) have no figure yet.
6. The pin modeled is the BP38111 as drawn; the plunger R5 tip and the shoulder step are drawn as a plain cylinder.
7. The latch mechanism is open (MODULE_INTERFACE.md section 7).

## What is placeholder

Front window, air slots, fan, USB-C, RP-SMA, RJ45 and IEC cut-outs (sizes and positions are guesses); latch (no screws, nuts or cam hardware); signal pogos; core as a plain block; no PCB mounting posts, no corner radii, no front-panel parts.
