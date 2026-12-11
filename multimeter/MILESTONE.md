# Milestone `2026-12-11` — multimeter schematic

Status: **schematic in progress, no PCB yet**. Enclosure v0.2 done. Scope of this milestone: the
power, measure and protection sheets, plus the 2-unit housing.

Branch: `multimeter/schematic` (local, not pushed). Base: `main` @ `392fc9f` (display decision,
pro modules), merged into the branch.

Commits, oldest first:

| Commit | What |
|---|---|
| `9a6085f` | hierarchy + power sheet (first version) |
| `b99e257` | every pin typed, ERC 0/0 at the time |
| `f3f2ec8` | buck wired (later replaced by labels) |
| `4c90046` | EN wire, SS cap re-layout, buck numbers in the doc |
| `3a92d52` | merge `main` (display decision 4.0" 480×480, branch/PR rules) |
| `87ae409` | measure sheet (ADC, reference, floating 5 V, SPI isolation) |
| `c80f4f4` | protection, input block (jacks, clamps, 10 M string, shunts) |
| `01effe9` | measure air-out (power symbols, 1.0 mm labels, A2) |
| `ba90da0` | 2-unit v0.2 housing + section titles |
| `badb04a` | air slots moved below the jack row |
| `4eb1713` | compact power sheet, label-based buck, blue section notes |
| `059c1b3` | protection completed + verification table |
| `2d64f4a` | current-range gain taps ×25 and ×63 |
| (this commit) | SCH: AD8436 true-RMS block, K2 RMS select, docs |

## Sheet state

5 sheets under `multimeter.kicad_sch`; **122 parts, 122 nets**.

| Sheet | Contents | State |
|---|---|---|
| `interface` | 4 coupling faces, CAN-FD, hot-swap | empty, waits for the CAN protocol **and the 48 V → 12 V input** |
| `power` | 12 V → 5 V buck (`TPS54331`), LDOs (`AMS1117`, `LP5907`), floating ±12 V (`B1212S`), isolated 5 V (`B0505S`) | done, label-based, 4 titled groups |
| `protection` | CAT II input, 10 MΩ divider, `K1` range, `K2` RMS select, `K3` 4 mA/400 mA, function mux `U6`, gain `U4`/`U5`, buffer `OUT_BUF`, relay drivers | done, verified |
| `measure` | `AD7175-2` + `ADR4525B` on the floating side, floating 12 → 5 V buck, one `ISO7741`, internal clock, **`AD8436` true-RMS block** | done |
| `mcu` | STM32, USB-C, front panel header | empty, blocked by the display controller choice |

Rails (renamed to KiCad power-lib names so the builder uses compact symbols): `+5VA`, `GNDA`,
`+12VA`, `-12VA` (floating core), `+2V5` (reference), `+5V`, `+3V3`, `+3V3_A`, `GND` (earth side),
`+5V_ISO`/`GND_ISO` (USB isolation).

## Verification (`2026-12-11`)

Full table in `multimeter.md` → "Protection verification". Summary:

- 19/19 net-membership checks pass against the exported netlist (relays, muxes, gain, shunts, ADC links).
- True-RMS block: `RMS_IN` = `CAC.1` + `R70.1` + `U7.5`; `RMS_OUT` = `K2.4/7` + `U7.13/14`;
  `U7` pins 2/3/4/9/11/12/18/19/5/10/15/16/17 checked against datasheet p.5 and Fig. 40.
- `K2` rewired: `3/8` = `ADC_AIN0`, `2/9` = `OUT_BUF`, `4/7` = `RMS_OUT`; the old `AMP_IN`/`AC_N`
  nets are gone, `FUNC_OUT` now drives the gain stage directly.
- Netlist diff against `2d64f4a`: only the intended nets changed (no other rail or signal moved).
- Divider `10 MΩ / 84.5 kΩ` → `298.36 V` FS, `10 MΩ / 1.43 MΩ` → `19.98 V` FS, as documented.
- Gain taps `1 / 10.09 / 101 / 25 / 62.9` cover V, mV and all current ranges; the 0.6–1 % errors are calibrated.
- `TQ2-5V` pinout taken from the datasheet figure (p.10, bottom view): coil `1`/`10`,
  `3`=COM/`2`=NC/`4`=NO and `8`=COM/`9`=NC/`7`=NO. Both poles paralleled.
- `ADG1408`: `A0`=1, `A1`=16, `A2`=15, `EN`=2 (active high), `D`=8, `S1..S8`=4,5,6,7,12,11,10,9.
- `OPA2188` unit 1 (`1,2,3,4,8`) and unit 2 (`5,6,7`) both placed.
- ERC: **9 errors, 15 warnings**. All 9 are `input not driven` on lines the `mcu` sheet will drive
  (6 mux address lines, 3 SPI inputs); 2 warnings `ground_pin_not_ground` for `GNDA`, 13 single-label warnings.
- 20 of 122 parts still have no LCSC code or footprint (jacks, HRC fuses, `MOV` footprint,
  `2N7002`, `BAV99` half, 0.1 % resistors); 3 more are marked `LCSC Part = TBD`
  (4.7 µF, 3.3 µF, 10 MΩ).

## Enclosure v0.2 (2 units)

- `enclosure/concept.py` builds the shell from `module_housing/housing.py`
  (`shell(2, front_window=...)`) and adds the multimeter panel: 77 × 80 display window,
  2× EC11, 8 keys, 4× 4 mm jacks. Output: `out/multimeter_v0.2.step`, renders in `render/`.
- `module_housing` changed twice: `shell()` takes an optional `front_window`, and the front air
  slots moved from `z 8..20` to `z 4..7` because they overlapped the jack row in every 1u/2u panel.
- Old `multimeter_v0.1.step` kept as history (standalone 185 × 165 × 88 shell with a 230 V inlet,
  obsolete: not on the grid, no coupling faces, no fan, 3.5" display).

## Decisions taken

- Interface **MODULE_INTERFACE v0.2**, 2-unit module, 4.0" 480 × 480 display (controller TBD).
- Schematics drawn **label-based** (user preference), functional groups with blue titles and a
  one-line description per group.
- `EN` on the buck is a wire (straight, `C2` moved horizontal); the rest of the buck is labels.
- **`AD8436` taps the gain-stage output (`OUT_BUF`), not the mux input.** The original plan
  ("RMS_OUT into `U6.S4`") would have fed the RMS its own output and loaded the 10 MΩ divider
  with the 10 MΩ bias; the gain output is low impedance and already scaled to 0–2.5 V.
- **`K2` is the RMS-select relay**: de-energised = `OUT_BUF` (DC), energised = `RMS_OUT` (AC).
  AC-only for now; AC+DC needs a switch across `CAC`.
- `AD8436` pins from datasheet p.5 (LFCSP `CP-20-10`); circuit from Fig. 40 (p.15).

## Open items — exact next steps

1. **Control-line isolation** (`protection`/`measure`): 9 lines cross the barrier (`CTRL_K1..3`,
   `FUNC_A0..2`, `GAIN_A0..2`); one spare `ISO7741` gives only 4 channels. Plan: one `74HC595`
   on the floating side driven by 3 wires (data/clock/latch) through the spare `ISO7741`; the 8
   outputs drive the 9 lines (cascade or one shared). BOM impact: one more `74HC595`.
2. **AC path**: decide AC+DC (switch across `CAC`, needs a relay pole or a small signal relay);
   document/verify crest factor vs range; simulate the gain stage + `AD8436` response before PCB.
3. **`mcu` sheet**: blocked by the display controller (`ST7796S` SPI cannot drive 480 × 480;
   an RGB panel needs a different front-panel header). Decide the controller, then draw STM32 +
   USB-C + header + the second `ISO7741` for the control lines.
4. **Parts data**: LCSC codes for the remaining parts; `MOV-14D471K` land pattern (14 mm disc,
   7.5 mm pitch — KiCad ships 12 mm only); footprints for the 4 mm jacks; `2N7002`/`BAV99` MPN.
5. **`interface` sheet**: 4 face sites, face switches, `CAN-FD`, hot-swap, E-stop — **and the
   48 V → 12 V isolated input** (the `power` sheet starts at `+12V`; nothing drives it yet).
6. **PCB**: outline 160 × 100 and mounting holes derived from the housing model, connector
   positions from the enclosure (not the other way round), then placement, then routing.
7. **Enclosure open items**: board mounting bosses, separate front panel (aluminium + panel PCB),
   shielding around the ADC/reference, wall thickness/material.

## Working conventions and pitfalls

- The `protection`/`measure` diff of this commit includes the removal of ~3.5 k whitespace-only
  lines left by earlier MCP rebuilds; there is no electrical change in that part of the diff.
- **Never delete the stub wires** the builder creates: labels sit at the stub ends, so deleting
  wires disconnects the whole sheet. Rebuild instead of pruning.
- The builder adds `PWR_FLAG`s in a row at the bottom of the sheet; delete those and keep flags
  only on rails with no `power_out` source (`+12V`, `+5V`, `GND` on `power`; `+5VA`, `GNDA` on `measure`).
- Keep parts at least 20–25 mm apart: power-symbol stubs are 5.08 mm and overlapping stubs from
  different nets have twice shorted rails (`GND`/`+5V`, `GND_F`/`+5V_F`). Always verify with the
  netlist, not with the picture.
- Labels: 1.0 mm font, horizontal (`at ... 0`), `justify left`; hide `PWR_FLAG` values.
- Local nets appear in the netlist as `/protection/NAME` or `/measure/NAME`; check them with the
  sheet prefix.
- Nine ERC errors are **expected** until `mcu` exists; do not chase them.
- A rebuild wipes text items and no-connect flags; re-add them with the scripts after each build.
- `sch_add_pin_labels` extends stubs to avoid label collisions; two passives sharing the same
  x can get overlapping stubs and silently merge two nets. Always check the netlist, not the
  picture, and keep signal columns at different x.
- FreeCAD is a flatpak, started as a transient user unit (`systemd-run --user --collect
  --unit=freecad-mcp-gui flatpak run org.freecad.FreeCAD`); it does not survive a reboot, and the
  MCP addon auto-starts the RPC on port 9875.

## How to resume

```bash
cd open-lab-kit/multimeter
kicad-cli sch erc multimeter.kicad_sch                 # expect 9 errors while mcu is empty
kicad-cli sch export netlist -o /tmp/mm.net multimeter.kicad_sch
kicad-cli sch export pdf -o /tmp/mm.pdf multimeter.kicad_sch
```

Enclosure: `enclosure/.venv/bin/python enclosure/concept.py` (build123d 0.13 in `enclosure/.venv`).

Renders for the README: `media/schematic_power.png`, `media/schematic_protection.png`,
`media/schematic_measure.png`, `enclosure/render/hero_v0.2.png`, `front_v0.2.png`.
