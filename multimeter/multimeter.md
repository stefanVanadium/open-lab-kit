# Multimeter

Author: Stefan Jipa

## Goal
A true **5.5-digit (`200,000` counts) True-RMS benchtop digital multimeter** (`~0.012%` DC accuracy target, `1 µV` resolution on `200 mV`, `4-wire` Kelvin Ohms, CAT II `300 V` input protection, and full galvanic isolation), built into the shared bench instrument enclosure family.

## Requirements
- **Resolution & accuracy (`2026-11-19`):** **5.5 digits** (`200,000` counts) around `AD7175-2` (`24-bit` Σ-Δ ADC, `24` noise-free bits at `5–20 SPS`) + `ADR4525B` (`2.5000 V`, `2 ppm/°C` reference) + `0.1%` `5 ppm/°C` thin-film divider networks
- **Measurement functions:**
  - **DC Volts:** `200 mV` (`1 µV` res) / `2 V` / `20 V` (`100 µV` res) / `300 V` (`> 10 GΩ` input Z on `<= 20 V`, `10 MΩ` on `300 V`)
  - **AC Volts (True-RMS):** dedicated monolithic **`AD8436`** True-RMS-to-DC converter (`AC` or `AC+DC`, up to `100 kHz`, crest factor `<= 10`)
  - **DC / AC Current:** `4 mA` / `400 mA` (protected by `500 mA / 500 V` HRC fuse) & `10 A` (`10 A / 500 V` HRC fuse)
  - **Resistance (2-wire & 4-wire Kelvin):** `200 Ω` (`1 mΩ` res) up to `100 MΩ`
  - **Diode (`3 V` compliance), Fast Continuity (`< 1 ms` hardware latch + buzzer), Capacitance**
- **Galvanic isolation & CAT II `300 V` safety (Safety Wave 0, `2026-11-19`):**
  - Floating analog measurement core completely isolated across a `>= 8 mm` PCB slot via `ISO7741DWR` (SPI + control) + `REM3.5E-1212D/R8/A` (reinforced, 8 kVDC / 4 kVAC, 2 MOPP) from the Earth-side MCU (`STM32H7B0VBT6`)
  - `CAT II 300 V` front-end clamping: `MOV-14D621K` (385 Vrms) **in series with** `SJ800` GDT (800 V), `PTCCL05H100SBE` 600 V PTC, `BAV199` low-leakage clamp to `±12VA`, 500 mA HRC on the mA jack and 10 kA HRC on the 10 A jack
  - Separate isolated USB-C (`ISO7741` + `B0505S`) for safe PC logging / SCPI
- **Bus-powered (`+48 V` SELV from the coupling faces, `MODULE_INTERFACE.md` v0.3):** draws up to **`10 W`** from `+48 V` through an isolated `48 V → 12 V` DC-DC (**Mean Well `SKM10C-12`**, 10 W, `36–75 V` in, `12 V / 833 mA`, `1.5 kVDC`, 1 A slow fuse). The converter is on the **non-floating** MCU/Earth side; the CAT II barrier is the separate `REM3.5E-1212D/R8/A` + `ISO7741` + >= 8 mm slot path (see the safety note in `OPEN_ISSUES.md`). The load sum is **3.6 W at 48 V** (design notes below), so 10 W leaves about 2.8× margin. No `230 V` parts inside the module.
- **2-unit module (`MODULE_INTERFACE.md` v0.3, display decision `2026-12-10`):**
  - 2 units (`220 × 90 × 230 mm`), `4×` shrouded `4 mm` jacks (`V/Ω/C`, `COM/FORCE-`, `SENSE+/mA`, `10 A`), `4.0"` `480 × 480` IPS (`DM-TFT40-389`, `ST7701S`), `STM32H7B0VBT6` + `2×25` front-panel header, `2× EC11` + `8` keys. No `DIN 41612`, no frame.
- **Calibration & ID:** `M24C64` calibration EEPROM (`U21`, `0x50`) and `M24C64` module ID EEPROM (`U48`, `0x51`) on the Earth side, shared `I2C1` (PB6/PB7) with `2×4.7 k` pull-ups.
- **Host connectivity:** CAN-FD to the `base` module (SCPI over TCP) + isolated USB-C (`CH343P` + `ISO7741` + `B0505S`); no backplane USB, no Wi-Fi in this module (base only).

## Architecture

```
Front Shrouded Jacks (V/Ω, COM, mA/SENSE, 10A)
  ├── HRC Fuses (500mA, 10A) + MOV + GDT + PTC Clamp
  ├── 10 MΩ Divider (10x 1MΩ 1206 0.1%) + TQ2-5V Relays + ADG1408 MUX
  ├── Shunts: 10 mΩ (10A) / 100 mΩ (400mA) / 10 Ω (4mA)
  ├── OPA2188 gain (x1 / x10.09 / x101 / x25 / x62.9) → OUT_BUF
  ├── AD8436 (True-RMS, AC-coupled from OUT_BUF) → RMS_OUT
  └── K2 selects OUT_BUF (DC) or RMS_OUT (AC) → AD7175-2 (24-bit ADC)
         ◄── ADR4525B (2.5 V, 2 ppm/°C)
         (Floating Measurement Core — ±12 V from REM3.5E-1212D/R8/A)
═══════════════╪══════ >= 8 mm PCB Isolation Slot ══════════════════════════════
               ▼ (2x ISO7741DWR SPI Isolation)
Coupling faces (MODULE_INTERFACE v0.3: +48 V SELV, CAN-FD, ESTOP#, TRIG; Powerpole + pogo signals)
  ├──► interface sheet: 6 face sites (L/R/T1/T2/B1/B2), PRESENT-gated face switches, bus standby 5V/3V3, hot-swap + ideal diode, isolated CAN-FD, E-stop/TRIG/TERM_EN isolation
  └──► Isolated 48 V → 12 V (SKM10C-12, 10 W) ─► TPS54331 (5 V) ─► STM32H7B0VBT6
                                                                                ├── I2C ─► M24C64 (Cal EEPROM)
                                                                                ├── 2x25 ─► 4.0" 480x480 RGB + EC11 + 8 keys + Buzzer
                                                                                └── CAN-FD ─► base module (no Wi-Fi in this module)
```

- **Why `AD7175-2` + `ADR4525B` (`5.5` digits) instead of `ADS1115` or `4.5-digit` DMM chipset:** `AD7175-2` reaches `24` noise-free bits at `5–20 SPS` (`~20` bits even at `2.5 kSPS`) and integrates programmable input buffers + `50/60 Hz` simultaneous line-cycle rejection. Paired with `ADR4525B` (`2 ppm/°C`), it achieves real `200,000`-count (`0.012%` class) stability so you can use `multimeter/` to calibrate `bench_psu/` and `electronic_load/`!
- **Why `AD8436` dedicated True-RMS IC:** calculating RMS digitally across wide bandwidths (`50 Hz – 100 kHz`) requires fast sampling and careful anti-aliasing. `AD8436` computes true RMS in analog up to `1 MHz` `-3 dB` (`1%` accuracy to `65 kHz`, crest factor up to `10`), feeding a clean DC voltage straight into `AD7175-2` (`±12 V` rails, output 0–2.5 V).
- **Why `ISO7741DWR` + floating front-end:** keeps the entire measurement section floating (`±300 V` CAT II common-mode vs Earth and PC USB) without running high-voltage common-mode wires through the front panel buttons or the `4.0"` TFT. One isolator carries SPI, the second carries the 3 control wires for the `74HC595` (9 relay/mux lines).
- **Why `10× RT1206BRD071ML` (`1 MΩ 0.1%`) in series:** a single `1206` resistor is only rated to `200 V` working voltage; `10` in series shares `300 V RMS` (`425 Vpk`) across `10` elements (`< 43 V` per resistor), avoiding voltage-coefficient drift and breakdown!

## Enclosure & Mechanical
- **2-unit module (`MODULE_INTERFACE.md` v0.3):** `220 × 90 × 230 mm` shell from `enclosure/concept.py` (built on `module_housing`), 2 units wide, front panel `220 × 90 mm`; coupling faces per v0.3 (Powerpole for power, pogo pins for signals), fan at the back.
- **Front panel:** `4.0"` `480 × 480` IPS (`DM-TFT40-389`), `2× EC11`, `8` keys, `4×` `4 mm` jacks; backlight `18.6 V / 40 mA` with a boost driver on the front-panel PCB; `2×25` header to the mainboard.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Isolated 5.5-Digit Measurement Core
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 24-bit Σ-Δ ADC | **AD7175-2BRUZ** | C68280 | TSSOP-24 | 229 | $25.14 | 1 | extended |
| 2.5 V 2 ppm/°C ref | **ADR4525BRZ** | C395112 | SOIC-8 | 454 | $8.53 | 1 | extended |
| True-RMS-to-DC IC | **AD8436JCPZ-R7** | C114208 | LFCSP-20 (4×4) | 719 | $10.55 | 1 | extended |
| zero-drift input/src | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 2 | extended |
| 8:1 low-Ron MUX | **ADG1408YRUZ-REEL** | C654800 | TSSOP-16 | 213 | $8.27 | 2 | extended |
| range/function relays | **TQ2-5V** | C46047 | DIP | 25565 | $1.20 | 3 | extended |
| 10 MΩ HV divider | **RT1206BRD071ML** (1 MΩ, 0.1%) | C309662 | 1206 | 49011 | $0.10 | 10 | extended |
| 5 ppm/°C 0.1% divider | **HoAR0805-10KR-0.1%-TCR5** | C2912582 | 0805 | 17641 | $0.71 | 6 | extended |
| 25 ppm/°C 0.1% net | **HoAR0603-100KR-0.1%-TCR25** | C2912578 | 0603 | 3055 | $0.07 | 4 | extended |
| 10 A shunt (`10 mΩ`) | **WSL2512R0100FEA** | C844901 | 2512 | 12818 | $0.36 | 1 | extended |
| 400 mA shunt (`100 mΩ`) | **WSL2512R1000FEA** | C844904 | 2512 | 1494 | $0.36 | 1 | extended |

### CAT II Protection & Galvanic Isolation
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| CAT II MOV clamp | **MOV-14D621K** | TBD | THT 14 mm | — | ~$0.43 | 1 | extended |
| 800 V surge GDT | **SJ800** | TBD | SMD 1812 | — | ~$0.69 | 1 | extended |
| input clamp PTC | **PTCCL05H100SBE** | C511356 | radial D5/P5 | — | ~$0.79 | 1 | extended |
| low-leakage clamp | **BAV199** | TBD | SOT-23 | — | ~$0.10 | 1 | extended |
| 5×20 mm fuse clips | **BLX-A-B** | C41371862 | THT | 8810 | $0.17 | 2 | extended |
| SPI & USB isolators | **ISO7741DWR** | C571196 | SOIC-16-300 | 11808 | $1.53 | 3 | extended |
| floating ±12 V DC-DC | **REM3.5E-1212D/R8/A** | TBD (RECOM) | DIP24 | — | ~$25–35 | 1 | external |
| USB iso 5 V DC-DC | **B0505S-1WR3** | C497204 | SIP | 34 | $1.02 | 1 | extended |

### MCU, Power & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32H7B0VBT6** | C730227 | LQFP-100 | 1259 | $8.20 | 1 | extended (`2026-12-11`) |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / port / ESD | **CH343P** + **TYPE-C-31-M-12** + **USBLC6** | C2846043 / C165948 / C7519 | TQFN / SMD / SOT23 | >14k | $1.35 | 1 | extended |
| 12→5 V & 3.3 V LDOs | **TPS54331DR**, **AMS1117-3.3**, **LP5907MFX-3.3** | C9865 / C6186 / C5370990 | SOIC / SOT223 / SOT23 | >176k | $0.59 | 3 | basic + ext |
| IO / glue / NTC | **74HC595D**, **SS14/B5819W/BAV99**, **NCP18XH103** | C5947 / C2480 / C8598 / C2500 / C13564 | SO-16 / SMA / 0603 | >255k | ~$0.30 | 9 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×2), **K2-1102SP** (×8), **DM-TFT40-389** (4.0" 480×480, ST7701S), **2×25** header (`PZ254V-12-50P`) | C202365 / C83916 / — / C22465948 | THT / SMD | >1100 | ~$42 | 1 set | extended (`2026-12-11`) |

### External / Mechanical (non-LCSC)

Open Lab Kit 2-unit module (`MODULE_INTERFACE.md` v0.3): no mains parts in the module. Prices checked on `2026-11-28` unless the row says otherwise.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 48 V → 12 V isolated DC-DC (10 W) | **Mean Well `SKM10C-12`** (`36–75 V` in, `12 V / 833 mA`, `1.5 kVDC`, 89%) | LCSC `C6228547`, stock 0 on `2026-12-10`; external from Jameco/Findchips, ~$18 | ~$18 | 1 | Same part and circuit as `bench_psu/power_in.kicad_sch`: `F2` 1 A slow (`0452001.MRL`), `C39` 2.2 µF/100 V, `C41` 22 µF + `C42` 100 nF + `C43` 10 µF + `C44` 10 nF, `C40` 100 nF on TRIM. In-stock alternative: `URB4812YMD-10WR3` (`C53454428`, 40 pcs, $5.56, 18–75 V, 1500 VDC). |
| shared display | **4.0" 480×480 IPS `DM-TFT40-389`** (ST7701S, RGB565, 45-pin FPC) | product page, `2026-12-11` | ~$34.90 | 1 | 45-pin FPC connector part TBD; backlight 18.6 V / 40 mA needs a boost driver on the front panel. |
| safety hardware | 4× shrouded 4 mm jacks, `500 mA/500 V` & `10 A/500 V` ceramic HRC fuses, test leads | TME / DigiKey | ~$28.5 | 1 | CAT II probes & HRC fuses; `2026-11-25` price minus ~$1 for the removed mains inlet |
| front panel | `2-unit` (`220 × 90 mm`) black anodised aluminium panel (JLC aluminium PCB with cut-outs + legend, green accent) | JLC | ~$15 | 1 | *rough estimate, not price-checked* |

## Who solders what

### JLC (assembly) — ~9 extended types (~$27 fees)
`AD8436JCPZ-R7`, `RT1206BRD071ML` (×10), `HoAR0805-10KR-0.1%-TCR5` (×6), `HoAR0603-100KR-0.1%-TCR25` (×4), `WSL2512R0100FEA`, `WSL2512R1000FEA`, `XXCEELNANF-25MHZ`, `CH343P`, `NCP18XH103F03RB`, plus `basic` (`AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32H7B0VBT6`, `AD7175-2BRUZ` (TSSOP-24), `ADG1408YRUZ` (×2 TSSOP-16), `ADR4525BRZ`, `OPA2188AIDR` (×2), `M24C64`, `TPS54331`, `ISO7741DWR` (×3), `SJ800`, `PTCCL05H100SBE`, `BAV199`, `TQ2-5V` (×3), `MOV-14D621K`, `REM3.5E-1212D/R8/A`, `B0505S-1WR3`, `EC11` (×2), `2×25` header.

## Cost estimate (historical, `2026-11-28` frame module; not updated for v0.3)

> **Historical:** this table was computed for the old 3U/DIN 41612 frame module. The module is now 2 units on `MODULE_INTERFACE.md` v0.3 (Powerpole, no backplane, 10 W `SKM10C-12`). The converter row was updated, but the PCB/panel/backplane lines and the totals are **not** valid for v0.3; re-quote before ordering.

> **Open Lab Frame module (`2026-11-28`, `../FRAME.md`):** the per-module mains supply, mains inlet and 3D-printed shell are gone. The module carries its own DC-DC converter, the DIN 41612 type F connector and a `3U` aluminium front panel. The shared `48 V` supply, backplane, eFuses and subracks are costed once, in `../FRAME.md`.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L w/ milled `≥5 mm` isolation slot) + 5× Front Panel (`168×72 mm`, 2L) | 40 | 195 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~9` types × `$3`) | 27 | 132 |
| LCSC BOM (`~$95`/board + `5%` passives/attrition spares) × `2` boards | 200 | 976 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 32 | 156 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 8 | 39 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 73 | 356 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **419** | **2,045** |

### 2. External hardware, front panel & consumables (1 module, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Mean Well `SKM10C-12` (`~$18`) + Harting DIN 41612 F `09061486901` (`~$6`) + `4.0"` `DM-TFT40-389` TFT (`~$35`) + `2×` ceramic HRC fuses (`500 mA` & `10 A / 500 V`, SIBA/Littelfuse `~$15`) + `4×` shrouded 4 mm jacks + test leads (`~$13.5`) (net) | 120 | 586 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 29 | 142 |
| `3U 21 HP` aluminium front panel (JLC aluminium PCB, cut-outs + legend), *rough estimate, not price-checked* | 15 | 73 |
| Continuity buzzer, `10 Ω` precision `4 mA` shunt, `±5 V` linear LDOs behind `REM3.5E-1212D/R8/A`, mains wiring, solder/flux (landed) | 16 | 78 |
| **Subtotal — External, front panel & consumables (1 module landed)** | **196** | **956** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **615** | **562** | **3,001** | 1 working module + 1 spare assembled Mainboard, aluminium front panel, all taxes/customs/shipping included; the frame is costed once in `../FRAME.md` |
| **B. Worst-case / re-spin budget (`+25%`)** | **769** | **703** | **3,752** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* `SKM10C-12` is ~$18 external; LCSC `C6228547` had stock 0 on `2026-12-10`; `URB4812YMD-10WR3` is ~$5.56 in stock. Section 1 still uses the PCB quote for the old `168×125 mm` board; the `100 × 160 mm` Eurocard is smaller, so it is conservative (re-quote TBD). Real certified `500 V` ceramic HRC multimeter fuses (`~$7.5` each at TME) are explicitly budgeted rather than cheap glass fuses. JLC+LCSC batch exceeds €150 IOSS limit → formal customs clearance included. Batching shared parts across the instrument/rework families (DC-DC converters and DIN 41612 connectors from TME, `4.0"` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** not in this module. `MODULE_INTERFACE.md` gives Wi-Fi to the `base` module only; the multimeter reaches the PC over CAN-FD → base Ethernet (`SCPI` over TCP) or the isolated USB-C. No `ESP32-C6` in the multimeter BOM.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN, acting as the precision reference meter for automated calibration and verification routines across `bench_psu`, `electronic_load`, and `battery_tester`.
- **AI integration (`MCP` / automated metrology):** exposes typed **MCP** tools (`dmm_set_function`, `dmm_set_range`, `dmm_read_value`, `dmm_start_log`, `dmm_get_stats`, `dmm_zero_rel`) via PC bridge or `lab_hub`. An AI agent can run automated multi-point calibration scripts, compute drift (`ppm/°C`), verify board power rails against a netlist table, and flag out-of-spec voltages automatically.

## Overkill Variant (Pro / High-Budget Spec)
For precision metrology hobbyists, voltage-reference builders, or calibration benches beyond the `~$615` v1 (`5.5-digit`) budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Resolution & Accuracy** | `5.5-digit` (`200,000` counts, `~0.012%` DCV) | **`7.5-digit` (`20,000,000` counts, `< 0.0015%` / `15 ppm` 1-yr DCV)** |
| **Voltage Reference** | `ADR4525B` (`2 ppm/°C`) | **`LTZ1000A` / `ADR1000`** ovenized buried-Zener reference (`0.05 ppm/°C`, thermally shielded sub-module on slotted PCB) |
| **ADC Architecture** | `AD7175-2` (24-bit sigma-delta) | **Custom multi-slope integrating ADC** (FPGA-timed + `LT5400` / Vishay **`VHP100` bulk metal foil** resistor network, `< 0.5 ppm` INL) |
| **Front-End & Guarding** | `OPA2188` + `ADG1408` + `AD8436` (CAT II `300 V`) | **`LTC2057` / `ADA4522`** bootstrapped JFET input (`> 100 GΩ` up to `10 V`), full **driven guard terminal** + **`1000 V` CAT II / `600 V` CAT III** input protection + `10-ch` rear scanner card option |
| **Enclosure & Thermal Stability** | `3U` aluminium front panel in the frame + `3.5"` TFT | Fanless CNC aluminum shielded chassis with internal isothermal copper shield around reference/ADC + `4.3"` OLED/IPS + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$615` | **`~$1,600–$2,400`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **Creepage & isolation barrier:** place a continuous `>= 8 mm` milled PCB slot (no copper on any layer!) under `ISO7741DWR` (×2) and `REM3.5E-1212D/R8/A` separating the floating CAT II `300 V` measurement zone from Earth/MCU/display/USB.
- **Guard ring around `AD7175-2` & `OPA2188`:** clean all solder flux thoroughly around `10 GΩ` input nodes and `ADR4525B` (`ultrasonic / IPA bath`), and surround high-impedance traces with a driven guard ring to eliminate board surface leakage!
- **Thermocouple / Seebeck minimization:** route Kelvin current-shunt traces symmetrically and keep `AD7175-2` + `ADR4525B` away from the `10 A` shunt and `REM3.5E` heat sources.
- **Test pads:** `+5VALT`, `-5V_FLT`, `V_REF_2V5`, `ADC_AIN0`, `RMS_OUT`, `12V_EARTH`, `5V_EARTH`, `3V3_D`, `SWD`.

### Power budget and 48 V → 12 V (`2026-12-14`)

The converter decision follows from the load sum, not from the old 20 W class.
Sources: display backlight from `bench_psu/code.md` (`DM-TFT40-389`, 18.6 V /
40 mA), relay coil 140 mW from the `TQ2-5V` datasheet, `AD7175` 8.4 mA from
its datasheet, `STM32G431` 34 mA max from datasheet Table 21, `CH343P` 15 mA
from its datasheet. The display **logic** current and the boost/LDO
efficiencies are estimates and are marked as such.

| Rail | Load | Power |
|---|---|---:|
| +5 V | backlight (0.744 W LED, 85% boost), display logic 50 mA, STM32 54 mA, CH343P/USB, misc | 1.60 W |
| +5 V | `TPS54331` input at 90% | **1.77 W from 12 V** |
| floating | relays 3 × 140 mW, ADC/reference/op-amps/AD8436, floating 5 V + ISO7741 | 0.69 W |
| floating | `REM3.5E-1212D/R8/A` input at 80% | **0.86 W from 12 V** |
| **12 V total** | | **2.63 W** |
| **48 V total** | +20% margin, 89% converter | **3.6 W** |
| worst case | `REM3.5E` at its 3.5 W maximum | **6.0 W at 48 V** |

So **10 W is the right class**: `SKM10C-12` leaves ~2.8× margin over 3.6 W and
~1.75× over the worst case. The old 20 W figure was the sum of the converter
ratings (3 A @5 V + 2 W + 1 W), not the load. `MODULE_INTERFACE.md` still says
20 W; changing it to 10 W is a shared-file change and needs its own PR.
`SKM10C-12` is 1.5 kVDC, which is enough because the 48→12 sits on the
non-floating side; the CAT II barrier is `REM3.5E-1212D/R8/A` + `ISO7741` + the >= 8 mm slot.

### Buck `12 V → 5 V` design numbers (`2026-12-10`, from `datasheets/TPS54331DR.pdf`)

| Quantity | Value | Source / formula |
|---|---|---|
| Switching frequency | `570 kHz` fixed | datasheet, features and `fsw` table |
| Reference | `0.8 V ±2 %` initial (`±3.5 %` over temperature) | datasheet, voltage reference |
| Feedback divider | `R1 = 10 k`, `R2 = 1.91 k` → `V_OUT = 0.8 × (1 + 10 k/1.91 k) = 4.99 V` | datasheet `VSENSE = 0.8 V` |
| Duty cycle at `12 V` in | `D = 5/12 = 0.42` | CCM approximation |
| Inductor ripple | `ΔI = V_OUT (1 − D)/(L fsw) = 0.23 A` with `L = 22 µH` | 8 % of 3 A |
| Output ripple | `≈ ΔI/(8 fsw C) = 1.2 mV` with `2 × 22 µF` (before ESR) | — |
| Soft-start | `C_SS = 10 nF`, `I_SS = 2 µA` → `t_SS = 4 ms` (recommended 1–10 ms) | datasheet, soft-start equation |
| Bootstrap | `100 nF` `BOOT`–`PH` | datasheet requires `0.1 µF` |
| Current limit | `3.5–5.8 A` | datasheet |
| EN | `100 k` to `+12 V`; `1.25 V` threshold, `1–4 µA` pin current | datasheet |

Open on this stage:

- **`D1` is an `SS14` (1 A).** At the full `3 A` output the average diode current is `I_OUT (1 − D) = 1.75 A`, so the diode is undersized. Our `+5 V` load is `< 1 A`, so it is fine now; use a `3 A` Schottky (`SS34`) if the `5 V` rail grows.
- **Compensation checked by simulation (`2026-12-14`, `sim/README.md`):** `R4 = 10 k`, `C17 = 10 nF` was stable but slow (load step 0.32 → 1 A droops 282 mV). Changed to `R4 = 20 k`, `C17 = 4.7 nF` plus `C186 = 47 pF` (`COMP`–`GND`) on both `U1` and `U10`; loop `Fco` 9.4–22.2 kHz, PM 78–83° over `C_OUT` 25–60 µF, load-step droop 159 mV. The floating buck `U10` had `R8`/`C37` in **parallel** to `GNDA` (regulated 1.54 V instead of 4.98 V); rewired as series `R8 = 20 k`, `C37 = 4.7 nF` plus `C187 = 47 pF` (`COMP_F`–`GNDA`). Model limits in `sim/README.md`; Bode/load step still to be measured on the board.
- **Input source:** the `12 V` comes from the isolated `SKM10C-12` (`10 W`). The `5 V` buck is rated `3 A` (`15 W`), but the 10 W input limits the whole module: with the `REM3.5E` (3.5 W) and `B0505S` (1 W) budgets, the `5 V` rail is effectively limited to about `1.4 A` continuous. The actual `5 V` load is ~`0.32 A`, so there is ~4× headroom.

### Input front end (protection) design numbers (`2026-12-10`)

The `AD7175-2` has no PGA: its differential input range is `±VREF` (datasheet), so the `200 mV` range needs external gain. Chosen topology: **10 MΩ string + switched bottom leg + gain stage** (option B).

| Range | Divider | Ratio | Full scale at `VREF = 2.5 V` |
|---|---|---|---|
| `300 V` | `10 MΩ / 84.5 kΩ` | `119.34` | `298.4 V` (`0.55 %` low, calibrated out) |
| `20 V` | `10 MΩ / 1.43 MΩ` | `7.993` | `19.98 V` |
| `2 V` | `20 V` tap (`0.25 V`) × `10` | — | `2.5 V` at the ADC |
| `200 mV` | `20 V` tap (`25 mV`) × `100` | — | `2.5 V` at the ADC |

Input impedance: `10.08 MΩ` on `300 V`, `11.43 MΩ` on the other ranges (the `1.43 MΩ` bottom leg is in circuit), not exactly `10 MΩ`.

Shunts: `10 mΩ` (`100 mV` at `10 A`), `100 mΩ` (`40 mV` at `400 mA`), `10 Ω` (`40 mV` at `4 mA`) — the gain stage needs `25×`, `62.5×`, `62.5×`.

Not drawn yet, in this order:

- the `MOV-14D621K` footprint (KiCad ships 12 mm discs only; needs a 14 mm, 7.5 mm pitch land pattern from the datasheet);
- the Ohms current source (2-wire / 4-wire), diode, continuity latch and capacitance blocks — `U6` inputs `S5..S8` are left free for them.

### True-RMS block and signal path (`2026-12-11`)

The gain-stage output (`OUT_BUF`, after the second `OPA2188` buffer) feeds `K2`, a `TQ2-5V`
DPDT that selects the ADC input: de-energised = `OUT_BUF` (DC), energised = `RMS_OUT` (AC).
The RMS converter therefore sits **after** the range/gain stage, not before it: the divider
and shunt signals are already scaled to 0–2.5 V, which is inside the `AD8436` input range and
keeps the 10 MΩ bias resistor (`R70`) from loading the 10 MΩ divider.

| Part | Value | Source |
|---|---|---|
| `CAC` | 1 µF input coupling | `AD8436` datasheet Fig. 40 (p.15) uses 0.47 µF; 1 µF keeps the corner far below 50 Hz (0.016 Hz with 10 MΩ) |
| `R70` | 10 MΩ, `IBUFIN+` to `IGND` | datasheet p.14, Fig. 33 |
| `C71` | 10 µF, `RMS` to `IBUFOUT` | datasheet Fig. 40 |
| `C72` | 4.7 µF, `IGND` to `GNDA` | datasheet p.15 (single-supply note) and Fig. 39 |
| `C73` | 3.3 µF, `OUT` to `GNDA` (LPF) | datasheet Fig. 40 |
| `C74` | 10 µF, `CAVG` to `+12VA` | datasheet Fig. 40 |
| `C75` | 0.1 µF, `CCF` to `+12VA` | datasheet Fig. 40 |
| Rails | ±12 V (`REM3.5E-1212D/R8/A`, 3.5 W, reinforced) | power sheet |

Not connected, per Fig. 40: `SUM` (20), `IBUFGN` (6, unity gain), `DNC` (1, 7), exposed pad (21).
Pin numbers are the LFCSP-20 (`CP-20-10`) numbers from datasheet p.5.

Open on this block:

- **AC+DC is not implemented.** The input is AC-coupled, so the RMS reading is AC-only. An
  AC+DC mode needs a switch across `CAC`; no spare relay pole is allocated.
- **Crest factor 10 only at low input.** At the 2.5 V rms full scale the peak is 3.5 V; the
  `AD8436` input limit (8.5 V p-p) allows CF ≈ 1.7. The datasheet's CF = 10 figure is at
  300 mV rms, so only the lower AC ranges keep the full crest factor.
- **AC path simulation (`2026-12-14`, `sim/README.md`):** the gain stage with the TI OPAx188
  model was simulated: -3 dB bandwidth `1.57 MHz` (gain 1) down to `18.4 kHz` (gain 101); a
  100 kHz full-scale 2.5 Vrms sine reaches only `35.8 %` (gain 1) / `19.7 %` (gain 101)
  because of the OPA2188 0.8 V/µs slew rate and bandwidth. The `AD8436` itself still waits
  for the user model. A faster op amp or separate AC buffer is needed for the 100 kHz
  requirement; OPA2188 bias current (160 pA) and ADG1408 leakage (±0.1 nA) also cause
  0.7 % / 0.5 % of FS on the 200 mV range (see `sim/README.md`).
- **Accuracy:** `AD8436` is ±0.5 % typical; the 0.012 % target applies to the DC path only.

### Protection verification (`2026-12-11`)

Checked against the datasheets in `datasheets/` and the numbers above.

| Check | Expected | Found | Verdict |
|---|---|---|---|
| `TQ2-5V` pinout (datasheet p.10, bottom view) | coil `1`/`10`; contact A `3`=COM, `2`=NC, `4`=NO; contact B `8`=COM, `9`=NC, `7`=NO | wired that way, both poles in parallel | pass |
| `ADG1408` pins | `A0`=1, `A1`=16, `A2`=15, `EN`=2 (active high), `D`=8, `S1..S8`=4,5,6,7,12,11,10,9 | matches | pass |
| `OPA2188` units | unit 1 = `1,2,3,4,8`; unit 2 = `5,6,7` | both units placed | pass |
| 19 net-membership checks (`DIV`, `K1_300`, `K1_20`, `FUNC_OUT`, `AC_N`, `AMP_IN`, `G`, `OUT_A`, `FB1..3`, `ADC_AIN0/1`, `SENSE_MA`, `SENSE_10A`, `J3_MA`, `MA_4M`, `COIL_K1`, `GATE_K1`) | as designed | all match the exported netlist | pass |
| `300 V` divider | `298.36 V` FS (`10 MΩ / 84.5 kΩ`, ratio `119.34`) | `298.36 V` | pass (`0.55 %` low, calibrated) |
| `20 V` divider | `19.98 V` FS (ratio `7.993`) | `19.98 V` | pass |
| Gain taps | `1 / 10.09 / 101` (`0.9 %` and `1 %` high) | `1 / 10.09 / 101` | pass, calibrated |
| `2 V` / `200 mV` ranges | `1.98 V` / `197.8 mV` FS via the `20 V` tap | matches | pass, calibrated |
| Current ranges | `10 A` needs `×25`; `400 mA` and `4 mA` need `×62.5` | `×25` (`RF4 24 k` on `S4`) and `×62.9` (`RF5 61.9 k` on `S5`) | pass (`0.6 %` high, calibrated) |
| `AD8436` true-RMS block | in the measurement path | drawn on `measure`: `RMS_IN`, `RMS_OUT`, `CAC`, `C71..C75`, `R70`; netlist checked | pass |
| `COM` reference | tied to floating `GNDA` | `R381` 0R `COM`–`GNDA` added `2026-12-14` (was floating: 2 V range read 0.025 V in SIM-2) | fixed, sim pass |
| Function mux `U6` | S1 `DIV`, S2 `SENSE_MA`, S3 `SENSE_10A`, S4 `MA_4M` | S4 connected to `MA_4M` `2026-12-14` (4 mA range was reading 0 V); table in `code.md` | fixed, sim pass |
| `K2` RMS select | DC = `OUT_BUF`, AC = `RMS_OUT` | `K2.3/8` = `ADC_AIN0`, `2/9` = `OUT_BUF`, `4/7` = `RMS_OUT` | pass |
| LCSC codes | every LCSC part | 20/122 missing (jacks, HRC fuses, `MOV` footprint, `2N7002`, `BAV99` half, 0.1 % resistors); 3 more marked `TBD` (4.7 µF, 3.3 µF, 10 MΩ) | open |
| Relay and mux control | 9 lines from the MCU (`CTRL_K1..3`, `FUNC_A0..2`, `GAIN_A0..2`) | no isolation part allocated; 2 spare `ISO7741` give 8 channels | **open: one `74HC595` behind a spare `ISO7741` (3 wires) drives all 9** |
| ERC | only nets that wait for `mcu` | 9 errors: 6 mux control + 3 SPI; 15 warnings (`ground_pin_not_ground` ×2, single-label ×13) | expected until `mcu` |

## Status (`2026-12-11`)

Interface: the module targets **[MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2** (modules couple directly, `CAN-FD`, no `DIN 41612` connector, no frame). Every `FRAME.md` reference below is kept as history and is superseded.

Done:
- [x] Hierarchy created: `interface`, `power`, `protection`, `measure`, `mcu` (5 sheets under `multimeter.kicad_sch`).
- [x] `power` sheet drawn: `+12 V` in, `TPS54331` buck to `+5 V`, `AMS1117-3.3` to `+3V3`, `LP5907` to `+3V3_A`, `REM3.5E-1212D/R8/A` floating `±12 V`, `B0505S-1WR3` isolated `+5V_ISO`. 29 parts with LCSC codes.
- [x] 48 V input block added (`2026-12-14`): `F3` 1 A slow, `C90` 2.2 µF/100 V, `PS3` `SKM10C-12` (10 W, 1.5 kVDC), `C91` TRIM, `C92..C95` output caps; input labels `+48V_BUS`/`GND_BUS` wait for `interface`. Power sheet now 37 parts; total 136 parts / 142 nets.
- [x] Electrical pin types set in `lib/multimeter.kicad_sym` and in the schematic caches (340 pins: `power_in`/`power_out`, `input`/`output`, `passive`, `no_connect`). ERC on the hierarchy: **0 errors, 0 warnings**.
- [x] Buck block wired (`2026-12-10`): `PH` = `U1.8`-`C1.2`-`L1.1`-`D1.1`, `BOOT` = `U1.1`-`C1.1`, `VSENSE` = `U1.5`-`R1.2`-`R2.1`, `COMP` = `U1.6`-`R4.1`, `SS` = `U1.4`-`C2.1`, `EN` = `U1.3`-`R3.2`. Net membership checked in the exported netlist (18 nets; `GND` 21 pins, `+5V` 11, `+12V` 5).
- [x] `measure` sheet drawn (`2026-12-10`): `AD7175-2` + `ADR4525B` on the floating side, floating `12 V → 5 V` buck, one `ISO7741` (3 forward + 1 reverse), internal `16 MHz` clock. `+5VA` 15 pins, `GNDA` 27 (joins the power sheet), `+2V5` 5.
- [x] `protection` sheet, first block (`2026-12-10`): 4 jacks, HRC fuses, `MOV`/`GDT`/`PTC`, the `10 × 1 MΩ` string and the two bottom legs, `10 mΩ` / `100 mΩ` shunts. Relay switching and the gain stage are the next block.
- [x] `protection` completed (`2026-12-11`): `K1` range relay, `K2` RMS select relay, `K3` 4 mA/400 mA relay, relay drivers, function mux `U6` (`ADG1408`), gain stage `U4`/`U5` (`1 / 10.09 / 101`), buffer `OUT_BUF`, relay drivers with flyback. Verified against the datasheets and the netlist (table above). Open: control-line isolation, some LCSC codes.
- [x] `measure` true-RMS block (`2026-12-11`): `AD8436` `U7` with the datasheet Fig. 40 circuit, input `RMS_IN` (AC-coupled `CAC` from `OUT_BUF`), output `RMS_OUT` selected by `K2`, `C71..C75`, `R70`, `±12 V` rails. 9 new parts, net membership checked (`RMS_IN`, `RMS_OUT`, `RMS_IBUF`, `RMS_IGND`, `RMS_CORE_OUT`, `RMS_CORE_IN`, `RMS_CAVG`, `RMS_CCF`).
- [x] Control-line isolation (`2026-12-14`): `U14` `ISO7741` (3 forward) + `U15`/`U16` `74HC595` cascade. `U15.Q0..Q7` = `CTRL_K1,K2,K3`, `FUNC_A0..2`, `GAIN_A0,GAIN_A1`; `U16.Q0` = `GAIN_A2`; chain `U14.OUTA` → `U15.DS`, `U15.Q7S` → `U16.DS`; `U16.Q7S` no-connect; `~MR` = `+5VA`, `~OE` = `GNDA`; unused `U14.IND` tied to `GNDA`, not `GND` (barrier). 6 new parts (with `C96..C98`); total 136 parts / 142 nets.
- [x] Full ERC before `mcu` (`2026-12-14`): **6 errors, 10 warnings**, all 6 expected until `mcu` drives `U13` (3 SPI) and `U14` (3 control); warnings are 8 single-label (4 SPI + 3 control + `+48V_BUS`) plus 2 `VSS`-on-`GNDA`.
- [x] `mcu` sheet drawn (`2026-12-14`): `STM32H7B0VBT6` (`U17` 3 units, LQFP-100) + `25 MHz` HSE (`Y1`, `12 pF`), `2×2.2 µF` `VCAP`, `8×100 nF + 4.7 µF + 2×1 µF` MCU-rail decoupling + `2×12 pF` HSE + `100 nF` `NRST`, `NRST` 100 nF, `BOOT0` 10 k pulldown, SWD `2×05` 1.27 mm (`J5`); isolated USB-C (`J6` Type-C, `U18` USBLC6, `U19` CH343P, `U20` ISO7741, `2×5.1 k` CC, `4×100 nF` (incl. `C120` on `U20.VCC1`)); `2×25` front-panel header `J7` (RGB565 + SPI + encoders + 8 keys, pinout in `code.md`); calibration EEPROM `U21` `M24C64` (`0x50`) + `2×4.7 k` pull-ups; connected to `U13` (`SPI_SCLK/DIN/DOUT/CS`), `U14` (`CTRL_SER/SRCLK/RCLK`) and `FDCAN_RX/TX` (global labels, wait for `interface`). Fitted all unused MCU pins with no-connect. 35 new parts incl. `C120` (171 total; 246 netlist nets, 79 `unconnected-*`). Verified against datasheets (`2026-12-14`): LQFP100 pin map 100/100, AF tables (PA15 `LCD_R3` = AF9, PC9 `LCD_G3` = AF10, other LTDC AF14), Fig. 12 power scheme, ISO7741/CH343P/M24C64/USBLC6/Type-C and DM-TFT40-389 RGB565/backlight. MCU symbol pin types fixed (`power_in`/`passive`/`bidirectional`), header pins `passive`.
- [x] Full ERC (`2026-12-14`, after `mcu`): **0 errors, 5 warnings** — 3 single-label awaiting `interface` (`+48V_BUS`, `FDCAN_RX`, `FDCAN_TX`) and 2 pre-existing `VSS`-on-`GNDA`.
- [x] `interface` sheet drawn (`2026-12-14`) by adapting the shared bus block (`bench_psu/bus.kicad_sch`) to v0.3: 6 face sites (`J8..J19`: L, R, T1, T2, B1, B2) with internal `XT60PW` power + `JST PH` 8-pin signal cables (v0.3 Powerpole + pogo pads are on the face PCB), PRESENT-delayed back-to-back face switches (`VOM1271T` + `TLV3202`), bus standby supply (`MP9486` 48→5 V + `LP5907` 3.3 V, `+5V_SB`/`+3V3_SB`), module tap (`F4` 15 A fuse, TVS, `LM5069` hot-swap, `LM5050` ideal diode → global `+48V_BUS`/`GND_BUS`), E-stop conditioning + `BRICK_RC` (now drives `PS3.6` RC: `SKM10C-12` off; `R378` pull-up moved to `+48V_BUS` per RC > 5.5 V ON spec), isolated CAN-FD (`ISO1042DWR`, choke, TVS, switchable split termination via `TMUX1219` + `TERM_EN`), isolated `ESTOP#_ISO`/`TRIG_A_ISO`/`TERM_EN` (`ISO7741F`). Integration: internal bus local net renamed `BUS_48V`; `+3V3_D`/`GND_D` → `+3V3`/`GND`; `TERM_EN`/`ESTOP#_ISO`/`TRIG_A_ISO` connected to `U17` PA0/PA1/PA7; module ID EEPROM `U48` `M24C64` (`0x51`) + `C153` on `mcu`; pin types of imported symbols fixed (`unspecified` → `passive`). Refs: `C154..C187`, `R306..R381`, `U49..U74`, `Q4..Q46`, `D3..D22`, `J8..J19`, `L3..L4`, `F4`.
- [x] CAT II / power-sheet fixes (`2026-12-14`, from Stefan review): `PS1` replaced with `REM3.5E-1212D/R8/A` (dual ±12 V, `Com` tied to `GNDA`, 8 kVDC/4 kVAC, >8 mm); `MOV-14D621K` in series with `SJ800` GDT (800 V); `PTCCL05H100SBE` 600 V PTC; `BAV199` clamp on `DIV` to `±12VA`; `F1` moved to the mA jack `J3`, 10 kA HRC ratings noted; `R381` remains the `COM`–`GNDA` star tie. ERC **0/2**, netlist **382 parts / 400 nets** (293 named + 107 `unconnected-*`).
- [x] Simulations (`2026-12-14`, `sim/`): **SIM-1** TPS54331 12→5 V loop/load-step/start-up (behavioural average current-mode; TI TINA model encrypted) and **SIM-2** analog front-end with the TI OPAx188 PSpice model + behavioural ADG1408. Fixed: `U10` `R8`/`C37` parallel→series (floating buck regulated 1.54 V), `COM` tied to `GNDA` via `R381` 0R, `U6.S4` connected to `MA_4M`, buck compensation → `20 k / 4.7 n / 47 p` (`C186`/`C187` added). Open findings: OPA2188 bias 160 pA → 0.7 % FS on 200 mV; ADG1408 leakage ±0.1 nA → ±0.5 % FS on 200 mV; OPA2188 BW/slew limits 100 kHz AC full scale. Details in `sim/README.md`.
- [x] Full ERC after simulation fixes (`2026-12-14`, all 5 sheets): **0 errors, 2 warnings** — only the 2 pre-existing `VSS`-on-`GNDA` (`U5`, `U6`). Netlist: **382 parts / 400 nets** (293 named + 107 `unconnected-*`).
- [x] `PWR_FLAG` on `+12V`, `+5V`, `GND` only; values hidden so the rail labels stay readable. `EN` is a wire as well (`C2` moved horizontal to clear the `EN` channel).
- [x] Symbols generated with `easyeda2kicad` for `AD7175-2`, `AD8436`, `OPA2188`, `TQ2-5V`, `WSL2512` shunts, `RT1206` divider; `REM3.5E-1212D`, `SJ800`, `BAV199`, `PTCCL05H100SBE` symbols/footprints added from datasheets. Pin numbers checked against the datasheet for `AD7175-2` (TSSOP-24).
- [x] Render of the power sheet: `media/schematic_power.png`.

Next:
- [ ] Front-end decisions from `sim/README.md`: OPA2188 vs OPA2192/split AC buffer (bias current, leakage, AC bandwidth/slew); low-leakage buffer at the divider tap; input impedance >10 GΩ requirement.
- [ ] Face PCB / coupler: **Powerpole PP15/45** 2×2 block (25 A PCB contacts) + **8 hard-gold pogo pads** per site, coupler with wire contacts and 8 spring pins, `GND_BUS` first-make decision, latch.
- [ ] CAN-FD message set / power-class protocol + base `PRESENT`/ID negotiation (firmware); switchable termination test in row/tower.
- [ ] Ohms current source (2-wire / 4-wire), diode, continuity latch, capacitance blocks (`U6.S5..S8` free).
- [ ] `MOV-14D621K` footprint, HRC fuse footprints and the remaining LCSC codes / footprints (jacks, `2N7002`, `BAV99`, 0.1 % resistors).
- [ ] `AD8436` AC path simulation with the user's model; AC+DC switch across `CAC`.

## Status history (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`5.5-digit`, `AD7175-2 + ADR4525B + AD8436`, CAT II `300 V`, isolated core)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `37/37` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

## Schematic
`multimeter.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0, Hi-Pot & hot-plug:** verify PE continuity from front panel to `DIN 41612 F` PE pin (`< 0.1 Ω`), confirm hot-plug inrush stays below the slot eFuse limit, verify `> 50 MΩ` insulation resistance across the `>= 8 mm` floating barrier (`Jacks COM ↔ backplane GND / Earth PE`), and verify `HRC` fuse continuity + `MOV`/`GDT` clamp breakdown voltage safely via current-limited lab supply.
2. **Noise-floor & 5.5-digit stability:** short `V/Ω` to `COM`, log `1,000` samples at `10 SPS`, verify peak-to-peak count jitter `<= ±2 counts` (`<= ±2 µV` on `200 mV` range).
3. **Transfer calibration:** calibrate DC ranges (`0.1 V`, `1.9 V`, `19 V`, `60 V` from `bench_psu` / reference), `4-wire Ω` (`100 Ω`, `10 kΩ`, `100 kΩ` `0.1%`), `AD8436` AC True-RMS (`50 Hz – 20 kHz` from `signal_generator`), and `10 A` shunt; commit to `M24C64`.

## Resources
- Datasheets: `datasheets/` (all 37 LCSC parts)
- ADI AD7175-2 & ADR4525: https://www.analog.com/en/products/ad7175-2.html
- ADI AD8436 True-RMS: https://www.analog.com/en/products/ad8436.html
- Repo: https://github.com/stefanVanadium/multimeter

## KiCad libraries
- `lib/multimeter.kicad_sym` + `lib/multimeter.pretty` + `lib/multimeter.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/multimeter --project-relative`
