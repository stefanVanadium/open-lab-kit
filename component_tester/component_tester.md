# Component Tester

Author: Stefan Jipa

## Goal
A true **2D Semiconductor Curve Tracer** (`±24 V / ±600 mA` Drain/Collector sweep, programmable Gate/Base step generator) combined with **auto-pinout identification** and an **LCR/ESR bridge** (`100 Hz – 100 kHz`), built into the shared bench instrument enclosure family.

## Requirements
- **True 2D Curve Tracer (`2026-11-19`):**
  - **Collector / Drain sweep:** `-24 V` to `+24 V`, up to `±600 mA` (`100 mA` continuous / `600 mA` pulsed so small-signal transistors never overheat), plotting full $I_C\text{-}V_{CE}$ and $I_D\text{-}V_{DS}$ curve families live on the `3.5"` display
  - **Base / Gate step generator:** programmable `0` to `±15 V` voltage steps (for MOSFET/JFET/IGBT $V_{GS(th)}$ & $g_{fs}$) or `1 µA – 20 mA` current steps (for NPN/PNP $h_{FE}$ & $V_{CE(sat)}$)
  - **Zener / Breakdown & Diode mode:** sweeps up to `±24 V` with programmable current limit to plot knee voltage and dynamic impedance
- **Arbitrary 3-pin Auto-Identification:** `2× ADG1414` (`9.5 Ω` octal SPST switches) + `G6K-2F-Y` relays route any combination of DUT pins `(1, 2, 3)` to Collector/Drain, Base/Gate, or Emitter/Source — insert a BJT/MOSFET/JFET/IGBT/SCR/Diode in any orientation
- **LCR / ESR Auto-Balancing Bridge:** `STM32G431` DAC + `OPA4192` sinusoidal excitation (`100 Hz / 1 kHz / 10 kHz / 100 kHz`) into a transimpedance I-V stage (`0.1% TCR5` reference resistors) with simultaneous dual `12-bit` ADC quadrature sampling for $R, L, C, \text{ESR}, D, Q$
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 M` backplane, `2026-11-26`, see `../FRAME.md`):** replaces the legacy `230 V` `2× Mean Well IRM-15-24` + IEC C14 inlet. Draws up to **`30 W`** from `+48 V` through an **isolated `48 V → ±24 V` DC-DC (`~30 W`, *TBD*, not price-checked)** so DUT test terminals remain fully floating. No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `21 HP` (`106.3 mm` wide)** black anodized aluminum front panel (green accent ring/strip), bottom row of the 2-tier 19" subrack; `100 × 160 mm` Eurocard `Mainboard` + `DIN 41612 M` rear connector; optional 1-slot standalone sleeve with external `48 V` brick
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** + `2× EC11` encoders + `6` tactile keys + front `3-pin ZIF` socket + `3× 4 mm` banana jacks / SMD tweezers port
- **Calibration, slot ID & PC export:** `M24C64` calibration EEPROM on the floating MCU side + non-isolated **`M24C64` slot ID EEPROM** on `+5 V_SB`; `ADS1256` 24-bit readback; isolated USB (`CH343P` + `ISO7741DWR`) moved to the backplane interface.
- **Host connectivity (backplane USB + `lab_hub`):** galvanically isolated USB 2.0 (`CH343P` + `ISO7741DWR`, `5 kVrms`) connects automatically to `lab_hub` over `DIN 41612 M` (`SCPI` + live `JSON`/`CSV` curve export), with optional standalone USB-C in a 1-slot sleeve.

## Architecture

```
DIN 41612 M Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/ESTOP#)
  ├──► Slot ID EEPROM (M24C64, non-isolated on +5 V_SB) + ISO7741DWR (USB/TRIG barrier)
  └──► Isolated 48 V → ±24 V DC-DC (~30 W, TBD) ─► FLOATING ±24 V ─► LM1875T & TPS54331 (5V→3.3V)

DAC80502 ChA ─► OPA454 ─► LM1875T (±24 V Sweep) ─► Shunt Bank (1Ω/100Ω/10kΩ) ─┐
DAC80502 ChB ─► OPA4192 (Gate V / Base I Step) ────────────────────────────────┼─► 2x ADG1414 + G6K ─► DUT (1,2,3)
STM32 DAC1 (100Hz–100kHz Sine) ─► OPA4192 LCR Bridge (TIA) ─────────────────────┘
                                         │
                        ADS1256 (24-bit DC) & STM32 Dual ADC (LCR I/Q)
                                         │
                                  STM32G431CBT6 ─┬─ I2C ─► M24C64 (Cal EEPROM)
                                                 ├─ 2x15 ─► ST7796S 3.5" + 2x EC11 + 6 keys
                                                 └─ ISO7741 + B0505S ─► CH343P ─► USB-C
```

- **Why `LM1875T` (`±24 V` power op-amp) driven by `OPA454` + `DAC80502`:** `LM1875T` (`$0.71`, `43k` stock, `TO-220-5`) operates up to `±30 V` (`60 V` total) and sources/sinks `> 1 A` effortlessly, while wrapping it inside `OPA454`'s outer precision loop eliminates `LM1875` DC offset (`< 50 µV`).
- **Why `2× ADG1414` (`±15 V` switch) + `G6K-2F-Y` relays:** note `ADG1414` is rated to `±16.5 V` (`36 V` span), so `ADG1414` handles Base/Gate routing (`±15 V`), shunt range selection (`TMUX1208` on low-side sense), and LCR bridge switching, while **`G6K-2F-Y`** mechanical relays route the high-voltage/high-current `±24 V / 600 mA` Collector/Drain sweep! (Respecting `ADG1414`'s `±15 V` rail ceiling avoids silicon latch-up!)
- **Why isolated `48 V → ±24 V` DC-DC (`~30 W`, *TBD*, `../FRAME.md`):** replaces the legacy `2× IRM-15-24` mains bricks while keeping symmetric floating `±24 V` rails (`+24 V` and `-24 V` tied at floating `0 V` star ground) with local LC filtering so switching ripple does not contaminate `10 µA` curve-tracer measurements.

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the bottom row of the 19" desktop mainframe (`100 × 160 mm` Mainboard, rear `DIN 41612 M`, bottom-to-top airflow).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT top-left, `2× EC11` encoders (green accent rings) + `6` keys (`CURVE`, `LCR`, `AUTO ID`, `STEP`, `HOLD`, `RUN`), bottom-row `3-pin` ZIF test socket, SMD tweezer pads, and `3× 4 mm` banana sockets (`T1`, `T2`, `T3`).

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Sweep, LCR Bridge & Switch Matrix
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| octal SPST switch | **ADG1414BCPZ-REEL7** | C206656 | LFCSP-24 (4×4) | 290 | $13.43 | 2 | extended |
| 8:1 sense MUX | **TMUX1208PWR** | C494728 | TSSOP-16 | 18947 | $0.56 | 1 | extended |
| HV/HC path relays | **G6K-2F-Y-5V** | C2982926 | SMD 10×6.5 | 18749 | $1.12 | 2 | extended |
| 16-bit dual DAC | **DAC80502DRXR** | C1880990 | WSON-10 | 958 | $8.20 | 1 | extended |
| 100 V driver amp | **OPA454AIDDAR** | C50636 | SOIC-8-EP | 251 | $8.11 | 1 | extended |
| ±24 V power buffer | **LM1875T** | C383068 | TO-220B-5 | 43744 | $0.71 | 1 | extended |
| quad LCR/step op-amp | **OPA4192IDR** | C2057908 | SOIC-14 | 1179 | $2.97 | 1 | extended |
| 24-bit ADC | **ADS1256IDBR** | C28186 | SSOP-28 | 5206 | $5.71 | 1 | extended |
| 2.5 V ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| 0.1% TCR5 LCR refs | **HoAR0805-10KR-0.1%-TCR5** | C2912582 | 0805 | 17641 | $0.71 | 4 | extended |

### Power, Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| ±12 V aux iso DC-DC | **B1212S-2WR2** | C2992388 | SIP | 568 | $2.18 | 1 | extended |
| 24 V → 5 V buck | **TPS54331DR** | C9865 | SOIC-8 | 346905 | $0.29 | 1 | extended |
| 3.3 V D/A LDOs | **AMS1117-3.3** / **LP5907MFX-3.3** | C6186 / C5370990 | SOT-223 / SOT-23-5 | >176k | $0.20 / $0.10 | 1+1 | basic / ext |
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / isolator | **CH343P** / **ISO7741DWR** / **B0505S-1WR3** | C2846043 / C571196 / C497204 | TQFN / SOIC / SIP | >34 | $3.55 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.35 | 1 | extended |
| IO / glue / NTC | **74HC595D**, **SS14/B5819W/BAV99**, **NCP18XH103** | C5947 / C2480 / C8598 / C2500 / C13564 | SO-16 / SMA / 0603 | >255k | ~$0.30 | 9 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×2), **K2-1102SP** (×6), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $6.61 | 1 set | extended |

### External / Mechanical (non-LCSC)

> **Legacy standalone v1 — superseded by `../FRAME.md` (`2026-11-26`):** Do not order the per-module `2× Mean Well IRM-15-24` or IEC C14 inlet below; replacement `DIN 41612 M` and `~30 W` isolated `48 V → ±24 V` DC-DC are *TBD*.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| ±24 V quiet supplies | **Mean Well IRM-15-24** | TME / DigiKey | ~$8 | 2 | Stacked as `+24 V` & `-24 V` |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch |
| ZIF / heatsink / jacks | `3-pin` ZIF socket, small TO-220 heatsink for `LM1875`, 3× banana jacks, IEC C14 | Local / TME | ~$12 | 1 | Front test fixture |

## Who solders what

### JLC (assembly) — ~7 extended types (~$21 fees)
`ADG1414BCPZ` (×2), `DAC80502DRXR`, `OPA454AIDDAR`, `HoAR0805-10KR-0.1%-TCR5` (×4), `XXCEELNANF-25MHZ`, `CH343P`, `NCP18XH103F03RB`, plus `basic` (`AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32G431CBT6`, `ADS1256IDBR`, `TMUX1208PWR`, `OPA4192IDR`, `REF5025`, `M24C64`, `TPS54331`, `ISO7741DWR`, `G6K-2F-Y`, `FH12-40S`, `LM1875T` (TO-220-5), `B0505S`, `B1212S`, `EC11` (×2), `2×15` header.

## Cost estimate (`2026-11-25`, full landed Romania budget)

> **Open Lab Frame update (`2026-11-26`, `../FRAME.md`):** Per-module `2× Mean Well IRM-15-24` and IEC C14 inlet are removed in favor of the `3U Eurocard` `+48 V` backplane (`DIN 41612 M` + `~30 W` isolated `48 V → ±24 V` DC-DC, all *TBD*, not price-checked yet). The legacy standalone v1 table below is retained for reference until `FRAME.md` parts are price-checked on LCSC/TME.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `1 oz`) + 5× Front Panel (`168×72 mm`, 2L) | 40 | 195 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~7` types × `$3`) | 21 | 102 |
| LCSC BOM (`~$75`/board + `5%` passives/attrition spares) × `2` boards | 158 | 771 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 30 | 146 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 6 | 29 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 62 | 303 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **356** | **1,737** |

### 2. External hardware, enclosure & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| `2×` Mean Well `IRM-15-24` (`~$18`) + `3.5"` `ST7796S` TFT (`~$7`) + 3-pin ZIF socket, `LM1875` TO-220 heatsink, `3×` banana jacks, IEC C14 (`~$14`) (net) | 39 | 190 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 12 | 59 |
| Standard `185×165×88 mm` PETG-CF/ASA 3D-printed shell + matte FR4 front/rear panels + M3 brass inserts/standoffs/feet (landed) | 28 | 137 |
| `LM317`/`LM337` `±15 V` linear regulators for `ADG1414` rails, test clips, internal wiring, solder/flux (landed) | 15 | 73 |
| **Subtotal — External, enclosure & consumables (1 unit landed)** | **110** | **537** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **466** | **426** | **2,274** | 1 working unit + 1 spare assembled Mainboard, 3D-printed shell, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **582** | **532** | **2,840** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |
| **C. Sheet-metal Al enclosure upgrade** | **531** | **485** | **2,591** | Scenario A + `~$65` (`~317 RON`) bent aluminum shell via JLCCNC (5-pc batch amortized, incl. `6%` Al duty + `21%` VAT) |

*Notes:* Includes `±15 V` linear regulator passives noted in Design notes. JLC+LCSC batch exceeds €150 IOSS threshold → formal customs clearance + courier brokerage included. Batching shared parts across the instrument/rework families (Mean Well PSUs from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`component-tester.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live `I-V` curve / LCR sweep streaming, and **`HTTP REST`**. Lets you pull full family-of-curves datasets and Bode/impedance plots directly onto a laptop wirelessly. Radio auto-mutes during sub-microamp leakage and `100 kHz` LCR bridge measurements.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN, feeding measured part parameters (actual `ESR`, `V_th`, `h_FE`, `R_DS(on)`, `C_iss`) straight into your lab inventory, BOM verification scripts, or SPICE model generator.
- **AI integration (`MCP` / part characterization):** exposes typed **MCP** tools (`comp_identify_part`, `comp_run_iv_curve`, `comp_measure_lcr`, `comp_sweep_impedance`, `comp_compare_golden`) via PC bridge or `lab_hub`. An AI assistant can classify unknown/unmarked parts, detect counterfeit MOSFETs/op-amps by comparing measured `I-V` and `C_iss` curves against datasheet curves, match transistor pairs, and auto-fit `.model` SPICE parameters.

## Overkill Variant (Pro / High-Budget Spec)
For analog IC designers, audio pair-matchers, or failure-analysis benches beyond the `~$466` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Curve Tracer Envelope** | `±24 V`, `±600 mA` pulsed (`100 mA` cont.) | **Dual-mode SMU Curve Tracer:** High-Voltage **`±250 V / 200 mA`** (for `SiC`/`GaN`/HV BJTs) + High-Current **`±30 V / 20 A` pulsed** (`300 µs` pulse) |
| **Low-Current / Leakage Floor** | `~1 µA` base step, `ADS1256` readback | **Sub-picoamp (`100 fA`) triaxial guarded SMU** (`LMP7721` electrometer front-end + PTFE standoffs + guarded triaxial connectors) |
| **LCR / Impedance Bridge** | `100 Hz – 100 kHz` (`STM32G431` DAC/ADC) | **`20 Hz – 10 MHz` Vector Impedance Analyzer** (`0.05%` basic accuracy, DC bias up to `±40 V` for MLCC C-V derating curves, 4-terminal pair BNC) |
| **Auto-Calibration & Reference** | `M24C64` + `REF5025` | **`ADR1399`** ref + Vishay `0.01%` foil reference resistors + `C0G` open/short/load auto-cal relays |
| **Connectivity & UI** | `3.5"` non-touch TFT + isolated USB-C + Wi-Fi | `5"` IPS + hardware `SPICE` model export + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$466` | **`~$1,800–$2,600`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **`ADG1414` voltage ceiling:** power `ADG1414` strictly from `±15 V` (`LM317`/`LM337` or regulated `±15 V` from `±24 V`) and keep `±24 V` Collector/Drain sweep routed ONLY through `G6K-2F-Y` relays and `OPA454`/`LM1875` — never connect `±24 V` directly to `ADG1414` or `TMUX1208`!
- **Pulsed high-current sweeps (`> 100 mA`):** limit `100–600 mA` sweep steps to `<= 2 ms` pulse width (`<= 5%` duty cycle) and acquire with `STM32G431` fast ADC so a `TO-92` transistor doesn't self-heat and skew curves.
- **Test pads:** `+24V`, `-24V`, `+15V`, `-15V`, `SWEEP_OUT`, `STEP_OUT`, `LCR_TIA`, `V_REF_2V5`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`±24 V` 2D Curve Tracer + `100 Hz–100 kHz` LCR/ESR + auto-pinout)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `32/32` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Verify `±15 V` vs `±24 V` protection clamps on `ADG1414` and `TMUX1208` sense nodes
- [ ] Safety Wave 0 mains wiring check (`2× IRM-15-24`)
- [ ] Hierarchical schematic sheets (`mains_rails`, `sweep_driver`, `switch_matrix`, `lcr_bridge`, `mcu_iso`, `front_panel`)

## Schematic
`component_tester.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0 & hot-plug:** verify PE continuity from front panel to `DIN 41612 M` pin `P8` (`< 0.1 Ω`), verify isolation between floating DUT terminals and backplane GND/PE, and confirm hot-plug inrush stays below the slot eFuse limit.
2. **2D Curve Tracer verification:** trace `2N2222A` (NPN), `2N2907A` (PNP), `2N7000` (NMOS), and `5.1 V` Zener; verify pinout auto-detection across all `6` terminal permutations and compare $h_{FE}$ / $V_{GS(th)}$ against datasheet curves.
3. **LCR verification:** calibrate open/short/load (`100 Ω` `0.1%`, `10 nF` C0G, `100 µH`) and verify `< 0.5%` accuracy from `100 Hz` to `100 kHz`.

## Resources
- Datasheets: `datasheets/` (all 32 LCSC parts)
- ADI ADG1414 & TI OPA454: https://www.analog.com/en/products/adg1414.html
- Repo: https://github.com/stefanVanadium/component-tester

## KiCad libraries
- `lib/component_tester.kicad_sym` + `lib/component_tester.pretty` + `lib/component_tester.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/component_tester --project-relative`
