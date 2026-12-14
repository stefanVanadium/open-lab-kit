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
| `bf8bf69` | SCH: AD8436 true-RMS block, K2 RMS select, docs |
| `721807c` | SCH: 48 V → 12 V input (`SKM10C-12`, 10 W) |
| `364600d` | DOCS: H7B0 + DM-TFT40; SCH: control-line isolation |
| (local commit) | SCH: `mcu` sheet (`U17` H7B0, isolated USB-C, `J7` 2×25, `U21` M24C64) + datasheet verification |
| (local commit) | SCH: `interface` sheet (shared bus block v0.3) + integration (`BRICK_RC`, `TERM_EN`/`ESTOP#_ISO`/`TRIG_A_ISO`, ID EEPROM `U48`) |
| (local commit) | SIM: SIM-1 buck + SIM-2 AFE; fixes: `U10` comp series, `COM`–`GNDA` `R381`, `U6.S4`=`MA_4M`, buck comp `20k/4.7n/47p` (`C186`/`C187`) |
| (local commit) | CAT II/power fixes: `REM3.5E-1212D/R8/A`, `MOV-14D621K`+`SJ800`, `PTCCL05H100SBE`, `BAV199` DIV clamp, `F1` on mA jack |

## Sheet state

5 sheets under `multimeter.kicad_sch`; **382 parts, 400 nets** in the `kicad-cli` netlist (293 named + 107 `unconnected-*`).

| Sheet | Contents | State |
|---|---|---|
| `interface` | shared bus block adapted to v0.3: 6 face sites (`XT60PW` + `JST PH` internal cables), PRESENT-gated face switches, bus standby 5V/3V3, hot-swap + ideal diode → `+48V_BUS`/`GND_BUS`, E-stop + `BRICK_RC` (drives `PS3.6`), isolated CAN-FD (`ISO1042` + choke/TVS/termination), isolated `ESTOP#`/`TRIG`/`TERM_EN` | done (copied from `bench_psu/bus.kicad_sch`, refs renumbered) |
| `power` | 48 V → 12 V (`SKM10C-12`), 12 V → 5 V buck (`TPS54331`), LDOs (`AMS1117`, `LP5907`), floating ±12 V (`REM3.5E-1212D/R8/A`, reinforced, `Com` = `GNDA`), isolated 5 V (`B0505S`) | done, label-based, 5 titled groups |
| `protection` | CAT II input (`MOV-14D621K` + `SJ800` series, `PTCCL05H100SBE`, `BAV199` DIV clamp), 10 MΩ divider, `K1` range, `K2` RMS select, `K3` 4 mA/400 mA, function mux `U6`, gain `U4`/`U5`, buffer `OUT_BUF`, relay drivers | done, verified + CAT II fixes |
| `measure` | `AD7175-2` + `ADR4525B` on the floating side, floating 12 → 5 V buck, `ISO7741` (SPI) + `ISO7741` (control) + 2× `74HC595`, internal clock, **`AD8436` true-RMS block** | done |
| `mcu` | `STM32H7B0VBT6` (`U17` A/B/C), HSE, VCAP/decoupling, reset/boot, SWD `J5`, isolated USB-C (`J6` Type-C, `U18` USBLC6, `U19` CH343P, `U20` ISO7741), front-panel `2×25` `J7`, EEPROM `U21` `M24C64` cal `0x50` + `U48` ID `0x51`, SPI/control to `U13`/`U14`, `TERM_EN`/`ESTOP#_ISO`/`TRIG_A_ISO` | done |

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
- 48 V input (`2026-12-14`): `+48V_BUS` = `F3.1` (global, waits for `interface`); `/power/+48V_F` =
  `C90.1` + `F3.2` + `PS3.1`; `GND_BUS` = `C90.2` + `PS3.2`; `/power/TRIM` = `C91.1` + `PS3.4`;
  `+12V` now includes `PS3.3` + `C92..C95`. No accidental merge.
- Divider `10 MΩ / 84.5 kΩ` → `298.36 V` FS, `10 MΩ / 1.43 MΩ` → `19.98 V` FS, as documented.
- Gain taps `1 / 10.09 / 101 / 25 / 62.9` cover V, mV and all current ranges; the 0.6–1 % errors are calibrated.
- `TQ2-5V` pinout taken from the datasheet figure (p.10, bottom view): coil `1`/`10`,
  `3`=COM/`2`=NC/`4`=NO and `8`=COM/`9`=NC/`7`=NO. Both poles paralleled.
- `ADG1408`: `A0`=1, `A1`=16, `A2`=15, `EN`=2 (active high), `D`=8, `S1..S8`=4,5,6,7,12,11,10,9.
- `OPA2188` unit 1 (`1,2,3,4,8`) and unit 2 (`5,6,7`) both placed.
- Control isolation (`2026-12-14`): `U14` `ISO7741` (3 forward) + `U15`/`U16`
  `74HC595` cascade. Mapping: `U15.Q0..Q7` = `CTRL_K1,K2,K3`, `FUNC_A0..2`,
  `GAIN_A0,GAIN_A1`; `U16.Q0` = `GAIN_A2`. Chain `U14.OUTA` → `U15.DS` and
  `U15.Q7S` → `U16.DS`; `U16.Q7S` no-connect; clocks common; `~MR` = `+5VA`,
  `~OE` = `GNDA`. Nets `CTRL_*`/`FUNC_*`/`GAIN_*` each have 2 pins
  (driver + load). The unused reverse input `U14.IND` was tied to `GND`
  (Earth side) by mistake and is now `GNDA`; only `U14.11` changed nets.
- Control block layout (`2026-12-14`): power-symbol values are horizontal and
  offset clear of the pin labels; `C96..C98` moved off the symbol bodies
  (grid 1.27 mm). Render checked.
- Datasheet verification of the `mcu` sheet (`2026-12-14`):
  - **STM32H7B0xB DS13196 Rev 6**: Table 7 LQFP100 pin map matches the symbol 100/100;
    AF tables 8–12: LTDC AF14 except `PA15 LCD_R3` = **AF9** and `PC9 LCD_G3` = **AF10**;
    SPI1 PB3/4/5 = AF5, SPI2 PB13/14/15 = AF5, I2C1 PB6/7 = AF4, USART2 PD5/6 = AF7,
    FDCAN1 PA11/12 = AF9, SWD PA13/14 = AF0. Fig. 12 power scheme: `2×2.2 µF`
    (ESR < 100 mΩ) on VCAP, `4.7 µF + 100 nF/pin` on VDD, `1 µF + 100 nF` on VDDA and
    VREF+, `100 nF` on VBAT — all present. NRST internal 40 k pull-up + 100 nF.
  - **ISO7741** (SLLSEP4G): pinout matches; `EN1/EN2` high; unused inputs `INB/INC`
    tied to `GND` (U20) / `IND` tied to `GNDA` (U14); 0.1 µF on VCC1 and VCC2 —
    `C120` (100 nF, `+3V3`) added for `U20.VCC1`, `C118` on `VCC2` (`V3_ISO`).
  - **CH343P**: pin numbering matches (1 VIO, 2 GND + EP 0, 3 VDD5, 4 TXD, 5 RXD, 6 V3,
    7 UD+, 8 UD−, 9 VBUS, 16 RI); `V3` 0.1 µF (`C115`), `VDD5` 100 nF (`C116`),
    `UD+/UD−` direct (no series R, `USBLC6` is pass-through I/O1 1↔6, I/O2 3↔4);
    `V3_ISO` load = `ISO7741` `ICC2` max 4.1 mA @ 1 Mbps + VIO µA ≤ 10 mA `V3` limit
    (margin ~5 mA; keep UART ≤ 1–2 Mbps or add `LP5907` later if needed).
  - **M24C64**: pinout E0/E1/E2/SDA/SCL/WC/VCC matches; A0–A2 = GND → `0x50`, WC = 0.
  - **USBLC6-2SC6 / TYPE-C-31-M-12**: pin tables match the symbols; CC1/CC2 5.1 k Rd.
  - **DM-TFT40-389**: 45-pin FPC, VCI/IOVCC 3.3 V, 16/18/24-bit RGB, RGB565
    (`VIPF=0101, MDT=0`) DB mapping and 18.6 V / 40 mA backlight documented in `code.md`.
- `interface` integration (`2026-12-14`): interface copied from `bench_psu/bus.kicad_sch`
  (v0.2 → v0.3: Powerpole+pogo on face PCB, `XT60PW`+`JST PH` remain the internal
  cables), all refs renumbered to free ranges, footprint/symbol prefixes
  `bench_psu:` → `multimeter:`, imported symbols' pin types `unspecified` → `passive`.
  Global nets: `+48V_BUS` = tap output (`F3.1`, `Q42` ideal-diode, `U64.6`, `R378.2`),
  `GND_BUS` = bus ground (73+ nodes, isolated from `GND` by `PS3`); `BUS_48V` local
  internal bus (32 nodes); `FDCAN_RX/TX` = `U17.70/71` ↔ `U65.5/3` (ISO1042);
  `TERM_EN`/`ESTOP#_ISO`/`TRIG_A_ISO` = `U17.22/23/31` ↔ `U68` (`ISO7741F`);
  `BRICK_RC` = `PS3.6` + `Q45.3` + `R378.1` (pull-up to `+48V_BUS`).
- ERC (`interface` done, `2026-12-14`): **0 errors, 2 warnings** — only the 2
  pre-existing `VSS`-on-`GNDA` (`U5`, `U6`).
- Simulations (`2026-12-14`, `multimeter/sim/`):
  - **SIM-1 TPS54331** (behavioural average current-mode): old `10k/10n` stable
    (PM 72–89°, Fco 4.9–11.4 kHz), load step 0.32→1 A droops 282 mV; new
    `20k/4.7n/47p` (PM 78–83°, Fco 9.4–22.2 kHz over 25–60 µF) droops 159 mV;
    start-up 4 ms ramp overshoot 13 mV. `U10` as drawn (`R8 || C37`) regulated
    only 1.54 V; series rewire + `C187` fixes it to 4.984 V. Schematic updated
    (`R4`/`R8` 20 k, `C17`/`C37` 4.7 n, `C186`/`C187` 47 p).
  - **SIM-2 AFE** (TI OPAx188 PSpice model, behavioural ADG1408): DC table
    +0.50 % (300 V/20 V gain-1 mux Ron), -0.71 % FS (200 mV OPA bias 160 pA
    across 1.25 M), 10 A +0.03 %, 400 mA/4 mA +0.66 %. Found and fixed:
    `COM` not tied to `GNDA` (`R381` 0R), 4 mA `MA_4M` not on mux (`U6.S4`
    connected). Open: ADG1408 leakage ±0.1 nA → ±0.51 % FS at 200 mV;
    OPA2188 BW 18.4 kHz at gain 101 / 0.8 V/µs slew → 100 kHz full-scale sine
    only 36 % (g1) / 20 % (g101); settling g101 72.5 µs to 0.01 %.
    Details in `sim/README.md`.
- ERC after sim fixes (`2026-12-14`): **0 errors, 2 warnings**; netlist
  **382 parts / 400 nets**.
- `mcu` sheet checks (`2026-12-14`): netlist confirms `SPI_SCLK`=U13.3+U17.89,
  `SPI_DIN`=U13.4+U17.91, `SPI_DOUT`=U13.6+U17.90, `SPI_CS`=U13.5+U17.51;
  `CTRL_SER/SRCLK/RCLK`=U14.3/4/5+U17.34/35/36; `MCU_UART_TX/RX`=U17.86/87+U20.3/6;
  `UART_ISO_TX/RX`=U19.4/5+U20.11/14; `I2C1_SCL/SDA`=U17.92/93+U21.6/5+R305.2/R304.2;
  USB `USB_DP/DN` (`U18.1/3`↔`U19.7/8`), `USB_DP_CON/DN_CON` (`J6`↔`U18.6/4`),
  `USB_VBUS` (`J6` VBUS×2 + `U18.5` + `U19.9` + PWR_FLAG), `USB_CC1/2` = 5.1 k to `GND_ISO`;
  `V3_ISO` = `U19.1/6` + `U20.10/16` + `C115/C118`; `+5V_ISO` = `U19.3` + `C116` + `PS2.4`.
  `J7` (2×25) pinout in `code.md`; `J7` pins 1/2 `+5V`, 5 `+3V3`, 7 GND, 40 signals.
  All unused `U17` pins (28) have no-connect markers; `J5.6` (SWO) NC because `PB3`
  is `SPI_SCLK`.
- 20 of 136 parts still have no LCSC code or footprint (jacks, HRC fuses, `MOV` footprint,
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

- Interface **MODULE_INTERFACE v0.3**, 2-unit module, 4.0" 480 × 480 display
  (`STM32H7B0VBT6` + `DM-TFT40-389` as in `bench_psu`; `mcu` sheet drawn `2026-12-14`).
- **48 V → 12 V: `SKM10C-12` (10 W, 1.5 kVDC),** drawn on `power` (`2026-12-14`). The load sum is
  3.6 W at 48 V (5.7 W worst case), so 10 W has ~2.8× margin; 20 W was the sum of converter
  ratings, not the load. The shared `MODULE_INTERFACE.md`/`ROADMAP.md` 20 W → 10 W change needs its
  own PR.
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

1. **Face PCB / coupler** (`interface` follow-up): draw the v0.3 face PCB (Powerpole
   PP15/45 2×2 block + 8 hard-gold pogo pads), coupler (wire contacts + spring pins),
   decide `GND_BUS` first-make and latch; CAN message set / power-class protocol;
   test switchable termination in row/tower.
2. **AC path / front-end decisions from SIM-2**: decide AC+DC (switch across `CAC`, needs a
   relay pole or a small signal relay); document/verify crest factor vs range; decide OPA2188 vs
   OPA2192/split AC buffer (100 kHz slew/bandwidth) and low-leakage divider buffer; simulate
   `AD8436` with the user model before PCB.
3. **Parts data**: LCSC codes for the remaining parts; `MOV-14D621K` land pattern (14 mm disc,
   7.5 mm pitch — KiCad ships 12 mm only); footprints for the 4 mm jacks; `2N7002`/`BAV99` MPN.
4. **CAN-FD protocol / power-class negotiation** (firmware; `interface` hardware is drawn).
5. **Visual QA on the control block** — done `2026-12-14`: power-symbol values horizontal,
   `C96..C98` clear of the bodies; render checked.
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
- ERC is **0 errors / 2 pre-existing warnings** (`U5`, `U6` `VSS`-on-`GNDA`).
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
kicad-cli sch erc multimeter.kicad_sch                 # expect 0 errors / 2 warnings
kicad-cli sch export netlist -o /tmp/mm.net multimeter.kicad_sch
kicad-cli sch export pdf -o /tmp/mm.pdf multimeter.kicad_sch
```

Enclosure: `enclosure/.venv/bin/python enclosure/concept.py` (build123d 0.13 in `enclosure/.venv`).

Renders for the README: `media/schematic_power.png`, `media/schematic_protection.png`,
`media/schematic_measure.png`, `enclosure/render/hero_v0.2.png`, `front_v0.2.png`.
