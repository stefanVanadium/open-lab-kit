# Soldering Iron

Author: Stefan Jipa

## Goal
A `150 W` precision **JBC C245 / Hakko T12 cartridge soldering station** (`150–450 °C`, `~2–3 s` heat-up, `24 V` DC SELV isolated, optional `140 W` USB-C PD 3.1 field input, stand sleep detection, and `1 MΩ` ESD tip grounding), sharing the **unified PID/EEPROM heater controller core** with `hot_plate/` and `hot_air_gun/`.

## Requirements
- **Cartridge support:** dual-profile support for **JBC C245** (`~2.5 Ω` heater, `130 W` peak at `24 V`, separate or 3-wire TC/heater) and **Hakko T12** (`~8 Ω` heater, `72 W` at `24 V`, series thermocouple in heater), selected via front connector ID pin or menu (`2026-11-19`)
- **Power supply (`230 V AC` + portable USB-C PD):**
  - Primary bench mode: rear IEC C14 fused/switched inlet + PE earth → internal **Mean Well LRS-150-24** (`24 V / 6.5 A`, `156 W` isolated SELV)
  - Secondary field mode: rear `USB-C PD 3.1` sink (`AP33772SDKZ-13-FA02`, up to `28 V / 5 A = 140 W` EPR) ORed via ideal-diode FETs (`BSC070N10NS5`) so the station also works off `powerbank/`!
- **Shared heater controller core (`PROJECTS.md`):** reuses `STM32G431CBT6` + PID/profile state machine + `M24C64` EEPROM calibration + `ST7796S 3.5"` + `EC11` + isolated USB-C telemetry from `hot_plate/` & `hot_air_gun/`
- **Precision tip sensing & fast protection:**
  - High-side synchronous driver (`LM5109BMAX` + `2× BSC070N10NS5` + `SS510`) with `INA240A1PWR` + `5 mΩ` shunt (`LR2512-22R005F4`) and **`LM393` hardware over-current trip** (`< 5 µs` shutoff on shorted cartridge!)
  - Zero-drift thermocouple amplifier (`OPA2188AIDR` + `BAV99` input clamp + `ADS1220IPWR` `24-bit` ADC with internal cold-junction temp sensor), sampled cleanly inside a `2 ms` heater-OFF blanking window every `20 ms`
- **ESD & Safety Wave 0 (`2026-11-19`):**
  - Tip earth (`GND_EARTH`) tied to IEC PE through a **`1 MΩ` (`0.5 W`) ESD-safe resistor** (zero mains/ground short hazard when touching live low-voltage boards, while bleeding static cleanly)
  - Stand cradle sleep sense (`TIP_SLEEP` pull-up) drops setpoint to `180 °C` immediately on docking, auto-off after configurable idle timeout
  - Hardware watchdog / `LM393` latch cuts high-side MOSFET if tip > `470 °C` or thermocouple opens (`no runaway heater`)
- **UI & calibration:** shared **3.5" 480×320 IPS TFT (`ST7796S`)** (large tip temp, live `W` bargraph, `3` preset buttons `300/350/400 °C`), `EC11` encoder, `4` keys, per-cartridge `M24C64` calibration
- **Host connectivity (PC / laptop / server)**: galvanically isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`) works plug-and-play (USB-C or USB-A cable, driverless CDC-ACM on Linux/macOS/Windows) exposing `SCPI` control and live `JSON`/`CSV` data readout directly to any computer/server or aggregated via the upcoming `lab_hub`.

## Architecture

```
230 V AC ─ IEC C14 ─► Mean Well LRS-150-24 (24 V / 6.5 A) ─┬─► ORing FETs ─► 24–28 V HEATER BUS
USB-C PD (140W) ────► AP33772SDKZ (28V/5A Sink) ───────────┘
   ├──► LM5109BMAX + 2x BSC070N10NS5 (High-Side Switch) ─► 5 mΩ Shunt ─► GX12-5 Handpiece
   │       ▲ (Hardware AND: LM393 Over-Current <15A AND MCU Watchdog)          │
   │       └─► INA240A1PWR ──► LM393 Trip + STM32 ADC                           ├─ Heater / TC
   └──► TPS54331 (5 V) ─► AMS1117 / LP5907 (3.3 V D/A)                          └─ 1MΩ ─► PE Earth

Cartridge TC (2 ms Off-Window) ─► BAV99 Clamp ─► OPA2188 ─► ADS1220 (24-bit + CJC) ─► STM32G431CBT6
Stand Sleep Pin + ID Pin ───────────────────────────────────────────────────────────►   ├── I2C ─► M24C64
                                                                                        ├── 2x15 ─► ST7796S 3.5" + EC11
                                                                                        └── ISO7741 + CH343P ─► USB-C
```

- **Why `C245` + `T12` with `24 V` DC (`LRS-150-24`) + `AP33772S` PD:** `C245` cartridges reach `350 °C` in `~2.5 seconds` thanks to `~2.5 Ω` heater resistance (`~130 W` peak at `24 V`, `~9.6 A` peak pulse). Using `24 V` DC SELV (instead of raw `24 V AC` transformer + triac) enables clean PWM blanking, sub-`5 µs` `INA240` short-circuit protection, and dual-power operation off a `140 W` USB-C PD charger or `powerbank/`!
- **Why `ADS1220` (`24-bit`, internal temp sensor) + `OPA2188` (`55 µV` max offset) instead of `MAX31856`:** on a `T12` cartridge, the thermocouple sits **in series** with the `24 V` heater wire, so the sense node jumps between `+24 V` (heater ON) and `~4–12 mV` (heater OFF). `MAX31856` cannot tolerate `+24 V` on `T+`; an `OPA2188` + `BAV99` diode clamp survives `24 V` switching effortlessly and recovers within `< 200 µs`!
- **Why `1 MΩ` PE soft-grounding on the tip:** matches ESD workstation standards (`ANSI/ESD S20.20`) — drains static charges without risking a short if you solder on an unpowered-yet-capacitive circuit.

## Enclosure & Mechanical
- **Rework Dock placement (`2026-11-26`, `../FRAME.md`):** stays outside the 3U measurement mainframe in the dedicated right-hand **Rework Dock**, fed from the frame's switched **`REWORK` mains outlet (`IEC C13`, 10 A — dropped by E-Stop, Master Switch, or Rework Kill)** when on bench AC (while retaining standalone `140 W` USB-C PD portable mode).
- **Outer shell:** `185 mm (W) × 165 mm (D) × 88 mm (H)` rework dock enclosure (`LRS-150-24` is `159 × 97 × 30 mm`, orange accent ring).
- **Front Panel (`168 × 72 mm`):** `3.5"` `480×320` IPS TFT, `1× EC11` encoder + `4` keys (`P1 300°C`, `P2 350°C`, `P3 400°C`, `MENU/BOOST`), front `GX12-5` / `GX16-6` handpiece socket + `3.5 mm` stand sleep jack + `4 mm` ESD ground banana jack.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Power Driver, PD Input & Tip Sense
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| high-side gate driver | **LM5109BMAX/NOPB** | C116862 | SOIC-8 | 13240 | $0.86 | 1 | extended |
| heater / ORing FETs | **BSC070N10NS5** | C534364 | TDSON-8 (5×6) | 20466 | $0.57 | 4 | extended |
| current shunt (`5 mΩ`) | **LR2512-22R005F4** | C108931 | 2512 | 18806 | $0.13 | 1 | extended |
| fast current amp | **INA240A1PWR** | C93965 | TSSOP-8 | 4043 | $3.17 | 1 | extended |
| HW over-current comp | **LM393DR2G** | C7955 | SOIC-8 | 311556 | $0.06 | 1 | **basic** |
| zero-drift TC amp | **OPA2188AIDR** | C17271 | SOIC-8 | 39831 | $0.96 | 1 | extended |
| 24-bit ADC (+ CJC) | **ADS1220IPWR** | C48263 | TSSOP-16 | 13000 | $2.49 | 1 | extended |
| 2.5 V ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| USB-C PD 3.1 sink | **AP33772SDKZ-13-FA02** | C50341643 | W-QFN4040-24 | 88 | $0.96 | 1 | extended |
| flyback / clamp | **SS510** | C65010 | SMA | 227882 | $0.05 | 2 | extended |
| 24→5 V & 3.3 V LDOs | **TPS54331DR**, **AMS1117-3.3**, **LP5907MFX-3.3** | C9865 / C6186 / C5370990 | SOIC / SOT223 / SOT23 | >176k | $0.59 | 3 | basic + ext |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART / isolator | **CH343P** / **ISO7741DWR** / **B0505S-1WR3** | C2846043 / C571196 / C497204 | TQFN / SOIC / SIP | >34 | $3.55 | 1 | extended |
| USB-C (SCPI + PD) / ESD | **TYPE-C-31-M-12** (×2) + **USBLC6-2SC6** | C165948 / C7519 | SMD / SOT-23-6 | >30k | $0.54 | 2+1 | extended |
| IO / glue / NTC | **74HC595D**, **SS14/B5819W/BAV99**, **NCP18XH103** | C5947 / C2480 / C8598 / C2500 / C13564 | SO-16 / SMA / 0603 | >255k | ~$0.25 | 8 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×1), **K2-1102SP** (×4), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $4.17 | 1 set | extended |

### External / Mechanical (non-LCSC)
| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 24 V / 6.5 A AC-DC | **Mean Well LRS-150-24** | TME / DigiKey | ~$15 | 1 | `159 × 97 × 30 mm` |
| handle + stand + tips | JBC `C245` handle + `3` cartridges + metal sleep stand | AliExpress | ~$30 | 1 | Or `T12` handle (~$12) |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch |
| connectors | `GX12-5` / `GX16-6` socket, `3.5 mm` sleep jack, `4 mm` ESD jack, IEC C14 | AliExpress / TME | ~$6 | 1 | |

## Who solders what

### JLC (assembly) — ~6 extended types (~$18 fees)
`BSC070N10NS5` (×4), `LR2512-22R005F4`, `AP33772SDKZ-13-FA02`, `CH343P`, `XXCEELNANF-25MHZ`, `NCP18XH103F03RB`, plus `basic` (`LM393DR2G`, `AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, passives).

### Me (iron + flux)
`STM32G431CBT6`, `ADS1220IPWR` (TSSOP-16), `INA240A1PWR` (TSSOP-8), `LM5109BMAX`, `OPA2188`, `REF5025`, `M24C64`, `TPS54331`, `ISO7741DWR`, `FH12-40S`, `TYPE-C-31-M-12`, `B0505S`, `EC11`, `2×15` header.

## Cost estimate (`2026-11-25`, full landed Romania budget)

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `1 oz`) + 5× Front Panel (`168×72 mm`, 2L) | 40 | 195 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~6` types × `$3`) | 18 | 88 |
| LCSC BOM (`~$27`/board + `5%` passives/attrition spares) × `2` boards | 58 | 283 |
| Shipping JLC/LCSC → Romania (Global Standard Direct Line) | 22 | 107 |
| EU 2026 low-value import fees (`€3` transitional duty + `€2` EU1 fee × ~2 HS categories; IOSS parcel ≤ €150) | 11 | 54 |
| Courier customs brokerage (`$0` via Global Standard Direct Line + IOSS) | 0 | 0 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 31 | 151 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **190** | **927** |

### 2. External hardware, enclosure & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Mean Well `LRS-150-24` (`~$17`) + JBC `C245` handle + `3` aftermarket cartridges + metal sleep stand (`~$32`; optional genuine JBC tip `+$35`/ea) + `3.5"` `ST7796S` TFT (`~$7`) + `GX16-6`, `3.5 mm` sleep jack, `4 mm` ESD jack, IEC C14 (`~$6`) (net) | 62 | 303 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 16 | 78 |
| Standard `185×165×88 mm` PETG-CF/ASA 3D-printed shell + matte FR4 front/rear panels + M3 brass inserts/standoffs/feet (landed) | 28 | 137 |
| Silicone heater cable, brass wool sponge, `1 MΩ / 0.5 W` ESD resistor, PE earth lugs, solder/flux (landed) | 14 | 68 |
| **Subtotal — External, enclosure & consumables (1 unit landed)** | **136** | **664** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **326** | **298** | **1,591** | 1 working unit + 1 spare assembled Mainboard, 3D-printed shell, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **408** | **373** | **1,991** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |
| **C. Sheet-metal Al enclosure upgrade** | **391** | **357** | **1,908** | Scenario A + `~$65` (`~317 RON`) bent aluminum shell via JLCCNC (5-pc batch amortized, incl. `6%` Al duty + `21%` VAT) |

*Notes:* JLC+LCSC goods (`~$126`) stay **under €150 (~$164)** → eligible for **IOSS** (21% VAT at checkout + €3 EU duty + €2 EU1 fee per HS category, avoiding express courier brokerage). Using `T12` handle instead of `C245` saves `~$18`. Batching shared parts across the instrument/rework families (Mean Well PSUs from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds an **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out) and linked to `STM32G431` via UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`soldering-iron.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live tip-temperature / wattage / PID-duty telemetry, and **`HTTP REST`** for syncing tip calibration tables (`C245`/`C210`/`T12`) and temperature presets wirelessly from a PC.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C or Wi-Fi LAN, unifying presets, sleep/standby timeouts, and fume-extractor auto-triggering across the entire rework station (`soldering_iron` + `hot_plate` + `hot_air_gun`).
- **AI integration (`MCP` / tip diagnostics):** exposes typed **MCP** tools (`iron_read_telemetry`, `iron_list_tips`, `iron_set_presets`, `iron_calibrate_tip`, `iron_standby`) via PC bridge or `lab_hub`. An AI assistant can auto-characterize new cartridges (thermal mass + PID tuning), track tip oxidation/heater resistance drift over time, and suggest optimal temps for lead-free vs. leaded solder on high-copper boards. **Hardware safety boundary:** AI can switch presets or force standby/off, but **cannot remotely wake/heat the iron** without physical handle pickup / front-panel confirmation; the `< 5 µs` `LM393` `14 A` short-circuit trip and `1 MΩ` PE ESD ground remain strictly hardware-enforced.

## Overkill Variant (Pro / High-Budget Spec)
For micro-soldering (`0201`/BGA), heavy ground-plane rework, or JBC DDE / Metcal-class dual-handpiece benches beyond the `~$326` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Channels & Handpieces** | Single `150 W` channel (`C245` / `T12`), `24 V` DC or `140 W` PD | **Dual simultaneous independent channels (`300 W` total)**: **`C245` (`150 W`) + `C210` (`40 W` micro) + `C470` (`250 W` heavy) / hot-tweezers (`PA120`/`HT140`)** with auto-cartridge ID |
| **Power Architecture** | `24 V` DC (`LRS-150-24`) + `140 W` PD 3.1 | **Dual isolated `24 V / 200 W` toroidal / low-leakage medical-grade AC-DC** (`< 10 µA` tip leakage, `< 2 mV` tip-to-PE noise for ultra-sensitive RF/GaAs/MOSFET gates) + **`240 W` USB-C PD 3.1 EPR** portable mode |
| **Sensing & Recovery** | `OPA2188` + `ADS1220` (`2 ms` blanking window) | **Sub-millisecond blanking + `ADS1256` 24-bit** + automatic cold-junction sensor in handle + per-tip 5-point calibration curves in FRAM (`MB85RC64`) |
| **Stand & Accessories** | Passive stand + manual tip swap | **Smart metallic cradle** with instant sleep detect, integrated **one-hand cartridge extractor**, tip cleaner, and automatic `24 V` fume-extractor trigger output |
| **UI & Connectivity** | `3.5"` TFT + isolated USB-C + Wi-Fi | `4.3"` IPS dual-channel graph + LXI Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$326` | **`~$750–$1,100`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **Bootstrap charge pump on `LM5109BMAX`:** because high-side `BSC070N10NS5` stays ON for `18 ms` out of `20 ms` (`90%` duty), add a tiny `BAV99` / `555` / `STM32` timer charge-pump refresh pulse into `LM5109` `HB-HS` (or clamp max duty at `90%` with `2 ms` off-time guaranteed!) — `2 ms` off-time per `20 ms` frame both refreshes the bootstrap capacitor AND serves as the thermocouple reading window!
- **Cartridge short protection (`C245` is only `~2.5 Ω`):** at `28 V` PD, a `2.5 Ω` cartridge draws `11.2 A` peak. Set `LM393` hardware trip at `14 A` (`70 mV` across `5 mΩ` shunt × `20` gain in `INA240A1` = `1.4 V` threshold!) so a shorted tip trips `< 5 µs`, while normal `C245` heating passes smoothly.
- **Test pads:** `24V_MAIN`, `28V_PD`, `5V`, `3V3`, `V_GATE_HS`, `TC_AMP_OUT`, `OCP_TRIP`, `SLEEP_SW`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Shared heater controller architecture & `C245/T12` sensing topology defined
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `31/31` datasheets saved in `datasheets/`
- [x] Cached KiCad library parts generated in `lib/`

Next:
- [ ] Verify exact `C245` handle connector pinout & cartridge cold resistance
- [ ] Safety Wave 0 checklist (`LRS-150-24` mains entry + `1 MΩ` ESD ground)
- [ ] Hierarchical schematic sheets (`mains_pd_input`, `heater_hs_switch`, `tc_sense_blanking`, `mcu_iso`, `front_panel`)

## Schematic
`soldering_iron.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0:** verify `1.0 MΩ` (±5%) between tip metal barrel and IEC C14 PE pin; verify `0 V` AC leakage on tip.
2. **Shorted-cartridge `LM393` trip test:** inject a `1 Ω` test pulse across output and verify `< 10 µs` hardware shutoff on `oscilloscope`.
3. **Tip calibration (`M24C64`):** measure tip temperature with an external tip thermometer (`FG-100` / K-type) at `200 °C`, `300 °C`, `400 °C` for both `C245` and `T12` profiles; store curve coefficients in `M24C64`.

## Resources
- Datasheets: `datasheets/` (all 31 LCSC parts)
- Shared heater controller design notes: `../PROJECTS.md`
- Repo: https://github.com/stefanVanadium/soldering-iron

## KiCad libraries
- `lib/soldering_iron.kicad_sym` + `lib/soldering_iron.pretty` + `lib/soldering_iron.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/soldering_iron --project-relative`
