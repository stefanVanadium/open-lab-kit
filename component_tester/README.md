# component-tester

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Tracer](https://img.shields.io/badge/Curve%20Tracer-%C2%B124V%20%2B%20LCR-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A **2D Semiconductor Curve Tracer** (`±24 V / ±600 mA` live $I_C\text{-}V_{CE}$ & $I_D\text{-}V_{DS}$ curve families) with **auto-pinout identification** and a **`100 Hz – 100 kHz` LCR/ESR bridge** — built as a `3U × 21 HP` Eurocard plug-in module for the [Open Lab Frame](../FRAME.md).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Pre-frame concept render" width="680">
</p>
<p align="center"><sub>Pre-frame concept render (superseded by <a href="../FRAME.md">FRAME.md</a>); new render pending.</sub></p>

## Highlights

- **Real 2D Curve Tracer**: sweeps Collector/Drain (`±24 V`, up to `±600 mA` pulsed) and steps Base/Gate (`±15 V` / `1 µA–20 mA`) to plot full semiconductor curve families on screen
- **Auto-Pinout Detection**: `2× ADG1414` switch matrix + `G6K-2F-Y` relays identify BJT, MOSFET, JFET, IGBT, Diode, Zener (`<= 24 V`), and Triac/SCR in any orientation
- **LCR / ESR Meter (`100 Hz – 100 kHz`)**: `OPA4192` auto-balancing bridge + dual `12-bit` synchronous ADC sampling (`0.1% TCR5` references)
- **Floating isolated `±24 V` supply**: `2× Mean Well MDS15C-24` (from the frame's `+48 V` SELV backplane via `DIN 41612 F`) + `OPA454`/`LM1875T` linear sweep stage; no `230 V` parts inside the module
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys, `M24C64` calibration EEPROM, isolated USB-C CSV export
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly or via the shared `lab_hub`

## How it works

```
DAC80502 ─► OPA454/LM1875T (±24 V Sweep) ─► Shunt Bank ─► G6K/ADG1414 Matrix ─► DUT (ZIF + Jacks)
STM32 DAC (100Hz-100kHz) ─► OPA4192 LCR Bridge ─────────┘          │
                                                           ADS1256 + STM32G431 ─► 3.5" TFT & USB-C
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration procedures are in **[component_tester.md](component_tester.md)**.

## Specs (planned)

| | |
|---|---|
| Sweep range | `±24 V` Collector/Drain (`±600 mA` pulsed), `±15 V` / `20 mA` Base/Gate steps |
| LCR / ESR | `100 Hz`, `1 kHz`, `10 kHz`, `100 kHz` auto-balancing I-V bridge |
| Precision | `DAC80502` (16-bit), `ADS1256` (24-bit), `REF5025`, `0.1% TCR5` refs |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `6` keys, 3-pin ZIF + jacks |
| Form factor & Power | `3U × 21 HP` Eurocard (`100 × 160 mm` Mainboard), `+48 V` SELV via `DIN 41612 F` (`Harting 09061486901`), `2× Mean Well MDS15C-24` (30 W isolated `±24 V`), no `230 V` parts |
| Calibration & Isolation | `M24C64` cal + slot ID EEPROMs, floating DUT terminals (`2× MDS15C-24` + `ISO7741DWR` `5 kVrms` barrier) |
| Host / PC link | Backplane isolated USB 2.0 to `lab_hub` (`DIN 41612 F`) or standalone USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost (`2026-11-28`) | `~$497` (`~€454` / `~2,425 RON`) landed in RO; `~$621` (`~€568`) w/ `25%` re-spin buffer (frame priced separately in [FRAME.md](../FRAME.md)) — see [component_tester.md](component_tester.md#cost-estimate-2026-11-28-open-lab-frame-module-landed-romania) |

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
- [ ] `3U × 21 HP` front panel & ZIF front fixture (`../FRAME.md`)
- [ ] Schematic & 4-layer PCB
- [ ] Firmware & LCR/curve calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
