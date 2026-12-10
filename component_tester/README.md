# component-tester

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Tracer](https://img.shields.io/badge/Curve%20Tracer-%C2%B124V-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A **2D Semiconductor Curve Tracer** (`±24 V / ±600 mA` live $I_C\text{-}V_{CE}$ & $I_D\text{-}V_{DS}$ curve families) with **auto-pinout identification** — built as a standalone 2-unit module (110 × 90 × 230 mm per unit) of the Open Lab Kit (`+48 V` SELV bus, CAN-FD, `ESTOP#`; no mains parts in the module; see [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md)).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the earlier design" width="680">
</p>
<p align="center"><sub>Concept render of the v0.1 standalone desktop shell; a render of the module is pending.</sub></p>

Decision (2026-12-10): the LCR/ESR bridge is removed from this module; the [lcr_meter](../lcr_meter/) module covers it.

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

## Highlights

- **Real 2D Curve Tracer**: sweeps Collector/Drain (`±24 V`, up to `±600 mA` pulsed) and steps Base/Gate (`±15 V` / `1 µA–20 mA`) to plot full semiconductor curve families on screen
- **Auto-Pinout Detection**: `2× ADG1414` switch matrix + `G6K-2F-Y` relays identify BJT, MOSFET, JFET, IGBT, Diode, Zener (`<= 24 V`), and Triac/SCR in any orientation
- **Floating isolated `±24 V` supply**: `2× Mean Well MDS15C-24` (from the `+48 V` SELV bus) + `OPA454`/`LM1875T` linear sweep stage; no `230 V` parts inside the module
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys, `M24C64` calibration EEPROM, isolated USB-C CSV export
- **Plug-and-play PC / laptop / server telemetry**: SCPI + CSV/JSON through the `base` module (CAN-FD on the coupling faces, Ethernet to the PC), or isolated USB-C directly, driverless on Linux, macOS and Windows (CDC-ACM)

## How it works

```
DAC80502 ─► OPA454/LM1875T (±24 V Sweep) ─► Shunt Bank ─► G6K/ADG1414 Matrix ─► DUT (ZIF + Jacks)
                                                            │
                                                           ADS1256 + STM32G431 ─► 3.5" TFT & USB-C
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration procedures are in **[component_tester.md](component_tester.md)**.

## Specs (planned)

| | |
|---|---|
| Sweep range | `±24 V` Collector/Drain (`±600 mA` pulsed), `±15 V` / `20 mA` Base/Gate steps |
| Precision | `DAC80502` (16-bit), `ADS1256` (24-bit), `REF5025` |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys, 3-pin ZIF + jacks |
| Form factor & Power | 2 units wide (`100 × 160 mm` Mainboard), `+48 V` SELV via the coupling faces, `2× Mean Well MDS15C-24` (30 W isolated `±24 V`), no `230 V` parts |
| Calibration & Isolation | `M24C64` cal + ID EEPROMs, floating DUT terminals (`2× MDS15C-24` + `ISO7741DWR` `5 kVrms` barrier) |
| Host / PC link | SCPI over the `base` module (CAN-FD on the faces, Ethernet to the PC) or isolated USB-C (`CH343P` + `ISO7741`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost (`2026-11-28`) | `~$497` (`~€454` / `~2,425 RON`) landed in RO; `~$621` (`~€568`) w/ `25%` re-spin buffer (power module priced separately) — see [component_tester.md](component_tester.md#cost-estimate-2026-11-28-open-lab-frame-module-landed-romania) |

## Repo layout

```
component_tester.md          project documentation (start here)
component_tester.kicad_*     KiCad 10 project
code.md                      firmware limits & safe DUT discharge
lib/                         symbols, footprints, 3D models
datasheets/                  datasheets for all 32 chosen parts
component_tester.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] front panel for the 90 mm module height & ZIF front fixture
- [ ] Schematic & 4-layer PCB
- [ ] Firmware & curve calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
