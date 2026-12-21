# Open Lab Kit

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Status](https://img.shields.io/badge/status-first%20module%20schematic%20done-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A complete, open-source electronics lab: bench instruments as standalone modules that couple to each other like building blocks (side by side, stacked, or both), fed by one base module, and three soldering / rework tools on one shared heater controller in a separate rework dock. Each module is a product on its own: buy the one you need, add more later. Every design file (KiCad schematics and PCBs, BOMs with live JLCPCB/LCSC prices, enclosure models, firmware notes) is in this repository under the MIT license.

The goal is a lab starter pack that a university, a high school or a hobbyist can build for a fraction of the price of commercial equipment, and then control from a PC, wirelessly, or through an AI assistant.

<p align="center">
  <a href="bench_psu/"><img src="bench_psu/enclosure/v04/hero.png" alt="Open Lab Kit bench power supply with a blue-grey enclosure, colour display and two rotary controls" width="800"></a>
</p>
<p align="center"><sub>The <a href="bench_psu/">bench power supply</a> is the first module. Its v0.4 exterior concept sets the visual direction for the kit.</sub></p>

- **Module interface** (power, data, mechanics, shared by every module): [MODULE_INTERFACE.md](MODULE_INTERFACE.md)
- **How to build a module** (checklist, with `bench_psu` as the example): [MODULE_GUIDE.md](MODULE_GUIDE.md)
- **First module:** [`bench_psu/`](bench_psu/), schematic, simulation and Mainboard PCB layout done, not built yet.

## Projects

| Folder | Project | Group |
|---|---|---|
| [`bench_psu/`](bench_psu/) | Bench Power Supply | Bench instruments |
| [`oscilloscope/`](oscilloscope/) | Oscilloscope | Bench instruments |
| [`electronic_load/`](electronic_load/) | Electronic Load | Bench instruments |
| [`battery_tester/`](battery_tester/) | Battery Capacity Tester / Analyzer | Bench instruments |
| [`component_tester/`](component_tester/) | Component Tester / Curve Tracer | Bench instruments |
| [`signal_generator/`](signal_generator/) | DDS Signal Generator | Bench instruments |
| [`multimeter/`](multimeter/) | Multimeter | Bench instruments |
| [`hot_plate/`](hot_plate/) | Reflow Hot Plate | Soldering & rework |
| [`hot_air_gun/`](hot_air_gun/) | Hot Air Rework Station | Soldering & rework |
| [`soldering_iron/`](soldering_iron/) | Soldering Iron | Soldering & rework |
| [`base/`](base/) | Base module: 48 V / 1 kW power, Ethernet, Wi-Fi, E-stop | Power + hub |
| [`logic_analyzer/`](logic_analyzer/) | Logic / protocol analyzer | Pro modules |
| [`smu/`](smu/) | Source-measure unit | Pro modules |
| [`lcr_meter/`](lcr_meter/) | LCR / impedance analyzer | Pro modules |
| [`vna/`](vna/) | Vector network analyzer | Pro modules |

Each folder is a self-contained KiCad project. Its `<name>.md` is the source of truth: requirements, architecture, BOM, cost estimate, design notes and tests.

## Shared across the kit

<p align="center">
  <img src="module_housing/render/c_two_on_top_iso.png" alt="CAD model: a 2-unit module with two 1-unit modules coupled on top" width="560">
</p>
<p align="center"><sub>CAD model of the module housings (draft v0.2), checked automatically for alignment and fit: <a href="module_housing/README.md">module_housing/</a>. Not built yet.</sub></p>

- **Coupled modules**: no frame. Every module is a standalone housing in a 110 × 90 × 230 mm grid that couples to its neighbours through flat contact faces carrying 48 V, CAN-FD and E-stop. The contract is in [MODULE_INTERFACE.md](MODULE_INTERFACE.md); the earlier frame design is kept in [FRAME.md](FRAME.md).
- **Wired host link**: galvanically isolated USB-C on every instrument (CDC-ACM, SCPI + CSV/JSON streaming, driverless on Linux, macOS and Windows).
- **Wireless link** (planned): an ESP32 Wi-Fi module per instrument, so a PC can read and control it without a cable.
- **Base module** ([`base/`](base/), pre-schematic): 48 V / 1 kW supply, E-stop, power budget, Ethernet and Wi-Fi to the PC.
- **AI integration** (planned): an AI assistant that reads and drives the instruments through the hub or the PC.
- **Overkill variant** (planned): each project documents a higher-end version for builders with a bigger budget.

## Budget

> **Note (`2026-12-10`):** the frame rows below are from the earlier frame design and will be replaced by the `base` module and the per-module couplers once their costs are checked. The base module's LCSC parts are about $37 plus a ~$257 Mean Well supply (see [base/base.md](base/base.md)).

Estimated landed prototype cost in Romania (parts, PCBs/PCBA, front panels, shipping, customs and 21 % VAT). Each row is copied from the cost section of that project's `<name>.md` (the frame's from [FRAME.md](FRAME.md)), with the date its prices were checked. **Scenario A** is the first build; **scenario B** adds 25 % for a board re-spin. A few lines inside those totals are marked *rough estimate, not price-checked* in the project files: the aluminium front panels, and the frame's outer case, guide rails and backplane PCB.

| Project | Checked | A — v1 | B — worst case |
|---|---|---:|---:|
| `bench_psu` | 2026-11-28 | $701 / €641 / 3,421 RON | $876 / €801 / 4,276 RON |
| `oscilloscope` | 2026-11-28 | $822 / €751 / 4,011 RON | $1,028 / €939 / 5,017 RON |
| `electronic_load` | 2026-11-28 | $466 / €426 / 2,274 RON | $583 / €532 / 2,843 RON |
| `battery_tester` | 2026-11-28 | $576 / €526 / 2,811 RON | $720 / €658 / 3,514 RON |
| `component_tester` | 2026-11-28 | $497 / €454 / 2,425 RON | $621 / €568 / 3,030 RON |
| `signal_generator` | 2026-11-28 | $709 / €648 / 3,460 RON | $886 / €810 / 4,324 RON |
| `multimeter` | 2026-11-28 | $615 / €562 / 3,001 RON | $769 / €703 / 3,752 RON |
| [Open Lab Frame](FRAME.md) (shared 48 V supply, mains entry, subracks, backplane, eFuses) | 2026-11-28 | $1,411 / €1,289 / 6,886 RON | $1,764 / €1,612 / 8,608 RON |
| **7 bench instruments + frame** | | **$5,797 / €5,298 / 28,289 RON** | **$7,247 / €6,623 / 35,365 RON** |
| `hot_plate` | 2026-11-25 | $283 / €259 / 1,381 RON | $354 / €324 / 1,728 RON |
| `hot_air_gun` | 2026-11-25 | $266 / €243 / 1,298 RON | $332 / €303 / 1,620 RON |
| `soldering_iron` | 2026-11-25 | $326 / €298 / 1,591 RON | $408 / €373 / 1,991 RON |
| **All 10 + frame** | | **$6,672 / €6,097 / 32,559 RON** | **$8,341 / €7,622 / 40,704 RON** |
| All 10 + frame, batched orders (~15 % off, *rough estimate, not price-checked*) | | ~$5,671 / ~€5,183 / ~27,675 RON | ~$7,090 / ~€6,479 / ~34,598 RON |

Not included yet: `lab_hub`, the 14 HP hub module, which has no BOM yet, and the ESP32 Wi-Fi modules (`+$3–6` per instrument, *rough estimate, not price-checked*).

Each project also documents an **overkill variant** for the future: a higher-end version for labs or builders who need better specs and have the budget for it (see the *Overkill Variant* section in each `<name>.md`).

Funding sources: [FUNDING.md](FUNDING.md). What comes next, including the planned pro modules (SMU, LCR meter, logic analyzer, VNA): [ROADMAP.md](ROADMAP.md).

## History

The projects started as separate repositories and were merged here on 2026-11-26 with their full git history (each one under its own folder).

## License

MIT, see [LICENSE](LICENSE).
