# soldering-iron

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Iron](https://img.shields.io/badge/Soldering-C245%20%2F%20T12%20(150W)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A `150 W` **JBC C245 / Hakko T12 cartridge soldering station** (`150–450 °C`, `~2.5 s` heat-up, `24 V` SELV mains + `140 W` USB-C PD 3.1 field input, stand sleep, and `1 MΩ` ESD tip ground) — sharing the **unified PID/EEPROM heater controller core** with `hot_plate/` and `hot_air_gun/`.

Not a bus module: it has its own mains heater and is not on the `+48 V` bus. Decision (2026-12-10): it becomes part of one 3-in-1 rework station module with the shared heater core and one mains inlet; this folder stays as it is until that sprint (ROADMAP.md, Order #9, §9). It may join CAN-FD later for logging, without power. See [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md) and [ROADMAP.md](../ROADMAP.md).

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 165 × 88 mm station, GX12-5 + sleep/ESD jacks, compact stand & stylized C245 iron). Not final.</sub></p>

## Highlights

- **Supports JBC C245 (`130 W`) & Hakko T12 (`72 W`)**: fast `2.5 s` heat-up with per-cartridge PID and thermocouple profiles in `M24C64` EEPROM
- **Dual power input**: `230 V AC` via `Mean Well LRS-150-24` on the bench, or `28 V / 5 A (140 W)` USB-C PD 3.1 (`AP33772S`) in the field
- **Clean series-TC blanking**: `OPA2188` + `ADS1220` (`24-bit` + CJC) samples tip temperature during the `2 ms` heater-OFF window
- **Hardware protection**: `INA240A1` + `LM393` `< 5 µs` shorted-tip trip, hot-swap cartridge detection, stand sleep (`180 °C`), and `1 MΩ` ESD-safe PE tip ground
- **Shared bench UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `EC11` encoder, `3` quick presets (`300/350/400 °C`), isolated USB-C telemetry
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly

## How it works

```
230 V AC ─► LRS-150-24 (24V) ─┬─► LM5109 + 2x BSC070N10NS5 ─► 5mΩ Shunt ─► GX12-5 (C245/T12)
USB-C PD ─► AP33772S (28V) ───┘        ▲ (2ms OFF window)                       │
                                    INA240A1 + LM393 OCP       OPA2188 ─► ADS1220 ─► STM32G431
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration tests are in **[soldering_iron.md](soldering_iron.md)**.

## Specs (planned)

| | |
|---|---|
| Cartridges & Power | JBC `C245` (`130 W`) & Hakko `T12` (`72 W`), `150–450 °C` |
| Power Inputs | `230 V AC` (`Mean Well LRS-150-24`) or USB-C PD 3.1 (`28 V / 140 W` via `AP33772S`) |
| Sensing & Protection | `OPA2188` + `ADS1220` (24-bit), `INA240A1` + `LM393` `< 5 µs` OCP, `1 MΩ` ESD ground |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `EC11` encoder, `4` keys |
| Calibration & PC | `M24C64` EEPROM, isolated USB-C telemetry |
| Host / PC link | Isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) for any PC, laptop or server |
| Est. prototype cost | `~$326` (`~€298` / `~1,591 RON`) landed in RO; `~$408` (`~€373`) w/ `25%` re-spin buffer — see [soldering_iron.md](soldering_iron.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
soldering_iron.md          project documentation (start here)
soldering_iron.kicad_*     KiCad 10 project
code.md                    firmware limits & TC blanking window
lib/                       symbols, footprints, 3D models
datasheets/                datasheets for all 31 chosen parts
soldering_iron.tex         printable writeup
```

## Status

- [x] Shared heater controller architecture & BOM v1 (`2026-11-19`)
- [x] Datasheets (`datasheets/`) & cached libraries (`lib/`)
- [ ] Verify `C245` handpiece connector & cold resistance
- [ ] Schematic & 4-layer PCB
- [ ] Firmware & tip temperature calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
