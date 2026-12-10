# bench-psu

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Power](https://img.shields.io/badge/Output-0--60V%20%2F%2010A%20(350W)-informational)
![Status](https://img.shields.io/badge/status-schematic%20%2B%20simulation%20done-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A serious programmable lab bench power supply (`0–60 V / 0–10 A`, `350 W` max) with a tracking switching pre-regulator, low-ripple linear post-regulator, and an auxiliary `140 W` USB-C PD 3.1 EPR port — a `3U × 21 HP` plug-in module of the [Open Lab Frame](../FRAME.md) (`+48 V` SELV backplane, no mains parts in the module).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Pre-frame concept render (v0.1 standalone desktop shell), superseded by <a href="../FRAME.md">FRAME.md</a>. A render of the 3U module is pending.</sub></p>

## Highlights

- **0–60 V / 0–10 A (350 W power-limited)**: covers `5 V` logic up to `48 V` industrial / `14S` battery packs inside the SELV touch-safe limit
- **Tracking pre-reg + linear post-reg**: `LM5177` 4-switch buck-boost tracks `V_OUT + 2 V` ahead of dual `IPP075N15N3G` linear pass FETs for `<1 mVrms` ripple and crisp CC/CV response
- **Built-in 140 W USB-C PD 3.1 port** (planned, not in the v1 Mainboard schematic): `TPS26750` + `BQ25756` EPR/PPS source on the front panel
- **24-bit readback + 16-bit control**: `DAC80502` + `ADS1220` + `INA240A1` + `REF5025`, calibrated in `M24C64` EEPROM from day one
- **4-wire remote sense** (`+S / -S`) compensating lead drop up to `10 A`
- **Frame-powered, no mains inside**: `+48 V` SELV from the frame backplane (`DIN 41612` type F) through an isolated `403 W` brick (Cosel `CHS4004848`), so the outputs float; `12 V` aux from an isolated Mean Well `SKM10C-12`
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`, non-touch), dual `EC11` rotary encoders, tactile keys, and isolated USB-C SCPI
- **Plug-and-play PC / laptop / server telemetry**: galvanically isolated (`ISO7741`, `5 kVrms`) USB 2.0 over the frame backplane to `lab_hub`, driverless on Linux, macOS and Windows (CDC-ACM, SCPI + CSV/JSON streaming); USB-C directly when the module runs alone in a 1-slot sleeve

## How it works

```
Frame +48 V SELV (DIN 41612 F) ─┬─ CHS4004848 isolated brick (floating 48 V) ─┬─ LM5177 (buck-boost) ─ linear FETs ─ + / - / +S / -S
                                │                                             └─ TPS26750 + BQ25756 ── USB-C PD 140W
                                └─ SKM10C-12 isolated (12V) ─── Fan + STM32G431 + 3.5" TFT + ISO7741 USB
```

`STM32G431CBT6` commands the 16-bit `DAC80502` for `V_SET` / `I_SET`, sets `LM5177` tracking voltage (`V_OUT + 2 V`), reads true 4-wire output voltage/current via `ADS1220`, and logs/calibrates over an `ISO7741` + `B0505S` isolated USB-C SCPI link.

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and bring-up/calibration tests are in **[bench_psu.md](bench_psu.md)**.

## Schematic and simulation

The Mainboard schematic is drawn (6 sheets, ERC 0 errors, every part with a footprint and an LCSC code): **[bench_psu_schematic.pdf](bench_psu_schematic.pdf)**. Below, the heart of the linear stage: the sense amplifiers and the CV / CC PI regulators that share the pass-FET gate through a diode-OR, with anti-windup clamps.

<p align="center">
  <img src="media/schematic_cv_cc_loop.png" alt="Sense amplifiers and CV/CC integrators from the linear sheet of the schematic" width="900">
</p>

Before any PCB, the CV / CC loops were designed by the book and checked in ngspice (testbench and scripts in [sim/](sim/README.md), analysis in [sim/control_analysis.md](sim/control_analysis.md)): phase and gain margin over the whole operating range, ITAE optimisation, Monte Carlo on tolerances, SOA of the pass FETs on an output short. The simulations found integrator windup and a no-load stability problem; both are fixed in the schematic.

<p align="center">
  <img src="sim/T1_cv_load_step.png" alt="Simulated 1 A to 10 A load step at 30 V: first design, hand-tuned and optimised" width="760">
</p>

| Simulated test | First design | Hand-tuned | Optimised (in schematic) |
|---|---|---|---|
| Load step 1 → 10 A at 30 V | 19.8 .. 41.8 V | 27.4 .. 32.6 V | **29.3 .. 30.6 V** |
| CV → CC handover, time above 5.5 A | – | 183 µs | **23 µs** |
| Short at 60 V, time above 11 A | – | 37 µs | **3.4 µs** |
| No load, +0.2 V step: overshoot | – | 75 % | **0.4 %** |

Simulation, not measurement: the numbers are checked again on the first board (Bode plot with an injection transformer, load steps, short test).

## Specs (planned)

| | |
|---|---|
| Main output | `0.00–60.00 V`, `0.000–10.000 A`, `350 W` continuous max |
| Auxiliary output | USB-C PD 3.1 EPR (`5–28 V`, up to `5 A` / `140 W`, PPS) |
| Topology | `LM5177` tracking pre-reg + `OPA2192` CV/CC PI loops / `2× IPP075N15N3G` low-side linear stage |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11` encoders, `6` tactile keys |
| Calibration | `M24C64` I2C EEPROM (`CRC32`), SCPI calibration over isolated USB-C |
| Power input | `+48 V` SELV + `+5 V_SB` from the frame backplane (`DIN 41612` type F), `400 W` max, through the isolated `CHS4004848` brick |
| Host / PC link | Isolated USB 2.0 (`CH343P` + `ISO7741`, `5 kVrms`) over the `DIN 41612` type F backplane to `lab_hub`, or USB-C when used alone in a 1-slot sleeve; driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost | `~$701` (`~€641` / `~3,421 RON`) landed in RO; `~$876` (`~€801`) w/ `25%` re-spin buffer; the shared frame is costed in [FRAME.md](../FRAME.md) — see [bench_psu.md](bench_psu.md#cost-estimate-2026-11-28-open-lab-frame-module-full-landed-romania-budget) |

## Repo layout

```
bench_psu.md          project documentation (start here)
bench_psu.kicad_*     KiCad 10 project
code.md               firmware architecture, calibration & hardware limits
lib/                  symbols, footprints, 3D models (generated from LCSC parts)
enclosure/            build123d v0.1 CAD of the pre-frame shell (superseded by ../FRAME.md)
datasheets/           datasheets for chosen parts
sim/                  ngspice testbench, loop analysis and plots
media/                images for this README
bench_psu_schematic.pdf  schematic as PDF
bench_psu.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [x] Safety Wave 0 requirements + Mainboard schematic (`2026-12-10`)
- [x] SPICE simulation and loop design of the linear stage (`2026-12-10`)
- [ ] `3U × 21 HP` front panel layout & display verification
- [ ] PCB layout (4-layer Mainboard + 2-layer Front Panel)
- [ ] Firmware & EEPROM calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
