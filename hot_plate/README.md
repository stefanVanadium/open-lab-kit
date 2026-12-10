# hot-plate

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Reflow](https://img.shields.io/badge/Reflow-550W%20Hot%20Plate-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A `550 W` `150 × 150 mm` SMD reflow hot plate with programmable `Sn63 / SAC305 / SnBi` thermal profiles, zero-cross PID control, and multi-layer hardware over-temperature safety — built around the **shared heater controller core**.

Not a bus module: it has its own mains heater and is not on the `+48 V` bus. Decision (2026-12-10): it becomes part of one 3-in-1 rework station module with the shared heater core and one mains inlet; this folder stays as it is until that sprint (ROADMAP.md, Order #9, §9). It may join CAN-FD later for logging, without power. See [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md) and [ROADMAP.md](../ROADMAP.md).

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 215 × 68 mm base, 150×150 mm aluminum hot plate on ceramic standoffs, stainless baffle, 3.5" TFT). Not final.</sub></p>

## Highlights

- **Shared heater controller core**: reuses `STM32G431` + `MAX31856` + `H11AA1` + `MOC3063` + `BTA24-600B` + PID/EEPROM stack across the rework family
- **Hardware-enforced Safety Wave 0**: `300 °C` physical thermal fuse, `HF115F` `16 A` safety contactor driven by independent `LM393` redundant OTP + MCU watchdog charge pump, and PE-bonded plate
- **Zero-EMI burst-fire PID**: `H11AA1` zero-cross synchronization + Bresenham half-cycle control
- **Live reflow profile display**: `3.5"` `480×320` IPS TFT (`ST7796S`) plotting target vs real-time curve, `EC11` encoder, isolated USB-C logging
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly

## How it works

```
230 V AC ─ IEC C14 ─► HF115F (16A OTP Relay) ─► 300°C Thermal Fuse ─► BTA24-600B ─► 550W Plate
Primary K-TC ──► MAX31856 ──► STM32G431 (Zero-Cross PID) ──► MOC3063 ─┘
Secondary TC ──► OPA2188  ──► LM393 Hardware OTP Cutoff ─────┘
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and safety/reflow tests are in **[hot_plate.md](hot_plate.md)**.

## Specs (planned)

| | |
|---|---|
| Plate & Power | `150 × 150 × 10 mm` 6061 aluminum, `550 W` `230 V AC`, `0–280 °C` |
| Sensing & Safety | `MAX31856` K-type + redundant `LM393` hardware OTP + `16 A` `HF115F` + `300 °C` fuse |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `EC11` encoder, `4` keys |
| Calibration & PC | `M24C64` EEPROM (PID/profiles), isolated USB-C telemetry |
| Host / PC link | Isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) for any PC, laptop or server |
| Est. prototype cost | `~$283` (`~€259` / `~1,381 RON`) landed in RO; `~$354` (`~€324`) w/ `25%` re-spin buffer — see [hot_plate.md](hot_plate.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
hot_plate.md          project documentation (start here)
hot_plate.kicad_*     KiCad 10 project
code.md               firmware limits & hardware watchdog
lib/                  symbols, footprints, 3D models
enclosure/            build123d v0.1 CAD, STEP & concept renders
datasheets/           datasheets for chosen parts
hot_plate.tex         printable writeup
```

## Status

- [x] Shared heater controller architecture & BOM v1 (`2026-11-19`)
- [x] Datasheets (`datasheets/`) & cached libraries (`lib/`)
- [ ] Safety Wave 0 & dual-sensor OTP validation
- [ ] Schematic & 2-layer PCB
- [ ] Firmware & PID profile tuning

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
