# bench-psu

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Power](https://img.shields.io/badge/Output-0--60V%20%2F%2010A%20(300W)-informational)
![Status](https://img.shields.io/badge/status-PCB%20routed%2C%20not%20built-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A serious programmable lab bench power supply (`0–60 V / 0–10 A`, `300 W` continuous) with a tracking switching pre-regulator and low-ripple linear post-regulator — a standalone 2-unit module (110 × 90 × 230 mm per unit) of the Open Lab Kit (`+48 V` SELV bus, CAN-FD, `ESTOP#`; no mains parts in the module; see [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md)).

<p align="center">
  <img src="enclosure/v04/hero.png" alt="Bench PSU v0.4 exterior concept in matte blue-grey with a dark faceplate" width="800">
</p>
<p align="center"><sub>v0.4 exterior concept · <a href="enclosure/v04/housing_v0.4.step">STEP model</a> · Physical fit and controls pending validation</sub></p>

<p align="center">
  <img src="enclosure/v04/front.png" alt="Front panel with separate output and remote sense terminals" width="52%">
  <img src="enclosure/v04/detail.png" alt="Close-up of the voltage and current dials, preset keys and illuminated output switch" width="44%">
</p>

## Mechanical layout (v0.3)

<p align="center"><sub>Render of the module (housing v0.3). Not built yet.</sub></p>

<p align="center">
  <img src="media/housing_open.png" alt="Render with the lid off" width="48%">
  <img src="media/housing_exploded.png" alt="Exploded render" width="48%">
</p>
<p align="center"><sub>Lid off (left) and exploded (right). Some parts are simplified boxes and the face-switch FETs are not shown.</sub></p>

<p align="center">
  <img src="media/housing_xray.png" alt="Side view through a transparent housing: heatsink, curved air duct and fan" width="680">
</p>
<p align="center"><sub>Side view through the housing. Air enters through the front slots, passes the heatsink fins and the curved duct (blue), and the fan blows it out at the back. Air flow is not simulated or measured yet.</sub></p>

<p align="center">
  <img src="media/housing_rear.png" alt="Rear view of the v0.3 housing showing the fan grille" width="480">
</p>

## Mainboard

<p align="center">
  <img src="media/pcb_top.png" alt="Render of the routed Mainboard, front side" width="48%">
  <img src="media/pcb_bottom.png" alt="Render of the routed Mainboard, back side" width="48%">
</p>
<p align="center"><sub>Mainboard, 100 × 160 mm, 6 layers: front (left) and back (right). Routed, not built yet.</sub></p>

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

## Highlights

- **0–60 V / 0–10 A (300 W continuous)**: covers `5 V` logic up to `48 V` industrial / `14S` battery packs inside the SELV touch-safe limit
- **Tracking pre-reg + linear post-reg**: `LM5177` 4-switch buck-boost tracks `V_OUT + 2 V` ahead of dual `IPP075N15N3G` linear pass FETs for `<1 mVrms` ripple and crisp CC/CV response
- **Future 140 W USB-C PD 3.1 port**: `TPS26750` + `BQ25756` EPR/PPS source on the front panel
- **24-bit readback + 16-bit control**: `DAC80502` + `ADS1220` + `INA240A1` + `REF5025`, calibrated in `M24C64` EEPROM from day one
- **4-wire remote sense** (`+S / -S`) compensating lead drop up to `10 A`
- **Bus-powered, no mains inside**: `+48 V` SELV from the bus through an isolated `403 W` brick (Cosel `CHS4004848`), so the outputs float; `12 V` aux from an isolated Mean Well `SKM10C-12`
- **Shared family UI**: `4.0"` `480×480` IPS TFT (`ST7701S`, RGB), dual `EC11` rotary encoders, and tactile keys
- **Plug-and-play PC / laptop / server telemetry**: SCPI + CSV/JSON through the `base` module (CAN-FD on the coupling faces, Ethernet to the PC). Direct isolated USB-C SCPI is a future expansion

## Roadmap and output leads

The accessible v1 remains a single-channel design; performance features such as µA readback, sequencing, active sinking, wireless control and a second channel are future proposals. The planned 5-way binding posts and accessible/performance cable kits, including separate alligator and breadboard-pin leads, are described in [the roadmap and cable notes](bench_psu.md#roadmap-accessible-v1-and-performance). PCB, firmware and accessory qualification are still pending.

## How it works

```
Bus +48 V SELV (face) ─┬─ CHS4004848 (floating 48 V) ─ LM5177 ─ linear FETs ─ OUT / SENSE
                       └─ SKM10C-12 (isolated 12 V) ─ fan and low-voltage supplies
```

`STM32H7B0VBT6` commands the 16-bit `DAC80502` for `V_SET` / `I_SET`, sets `LM5177` tracking voltage (`V_OUT + 2 V`), reads true 4-wire output voltage/current via `ADS1220`, and communicates with the base over CAN-FD.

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
| Main output | `0.00–60.00 V`, `0.000–10.000 A`, `300 W` continuous |
| Future auxiliary output | USB-C PD 3.1 EPR (`5–28 V`, up to `5 A` / `140 W`, PPS) |
| Topology | `LM5177` tracking pre-reg + `OPA2192` CV/CC PI loops / `2× IPP075N15N3G` low-side linear stage |
| Display & UI | `4.0"` `480×480` IPS TFT (`DM-TFT40-389`, `ST7701S`), `2× EC11` encoders, `6` tactile keys |
| Calibration | `M24C64` I2C EEPROM (`CRC32`) |
| Power input | `+48 V` SELV from the bus, `400 W` max, through the isolated `CHS4004848` brick |
| Host / PC link | SCPI over the `base` module (CAN-FD on the faces, Ethernet to the PC) (SCPI + CSV/JSON). Direct isolated USB-C is a future expansion |
| Est. prototype cost | `~$701` (`~€641` / `~3,421 RON`) landed in RO; `~$876` (`~€801`) w/ `25%` re-spin buffer; the shared power module is not included — see [bench_psu.md](bench_psu.md#cost-estimate-2026-11-28-open-lab-frame-module-full-landed-romania-budget) |

## Repo layout

```
bench_psu.md          project documentation (start here)
bench_psu.kicad_*     KiCad 10 project
code.md               firmware architecture, calibration & hardware limits
lib/                  symbols, footprints, 3D models (generated from LCSC parts)
enclosure/            v0.3 housing CAD and checks, v0.4 exterior concept, STEP files and render scripts
datasheets/           datasheets for chosen parts
sim/                  ngspice testbench, loop analysis and plots
media/                images for this README
bench_psu_schematic.pdf  schematic as PDF
bench_psu.tex         printable writeup
```

## Status

The [December 21 simulation report](sim/review_2026-12-21/README.md) shows a shared SENSE/OVP failure and oscillation with some cable and load combinations. See the [hardware backlog](bench_psu.md#review-backlog-2026-12-21) and [firmware checks](code.md#validation-backlog) before ordering or powering the prototype.

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [x] Safety Wave 0 requirements + Mainboard schematic (`2026-12-10`)
- [x] SPICE simulation and loop design of the linear stage (`2026-12-10`)
- [ ] front panel layout (90 mm module height) & display verification
- [x] Mainboard PCB layout, 6 layers (`2026-12-18`), not ordered or tested yet
- [x] Housing CAD v0.3 with curved air duct (`2026-12-19`), not printed or tested yet
- [ ] Front Panel PCB (2 layers)
- [ ] Firmware & EEPROM calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
