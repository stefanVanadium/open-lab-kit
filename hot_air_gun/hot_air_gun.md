# Hot Air Rework Station

Author: Stefan Jipa

## Goal
A closed-loop SMD hot air rework station (`100–500 °C`, `550–700 W` `230 V AC` handpiece with `24 V` brushless blower, magnetic cradle auto-cooldown, and airflow control), reusing the **shared heater controller core** and **multi-layer hardware safety interlock**.

## Requirements
- **Handpiece compatibility:** standard `858D` / `8586` `230 V AC` (`550–700 W`) replacement wand (`24 V` brushless turbine fan, integrated K-type thermocouple, magnetic reed cradle switch, internal thermal fuse, PE-earthed metal nozzle/barrel) (`2026-11-19`)
- **Temperature & airflow:** `100–500 °C` closed-loop zero-cross PID (`±2 °C`), `1–100%` PWM airflow (`24 V` blower via `BSC070N10NS5`), `3` quick-recall presets (`e.g. 280 °C / 40%`, `350 °C / 60%`, `420 °C / 80%`)
- **Shared heater controller core (`PROJECTS.md`):** exact same `STM32G431CBT6` + `MAX31856MUD+T` + `H11AA1M` + `MOC3063SR2M` + `BTA24-600B` + `HF115F` + `M24C64` hardware/firmware core as `hot_plate/`
- **Safety Wave 0 (`230 V AC` wand heater — NON-NEGOTIABLE):**
  1. **Hardware Blower-Loss & Cradle Interlock:** `LM393` hardware comparator monitors `24 V` blower current/tach AND cradle reed switch; **`HF115F` `16 A` safety relay physically drops AC Live** if blower current drops `< 50 mA` (stalled/unplugged fan) or wand is seated in cradle — heater cannot melt the handle even if firmware crashes
  2. **Hardware OTP & Watchdog:** `LM393` secondary over-temperature cutoff (`> 520 °C`) + MCU heartbeat charge pump + wand internal thermal fuse (`~135–150 °C` on handle / heater core)
  3. **Auto-cooldown on cradle return:** placing wand in holder disables heater immediately and keeps blower at `100%` until `T_NOZZLE < 80 °C`
  4. **PE Earth & Isolation:** wand metal barrel connected via green/yellow PE conductor to IEC C14 earth (`< 0.1 Ω`); `>= 6.4 mm` PCB isolation slot between `230 V` heater triac and `24 V` / `3.3 V` electronics
- **UI & calibration:** shared **3.5" 480×320 IPS TFT (`ST7796S`)** + `2× EC11` encoders (`Temp` + `Airflow`) + `4` keys + `M24C64` EEPROM + isolated USB-C (`CH343P` + `ISO7741` + `B0505S`)
- **Host connectivity (PC / laptop / server)**: galvanically isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`) works plug-and-play (USB-C or USB-A cable, driverless CDC-ACM on Linux/macOS/Windows) exposing `SCPI` control and live `JSON`/`CSV` data readout directly to any computer/server or aggregated via the upcoming `lab_hub`.

## Architecture

```
230 V AC ─ IEC C14 (5A fuse + switch + PE ──► Wand Metal Barrel)
   ├──► HF115F (16A Safety Relay) ─► BTA24-600B ─► Wand Heater (550–700 W)
   │       ▲ (Hardware AND: Blower Current OK AND Cradle Lifted AND OTP < 520°C AND MCU Watchdog)
   ├──► H11AA1M (Zero-Cross) ──► STM32G431 (Zero-Cross PID) ──► MOC3063SR2M ─┘
   └──► Mean Well IRM-20-24 (24 V / 0.83 A)
           ├──► BSC070N10NS5 (PWM + Shunt/Tach) ──► 24 V Brushless Blower
           └──► TPS54331 (5 V) ─► AMS1117 / LP5907 (3.3 V D/A)
═══════════════ 6.4 mm Isolation Slot ═════════════════════════════════════════════════
Wand K-TC ──► MAX31856MUD+T (SPI, CJC, Fault Detect) ──┐
Blower I/S & Reed ──► OPA2188 + LM393 HW Interlock ─────┼─► STM32G431CBT6
                                                        ├── I2C ─► M24C64 (PID + Cal)
                                                        ├── 2x15 ─► ST7796S 3.5" + 2x EC11
                                                        └── ISO7741 + CH343P ─► USB-C
```

- **Why `IRM-20-24` (`$6.39`, `5,171` stock on LCSC) instead of `IRM-10-12`:** standard `858D` hot air wands use a **`24 V`** brushless turbine blower (`~0.3–0.5 A` peak = `~12 W`). `IRM-20-24` (`52.4 × 27.2 mm`) supplies `24 V` directly to the fan (`SS510` flyback diode!) and steps down to `5 V / 3.3 V` via `TPS54331`.
- **Why hardware blower-current interlock (`LM393` + `HF115F`):** the single most dangerous failure mode of a hot air gun is a stalled fan while the `600 W` heater stays powered (melts the plastic handle and starts a fire in `< 15 s`). Sensing actual blower current via `OPA2188` + `LM393` guarantees the `HF115F` contactor opens even if a fan wire breaks!
- **Why `MAX31856MUD+T` + `BTA24-600B` + `H11AA1M`:** 100% identical heater-controller block as `hot_plate/`, cutting schematic and firmware effort in half.

## Enclosure & Mechanical
- **Rework Dock placement (`2026-11-26`, `../FRAME.md`):** stays outside the 3U measurement mainframe in the dedicated right-hand **Rework Dock**, fed from the frame's switched **`REWORK` mains outlet (`IEC C13`, 10 A — dropped by E-Stop, Master Switch, or Rework Kill)**. Retains its own internal hardware blower-loss/cradle/OTP contactor (`HF115F`).
- **Outer shell:** `185 mm (W) × 165 mm (D) × 88 mm (H)` rework dock enclosure (`Front Panel 168 × 72 mm` + `Mainboard 168 × 125 mm`, orange accent ring), with a side-mounted magnetic wand cradle wired to the reed-switch input (`or wand's internal reed switch`).
- **Wand connector:** `8-pin` locking aviation plug (`GX16-8` or `GX20-8` rated `250 V / 5 A`) with separated pin grouping (Pins 1–2: `230 V` Heater, Pin 3: `PE Earth`, Pins 4–5: `24 V` Fan, Pins 6–7: `K-TC`, Pin 8: `Reed`).

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Shared Heater Controller, Blower & Mains
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| thermocouple ADC | **MAX31856MUD+T** | C2653162 | TSSOP-14 | 11165 | $4.12 | 1 | extended |
| blower sense / amp | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 1 | extended |
| HW interlock comp | **LM393DR2G** | C7955 | SOIC-8 | 311556 | $0.06 | 1 | **basic** |
| zero-cross opto-triac | **MOC3063SR2M** | C13411 | SOP-6-2.54 | 4422 | $0.65 | 1 | extended |
| zero-cross AC detect | **H11AA1M** | C416004 | PDIP-6 | 2310 | $0.63 | 1 | extended |
| 24 A / 600 V triac | **BTA24-600B** | C916338 | TO-220AB | 322 | $0.55 | 1 | extended |
| 16 A safety contactor | **HF115F/005-2ZS4** | C9226 | DIP 29×12.7 | 3818 | $3.05 | 1 | extended |
| 24 V / 0.83 A AC-DC | **IRM-20-24** | C194964 | THT 52.4×27.2 | 5171 | $6.39 | 1 | extended |
| blower PWM FET & flyback | **BSC070N10NS5** + **SS510** | C534364 / C65010 | TDSON-8 / SMA | >20k | $0.62 | 1+1 | extended |
| 24→5 V & 3.3 V LDOs | **TPS54331DR**, **AMS1117-3.3**, **LP5907MFX-3.3** | C9865 / C6186 / C5370990 | SOIC / SOT223 / SOT23 | >176k | $0.59 | 3 | basic + ext |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / isolator | **CH343P** / **ISO7741DWR** / **B0505S-1WR3** | C2846043 / C571196 / C497204 | TQFN / SOIC / SIP | >34 | $3.55 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.35 | 1 | extended |
| IO / glue / NTC | **74HC595D**, **SS14/B5819W/BAV99**, **NCP18XH103** | C5947 / C2480 / C8598 / C2500 / C13564 | SO-16 / SMA / 0603 | >255k | ~$0.25 | 8 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×2), **K2-1102SP** (×4), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $6.49 | 1 set | extended |

### External / Mechanical (non-LCSC)
| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 858D wand + nozzles | `858D` `230 V` + `24 V` blower handpiece + `4` nozzles + cradle | AliExpress | ~$15 | 1 | Verify K-TC polarity & PE wire |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch |
| connectors | `GX16-8` / `GX20-8` aviation plug + IEC C14 (`5 A` fuse + switch) | AliExpress / TME | ~$6 | 1 | |

## Who solders what

### JLC (assembly) — ~4 extended types (~$12 fees)
`CH343P`, `XXCEELNANF-25MHZ`, `BSC070N10NS5`, `NCP18XH103F03RB`, plus `basic` (`LM393DR2G`, `AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32G431CBT6`, `MAX31856MUD+T`, `OPA2188`, `M24C64`, `TPS54331`, `ISO7741DWR`, `MOC3063SR2M`, `FH12-40S`, `H11AA1M`, `BTA24-600B`, `HF115F`, `IRM-20-24`, `B0505S`, `EC11` (×2), `2×15` header.

## Cost estimate (`2026-11-25`, full landed Romania budget)

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 2L w/ milled `6.4 mm` isolation slot) + 5× Front Panel (`168×72 mm`, 2L) | 22 | 107 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~4` types × `$3`) | 12 | 59 |
| LCSC BOM (`~$29`/board incl. `IRM-20-24` + `5%` spares) × `2` boards | 62 | 303 |
| Shipping JLC/LCSC → Romania (Global Standard Direct Line) | 20 | 98 |
| EU 2026 low-value import fees (`€3` transitional duty + `€2` EU1 fee × ~2 HS categories; IOSS parcel ≤ €150) | 11 | 54 |
| Courier customs brokerage (`$0` via Global Standard Direct Line + IOSS) | 0 | 0 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 26 | 127 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **163** | **795** |

### 2. External hardware, enclosure & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| `858D` `230 V` heater + `24 V` blower handpiece + `4` nozzles + magnetic cradle (`~$19`) + `3.5"` `ST7796S` TFT (`~$7`) + `GX16-8`/`GX20-8` plug + IEC C14 (`5 A` fuse) (`~$8`) (net) | 34 | 166 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 15 | 73 |
| Romania VAT (`21%` on external hardware + shipping) | 10 | 49 |
| Standard `185×165×88 mm` PETG-CF/ASA 3D-printed shell + side cradle bracket + FR4 front/rear panels + M3 hardware (landed) | 30 | 146 |
| High-temp silicone `230 V` wiring, Triac heatsink, `X2` snubber cap, PE earth ring lugs, solder/flux (landed) | 14 | 68 |
| **Subtotal — External, enclosure & consumables (1 unit landed)** | **103** | **503** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **266** | **243** | **1,298** | 1 working unit + 1 spare assembled Mainboard, 3D-printed shell, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **332** | **303** | **1,620** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |
| **C. Sheet-metal Al enclosure upgrade** | **331** | **302** | **1,615** | Scenario A + `~$65` (`~317 RON`) bent aluminum shell via JLCCNC (5-pc batch amortized, incl. `6%` Al duty + `21%` VAT) |

*Notes:* JLC+LCSC goods (`~$106`) stay **under €150 (~$164)** → eligible for **IOSS** (21% VAT at checkout + €3 EU duty + €2 EU1 fee per HS category, avoiding express courier brokerage). Batching shared parts across the instrument/rework families (Mean Well PSUs from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **low-voltage MCU side** (outside the `>= 6.4 mm` `230 V AC` zone), powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`hot-air-gun.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live nozzle-temperature / airflow-PWM / blower-current telemetry, and **`HTTP REST`** for syncing temperature/airflow presets wirelessly from a PC.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN, coordinating with `hot_plate` for synchronized bottom-preheat + top-air BGA rework logs and shared preset libraries.
- **AI integration (`MCP` / rework guidance):** exposes typed **MCP** tools (`hotair_read_telemetry`, `hotair_set_presets`, `hotair_get_usage_log`, `hotair_emergency_stop`) via PC bridge or `lab_hub`. An AI assistant can recommend nozzle temp/airflow presets per package (`QFN`/`BGA`/`0402`), monitor blower-current degradation (early bearing/stall warning), and log rework thermal exposure. **Hardware safety boundary (mandatory for `230 V AC` heater):** AI can **never ignite the heater remotely** — heating requires the wand to be lifted from the magnetic cradle (`REED_SW`) + local front-panel arming; the hardware blower-loss interlock (`< 50 mA`), `> 520 °C` `LM393` OTP latch, watchdog `HF115F` contactor, and handle thermal fuse remain strictly hardware-enforced.

## Overkill Variant (Pro / High-Budget Spec)
For BGA/QFN rework labs, heavy ground-plane boards, or Quick 861DW / JBC JTSE-class performance beyond the `~$266` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Heater & Airflow** | `550–700 W` 858D wand (`24 V` DC fan in handle) | **`1,000–1,300 W` ceramic core + brushless diaphragm/turbine pump** in base unit (`120 L/min` high-pressure airflow, whisper-quiet, closed-loop mass-airflow sensor) |
| **Temperature Control** | Single K-type TC in wand (`±2 °C`) | **Dual-sensor closed loop** (nozzle K-TC + external PCB witness K-TC) with multi-step programmable BGA top-heater profiles |
| **Ergonomics & Mechanics** | Standard 858D wand + magnetic stand | **Articulated Z-axis rework stand** with quick-change magnetic nozzles (`2–12 mm` + BGA hoods) + integrated vacuum pickup pen |
| **Safety & Switching** | `BTA24-600B` + `HF115F` + blower-loss HW interlock | **Dual-pole safety contactor** + differential pressure/mass-flow sensor interlock + auto-cooldown backup capacitor/rail |
| **UI & Connectivity** | `3.5"` TFT + isolated USB-C + Wi-Fi | `4.3"` IPS + foot-pedal trigger input + synced `hot_plate` preheater link + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$266` | **`~$750–$1,100`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **Wand wire check before powering:** cheap `858D` replacement wands often omit or mis-wire the green/yellow PE ground conductor and vary K-type polarity. Always disassemble the handle once to confirm PE continuity to the metal barrel and thermal fuse presence before connecting `230 V AC`.
- **Test pads:** `24V`, `5V`, `3V3`, `FAN_PWM`, `FAN_CURR`, `REED_SW`, `ZC_PULSE`, `OTP_FAULT`, `WD_HEARTBEAT`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Shared heater controller architecture & Safety Wave 0 interlock defined (`MAX31856` + `BTA24` + `HF115F` + blower-loss HW cutoff)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `31/31` datasheets saved in `datasheets/`
- [x] Cached KiCad library parts generated in `lib/`

Next:
- [ ] Buy `858D` replacement wand and verify internal wiring (PE, K-TC, blower current, reed switch)
- [ ] Hierarchical schematic sheets (reusing `mains_triac_otp` and `thermocouple_afe` from `hot_plate/`)
- [ ] Complete `easyeda2kicad` for remaining rework LCSC IDs

## Schematic
`hot_air_gun.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0:** PE continuity `< 0.1 Ω` from IEC C14 to wand metal nozzle; `>= 6.4 mm` clearance on `230 V` mains zone.
2. **Blower-loss hardware interlock:** unplug or stall the `24 V` fan while commanding `350 °C` — verify `HF115F` cuts heater AC Live within `< 50 ms` purely in hardware (`LM393`).
3. **Cradle cooldown & PID accuracy:** verify `100%` blower cooldown when wand returns to cradle (`< 80 °C` shutoff) and `±3 °C` stability across `20–100%` airflow using an external K-type probe at the nozzle.

## Resources
- Datasheets: `datasheets/` (all 31 LCSC parts)
- Shared heater controller design notes: `../PROJECTS.md`
- Repo: https://github.com/stefanVanadium/hot-air-gun

## KiCad libraries
- `lib/hot_air_gun.kicad_sym` + `lib/hot_air_gun.pretty` + `lib/hot_air_gun.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/hot_air_gun --project-relative`
