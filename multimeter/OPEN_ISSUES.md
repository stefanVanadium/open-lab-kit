# Multimeter — open issues and handoff

Status: **2026-12-14**, branch `multimeter/schematic`, commit `bf8bf69`.
This file lists what is done, what is broken or missing, the options, and the
order to continue. It is meant to be handed to another engineer; every number
has a source or is marked as an estimate.

---

## 1. Snapshot

- Branch `multimeter/schematic`; the **48 V → 12 V block was added on
  `2026-12-14`**.
- `main` is `d2d4978`; the branch includes the `origin/main` merge. No
  `multimeter/` conflicts.
- Schematic: 5 sheets under `multimeter.kicad_sch`, **130 parts / 127 nets**.
  - `power` — done: `TPS54331` 12→5 V, `AMS1117` 3V3, `LP5907` 3V3_A,
    `B1212S-2WR2` floating ±12 V, `B0505S-1WR3` isolated 5 V, and the
    **48 V → 12 V input** (`F3`, `C90`, `PS3` `SKM10C-12`, `C91..C95`).
  - `protection` — done: CAT II input, 10 MΩ divider, `K1` range, `K2` RMS
    select, `K3` 4 mA/400 mA, `U6` mux, `U4`/`U5` gain + buffer, relay drivers.
  - `measure` — done: `AD7175-2`, `ADR4525B`, floating 12→5 V buck, one
    `ISO7741`, `AD8436` true-RMS block (`U7`).
  - `interface` — **empty**.
  - `mcu` — **empty**.
- ERC: **9 errors / 16 warnings**. The 9 errors are the expected
  `input not driven` on 6 mux address lines + 3 SPI inputs that the `mcu`
  sheet must drive. The warnings are 13 single-label (control lines/SPI),
  2 `VSS not connected to ground` (`U5`, `U6`), and 1 for the `+48V_BUS`
  global label that the `interface` sheet will join.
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

- The multimeter is a **2-unit** module, so the interface decision gives it a
  **4.0" 480 × 480 IPS** display.
- `STM32G431` has **no LTDC**; a 480 × 480 `ST7701S` panel is RGB, not SPI.
  The current `multimeter.md` still says `STM32G431` + 3.5" `ST7796S` in
  places. That combination cannot drive the chosen 4.0" panel.
- `main` already decided for `bench_psu` (`2026-12-11`):
  **`STM32H7B0VBT6` + `DM-TFT40-389`** (ST7701S, RGB565, 2×25 header,
  backlight 18.6 V / 40 mA).
- Options:
  1. **Adopt the same pair** (`STM32H7B0VBT6` + `DM-TFT40-389`) in the
     multimeter. Pros: one MCU/display for the kit, LTDC, 1.4 MB RAM.
     Cons: new `mcu` sheet (LQFP-100), 2×25 front header, backlight boost on
     the front panel.
  2. Keep `STM32G431` and use a **3.5" 480 × 320 SPI** panel, which means a
     **1-unit** module or a very tight 2-unit panel; contradicts the
     2026-12-10 display decision.
  3. Keep `STM32G431` + a bridge IC (`SSD1963`-class) for RGB. Not verified
     for 480 × 480; needs 8080 parallel + crystal + GPIO the G431 does not
     have.
- **Recommendation: option 1.** It is the only path consistent with the
  current interface and with `bench_psu`.

### 2.2 48 V → 12 V converter and module power class

**Resolved `2026-12-14`: `SKM10C-12` (10 W) is drawn on `power`.**
- `PS3` `SKM10C-12` at `(420.37, 100.33)`, `F3` 1 A slow, `C90` 2.2 µF/100 V,
  `C91` 100 nF on TRIM, `C92` 22 µF + `C93` 100 nF + `C94` 10 µF + `C95` 10 nF.
- Input labels `+48V_BUS`/`GND_BUS` are global and wait for the `interface`
  sheet; `RC` is left open (ON), so the bus hot-swap/E-stop removes input.
- The converter is on the **non-floating Earth/MCU side**, so 1.5 kVDC is
  enough; the “reinforced 5 kVAC” wording was removed from `multimeter.md`.
- Load sum (§3): **2.63 W on 12 V**, **3.6 W at 48 V** with 20% margin;
  **5.7 W** if `B1212S` runs at its 2 W maximum. 10 W has ~2.8× margin.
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

- `main` changed the contact system to **v0.3**: power on **Anderson
  Powerpole PP15/45** (2×2 block, 25 A PCB contacts, coupler with wire
  contacts), pogo pins for signals only. `bench_psu/bus.kicad_sch` is still
  written for v0.2 (XT60PW + CFE `BP38111`) and must be updated before it is
  copied.
- The `interface` sheet is empty. It must provide:
  - **6 sites** for a 2-unit module: L, R, T1, T2, B1, B2. `MILESTONE.md`
    still says “4 coupling faces”; that is wrong for 2 units.
  - face switches gated by `PRESENT`, hot-swap/eFuse, reverse protection,
    isolated DC-DC, isolated CAN-FD, `ESTOP#`/`TRIG` buffers, switchable
    termination, ID EEPROM, 48→12 input.
- Blocked by: CAN message set / power-class protocol, v0.3 face PCB and
  coupler mechanics, `GND_BUS` first-make decision.

### 2.4 CAT II isolation barrier (safety, needs review)

- `B1212S-2WR2` crosses the CAT II barrier and is rated **1500 VDC**
  (datasheet). `ISO7741` is 5 kVrms; the PCB slot is 5 mm.
- For CAT II 300 V the barrier is expected to be **reinforced**; 1.5 kVDC is
  basic-class. The docs call the 48→12 “reinforced”, but the part that
  actually crosses the measurement barrier is `B1212S`.
- Options:
  1. Use a **reinforced** isolated DC-DC for the floating ±12 V (5 kVAC
     class), or
  2. keep `B1212S` and write a safety case with the 5 mm slot + 5 kVrms
     isolators (needs a safety review; do not assume it passes), or
  3. move the floating supply to a certified barrier module.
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

### 3.2 Floating side (from `B1212S-2WR2`)

| Load | Calculation | Power | Source |
|---|---|---:|---|
| Relays K1–K3 | 3 × 140 mW | 0.42 W | TQ2-5V datasheet (nominal coil power) |
| AD7175-2 | 8.4 mA @5 V + ~5 mA @3.3 V | 0.06 W | AD7175 datasheet |
| ADR4525/OPA2188/AD8436/ADG1408 | small | 0.06 W | datasheets |
| Floating 5 V buck + ISO7741 + 595 | — | 0.15 W | estimate |
| **Subtotal floating** | | **0.69 W** | |
| `B1212S` at 80% | 0.69 / 0.80 | **0.86 W** | B1212S datasheet |

### 3.3 Total

- 12 V real: 1.77 + 0.86 = **2.63 W**.
- +20% margin: **3.2 W**; at 48 V (89%): **3.6 W**.
- If `B1212S` runs at its 2 W maximum: 1.77 + 2.5 = 4.27 W → **5.7 W** at 48 V.
- `SKM10C-12` (10 W) fits both; a 5 W part would be marginal.
- **Implemented on the power sheet (`2026-12-14`):** `F3`, `C90`, `PS3`,
  `C91..C95`. The diagram is at `multimeter/power.kicad_sch`, group
  “48 V input to 12 V (SKM10C-12)”.
- **The 20 W class in `MODULE_INTERFACE.md` is not the load; it is the sum of
  the converter ratings (3 A @5 V + 2 W + 1 W).** Reduce it to 10 W in the
  shared files after review.

---

## 4. Schematic gaps (not done)

1. **Control-line isolation** — 9 lines cross the barrier:
   `CTRL_K1..3`, `FUNC_A0..2`, `GAIN_A0..2`. Plan: one `74HC595` on the
   floating side driven by 3 wires (data/clock/latch) through a spare
   `ISO7741`. Not drawn. `74HC595` symbol exists in `lib/multimeter.kicad_sym`.
2. **`mcu` sheet** — empty. Needs MCU, USB-C, display header, EEPROM, control
   lines; blocked by §2.1.
3. **48 V hot-swap / face switches** — not drawn; the converter itself is on
   `power` (done), the hot-swap and face switches come from `interface`
   (§2.3).
4. **Ohms current source** (2-wire and 4-wire), **diode**, **continuity
   latch**, **capacitance** — not drawn. `U6.S5..S8` are free.
5. **AC+DC** — the `AD8436` input is AC-coupled (`CAC`); only AC-RMS is
   implemented. AC+DC needs a switch across `CAC`; no spare relay pole is
   allocated.
6. **Crest factor** — datasheet CF = 10 is at 300 mV rms. At 2.5 V rms full
   scale the peak is 3.5 V; the `AD8436` input limit (8.5 V p-p) allows
   CF ≈ 1.7. Only lower AC ranges keep CF = 10.
7. **AC path simulation** — not done; the values are the datasheet
   application circuit. The user will provide an `AD8436` simulation.
8. **5 V buck compensation** — `R4 = 10 k`, `C17 = 10 nF` is a starting
   point, not verified with the datasheet procedure.
9. **`D1` `SS14`** — 1 A diode; at 3 A output the average is 1.75 A. Actual
   5 V load is ~0.32 A, so it is fine now; use `SS34` if the rail grows.

---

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

Still to check: `AD7175` TSSOP-24, `ISO7741` SOIC-16, `TQ2`, `B1212S`/`B0505S`,
`WSL2512`, `RT1206`, `MOV-14D471K`, `PTC` F1812, `TPS54331`, `ADR4525`,
`OPA2188`, `ADG1408` (standard KiCad TSSOP-16), `AMS1117`, `LP5907`, `SS14`,
`L` 22 µH, jacks/fuses.

### 5.2 LCSC and footprints

- **20 parts** have no LCSC code or no footprint:
  `DF1..DF3` (BAV99 half), `F1`, `F2`, `J1..J4`, `MOV1` (footprint), `Q1..Q3`
  (`2N7002`), `R4MA`, `R20`, `R300`, `RF2..RF5`.
- **3 parts** are `LCSC Part = TBD`: `C72` 4.7 µF, `C73` 3.3 µF, `R70` 10 MΩ.
- The 8 new 48 V parts (`F3`, `C90..C95`, `PS3`) have LCSC codes; total is
  now **130 parts / 127 nets**.
- `MOV-14D471K` needs a 14 mm disc, 7.5 mm pitch land pattern; KiCad has
  12 mm only.
- The 4 mm jacks and HRC fuse clips need footprints.

### 5.3 Safety/hardware checks

- **10 A shunt**: `WSL2512R0100FEA` is **1.0 W at 70 °C** (datasheet); at
  10 A through 10 mΩ it dissipates **1.0 W** — 100% of rating. At higher
  ambient or continuous 10 A it needs derating. Options: `WSL2816` 10 mΩ
  (2 W), a 5 mΩ shunt with a different gain, or parallel shunts. Verify the
  10 A path and Kelvin sense.
- **CAT II**: 5 mm slot/creepage, HRC fuses, MOV/GDT/PTC ratings, and the
  `B1212S` barrier need a safety review; the PCB creepage is not checked yet.
- **Relays**: `TQ2` contact rating vs 400 mA/4 mA (fine), but verify the
  contact rating and the 10 A path does not go through a relay.

### 5.4 ERC

- 9 errors / 15 warnings as above. Do not chase the 9 until `mcu` exists.
- 2 `VSS` warnings on `U5`/`U6` (`GNDA` vs `VSS` name) are real but benign;
  could be fixed by renaming the pin/net or adding a `PWR_FLAG`; decide.

---

## 6. Documentation inconsistencies

`multimeter.md` and `README.md` still contain text from the old frame era and
from the 3.5" display. Fix in the next docs pass:

- `DIN 41612 F`, `3U × 21 HP`, `FRAME.md`, `THM 20-4812WI` (should be
  interface v0.3 and the chosen 10 W converter).
- `3.5" 480 × 320 ST7796S` in the architecture/BOM vs **4.0" 480 × 480**
  (controller TBD, recommendation H7B0 + `DM-TFT40-389`).
- `ESP32-C6` Wi-Fi in the multimeter: the interface says **only the base
  module has Wi-Fi**. Remove/defer.
- `4 coupling faces` vs **6 sites** for a 2-unit module.
- `20 W` vs the **10 W** sum.
- `AD8436` “AC/AC+DC” vs the implemented **AC-only**.
- `CH343P` isolated USB-C is in the docs but not drawn; decide whether the
  module keeps it or uses CAN/Ethernet via the base.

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
6. **Control-line isolation** (`74HC595` + spare `ISO7741`).
7. **Ohms/diode/continuity/capacitance** blocks (`U6.S5..S8`).
8. **`mcu` sheet** once the display/MCU is decided.
9. **Footprint/LCSC audit** (§5.1/5.2), including the 10 A shunt.
10. **Simulation** before PCB: AC path (with the user's `AD8436` model),
    5 V buck compensation, protection/transient.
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
- `B1212S` CAT II suitability; the 5 mm slot/creepage is a design target,
  not measured.
- 10 A shunt thermal derating at ambient.
- The `annotation errors` netlist warning (pre-existing).

---

## 9. Sources

- `MODULE_GUIDE.md`, `MODULE_INTERFACE.md` v0.3, `ROADMAP.md` (main `d2d4978`).
- `multimeter/MILESTONE.md`, `multimeter/multimeter.md`, `multimeter/README.md`.
- `bench_psu/bench_psu.md`, `bench_psu/power_in.kicad_sch`,
  `bench_psu/bus.kicad_sch`, `bench_psu/bench_psu_schematic.pdf` page 3.
- Datasheets in `multimeter/datasheets/`: `AD8436JCPZ`, `AD7175-2BRUZ`,
  `B1212S-2WR2`, `B0505S-1WR3`, `TQ2-5V`, `WSL2512R0100FEA`, `STM32G431CBT6`,
  `CH343P`, `TPS54331DR`.
- `bench_psu/datasheets/SKM10C-12.pdf`.
