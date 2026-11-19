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
- **Outer shell:** `185 mm (W) × 165 mm (D) × 88 mm (H)` shared angled bench shell (`Front Panel 168 × 72 mm` + `Mainboard 168 × 125 mm`), with a side-mounted magnetic wand cradle wired to the reed-switch input (`or wand's internal reed switch`).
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

## Cost estimate (`2026-11-19`, to re-check when ordering)

LCSC/JLC board parts per unit (qty 1–9): **~$29**

Prototype batch (5× 2-layer Mainboards, 2 assembled at JLC; 5× 2-layer Front Panel bare):
| What | ~$ |
|---|---|
| 2-layer Mainboard ×5 + 2-layer Front Panel ×5 | 18 |
| PCBA setup + stencil | 10 |
| extended fees (~4 × $3) | 12 |
| LCSC parts for 2 boards | 58 |
| shipping to RO | 15 |
| VAT 21% | 24 |
| **total (PCBs + PCBA + LCSC)** | **~137 (~630 lei)** |

External per unit: `858D` wand/nozzles/cradle (~$15), 3.5" IPS TFT (~$7), GX16-8/IEC C14 (~$6) = **~$28 (~129 lei)**.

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
