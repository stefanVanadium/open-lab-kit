# Reflow Hot Plate

Author: Stefan Jipa

## Goal
A `500–600 W` temperature-controlled SMD reflow hot plate (`0–280 °C`) with selectable lead-free/leaded reflow profiles (`Sn63/Pb37`, `SAC305`, `Sn42/Bi58`, bake), sharing the **unified heater controller core** and **multi-layer hardware safety cutoff** with `hot_air_gun/` and `soldering_iron/`.

## Requirements
- **Plate & thermal capability:** `150 × 150 × 10 mm` 6061 aluminum top plate heated by a `230 V AC` `500–600 W` silicone/cartridge heater element bolted underneath; `0–280 °C` programmable setpoint (`±2 °C` steady-state), `12 V` bottom cooling fan for controlled cool-down slope (`2026-11-19`)
- **Shared heater controller core (`PROJECTS.md`):** reuses the exact same **`STM32G431CBT6` + `MAX31856MUD+T` + `M24C64` + `ST7796S 3.5"` + `EC11`** PID/profile core and **zero-cross `H11AA1M` + `MOC3063SR2M` + `BTA24-600B`** mains heater driver as `hot_air_gun/`
- **Safety Wave 0 (`230 V AC` heated plate — NON-NEGOTIABLE):**
  1. **Physical thermal fuse (`300 °C`):** bolted directly against the aluminum plate in series with AC Live
  2. **Independent hardware OTP contactor (`HF115F/005-2ZS4`, `16 A / 250 VAC`):** driven by a **standalone `LM393` comparator** monitoring a **redundant secondary sensor** (`OPA2188` RTD/NTC/secondary thermocouple) + an **AC-coupled MCU heartbeat watchdog** — physically disconnects AC Live if plate exceeds `305 °C` OR MCU freezes (`even if the Triac fails shorted`)
  3. **PE Earth Bonding:** IEC C14 PE pin bolted via ring lug directly to the aluminum top plate and chassis (`< 0.1 Ω`)
  4. **`>= 6.4 mm` Milled PCB Isolation Slot:** separates `230 V AC` primary (`H11AA1`, `MOC3063`, `BTA24`, `HF115F`, `IRM-10-12`) from low-voltage `3.3 V` logic & UI
- **2-PCB modular UI (`2026-11-19`):** `Front Panel` (`168 × 72 mm`, angled away from the hot plate behind a thermal baffle) + `Mainboard` (`168 × 125 mm`), shared **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** plotting live `Target vs Measured` reflow curve + `EC11` + `4` tactile keys
- **Calibration & telemetry:** `M24C64` EEPROM storing PID gains, thermocouple offset, and custom reflow profiles + isolated USB-C (`CH343P` + `ISO7741` + `B0505S`) for live curve logging and PID auto-tune
- **Host connectivity (PC / laptop / server)**: galvanically isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`) works plug-and-play (USB-C or USB-A cable, driverless CDC-ACM on Linux/macOS/Windows) exposing `SCPI` control and live `JSON`/`CSV` data readout directly to any computer/server or aggregated via the upcoming `lab_hub`.

## Architecture

```
230 V AC ─ IEC C14 (5A fuse + DPST switch + PE bolted to Aluminum Plate)
   ├──► HF115F (16A Safety Relay) ─► 300°C Thermal Fuse ─► BTA24-600B ─► 550W Heater Pad
   │       ▲ (Hardware AND: LM393 Redundant OTP < 305°C AND MCU Watchdog Heartbeat!)
   ├──► H11AA1M (Zero-Cross Opto) ──► STM32G431 (Bresenham Cycle-Skip PID, zero phase-cut EMI)
   └──► Mean Well IRM-10-12 (12 V / 0.85 A) ─┬─► 12 V Cooling Fan (Cool phase & Triac sink)
                                             └─► TPS54331 (5 V) ─► AMS1117 / LP5907 (3.3 V D/A)
═══════════════ 6.4 mm Isolation Slot ════════════════════════════════════════════════════════
Primary K-Type TC (bolted in plate) ─► MAX31856MUD+T (SPI, CJC, 50/60Hz reject) ─┐
Secondary Sensor (RTD/TC) ─► OPA2188 ─► LM393 HW OTP + STM32 ADC ─────────────────┼─► STM32G431CBT6
                                                                                  ├── I2C ─► M24C64
                                                                                  ├── 2x15 ─► ST7796S 3.5" + EC11
                                                                                  └── ISO7741 + CH343P ─► USB-C
```

- **Why `BTA24-600B` + `MOC3063SR2M` zero-cross burst firing instead of phase-angle dimming:** resistive heating plates have thermal time constants of seconds; half-cycle Bresenham burst-fire PID (`100` half-cycles per second at `50 Hz`) gives `1%` power resolution with zero switching EMI!
- **Why `MAX31856MUD+T` (`11k+` stock, `$4.12`) instead of `MAX31855` (`0` stock on JLC):** `MAX31856` is stocked at JLCPCB, includes `50/60 Hz` mains rejection filtering, open/short/over-voltage thermocouple fault detection, and supports `K / J / T / N / S` types.
- **Why dual independent sensors + `HF115F` relay:** triacs typically fail short-circuit (`100%` ON). Software alone cannot save a shorted triac; the hardware `LM393` + `HF115F` relay (`16 A`) breaks AC Live unconditionally before the `300 °C` one-shot thermal fuse even has to sacrifice itself.

## Enclosure & Mechanical
- **Rework Dock placement (`2026-11-26`, `../FRAME.md`):** stays outside the 3U measurement mainframe in the dedicated right-hand **Rework Dock**, fed from the frame's switched **`REWORK` mains outlet (`IEC C13`, 10 A — dropped by E-Stop, Master Switch, or Rework Kill)**. Retains its own internal hardware OTP contactor (`HF115F`) and `300 °C` thermal fuse.
- **Layout:** `150 × 150 mm` aluminum hot plate mounted on ceramic/stainless standoffs above an insulated air-gap + reflector tray; slanted `~15°` front bezel (`185 × 88 mm`, orange accent ring) sits forward/below a stainless thermal shield so the `3.5"` TFT and `EC11` stay `< 45 °C` during `260 °C` reflows.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Shared Heater Controller & Mains Switching
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| thermocouple ADC | **MAX31856MUD+T** | C2653162 | TSSOP-14 | 11165 | $4.12 | 1 | extended |
| redundant sensor amp | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 1 | extended |
| HW OTP comparator | **LM393DR2G** | C7955 | SOIC-8 | 311556 | $0.06 | 1 | **basic** |
| zero-cross opto-triac | **MOC3063SR2M** | C13411 | SOP-6-2.54 | 4422 | $0.65 | 1 | extended |
| zero-cross AC detect | **H11AA1M** | C416004 | PDIP-6 | 2310 | $0.63 | 1 | extended |
| 24 A / 600 V triac | **BTA24-600B** | C916338 | TO-220AB | 322 | $0.55 | 1 | extended |
| 16 A safety contactor | **HF115F/005-2ZS4** | C9226 | DIP 29×12.7 | 3818 | $3.05 | 1 | extended |
| 12 V aux AC-DC | **IRM-10-12** | C42418573 | THT 45.7×25.4 | 2754 | $5.24 | 1 | extended |
| 12→5 V & 3.3 V LDOs | **TPS54331DR**, **AMS1117-3.3**, **LP5907MFX-3.3** | C9865 / C6186 / C5370990 | SOIC / SOT223 / SOT23 | >176k | $0.59 | 3 | basic + ext |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal/profile EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / isolator | **CH343P** / **ISO7741DWR** / **B0505S-1WR3** | C2846043 / C571196 / C497204 | TQFN / SOIC / SIP | >34 | $3.55 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.35 | 1 | extended |
| IO / glue / NTC | **74HC595D**, **SS14/B5819W/BAV99**, **NCP18XH103** | C5947 / C2480 / C8598 / C2500 / C13564 | SO-16 / SMA / 0603 | >255k | ~$0.25 | 8 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×1), **K2-1102SP** (×4), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $4.17 | 1 set | extended |

### External / Mechanical (non-LCSC)
| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| heater & plate | `150×150×10 mm` 6061 plate + `550 W` `230 V` heater pad + `300 °C` thermal fuse + K-TC + secondary RTD/NTC | AliExpress / Local | ~$25 | 1 | Ceramic standoffs + steel shield |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch |
| IEC C14 + fan | IEC C14 (`5 A` fuse + switch) + `12 V` cooling fan | Local / TME | ~$8 | 1 | |

## Who solders what

### JLC (assembly) — ~3 extended types (~$9 fees)
`CH343P`, `XXCEELNANF-25MHZ`, `NCP18XH103F03RB`, plus `basic` (`LM393DR2G`, `AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32G431CBT6`, `MAX31856MUD+T` (TSSOP-14), `OPA2188`, `M24C64`, `TPS54331`, `ISO7741DWR`, `MOC3063SR2M` (SOP-6), `FH12-40S`, `H11AA1M`, `BTA24-600B` (TO-220), `HF115F` relay, `IRM-10-12`, `B0505S`, `EC11`, `2×15` header.

## Cost estimate (`2026-11-25`, full landed Romania budget)

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 2L w/ milled `6.4 mm` isolation slot) + 5× Front Panel (`168×72 mm`, 2L) | 22 | 107 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~3` types × `$3`) | 9 | 44 |
| LCSC BOM (`~$25`/board incl. `IRM-10-12` + `5%` spares) × `2` boards | 54 | 264 |
| Shipping JLC/LCSC → Romania (Global Standard Direct Line) | 20 | 98 |
| EU 2026 low-value import fees (`€3` transitional duty + `€2` EU1 fee × ~2 HS categories; IOSS parcel ≤ €150) | 11 | 54 |
| Courier customs brokerage (`$0` via Global Standard Direct Line + IOSS) | 0 | 0 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 24 | 117 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **150** | **732** |

### 2. External hardware, enclosure & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| `150×150×10 mm` 6061 aluminum plate + `550 W` `230 V` heater pad + `300 °C` thermal fuse + K-TC + secondary RTD/NTC + ceramic standoffs (`~$36`) + `3.5"` `ST7796S` TFT (`~$7`) + IEC C14 (`5 A` fuse) + `12 V` fan (`~$9`) (net) | 52 | 254 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 14 | 68 |
| Base `185×215×68 mm` ASA/PETG-CF 3D-printed shell + stainless steel thermal baffle/reflector + FR4 front/rear panels + M3 hardware (landed) | 35 | 171 |
| High-temp fiberglass-insulated `230 V` silicone wire, crimp lugs, Triac heatsink, `X2` snubber cap, PE earth hardware, solder/flux (landed) | 16 | 78 |
| **Subtotal — External, enclosure & consumables (1 unit landed)** | **133** | **649** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **283** | **259** | **1,381** | 1 working unit + 1 spare assembled Mainboard, 3D-printed shell, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **354** | **324** | **1,728** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |
| **C. Sheet-metal Al enclosure upgrade** | **348** | **318** | **1,698** | Scenario A + `~$65` (`~317 RON`) bent aluminum shell via JLCCNC (5-pc batch amortized, incl. `6%` Al duty + `21%` VAT) |

*Notes:* JLC+LCSC goods (`~$95`) stay **under €150 (~$164)** → eligible for **IOSS** (21% VAT collected at checkout + €3 EU transitional duty + €2 EU1 fee per HS category, no DHL brokerage). Aluminum plate + thermal baffle priced realistically for safe `230 V` mains operation. Batching shared parts across the instrument/rework families (Mean Well PSUs from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **low-voltage MCU side** (well clear of the `>= 6.4 mm` `230 V AC` mains barrier), powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`hot-plate.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live reflow temperature/PID curve streaming, and **`HTTP REST`** for uploading custom JEDEC solder-paste profiles wirelessly from any PC.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN for unified rework-station telemetry, profile library syncing across benches, and automated reflow-run archival (actual vs. target temperature curve per PCB serial).
- **AI integration (`MCP` / profile optimization):** exposes typed **MCP** tools (`hotplate_read_temp`, `hotplate_list_profiles`, `hotplate_upload_profile`, `hotplate_get_pid_log`, `hotplate_emergency_stop`) via PC bridge or `lab_hub`. An AI assistant can analyze overshoot/soak lag from previous runs, auto-tune PID gains for different PCB thicknesses/copper weights, and verify JEDEC `SAC305` / `SnBi` compliance. **Hardware safety boundary (mandatory for `230 V AC` heater):** AI is **read + profile-upload + emergency-stop only** for heating; starting a reflow cycle **always requires physical confirmation on the front panel** (no unattended remote ignition), and the hardware `LM393` (`> 305 °C`) + watchdog `HF115F` contactor + `300 °C` thermal fuse remain 100% independent of firmware/AI.

## Overkill Variant (Pro / High-Budget Spec)
For multi-layer high-thermal-mass PCBs, BGA rework, or small-batch assembly beyond the `~$283` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Heating Plate & Power** | `150 × 150 × 10 mm` 6061 Al, `500–600 W` single zone | **`250 × 200 × 15 mm` CNC copper-core / anodized Al** plate, **`1,500 W` dual-zone** (center + perimeter guard heater for `< ±1 °C` flatness) |
| **Temperature Sensing** | `1×` K-type TC (`MAX31856`) + secondary OTP sensor | **`4×` independent K-type / PT1000 channels** (2× plate zones + 2× magnetic PCB-surface witness probes) + optional **`MLX90640` thermal camera** overlay |
| **Active Cooling & Fume** | Passive cooldown | Integrated **forced-air cooldown manifold** (fast JEDEC `-3 °C/s` post-reflow cooling) + interlocked carbon/HEPA fume-extractor relay |
| **Safety & Switching** | `BTA24-600B` TRIAC + `HF115F` contactor + thermal fuse | **Dual-pole safety contactor** (cuts both Live & Neutral) + solid-state zero-cross SSR (`40 A` crydom-class) + hardware door/hood interlock |
| **UI & Connectivity** | `3.5"` TFT + isolated USB-C + Wi-Fi | `4.3"` IPS with live thermal-map view + magnetic PCB hold-down rails + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$283` | **`~$850–$1,250`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **Creepage & high-current mains traces:** route `230 V AC` heater traces (`~2.5 A` RMS, fused `5 A`) with `>= 3 mm` trace width (or `2 oz` copper + solder-mask opening/busbar wire), `>= 6.4 mm` clearance + milled PCB slot separating Live/Neutral from all `3.3 V`/`12 V` signals.
- **Zero-cross & RC snubber:** include `100 Ω 1 W` + `100 nF 630 V` X2/film snubber across `BTA24-600B` `MT1–MT2` and keep `BTA24-600B` isolated tab bolted to an internal heatsink.
- **Test pads:** `12V`, `5V`, `3V3`, `ZC_PULSE` (isolated side!), `WD_HEARTBEAT`, `OTP_FAULT`, `MAX31856_SPI`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Shared heater controller core & Safety Wave 0 architecture defined (`MAX31856` + `BTA24` + `HF115F` hardware OTP + `300 °C` thermal fuse)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `28/29` datasheets saved in `datasheets/` (`IRM-10-12` PDF to fetch manually)
- [x] Cached KiCad library parts generated in `lib/` (`easyeda2kicad` for remaining parts pending CloudFront WAF cooldown)

Next:
- [ ] Safety Wave 0 mains wiring & dual-sensor hardware OTP circuit simulation
- [ ] Hierarchical schematic sheets (`heater_core_mcu`, `mains_triac_otp`, `thermocouple_afe`, `front_panel`)
- [ ] Complete `easyeda2kicad` for the remaining 10 rework-specific LCSC IDs

## Schematic
`hot_plate.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0 (cold check):** verify PE continuity (`< 0.1 Ω`) from IEC C14 to aluminum plate; verify `>= 6.4 mm` clearance and `> 50 MΩ` DC resistance across isolation barrier.
2. **Hardware OTP & Watchdog test (before connecting 230 V heater):** power `IRM-10-12` / logic only; halt MCU via debugger and verify `HF115F` drops out within `< 200 ms`; simulate `310 °C` on secondary sensor input and verify `LM393` latches `HF115F` OFF cleanly.
3. **Reflow profile tuning:** run PID auto-tune with Kapton-taped K-type test thermocouple on a dummy FR4 PCB; verify `SAC305` soak (`150–180 °C`) and peak (`242–248 °C` for `30 s`) within `±3 °C`.

## Resources
- Datasheets: `datasheets/` (28 LCSC parts; Mean Well IRM-10: https://www.meanwell.com/webapp/product/search.aspx?prod=IRM-10)
- Shared heater controller design notes: `../PROJECTS.md`
- Repo: https://github.com/stefanVanadium/hot-plate

## KiCad libraries
- `lib/hot_plate.kicad_sym` + `lib/hot_plate.pretty` + `lib/hot_plate.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/hot_plate --project-relative`
