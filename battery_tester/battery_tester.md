# Battery Capacity Tester

Author: Stefan Jipa

## Goal
A `1S–6S` battery analyzer and cell-sorting instrument combining **4-wire `1 kHz` AC internal resistance** measurement (`YR1035+` class, `0.1 mΩ` resolution) with a programmable **CC/CV charger and CC discharge cycler**, built into the shared bench instrument enclosure family.

## Requirements
- **Cell & pack range:** **`1S–6S` (`0.5–26.0 V`)** Li-ion / LiFePO4 / LTO via front `XT60` + `7-pin` `JST-XH` balance port + `4-wire` Kelvin test leads (`FORCE+/-`, `SENSE+/-`), decided `2026-11-19`
- **4-wire `1 kHz` AC internal resistance (IR):** `AD9833` `1 kHz` sine excitation (`~50 mA pk-pk` AC-coupled) + `INA826` Kelvin sensing + synchronous demodulation in `ADS1256`/`STM32G431`, **relay-isolated (`TQ2-5V`)** from charger/load bulk capacitors during the `200 ms` IR pulse (`2026-11-19`)
- **Charge & discharge cycling:**
  - **Charge (`BQ25756`):** programmable `0.1–5.0 A` CC/CV up to `25.2 V` (`6S`) with `BQ76952` per-cell voltage monitoring and balancing
  - **Discharge (`2× IRFP250N` linear sink):** programmable `0.1–10.0 A` (`100 W` continuous on heatsink + fan), operates cleanly down to `0.5 V` for `1S` deep-discharge curves
- **Automated cell-sorting / cycle mode:** Charge → Rest (1 h) → 1 kHz AC IR → CC Discharge (`mAh`/`Wh`) → Recharge to storage (`3.85 V/cell`) with curve plotting on the `3.5"` screen and CSV export over isolated USB-C
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 F` backplane, `2026-11-26`, see `../FRAME.md`):** replaces the mains supply and inlet of the standalone design. Draws up to **`150 W`** from `+48 V` through an **isolated `48 V → 24 V` DC-DC (`~150 W`, Cincon `CQB150W-48S24`, price-checked `2026-11-28`)** so pack terminals stay fully floating. No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `21 HP` (`106.3 mm` wide)** black anodized aluminum front panel (yellow accent ring/strip), bottom row of the 2-tier 19" subrack; `100 × 160 mm` Eurocard `Mainboard` + `DIN 41612 F` rear connector; optional 1-slot standalone sleeve with external `48 V` brick
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** + `2× EC11` encoders + `6` tactile keys
- **Calibration & slot ID from day one (`PROJECTS.md`):** `M24C64` calibration EEPROM on the floating MCU side + non-isolated **`M24C64` slot ID EEPROM** on `+5 V_SB`
- **Host connectivity (backplane USB + `lab_hub`):** galvanically isolated USB 2.0 (`CH343P` + `ISO7741DWR`, `5 kVrms`, moved to the backplane interface) connects automatically to `lab_hub` over `DIN 41612 F` (`SCPI` + live `JSON`/`CSV`), with optional standalone USB-C in a 1-slot sleeve.

## Architecture

```
DIN 41612 F Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/ESTOP#)
   ├──► Slot ID EEPROM (M24C64, non-isolated on +5 V_SB) + ISO7741DWR (USB/TRIG barrier)
   └──► Isolated 48 V → 24 V DC-DC (CQB150W-48S24, 150 W) ─► FLOATING 24 V BUS
           ├──► BQ25756 (4x BSC070N10NS5, 10 µH) ──► Charge Path ──┐
           └──► LMR36520 (12 V fan) ─► TPS54331 (5 V) ─► 3.3 V D/A │
                                                           ├──► TQ2-5V Isolate ─► XT60 + Kelvin 4W
2x IRFP250N + 50mΩ + 2x OPA2188 ─────────► Discharge Sink ─┘         ▲
                                                                     │ (Relay disconnects C_bulk during IR!)
AD9833 (1 kHz Sine) ─► AC-Coupled I_SRC ────────────────────► FORCE+/-
SENSE+/- (DC-block film caps) ─► INA826 ─► ADS1256 (24-bit) ◄── 1 kHz Sync Demod
Balance Header (JST-XH 7P) ─► BQ76952 (6S Monitor / Balance) ── I2C ──► STM32G431CBT6
                                                                         ├── SPI ─► ADS1256, AD9833
                                                                         ├── I2C ─► M24C64, BQ25756
                                                                         ├── 2x15 ─► ST7796S 3.5" + UI
                                                                         └── ISO7741 + CH343P ─► USB-C
```

- **Why relay-disconnect (`TQ2-5V`) the charger and load during `1 kHz` AC IR:** `BQ25756`'s output ceramic/electrolytic capacitor bank has `~10–30 mΩ` ESR at `1 kHz` — in parallel with a `15 mΩ` 18650 cell, it would cut the measured IR reading in half! Opening the `TQ2-5V` relay disconnects the power stages completely during the `200 ms` `AD9833` `1 kHz` Kelvin measurement.
- **Why `BQ25756` + `BQ76952`:** shared directly with `powerbank/` (`powerbank` uses the exact same pair for `6S` Li-ion packs); `BQ25756` charges `1S` through `6S` seamlessly from `24 V` via 4-switch buck-boost, while `BQ76952` monitors individual cell taps and temperature during `2S–6S` cycling.
- **Why linear `2× IRFP250N` discharge instead of switching load:** a linear sink maintains accurate `0.1–10.0 A` discharge all the way down to `0.5 V` (`1S` deeply discharged cell) with zero current ripple corrupting the capacity curve.
- **Power budget (`../FRAME.md`):** **`150 W` max** from `+48 V` backplane via isolated `48 V → 24 V` DC-DC (Cincon `CQB150W-48S24`) covering `100 W` charging (`25.2 V @ 4 A` or `4.2 V @ 5 A`), `12 V` heatsink fan (`~5 W`), and control/Wi-Fi logic (`~2 W`).

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the bottom row of the 19" desktop mainframe (`100 × 160 mm` Mainboard, rear `DIN 41612 F`, bottom-to-top airflow).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT, `2× EC11` (yellow accent rings), `6` keys (`IR TEST`, `CHG`, `DSG`, `CYCLE`, `CELLS`, `START/STOP`), bottom-row `XT60` + `JST-XH 7P` balance socket + `4× 4 mm` Kelvin banana sockets (`FORCE+`, `SENSE+`, `SENSE-`, `FORCE-`).

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Power, Charger & Discharger
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 1S–6S charger | **BQ25756RRVR** | C19272232 | VQFN-36 (5×6) | 3347 | $4.89 | 1 | extended |
| buck-boost FETs | **BSC070N10NS5** | C534364 | TDSON-8 (5×6) | 20466 | $0.57 | 4 | extended |
| charger inductor | **TMPC1265HP-100MG-D** (10 µH) | C305223 | SMD 13.5×12.5 | 4597 | $0.72 | 1 | extended |
| chg shunts (5 mΩ) | **LR2512-22R005F4** | C108931 | 2512 | 18806 | $0.13 | 2 | extended |
| 6S tap monitor/BMS | **BQ76952PFBR** | C2862742 | TQFP-48 | 11670 | $2.99 | 1 | extended |
| linear discharge FETs | **IRFP250N** | C20624228 | TO-247 | 495 | $0.82 | 2 | extended |
| discharge shunts (50 mΩ) | **WSL2512R0500FEA** | C413486 | 2512 | 37174 | $0.20 | 2 | extended |
| zero-drift loop amp | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 2 | extended |
| 24 V → 12 V aux buck | **LMR36520ADDAR** | C2879422 | SO-8-EP | 2430 | $1.21 | 1 | extended |
| 12 V → 5 V buck | **TPS54331DR** | C9865 | SOIC-8 | 346905 | $0.29 | 1 | extended |
| 3.3 V D/A LDOs | **AMS1117-3.3** / **LP5907MFX-3.3** | C6186 / C5370990 | SOT-223 / SOT-23-5 | >176k | $0.20 / $0.10 | 1+1 | basic / ext |

### 1 kHz AC IR & Precision Readback
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 1 kHz sine DDS | **AD9833BRMZ-REEL7** | C9652 | MSOP-10 | 1359 | $11.25 | 1 | extended |
| Kelvin IR inst-amp | **INA826AIDR** | C38433 | SOIC-8 | 19102 | $1.38 | 1 | extended |
| IR isolation relays | **TQ2-5V** | C46047 | DIP | 25565 | $1.20 | 2 | extended |
| 24-bit ADC | **ADS1256IDBR** | C28186 | SSOP-28 | 5206 | $5.71 | 1 | extended |
| 2.5 V ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| NTC thermistors | **NCP18XH103F03RB** | C13564 | 0603 | 255884 | $0.05 | 3 | extended |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / isolator | **CH343P** / **ISO7741DWR** / **B0505S-1WR3** | C2846043 / C571196 / C497204 | TQFN / SOIC / SIP | >34 | $3.55 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.35 | 1 | extended |
| IO / glue diodes | **74HC595D** / **SS14** / **B5819W** / **BAV99** | C5947 / C2480 / C8598 / C2500 | SO-16 / SMA / SOT23 | >316k | ~$0.25 | 8 | **basic** |
| encoders / keys / display | **EC11E18244AU** (×2), **K2-1102SP** (×6), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $6.61 | 1 set | extended |

### External / Mechanical (non-LCSC)

Open Lab Frame module (`../FRAME.md`): no mains parts in the module. Prices checked on `2026-11-28` unless the row says otherwise.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 48 V → 24 V isolated brick (150 W) | **Cincon `CQB150W-48S24`** (quarter brick, `18–75 V` in, `2.25 kVAC`) | DigiKey UK, `2026-11-28` | £104.50 (~$137) | 1 | Floating `24 V` bus; 207 in stock on the day |
| backplane connector | **Harting `09061486901`** (DIN 41612 type F, 48-pin, 6 A/contact, male, 90° THT) | TME, `2026-11-28` | €5.10 (~$5.60) | 1 | Mates with `09062486834` on the backplane (`../FRAME.md`) |
| slot ID EEPROM | **`M24C64-RMN6TP`** | LCSC `C79988`, `2026-11-28` | $0.17 | 1 | Non-isolated side, `+5 V_SB`; goes in the LCSC order |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch; price from the `2026-11-25` check |
| Kelvin clips / heatsink | 4-wire Kelvin probe clips, heatsink + 60 mm fan, XT60, JST-XH 7P, `15 A` fuse, 4× banana jacks | AliExpress / TME | ~$21 | 1 | For 1S–6S cells & packs; `2026-11-25` price minus ~$1 for the removed mains inlet (a plain inlet is €0.99–1.50 at Farnell / TME, `2026-11-28`) |
| front panel | `3U 21 HP` black anodised aluminium panel (JLC aluminium PCB with cut-outs + legend, yellow accent) | JLC | ~$15 | 1 | *rough estimate, not price-checked* |

## Who solders what

### JLC (assembly) — ~9 extended types (~$27 fees)
`BQ25756RRVR`, `BSC070N10NS5` (×4), `TMPC1265HP-100MG-D`, `LR2512-22R005F4` (×2), `WSL2512R0500FEA` (×2), `LMR36520ADDAR`, `XXCEELNANF-25MHZ`, `CH343P`, `NCP18XH103F03RB` (×3), plus `basic` (`AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32G431CBT6`, `BQ76952PFBR`, `ADS1256IDBR`, `AD9833BRMZ` (MSOP-10), `INA826`, `OPA2188`, `REF5025`, `M24C64`, `TPS54331`, `ISO7741DWR`, `FH12-40S`, `IRFP250N` (×2 TO-247), `TQ2-5V`, `B0505S`, `EC11` (×2), `2×15` header.

## Cost estimate (`2026-11-28`, Open Lab Frame module, full landed Romania budget)

> **Open Lab Frame module (`2026-11-28`, `../FRAME.md`):** the per-module mains supply, mains inlet and 3D-printed shell are gone. The module carries its own DC-DC converter, the DIN 41612 type F connector and a `3U` aluminium front panel. The shared `48 V` supply, backplane, eFuses and subracks are costed once, in `../FRAME.md`.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `1 oz`) + 5× Front Panel (`168×72 mm`, 2L) | 40 | 195 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~9` types × `$3`) | 27 | 132 |
| LCSC BOM (`~$58`/board + `5%` passives/attrition spares) × `2` boards | 122 | 595 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 30 | 146 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 6 | 29 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 55 | 268 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **319** | **1,557** |

### 2. External hardware, front panel & consumables (1 module, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Cincon `CQB150W-48S24` (`~$137`) + Harting DIN 41612 F `09061486901` (`~$6`) + `3.5"` `ST7796S` TFT (`~$7`) + 4-wire Kelvin clips, heatsink + `60 mm` fan, XT60, `4×` banana jacks, JST-XH 7P, `15 A` fuse (`~$21`) (net) | 171 | 834 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 39 | 190 |
| `3U 21 HP` aluminium front panel (JLC aluminium PCB, cut-outs + legend), *rough estimate, not price-checked* | 15 | 73 |
| Silicone battery leads, polypropylene AC-coupling film caps for `1 kHz` EIS, TO-247 thermal pads, solder/flux (landed) | 16 | 78 |
| **Subtotal — External, front panel & consumables (1 module landed)** | **257** | **1,254** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **576** | **526** | **2,811** | 1 working module + 1 spare assembled Mainboard, aluminium front panel, all taxes/customs/shipping included; the frame is costed once in `../FRAME.md` |
| **B. Worst-case / re-spin budget (`+25%`)** | **720** | **658** | **3,514** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* `CQB150W-48S24` is priced at DigiKey UK net, converted at `1 £ = $1.312` (ECB, `2026-11-27`). Section 1 still uses the PCB quote for the old `168×125 mm` board; the `100 × 160 mm` Eurocard is smaller, so it is conservative (re-quote TBD). JLC+LCSC order (~$199 goods) exceeds the €150 IOSS threshold → formal Romanian customs clearance budgeted. Ordering LCSC hand-soldered ICs separately could keep each parcel under €150. Batching shared parts across the instrument/rework families (DC-DC converters and DIN 41612 connectors from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`battery-tester.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live per-cell `V / I / T / AC-IR / mAh / Wh` curves, and **`HTTP REST`**, with RF mute during `1 kHz` AC IR reads. Lets you monitor multi-hour Li-ion charge/discharge cycles wirelessly from another room and get push alerts on thermal or cell-imbalance faults.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN for automated cell-grading databases (logging cycle life, `1 kHz` AC IR, and capacity fade across batches alongside `bench_psu` and `electronic_load`).
- **AI integration (`MCP` / cell health analytics):** exposes typed **MCP** tools (`batt_measure_ac_ir`, `batt_start_cycle`, `batt_read_cells`, `batt_get_curve`, `batt_abort`) via PC bridge or `lab_hub`. An AI agent can grade 18650/21700 cells automatically, match packs by capacity + internal resistance, detect aging/dendrite signatures from `dQ/dV` curves, and export pack-matching reports. **Hardware safety boundary:** `BQ76952` hardware OV/UV/OC/OT cell protections and polarity interlocks cannot be bypassed by AI; starting any charge/discharge cycle requires local arming (`Remote Arm`) and verified NTC attachment.

## Overkill Variant (Pro / High-Budget Spec)
For EV/drone pack builders, battery research labs, or high-precision cell characterization beyond the `~$576` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Pack Range & Channels** | Single `1S–6S` (`26 V`), `5 A` charge / `10 A` discharge (`100 W`) | **4-channel independent** (`1S–4S` per channel) OR single **`1S–16S` (`72 V`)**, **`20 A` bidirectional** (`600 W`) |
| **Impedance Measurement** | Fixed `1 kHz` AC IR (`AD9833` + `INA826`, `0.1 mΩ` res) | **Full Electrochemical Impedance Spectroscopy (EIS)** `0.01 Hz – 100 kHz` (Nyquist plots, `10 µΩ` resolution, lock-in `AD5940` / FPGA DDS + 24-bit ADC) |
| **Energy Recovery** | Dissipative `2× IRFP250N` linear dump (`100 W` heat) | **Regenerative bidirectional DC-DC** (`LTC8705` / `LM5177` + grid/bus tie) returning discharge energy to a `48 V` lab bus instead of wasting heat |
| **Precision & Thermal** | `ADS1256` + `REF5025` + 1× pack NTC | **`AD7175-2`** + **`ADR4525B`** (`2 ppm/°C`) + **8-ch isolated cell temperature array** + programmable chamber fan/heater control |
| **Cell Fixture & Connectivity** | Banana + JST-XH balance header | Dedicated **4-wire gold-plated Kelvin 18650/21700/pouch fixture** + barcode/QR cell ID scanner + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$576` | **`~$1,400–$2,200`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **AC-coupling film caps for `1 kHz` IR:** use `1 µF – 10 µF` `50 V` polypropylene/X7R (with low DC leakage) on `FORCE+/-` and `SENSE+/-` so connecting a `25.2 V` `6S` pack never feeds DC into `AD9833` or `INA826`, and clamp `INA826` inputs with series resistors + `BAV99` against capacitor charging transients when plugging in a pack!
- **Reverse cell protection:** verify `BQ76952` `VC` input protection resistors and pre-check polarity via `ADS1256` before closing `TQ2-5V` or enabling `BQ25756`/`IRFP250N`.
- **Test pads:** `24V_IN`, `VBAT_DUT`, `1KHZ_EXC`, `INA826_OUT`, `V_REF_2V5`, `BQ_INT`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`1S–6S`, `1 kHz` 4W AC IR + `BQ25756` charge + `100 W` linear discharge)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `35/35` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Verify `AD9833` + `INA826` + `ADS1256` synchronous 1 kHz demodulation math & film-cap settling time
- [ ] Safety Wave 0: backplane `48 V` / PE check + Li-ion cell fuse/protection
- [ ] Hierarchical schematic sheets (`mains_aux`, `charger_bq25756`, `discharge_sink`, `ir_1khz`, `bms_taps`, `mcu_iso`, `front_panel`)

## Schematic
`battery_tester.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0 & hot-plug:** verify PE continuity from front panel to `DIN 41612 F` PE pin (`< 0.1 Ω`), confirm hot-plug inrush stays below the slot eFuse limit, and verify the `15 A` fuse on the `XT60` battery port.
2. **1 kHz AC IR precision check:** measure precision `10 mΩ`, `50 mΩ`, `100 mΩ`, `1 Ω` four-terminal shunts and compare against `YR1035+`; verify `< 0.3 mΩ` repeatability even with `0 V` vs `25.2 V` DC bias superimposed.
3. **Charge / Discharge calibration:** calibrate `BQ25756` charge current & `IRFP250N` discharge current against `5.5-digit multimeter`; test full automatic cycle on an `EVE ICR18650/26V` cell from `powerbank/`.

## Resources
- Datasheets: `datasheets/` (all 35 LCSC parts)
- TI BQ25756 & BQ76952: https://www.ti.com/product/BQ25756
- Repo: https://github.com/stefanVanadium/battery-tester

## KiCad libraries
- `lib/battery_tester.kicad_sym` + `lib/battery_tester.pretty` + `lib/battery_tester.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/battery_tester --project-relative`
