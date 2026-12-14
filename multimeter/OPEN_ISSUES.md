# Multimeter — open issues and handoff

Status: **2026-12-14**, branch `multimeter/schematic`, local commits incl. `mcu` + `interface` sheets + simulation/fixes.
This file lists what is done, what is broken or missing, the options, and the
order to continue. It is meant to be handed to another engineer; every number
has a source or is marked as an estimate.

---

## 1. Snapshot

- Branch `multimeter/schematic`; **`mcu` + `interface` sheets drawn on
  `2026-12-14`** (local commits, not pushed); simulations in `multimeter/sim/`.
- `main` is `d2d4978`; the branch includes the `origin/main` merge. No
  `multimeter/` conflicts.
- Schematic: 5 sheets under `multimeter.kicad_sch`, **382 parts / 400 nets**
  (`kicad-cli` netlist: 293 named + 107 `unconnected-*`).
  - `power` — done: `TPS54331` 12→5 V (comp `20k/4.7n` + `C186` 47p from SIM-1),
    `AMS1117` 3V3, `LP5907` 3V3_A, `REM3.5E-1212D/R8/A` floating ±12 V, `B0505S-1WR3`
    isolated 5 V, and the **48 V → 12 V input** (`F3`, `C90`, `PS3`
    `SKM10C-12`, `C91..C95`).
  - `protection` — done: CAT II input, 10 MΩ divider, `K1` range, `K2` RMS
    select, `K3` 4 mA/400 mA, `U6` mux, `U4`/`U5` gain + buffer, relay drivers;
    `COM`–`GNDA` `R381` 0R star tie and `U6.S4`=`MA_4M` fixed from SIM-2.
  - `measure` — done: `AD7175-2`, `ADR4525B`, floating 12→5 V buck, two
    `ISO7741` (SPI + control) + 2× `74HC595`, `AD8436` true-RMS block (`U7`).
  - `mcu` — **done `2026-12-14`**: `STM32H7B0VBT6` (`U17`), HSE, decoupling,
    SWD `J5`, isolated USB-C (`J6`, `U18` USBLC6, `U19` CH343P, `U20`
    ISO7741), `2×25` front header `J7`, `M24C64` calibration EEPROM `U21`
    (`0x50`) + module ID EEPROM `U48` (`0x51`), `TERM_EN`/`ESTOP#_ISO`/
    `TRIG_A_ISO` on PA0/PA1/PA7, SPI/control/UART/FDCAN labels wired to
    `U13`/`U14`/`U20`/`interface`.
  - `interface` — **done `2026-12-14`** (shared bus block adapted to v0.3):
    6 face sites, PRESENT-gated face switches, standby 5V/3V3, hot-swap + ideal
    diode → `+48V_BUS`/`GND_BUS`, E-stop + `BRICK_RC` (`PS3.6`), isolated CAN-FD
    (`ISO1042` + choke/TVS/termination), isolated `TERM_EN`/`ESTOP#_ISO`/`TRIG_A_ISO`.
- ERC: **0 errors / 2 warnings** — only the 2 pre-existing `VSS not connected to
  ground` (`U5`, `U6`).
- Symbol/footprint additions from `bench_psu`: `STM32H7B0VBT6` and
  `PZ254V-12-50P` symbols (library + sheet cache) and the `LQFP-100` /
  `HDR-TH_50P-P2.54` footprints; MCU pin types fixed
  (`power_in`/`passive`/`bidirectional`) so ERC has no false `input not driven`.
- Netlist export prints `Warning: schematic has annotation errors` — this is
  **pre-existing** at `HEAD`; all references are unique and ERC is unaffected.
  Not investigated further.

Reproduce:

```bash
cd open-lab-kit/multimeter
kicad-cli sch erc --exit-code-violations -o /tmp/erc.rpt multimeter.kicad_sch
kicad-cli sch export netlist --format kicadxml -o /tmp/mm.xml multimeter.kicad_sch
kicad-cli sch export pdf -o /tmp/mm.pdf multimeter.kicad_sch
```

---

## 2. Decisions needed before more schematic

### 2.1 Display and MCU (hard blocker for `mcu`)

**Resolved `2026-12-14`: `STM32H7B0VBT6` + `DM-TFT40-389` adopted.**
- `STM32G431` has no LTDC and cannot drive a 480 × 480 RGB panel; the
  multimeter now uses the same pair as `bench_psu` (LQFP-100, RGB565,
  `2×25` header, backlight 18.6 V / 40 mA).
- `multimeter.md`, `README.md` and `code.md` were cleaned to this pair
  (no more `STM32G431`, `ST7796S`, 3.5", `DIN 41612` in the current
  sections; the old cost table is marked historical).
- Next: draw the `mcu` sheet (MCU, USB-C, `2×25` header, `M24C64`, second
  `ISO7741` for the control lines).

### 2.2 48 V → 12 V converter and module power class

**Resolved `2026-12-14`: `SKM10C-12` (10 W) is drawn on `power`.**
- `PS3` `SKM10C-12` at `(420.37, 100.33)`, `F3` 1 A slow, `C90` 2.2 µF/100 V,
  `C91` 100 nF on TRIM, `C92` 22 µF + `C93` 100 nF + `C94` 10 µF + `C95` 10 nF.
- Input labels `+48V_BUS`/`GND_BUS` are global and wait for the `interface`
  sheet; `RC` is left open (ON), so the bus hot-swap/E-stop removes input.
- The converter is on the **non-floating Earth/MCU side**, so 1.5 kVDC is
  enough; the “reinforced 5 kVAC” wording was removed from `multimeter.md`.
- Load sum (§3): **2.63 W on 12 V**, **3.6 W at 48 V** with 20% margin;
  **6.0 W** if `REM3.5E` runs at its 3.5 W maximum. 10 W has ~2.8× margin.
- Still open: `MODULE_INTERFACE.md`/`ROADMAP.md` say **20 W**. That is a
  shared-file change and needs its own PR; do not edit it in the multimeter
  PR. `SKM10C-12` was 0 on LCSC on `2026-12-10`; `URB4812YMD-10WR3`
  (`C53454428`) is the in-stock alternative.

Reference circuit (from `bench_psu/power_in.kicad_sch`, page 3 of the PDF):
`PS2.1` = `+48V_AUXF` after `F2` 1 A slow, `C39` 2.2 µF/100 V;
`PS2.2` = `GND_BP`; `PS2.3` = `+12V_AUX`, `C41` 22 µF + `C42` 100 nF +
`C43` 10 µF + `C44` 10 nF; `PS2.4` = `AUX_TRIM` (`C40` 100 nF);
`PS2.5` = `AGND`; `PS2.6` = `AUX_RC`, forced off by `Q44` (`AO3400A`).

### 2.3 Interface v0.3 and the shared bus block

**Resolved `2026-12-14` (sheet drawn).** `interface.kicad_sch` is the shared
bus block from `bench_psu/bus.kicad_sch` adapted to the multimeter:
- 6 sites L, R, T1, T2, B1, B2 (`J8..J19`); per §4.1 the **internal cables**
  stay `XT60PW` (power) + `JST PH` 8-pin (signals); the **face PCB** carries
  the v0.3 Powerpole PP15/45 2×2 block + 8 pogo pads.
- PRESENT-gated back-to-back face switches (`VOM1271T` + `TLV3202`), bus
  standby supply (`MP9486` 48→5 V + `LP5907` 3.3 V: `+5V_SB`/`+3V3_SB`),
  module tap (`F4` 15 A, TVS, `LM5069` hot-swap, `LM5050` ideal diode) →
  global `+48V_BUS`/`GND_BUS` feeding `PS3`.
- E-stop conditioning + `BRICK_RC`: `PS3.6` RC is pulled low by `Q45` to turn
  `SKM10C-12` off; `R378` pull-up moved to `+48V_BUS` (RC ON needs > 5.5 V).
- Isolated CAN-FD: `ISO1042DWR` + choke + TVS + switchable split termination
  (`TMUX1219` + `TERM_EN` from `U17` PA0); `FDCAN_RX/TX` from PA11/PA12.
- Isolated signals: `ISO7741F` → `TERM_EN`, `ESTOP#_ISO` (PA1), `TRIG_A_ISO`
  (PA7). Module ID EEPROM `U48` `M24C64` (`0x51`) sits on `mcu` (as in
  `bench_psu`) beside calibration `U21` (`0x50`), shared `I2C1`.
- Still open: v0.3 face PCB/coupler mechanics (`GND_BUS` first-make, latch),
  CAN message set / power-class protocol, termination test, standby load in
  the 48 V budget.

### 2.4 CAT II isolation barrier (safety, needs review)

- `REM3.5E-1212D/R8/A` crosses the CAT II barrier: reinforced, 8 kVDC / 4 kVAC,
  2 MOPP, 250 VAC working voltage, >8 mm clearance/creepage (datasheet).
  `ISO7741` is 5 kVrms; the PCB slot must be >=8 mm, not the old 5 mm.
- The remaining CAT II question is the **250 VAC working voltage rating vs
  300 V CAT II**: a formal IEC 61010-1 review is still required before PCB.
- Options: keep `REM3.5E` with a written safety case + >=8 mm slot, or move
  the floating supply to a certified 300 V CAT II barrier module.
- **Do not freeze the PCB before this is resolved.**

---

## 3. Power budget (the sum behind §2.2)

### 3.1 Earth-side +5 V (from `U1` `TPS54331`)

| Load | Calculation | Power | Source |
|---|---|---:|---|
| Display backlight 4.0" | 18.6 V × 40 mA = 0.744 W; boost 85% | 0.875 W | `bench_psu/code.md` (DM-TFT40-389 datasheet p.5.4) |
| Display logic | 50 mA × 3.3 V, AMS1117 from 5 V | 0.25 W | **assumption** (panel datasheet not in repo) |
| STM32G431 @170 MHz | 34 mA max core + 20 mA I/O, AMS1117 | 0.27 W | STM32G431 datasheet Table 21 |
| CH343P + USB | 15 + 10 mA at 3.3 V, B0505S 82% | 0.10 W | CH343P datasheet |
| Encoders/keys/buzzer/EEPROM/595/LEDs | — | 0.10 W | estimate |
| **Subtotal 5 V** | | **1.60 W** | |
| `TPS54331` 12→5 V | 1.60 / 0.90 | **1.77 W** | 90% assumed |

### 3.2 Floating side (from `REM3.5E-1212D/R8/A`)

| Load | Calculation | Power | Source |
|---|---|---:|---|
| Relays K1–K3 | 3 × 140 mW | 0.42 W | TQ2-5V datasheet (nominal coil power) |
| AD7175-2 | 8.4 mA @5 V + ~5 mA @3.3 V | 0.06 W | AD7175 datasheet |
| ADR4525/OPA2188/AD8436/ADG1408 | small | 0.06 W | datasheets |
| Floating 5 V buck + ISO7741 + 595 | — | 0.15 W | estimate |
| **Subtotal floating** | | **0.69 W** | |
| `REM3.5E` at 80% | 0.69 / 0.80 | **0.86 W** | RECOM datasheet |

### 3.3 Total

- 12 V real: 1.77 + 0.86 = **2.63 W**.
- +20% margin: **3.2 W**; at 48 V (89%): **3.6 W**.
- If `REM3.5E` runs at its 3.5 W maximum: 1.77 + 3.5/0.8 = 6.15 W → **6.0 W** at 48 V (round).
- `SKM10C-12` (10 W) fits both; a 5 W part would be marginal.
- **Implemented on the power sheet (`2026-12-14`):** `F3`, `C90`, `PS3`,
  `C91..C95`. The diagram is at `multimeter/power.kicad_sch`, group
  “48 V input to 12 V (SKM10C-12)”.
- **The 20 W class in `MODULE_INTERFACE.md` is not the load; it is the sum of
  the converter ratings (3 A @5 V + 2 W + 1 W).** Reduce it to 10 W in the
  shared files after review.

---

## 4. Schematic gaps (not done)

1. **Control-line isolation — done `2026-12-14`.** `U14` `ISO7741` (3
   forward) + `U15`/`U16` `74HC595` cascade; `U15.Q0..Q7` = `CTRL_K1..3`,
   `FUNC_A0..2`, `GAIN_A0,GAIN_A1`; `U16.Q0` = `GAIN_A2`. Chain
   `U14.OUTA` → `U15.DS` → (`U15.Q7S`) → `U16.DS`.
   - Bug fixed `2026-12-14`: `U14.IND` (unused reverse input, floating
     side) was tied to `GND` (Earth) which bridges the CAT II barrier;
     now tied to `GNDA`. Only `U14.11` changed net.
   - Layout: power-symbol values horizontal and clear of pin labels,
     `C96..C98` off the symbol bodies; render checked.
2. **`mcu` sheet — done `2026-12-14`.** Follow-ups:
   - **Checked `2026-12-14` against datasheets** (`STM32H7B0xB` DS13196 Rev 6,
     `ISO7741` SLLSEP4G, `CH343P`, `M24C64`, `USBLC6-2SC6`, `TYPE-C-31-M-12`,
     `DM-TFT40-389`): 100/100 LQFP100 pin map match; AF verified (`PA15 LCD_R3`
     = AF9, `PC9 LCD_G3` = AF10, rest LTDC AF14); power scheme Fig. 12 matches;
     `C120` 100 nF added on `U20.VCC1` (`+3V3`) per ISO7741 requirement;
     `V3_ISO` load (`ISO7741 ICC2` max 4.1 mA + CH343P VIO) is inside the
     CH343P `V3` 10 mA limit (~5 mA margin) — `LP5907` not needed.
   - `J7` 2×25 pinout checked against `DM-TFT40-389`: RGB565 (`VIPF=0101`,
     `MDT=0`) panel DB mapping and backlight 18.6 V/40 mA documented in
     `code.md` (front-panel PCB must map `LCD_R3..R7/G2..G7/B3..B7` to
     `DB16..20 / DB8..13 / DB0..4` and tie unused DB to GND).
   - Still open: ST7701S init sequence (`C3h` DE mode + `VIPF`/`MDT`) in
     firmware; resistive touch pins 1–4 unused.
   - `FDCAN_RX/TX` (`PA11/PA12`) and `+48V_BUS` global labels wait for
     `interface`.
   - USB-C is self-powered from `+5V_ISO`; `USB_VBUS` only feeds `CH343P`
     detection + `USBLC6` (`PWR_FLAG` added, no VBUS load).
3. **48 V hot-swap / face switches — done on `interface` (`2026-12-14`).**
   Still open: the v0.3 **face PCB** (Powerpole 2×2 + 8 pogo pads, coupler with
   wire contacts/spring pins, `GND_BUS` first-make, latch), the CAN message
   set / power-class protocol, and the idle overhead of the bus standby
   supply (`MP9486` + `LP5907`) not yet measured/added to the 48 V load sum.
4. **Ohms current source** (2-wire and 4-wire), **diode**, **continuity
   latch**, **capacitance** — not drawn. `U6.S5..S8` are free.
5. **AC+DC** — the `AD8436` input is AC-coupled (`CAC`); only AC-RMS is
   implemented. AC+DC needs a switch across `CAC`; no spare relay pole is
   allocated.
6. **Crest factor** — datasheet CF = 10 is at 300 mV rms. At 2.5 V rms full
   scale the peak is 3.5 V; the `AD8436` input limit (8.5 V p-p) allows
   CF ≈ 1.7. Only lower AC ranges keep CF = 10.
7. **AC path simulation** — gain stage simulated (`sim/README.md`): OPA2188
   bandwidth `18.4 kHz` at gain 101 / `0.8 V/µs` slew → 100 kHz full-scale
   sine only 36 % (gain 1) / 20 % (gain 101); `AD8436` model still awaited.
8. **5 V buck compensation — done by SIM-1 (`2026-12-14`).** `R4`/`R8` =
   20 k, `C17`/`C37` = 4.7 n, added `C186`/`C187` 47 p (`COMP`/`COMP_F` to
   ground); `U10` `R8`/`C37` were parallel to `GNDA` (regulated 1.54 V) and
   are now series. Load step 0.32→1 A droop 282 → 159 mV; PM 78–83°.
   Open from SIM-2: OPA2188 bias 160 pA → 0.7 % FS on 200 mV; ADG1408
   leakage ±0.1 nA → ±0.5 % FS on 200 mV; >10 GΩ input impedance on <=20 V
   not met (11.43 MΩ). See `sim/README.md`.
9. **`D1` `SS14`** — 1 A diode; at 3 A output the average is 1.75 A. Actual
   5 V load is ~0.32 A, so it is fine now; use `SS34` if the rail grows.

---

### 4.1 CAT II / power fixes (`2026-12-14`)

- `PS1`: `B1212S-2WR2` (single 12 V output wired as ±12 V, `GNDA` floating, 1.5 kVDC basic) replaced with `REM3.5E-1212D/R8/A` (dual ±12 V, 3.5 W, 8 kVDC/4 kVAC, 2 MOPP, >8 mm, `Com` tied to `GNDA`).
- `MOV1`: `MOV-14D471K` → `MOV-14D621K` (385 Vrms), now **in series** with `SJ800` GDT (800 V) instead of the old 90 V GDT directly across the input.
- `PTC1`: `SMD1812P110TF` (8 V) → `PTCCL05H100SBE` (600 V, 10 mA).
- `DIV` clamp: `BAV199` (3 pA typ leakage) pin 3 = `DIV`, pin 1 = `-12VA`, pin 2 = `+12VA`.
- `F1` 500 mA HRC moved from `J1` to the mA jack `J3`; `J4` keeps the 10 A fuse. Footprints and 10 kA HRC holder choice still need the footprint/LCSC audit.
- Open: formal IEC 61010-1 review (250 VAC working voltage + creepage on the actual PCB), HRC holder footprints, `MOV-14D621K` footprint; the front-end topology/bias/leakage issues in `sim/README.md` remain.

## 5. Verification gaps

### 5.1 Footprints vs datasheet land patterns

The new `MODULE_GUIDE.md` checklist requires a pad-by-pad comparison. Not done
for the imported footprints. First result:

- `AD8436` `LFCSP-20` (`multimeter/lib/multimeter.pretty/LFCSP-20_L4.0-W4.0-P0.50-BL-EP.kicad_mod`):
  pads 0.28 × 0.90 mm at ±2.05 mm, pitch 0.5, EP 2.6 × 2.6. The AD8436
  datasheet (p.19) gives the package (pin 0.20–0.30 wide, 0.70–0.80 long,
  pitch 0.50, EP 2.35–2.65 SQ) but **no recommended land pattern**; the
  footprint is derived and within the package tolerances. Confirm with
  IPC-7351 before the PCB.

Still to check: `AD7175` TSSOP-24, `ISO7741` SOIC-16, `TQ2`, `REM3.5E`/`B0505S`,
`WSL2512`, `RT1206`, `MOV-14D621K`, `PTCCL05H100SBE`, `SJ800`, `TPS54331`, `ADR4525`,
`OPA2188`, `ADG1408` (standard KiCad TSSOP-16), `AMS1117`, `LP5907`, `SS14`,
`L` 22 µH, jacks/fuses.

### 5.2 LCSC and footprints

- **20 parts** have no LCSC code or no footprint:
  `DF1..DF3` (BAV99 half), `F1`, `F2`, `J1..J4`, `MOV1` (footprint), `Q1..Q3`
  (`2N7002`), `R4MA`, `R20`, `R300`, `RF2..RF5`.
- **3 parts** are `LCSC Part = TBD`: `C72` 4.7 µF, `C73` 3.3 µF, `R70` 10 MΩ.
- The `mcu` sheet added 35 parts (`U17..U21`, `C99..C120`, `R301..R305`,
  `Y1`, `J5..J7`) — LCSC codes for `U17`, `Y1`, `J5`, `J6`, `J7`, `U18`,
  `U19`, `U20`, `U21` and passives are in the library; total is now
  **171 parts / 246 netlist nets**.
- `MOV-14D621K` needs a 14 mm disc, 7.5 mm pitch land pattern; KiCad has
  12 mm only.
- The 4 mm jacks and HRC fuse clips need footprints.

### 5.3 Safety/hardware checks

- **10 A shunt**: `WSL2512R0100FEA` is **1.0 W at 70 °C** (datasheet); at
  10 A through 10 mΩ it dissipates **1.0 W** — 100% of rating. At higher
  ambient or continuous 10 A it needs derating. Options: `WSL2816` 10 mΩ
  (2 W), a 5 mΩ shunt with a different gain, or parallel shunts. Verify the
  10 A path and Kelvin sense.
- **CAT II**: >=8 mm slot/creepage, HRC fuses, MOV/GDT/PTC ratings, and the
  `REM3.5E` barrier need a safety review (250 VAC working vs 300 V CAT II); the PCB creepage is not checked yet.
- **Relays**: `TQ2` contact rating vs 400 mA/4 mA (fine), but verify the
  contact rating and the 10 A path does not go through a relay.

### 5.4 ERC

- **0 errors / 2 warnings** (`2026-12-14`, all 5 sheets after sim fixes).
- 2 `VSS` warnings on `U5`/`U6` (`GNDA` vs `VSS` name) are real but benign;
  could be fixed by renaming the pin/net or adding a `PWR_FLAG`; decide.
- Netlist export prints the pre-existing `schematic has annotation errors`
  warning; all refs are unique and ERC is unaffected.
- Simulation findings (not schematic/ERC errors): `sim/README.md` — front-end
  bias current, mux leakage, OPA2188 AC bandwidth/slew, input impedance, and
  the gain-1/current static gain errors; `+3V3_A` (`U3` LP5907) currently has
  no loads in the netlist (C10/C11 only) — decide whether to use it for ADC
  IOVDD (would need level matching to `U13`) or remove it.

---

## 6. Documentation inconsistencies

**Mostly cleaned `2026-12-14`.** The current requirements, architecture,
enclosure, BOM, `README.md` and `code.md` now use `STM32H7B0VBT6` +
`DM-TFT40-389`, 2 units, interface v0.3, 10 W `SKM10C-12`. Still open:

- The old cost table is marked **historical** (frame-era numbers); re-quote
  before ordering.
- `AD8436` is still described as “AC or AC+DC” in the requirements while the
  schematic is **AC-only**; AC+DC needs a switch across `CAC`.
- `CH343P` isolated USB-C is in the docs but not drawn; the `mcu` sheet must
  include it or the docs must drop it.
- `4 coupling faces` vs **6 sites** for a 2-unit module: check the remaining
  historical sections; `MILESTONE.md` is already 6.
- `20 W` → **10 W** is PR #2 (`MODULE_INTERFACE.md`/`ROADMAP.md`); merge
  after review.

---

## 7. Continuation plan (recommended order)

1. **Merge `origin/main` into `multimeter/schematic`** (clean), then update
   the module docs to interface **v0.3** and the new `MODULE_GUIDE.md`
   checklist.
2. **Decide §2.1 (display/MCU)**; §2.2 is resolved and the 48→12 block is
   drawn. Without §2.1 the `mcu` sheet cannot be finished.
3. **Resolve §2.4 (CAT II barrier)** with a safety review before any PCB.
4. **Docs pass** (§6): remove frame-era text, fix sites/display/Wi-Fi/power.
5. **Draw `interface`** from the updated shared bus block (v0.3 Powerpole,
   6 sites, hot-swap, CAN, E-stop); it must drive `+48V_BUS`/`GND_BUS` for
   the converter already on `power`.
6. **Update the shared power class** 20 W → 10 W in
   `MODULE_INTERFACE.md`/`ROADMAP.md` in a **separate PR**.
7. **Ohms/diode/continuity/capacitance** blocks (`U6.S5..S8`).
8. **`mcu` sheet** once the display/MCU is decided.
9. **Footprint/LCSC audit** (§5.1/5.2), including the 10 A shunt.
10. **Simulation** before PCB: `AD8436` AC path (user model); decide front-end
    fixes from `sim/README.md`; power-tree / hot-swap transients.
11. **PCB + enclosure fit**, then tests.

---

## 8. What is not verified (explicit)

- Display logic current (50 mA) and the exact panel part; backlight is from
  `bench_psu`'s `DM-TFT40-389`.
- 12 V load sum: component currents are datasheet or estimates; no bench
  measurement.
- `SKM10C-12`/`URB4812` stock and price: `2026-12-10` data; re-check on the
  order day. `SKM10C-12` had 0 on LCSC; `URB4812` had 40.
- Footprint land patterns: only `AD8436` checked; no recommended pattern in
  the AD8436 datasheet.
- `REM3.5E` CAT II suitability (250 VAC working rating); the >=8 mm slot/creepage is a design target,
  not measured.
- 10 A shunt thermal derating at ambient.
- The `annotation errors` netlist warning (pre-existing).
- Simulation model limits (`sim/README.md`): TPS54331 is a behavioural average
  current-mode model (no ripple/input voltage/current limit); ADG1408 is
  behavioural (Ron 5 Ω, no charge injection); OPAx188 is the TI PSpice model;
  AD8436, AD7175-2, LDOs, `REM3.5E` and interface transients are not simulated.
- `+3V3_A` has no load in the schematic.

---

## 9. Sources

- `MODULE_GUIDE.md`, `MODULE_INTERFACE.md` v0.3, `ROADMAP.md` (main `d2d4978`).
- `multimeter/MILESTONE.md`, `multimeter/multimeter.md`, `multimeter/README.md`.
- `bench_psu/bench_psu.md`, `bench_psu/power_in.kicad_sch`,
  `bench_psu/bus.kicad_sch`, `bench_psu/bench_psu_schematic.pdf` page 3.
- Datasheets in `multimeter/datasheets/`: `AD8436JCPZ`, `AD7175-2BRUZ`,
  `REM3.5E-1212D/R8/A`, `B0505S-1WR3`, `TQ2-5V`, `WSL2512R0100FEA`, `STM32H7B0VBT6`,
  `CH343P`, `TPS54331DR`.
- `bench_psu/datasheets/SKM10C-12.pdf`.
