# Electronic Load

Author: Stefan Jipa

## Goal
A programmable DC electronic load (`0–60 V`, `0–15 A`, `150 W` continuous) with independent parallel linear MOSFET current loops, 4-wire remote sense, `CC / CV / CR / CP / Pulse` modes, battery capacity cutoff, and `M24C64` EEPROM calibration.

## Requirements
- **Sink range:** `0.5–60.0 V`, `0.000–15.000 A`, **`150 W` continuous** dissipation (`200 W` peak `< 30 s` while heatsink `< 65 °C`), decided `2026-11-19`
- **Operating modes:** Constant Current (`CC`), Constant Voltage (`CV`), Constant Resistance (`CR`), Constant Power (`CP`), **Dynamic Transient Pulse** (up to `10 kHz` slew testing for power supplies), and **Battery Discharge** (`mAh`/`Wh` integration + programmable cutoff voltage)
- **4-wire Kelvin remote sense:** front `+S / -S` banana terminals so `CV` and `V_DUT` readings ignore high-current lead voltage drop (`0–15 A`)
- **Thermal-runaway-proof linear bank:** `3× IRFP260N` (`TO-247`) each driven by its own dedicated **`OPA2188`** zero-drift op-amp loop and `50 mΩ` Kelvin shunt (`5 A` max per FET = `1.25 W` per shunt, `50 W` max per FET), decided `2026-11-19`
- **Input protection:** back-to-back reverse-polarity blocking & soft-start disconnect (`4× BSC070N10NS5`), hardware `OVP / OCP / OPP / OTP` latch, dual heatsink NTCs (`NCP18XH103F03RB`), `12 V` PWM fan
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 F` backplane, `2026-11-26`, see `../FRAME.md`):** replaces the mains supply and inlet of the standalone design. Draws up to **`25 W`** from `+48 V` through an **isolated `48 V → 12 V` DC-DC (`~25 W`, Mean Well `SKM30C-12`, price-checked `2026-11-28`)** so load input terminals stay fully floating (preventing ground loops with `bench_psu` or DUT). The `150 W` sunk power comes from the DUT, not the frame. No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `21 HP` (`106.3 mm` wide)** black anodized aluminum front panel (yellow accent ring/strip), bottom row of the 2-tier 19" subrack; optional 1-slot standalone sleeve with external `48 V` brick
  - **2-PCB modular split:** `Front Panel` UI PCB + **`100 × 160 mm` Eurocard `Mainboard`** with rear `DIN 41612 type F` connector (`+48 V`, `+5 V_SB`, `USB 2.0`, `I²C`, `TRIG_A/B`, `ESTOP#`). `15 A` load paths wire directly from Mainboard copper lugs to bottom-row front banana jacks.
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** + `2× EC11` encoders + `6` tactile keys + Load ON/OFF switch
- **Calibration, slot ID & PC logging from day one:** `M24C64` calibration EEPROM on the floating MCU side + non-isolated **`M24C64` slot ID EEPROM** on `+5 V_SB`; `ADS1256` 24-bit readback; isolated USB (`CH343P` + `ISO7741DWR`) moved to the backplane interface.
- **Host connectivity (backplane USB + `lab_hub`):** galvanically isolated USB 2.0 (`CH343P` + `ISO7741DWR`, `5 kVrms`) connects automatically to `lab_hub` over `DIN 41612 F` (`SCPI` + live `JSON`/`CSV` + `TRIG_A/B` transient sync), with optional standalone USB-C in a 1-slot sleeve.

## Architecture

```
DUT + / - ─► 4x BSC070N10NS5 (Rev-Pol + Enable) ─┬─► Q1 (IRFP260N) ─ 50 mΩ ─┐ (Loop 1: OPA2188)
                                                 ├─► Q2 (IRFP260N) ─ 50 mΩ ─┼─► Star GND
                                                 └─► Q3 (IRFP260N) ─ 50 mΩ ─┘ (Loop 3: OPA2188)
DUT +S / -S ─► OPA2188 Diff Sense ──► ADS1256 (24-bit) & CV Error Amp

STM32G431CBT6
  ├── SPI1 ──► DAC80502 (16-bit I_SET, V_LIM) + ADS1256 (24-bit V_SENSE, I_SENSE)
  ├── DAC1 ──► Analog MUX / Pulse Switch (CC transient square wave up to 10 kHz)
  ├── ADC  ──► 2x Heatsink NTC + INA240A1 (fast over-current) + Fan Tach
  ├── I2C1 ──► M24C64 (EEPROM calibration)
  ├── 2x15 header ──► Front Panel (ST7796S 3.5", 2x EC11, 6 keys, LEDs)
  └── USART ──► ISO7741DWR + B0505S-1WR3 ──► CH343P ──► Isolated USB-C (SCPI/CSV)

DIN 41612 F Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/ESTOP#)
  ├──► Slot ID EEPROM (M24C64, non-isolated on +5 V_SB) + ISO7741DWR (USB/TRIG barrier)
  └──► Isolated 48 V → 12 V DC-DC (SKM30C-12, 30 W) ─┬─► 12 V PWM Heatsink Fan (if needed)
                                                 └─► TPS54331 (5 V) ─► AMS1117 / LP5907 (3.3 V D/A + ESP32-C6)
```

- **Why `3× IRFP260N` with 3 independent `OPA2188` loops instead of 1 big FET or shared gate resistor:** MOSFETs in linear mode have a negative $V_{GS(th)}$ tempco (Spirito effect); paralleling gates directly causes the hottest FET to hog all current and fail. Three independent `OPA2188` (`55 µV` max offset, zero-drift) loops force exact `I_TOTAL / 3` current sharing (`<= 5 A` and `<= 50 W` per `TO-247` die).
- **Why `ADS1256` (`24-bit`) + `REF5025`:** gives sub-`100 µV` voltage readback and sub-`100 µA` current resolution for accurate `mAh`/`Wh` battery integration and `CR`/`CP` digital outer loops without trimming pots.
- **Why `4× BSC070N10NS5` (`2S2P` back-to-back) at the input:** protects the MOSFET bank against accidental reversed battery connections without a `0.7 V × 15 A = 10.5 W` series Schottky diode drop, letting the load sink down to `< 0.5 V` at `15 A`!
- **Power budget (`../FRAME.md`):** **`25 W` max** from `+48 V` backplane via isolated `48 V → 12 V` DC-DC (Mean Well `SKM30C-12`) for fan (`~4–6 W`), `STM32G431 + ST7796S + ESP32-C6` (`~2 W`), and analog control.

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the bottom row of the 19" desktop mainframe (`100 × 160 mm` Mainboard, rear `DIN 41612 F`).
- **Thermal assembly:** `3× IRFP260N` bolted via ceramic `Al2O3` / Sil-Pad insulators to an extruded aluminum heatsink oriented vertically for the frame's bottom-to-top fan-tray airflow (dedicated local fan TBD in `ARCH:` for `150 W` continuous in `21 HP`).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT, `2× EC11` encoders (yellow accent rings), `6` tactile keys (`CC/CV/CR/CP`, `PULSE`, `BATT`, `TRIG`, `MENU`, `LOAD ON/OFF`), and bottom-row `4× 4 mm` banana jacks (`+LOAD`, `-LOAD`, `+SENSE`, `-SENSE` on `19.05 mm` pitch) wired via `12 AWG` / M4 lugs to the Mainboard.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Power Sink & Protection
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| linear sink MOSFETs | **IRFP260N** (200 V) | C33129608 | TO-247 | 612 | $0.90 | 3 | extended |
| 50 mΩ Kelvin shunts | **WSL2512R0500FEA** (1%, 2 W) | C413486 | 2512 | 37174 | $0.20 | 3 | extended |
| rev-pol / enable FETs | **BSC070N10NS5** (100 V, 7 mΩ) | C534364 | TDSON-8 (5×6) | 20466 | $0.57 | 4 | extended |
| input TVS clamp | **SMB15J28AX** | C3038081 | SMB | 1540 | $0.15 | 2 | extended |
| clamp diode | **SS510** | C65010 | SMA | 227882 | $0.05 | 2 | extended |
| 12 V → 5 V buck | **TPS54331DR** | C9865 | SOIC-8 | 346905 | $0.29 | 1 | extended |
| 3.3 V digital LDO | **AMS1117-3.3** | C6186 | SOT-223 | 1337340 | $0.20 | 1 | **basic** |
| 3.3 V analog LDO | **LP5907MFX-3.3** | C5370990 | SOT-23-5 | 176565 | $0.10 | 1 | extended |

### Precision Analog & Readback
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| zero-drift loop amp | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 2 | extended |
| 16-bit dual DAC | **DAC80502DRXR** | C1880990 | WSON-10 | 958 | $8.20 | 1 | extended |
| 24-bit ADC | **ADS1256IDBR** | C28186 | SSOP-28 | 5206 | $5.71 | 1 | extended |
| 80 V CM current amp | **INA240A1PWR** | C93965 | TSSOP-8 | 4043 | $3.17 | 1 | extended |
| 2.5 V precision ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| heatsink NTCs | **NCP18XH103F03RB** | C13564 | 0603 | 255884 | $0.05 | 3 | extended |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART | **CH343P** | C2846043 | TQFN-16-EP | 14736 | $1.00 | 1 | extended |
| digital isolator | **ISO7741DWR** | C571196 | SOIC-16-300 | 11808 | $1.53 | 1 | extended |
| isolated 5 V DC-DC | **B0505S-1WR3** | C497204 | SIP | 34 | $1.02 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.35 | 1 | extended |
| IO / glue diodes | **74HC595D** / **SS14** / **B5819W** / **BAV99** | C5947 / C2480 / C8598 / C2500 | SO-16 / SMA / SOT23 | >316k | ~$0.25 | 8 | **basic** |
| rotary encoders | **EC11E18244AU** | C202365 | THT | 3180 | $2.32 | 2 | extended |
| tact buttons | **K2-1102SP-A4SC-04** | C83916 | SMD 6×6 | 53969 | $0.06 | 6 | extended |
| TFT FPC / B2B | **FH12-40S-0.5SH(55)** + **2×15** header | C202114 / C5337168 / C2897416 | SMD / THT | >1100 | $1.61 | 1 | extended |

### External / Mechanical (non-LCSC)

Open Lab Frame module (`../FRAME.md`): no mains parts in the module. Prices checked on `2026-11-28` unless the row says otherwise.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 48 V → 12 V isolated DC-DC (30 W) | **Mean Well `SKM30C-12`** (`36–75 V` in) | TME, `2026-11-28` | ~$39.11 | 1 | Floating `12 V` for fan + control (25 W budget) |
| backplane connector | **Harting `09061486901`** (DIN 41612 type F, 48-pin, 6 A/contact, male, 90° THT) | TME, `2026-11-28` | €5.10 (~$5.60) | 1 | Mates with `09062486834` on the backplane (`../FRAME.md`) |
| slot ID EEPROM | **`M24C64-RMN6TP`** | LCSC `C79988`, `2026-11-28` | $0.17 | 1 | Non-isolated side, `+5 V_SB`; goes in the LCSC order |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch; price from the `2026-11-25` check |
| heatsink / fan / jacks | 150 W CPU heatsink + 80 mm PWM fan, 4× banana jacks | Local / TME | ~$24.5 | 1 | `19.05 mm` jack pitch; `2026-11-25` price minus ~$1 for the removed mains inlet (a plain inlet is €0.99–1.50 at Farnell / TME, `2026-11-28`) |
| front panel | `3U 21 HP` black anodised aluminium panel (JLC aluminium PCB with cut-outs + legend, yellow accent) | JLC | ~$15 | 1 | *rough estimate, not price-checked* |

## Who solders what

### JLC (assembly) — ~6 extended types (~$18 fees)
`WSL2512R0500FEA` (×3), `DAC80502DRXR`, `BSC070N10NS5` (×4), `XXCEELNANF-25MHZ`, `CH343P`, `NCP18XH103F03RB` (×3), plus `basic` (`AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, 0603/0805 passives).

### Me (iron + flux)
`STM32G431CBT6` (LQFP-48), `ADS1256IDBR` (SSOP-28), `INA240A1PWR` (TSSOP-8), `OPA2188AIDR` / `REF5025` / `M24C64` / `TPS54331` / `ISO7741DWR` (SOIC), `FH12-40S-0.5SH(55)` (FPC), `IRFP260N` (×3 TO-247), `B0505S-1WR3`, `EC11`, `2×15` header, banana lugs.

## Cost estimate (`2026-11-28`, Open Lab Frame module, full landed Romania budget)

> **Open Lab Frame module (`2026-11-28`, `../FRAME.md`):** the per-module mains supply, mains inlet and 3D-printed shell are gone. The module carries its own DC-DC converter, the DIN 41612 type F connector and a `3U` aluminium front panel. The shared `48 V` supply, backplane, eFuses and subracks are costed once, in `../FRAME.md`.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `2 oz` copper) + 5× Front Panel (`168×72 mm`, 2L) | 85 | 415 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~6` types × `$3`) | 18 | 88 |
| LCSC BOM (`~$42`/board + `5%` passives/attrition spares) × `2` boards | 88 | 429 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 30 | 146 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 6 | 29 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 56 | 273 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **322** | **1,571** |

### 2. External hardware, front panel & consumables (1 module, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Mean Well `SKM30C-12` (`~$39`) + Harting DIN 41612 F `09061486901` (`~$6`) + `3.5"` `ST7796S` TFT (`~$7`) + `150 W` CPU heatsink + `80 mm` PWM fan + `4×` banana jacks (`~$24.5`) (net) | 76 | 371 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 19 | 93 |
| `3U 21 HP` aluminium front panel (JLC aluminium PCB, cut-outs + legend), *rough estimate, not price-checked* | 15 | 73 |
| `12 AWG` high-current wiring, M4 ring lugs, `3×` TO-247 `Al2O3`/Sil-Pad thermal insulators + paste, solder/flux (landed) | 18 | 88 |
| **Subtotal — External, front panel & consumables (1 module landed)** | **144** | **703** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **466** | **426** | **2,274** | 1 working module + 1 spare assembled Mainboard, aluminium front panel, all taxes/customs/shipping included; the frame is costed once in `../FRAME.md` |
| **B. Worst-case / re-spin budget (`+25%`)** | **583** | **532** | **2,843** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* `SKM30C-12` is priced at TME net. Section 1 still uses the PCB quote for the old `168×125 mm` board; the `100 × 160 mm` Eurocard is smaller, so it is conservative (re-quote TBD). `2 oz` 4-layer copper pushes the JLC+LCSC batch over the €150 (~$164) IOSS limit, triggering formal Romanian customs clearance. Splitting bare PCBs and LCSC parts into two ≤€150 orders can avoid DHL brokerage (~$29). Batching shared parts across the instrument/rework families (DC-DC converters and DIN 41612 connectors from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`electronic-load.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live `V/I/W/mAh/Wh` telemetry, and **`HTTP REST`**, with a front-panel RF mute option. Ideal for long multi-hour battery discharge tests or thermal soak runs monitored wirelessly from a laptop.
- **Smart Lab Hub (`lab_hub`) integration:** joins the 10-instrument `lab_hub` over isolated USB-C or Wi-Fi LAN, enabling closed-loop power-supply characterization (automated load-regulation sweeps with `bench_psu`, transient response capture on `oscilloscope`, and efficiency curves with `multimeter`).
- **AI integration (`MCP` / automated testing):** exposes typed **MCP** tools (`eload_set_mode`, `eload_set_level`, `eload_configure_pulse`, `eload_start_battery_test`, `eload_read_telemetry`, `eload_abort`) via PC bridge or `lab_hub`. An AI agent can automatically run full PSU load-regulation & transient-response compliance reports and plot efficiency/derating curves. **Hardware safety boundary:** hardware `OVP`/`OCP`/`OPP`/`OTP` latches and heatsink thermal limits cannot be overridden by AI; load enable above `50 W` requires local arming (`Remote Arm`).

## Overkill Variant (Pro / High-Budget Spec)
For power-electronics labs or high-current battery/inverter testing beyond the `~$466` v1 (`150 W`) budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Power & Range** | `0.5–60 V`, `0–15 A`, `150 W` continuous (`200 W` peak) | **`0.1–150 V`, `0–60 A`, `600 W` continuous** (`1 kW` short pulse) |
| **Linear MOSFET Bank** | `3× IRFP260N` (`TO-247`) + `3× OPA2188` | **`8× IXTK90N25L2` / `IXTH75N10L2`** (dedicated linear-SOA MOSFETs) with `8×` independent zero-drift loops + **`10 mΩ` Vishay Foil** shunts |
| **Transient Slew & Modes** | `10 kHz` CC pulse | **`50 kHz` arbitrary list/wave mode** (`> 2.5 A/µs` slew rate), programmable **`R_S` / `C_LOAD`** emulation, hardware OCP/OPP sweep capture |
| **Thermal Management** | `80 mm` aluminum CPU cooler | **Copper vapor-chamber / liquid-cooled coldplate** or dual heat-pipe `600 W` tunnel heatsink with redundant `120 mm` Noctua PWM fans |
| **Accuracy & Interface** | `DAC80502` (16-bit) + `ADS1256` (24-bit) | **`DAC11001A`** (20-bit) + **`AD7177-2`** (32-bit) + **`ADR4525B`** + isolated analog `0–10 V` external modulation BNC + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$466` | **`~$1,200–$1,650`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **MOSFET gate compensation:** `IRFP260N` has high $C_{iss}$ (`~4 nF`). Add a `100 Ω` gate stopper + local RC integrator (`1 kΩ + 1 nF`) around each `OPA2188` so the three linear loops stay unconditionally stable across inductive battery leads (`oscillation = instant thermal failure`).
- **Star ground & Kelvin sensing:** keep `3× 50 mΩ` shunts symmetric in copper length to the star negative lug; take differential sense traces directly from each shunt's inner pads.
- **Transient pulse switching:** switch a small `BAV99`/`2N7002` mux between `DAC80502` steady `I_SET` and a second `I_PULSE` level so hardware pulse edges don't wait on SPI writes.
- **Test pads:** `+12V_AUX`, `+5V`, `+3V3_D`, `+3V3_A`, `V_REF_2V5`, `I_SET_DAC`, `GATE_1..3`, `SHUNT_1..3`, `VSENSE_DIFF`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`0–60 V / 0–15 A / 150 W`, 3× independent `OPA2188` + `IRFP260N` loops)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `31/31` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Buy CPU heatsink/fan, `SKM30C-12`, and `3.5"` TFT; finalize `enclosure/` thermal airflow
- [ ] Safety Wave 0 backplane `48 V` / PE check + `15 A` copper pour sizing
- [ ] Hierarchical schematic sheets (`mains_aux`, `sink_bank`, `sense_adc`, `mcu_iso`, `front_panel`)

## Schematic
`electronic_load.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0 & hot-plug:** verify PE continuity from front panel to `DIN 41612 F` PE pin (`< 0.1 Ω`), verify `> 50 MΩ` isolation between floating load terminals and backplane GND/PE, and confirm hot-plug inrush stays below the slot eFuse limit.
2. **Loop stability check:** feed `5 V` from `bench_psu` (`1 A` limit), ramp `CC` from `0.05 A` to `1 A`, verify zero oscillation across `IRFP260N` gates with `oscilloscope` (even with `1 m` twisted leads).
3. **Current sharing balance:** measure voltage across all three `50 mΩ` shunts at `15 A` (`250 mV ± 2 mV` on each = `< 1%` mismatch).
4. **Thermal soak:** `150 W` (`30 V @ 5 A` and `15 V @ 10 A`) for `30 min` — verify heatsink NTC stays `< 70 °C`.
5. **EEPROM calibration:** 4-point voltage & current calibration against `5.5-digit multimeter`, save to `M24C64`.

## Resources
- Datasheets: `datasheets/` (all 31 LCSC parts)
- TI OPA2188 precision current sink app notes: https://www.ti.com/product/OPA2188
- Repo: https://github.com/stefanVanadium/electronic-load

## KiCad libraries
- `lib/electronic_load.kicad_sym` + `lib/electronic_load.pretty` + `lib/electronic_load.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/electronic_load --project-relative`
