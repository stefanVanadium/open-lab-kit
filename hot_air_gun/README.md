# hot-air-gun

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Rework](https://img.shields.io/badge/Hot%20Air-650W%20Closed--Loop-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A closed-loop **Hot Air SMD Rework Station** (`100–500 °C`, `550–700 W`, PWM `24 V` blower, magnetic cradle cooldown) built on the **shared heater controller core** with hardware blower-loss and over-temperature interlocks.

Not a bus module: it has its own mains heater and is not on the `+48 V` bus. Decision (2026-12-10): it becomes part of one 3-in-1 rework station module with the shared heater core and one mains inlet; this folder stays as it is until that sprint (ROADMAP.md, Order #9, §9). It may join CAN-FD later for logging, without power. See [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md) and [ROADMAP.md](../ROADMAP.md).

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 165 × 88 mm station, GX16-8 socket, side magnetic cradle & stylized 858D wand). Not final.</sub></p>

## Highlights

- **Shared heater controller core**: reuses `STM32G431` + `MAX31856` + `H11AA1` + `MOC3063` + `BTA24-600B` + PID/EEPROM stack from `hot_plate/`
- **Hardware blower-loss & cradle interlock**: `LM393` monitors `24 V` fan current + cradle reed switch and drops the `HF115F` `16 A` safety relay if airflow stalls or the wand is docked
- **Gain-scheduled zero-cross PID**: adjusts PID gains automatically with airflow (`1–100%` PWM) for tight `±2 °C` stability
- **Auto-cooldown**: `100%` fan blast when docked until nozzle drops below `80 °C`
- **Shared bench UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11` encoders (`Temp` & `Air`), `3` presets, isolated USB-C telemetry
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly

## How it works

```
230 V AC ─ IEC C14 ─► HF115F (16A Interlock) ─► BTA24-600B ─► 858D Heater (550-700W)
                  └─► IRM-20-24 (24V) ─► BSC070N10NS5 PWM ─► Brushless Blower
Wand K-TC ─► MAX31856 ─► STM32G431 (Zero-Cross PID + Air Compensation) ─► 3.5" TFT
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and safety tests are in **[hot_air_gun.md](hot_air_gun.md)**.

## Specs (planned)

| | |
|---|---|
| Temperature / Power | `100–500 °C`, `550–700 W` (`858D` `230 V AC` wand + `24 V` blower) |
| Safety interlock | `HF115F` `16 A` relay gated by hardware `LM393` blower-current + OTP + watchdog |
| Sensing & Control | `MAX31856` K-type, `H11AA1` zero-cross, `BSC070N10NS5` `24 V` fan PWM |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `4` keys |
| Calibration & PC | `M24C64` EEPROM, isolated USB-C telemetry |
| Host / PC link | Isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) for any PC, laptop or server |
| Est. prototype cost | `~$266` (`~€243` / `~1,298 RON`) landed in RO; `~$332` (`~€303`) w/ `25%` re-spin buffer — see [hot_air_gun.md](hot_air_gun.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
hot_air_gun.md          project documentation (start here)
hot_air_gun.kicad_*     KiCad 10 project
code.md                 firmware limits & cooldown state machine
lib/                    symbols, footprints, 3D models
datasheets/             datasheets for all 31 chosen parts
hot_air_gun.tex         printable writeup
```

## Status

- [x] Shared heater controller architecture & BOM v1 (`2026-11-19`)
- [x] Datasheets (`datasheets/`) & cached libraries (`lib/`)
- [ ] Verify `858D` handpiece wiring & PE earth
- [ ] Schematic & 2-layer PCB
- [ ] Firmware & airflow-scheduled PID tuning

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
