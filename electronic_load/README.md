# electronic-load

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Load](https://img.shields.io/badge/Load-0--60V%20%2F%2015A%20(150W)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A programmable `0–60 V / 0–15 A / 150 W` DC electronic load with three independent zero-drift linear MOSFET loops, 4-wire remote sense, `10 kHz` transient pulsing, battery discharge analysis, and `M24C64` EEPROM calibration — a `3U × 21 HP` plug-in module of the [Open Lab Frame](../FRAME.md) (`+48 V` SELV backplane, no mains parts in the module).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Pre-frame concept render (v0.1 standalone desktop shell), superseded by <a href="../FRAME.md">FRAME.md</a>. A render of the 3U module is pending.</sub></p>

## Highlights

- **0–60 V / 0–15 A / 150 W continuous** (`200 W` brief peak) on a cooled CPU heatsink
- **Balanced 3-FET linear bank**: `3× IRFP260N` (`TO-247`), each with its own `OPA2188` zero-drift op-amp and `50 mΩ` Kelvin shunt (no thermal runaway)
- **CC / CV / CR / CP + 10 kHz Transient Pulse + Battery Capacity mode** (`mAh` / `Wh` + cutoff)
- **24-bit precision + 4-wire Kelvin sense**: `ADS1256` + `DAC80502` + `REF5025` + `M24C64` EEPROM calibration
- **Active reverse-polarity & enable protection**: `4× BSC070N10NS5` back-to-back FETs (sinks down to `< 0.5 V` at `15 A` without diode losses)
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys, isolated USB-C SCPI (`ISO7741` + `CH343P`)
- **Plug-and-play PC / laptop / server telemetry**: galvanically isolated (`ISO7741`, `5 kVrms`) USB 2.0 over the frame backplane to `lab_hub`, driverless on Linux, macOS and Windows (CDC-ACM, SCPI + CSV/JSON streaming); USB-C directly when the module runs alone in a 1-slot sleeve

## How it works

```
DUT +/- ─► Back-to-back FETs ─► 3x [IRFP260N + 50mΩ + OPA2188] ─► Star GND
DUT +S/-S ─► OPA2188 Diff ──► ADS1256 (24-bit) ──► STM32G431 ──► 3.5" TFT & Isolated USB-C
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and stability/calibration tests are in **[electronic_load.md](electronic_load.md)**.

## Specs (planned)

| | |
|---|---|
| Input range | `0.5–60.0 V`, `0.000–15.000 A`, `150 W` continuous |
| Modes | `CC`, `CV`, `CR`, `CP`, `Pulse (<= 10 kHz)`, `Battery Discharge` |
| Precision | `DAC80502` (16-bit), `ADS1256` (24-bit), `REF5025`, `4-wire` sense |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys |
| Calibration & PC | `M24C64` EEPROM (`CRC32`), isolated USB-C SCPI (`ISO7741` + `B0505S`) |
| Power input | frame `+48 V` backplane → isolated Mean Well `SKM30C-12` (`25 W`); the `150 W` it sinks comes from the DUT |
| Host / PC link | Isolated USB 2.0 (`CH343P` + `ISO7741`, `5 kVrms`) over the `DIN 41612` type F backplane to `lab_hub`, or USB-C when used alone in a 1-slot sleeve; driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost | `~$466` (`~€426` / `~2,274 RON`) landed in RO; `~$583` (`~€532`) w/ `25%` re-spin buffer; the shared frame is costed in [FRAME.md](../FRAME.md) — see [electronic_load.md](electronic_load.md#cost-estimate-2026-11-28-open-lab-frame-module-full-landed-romania-budget) |

## Repo layout

```
electronic_load.md          project documentation (start here)
electronic_load.kicad_*     KiCad 10 project
code.md                     firmware limits & calibration
lib/                        symbols, footprints, 3D models
datasheets/                 datasheets for all 31 chosen parts
electronic_load.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] `3U × 21 HP` front panel & heatsink layout
- [ ] Schematic & 4-layer 2 oz PCB
- [ ] Firmware & EEPROM calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
