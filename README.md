# Open Lab Kit

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A complete, open-source electronics lab: seven bench instruments as plug-in modules in one 19" 3U desktop mainframe, and three soldering / rework tools on one shared heater controller in a separate rework dock. Every design file (KiCad schematics and PCBs, BOMs with live JLCPCB/LCSC prices, enclosure models, firmware notes) is in this repository under the MIT license.

The goal is a lab starter pack that a university, a high school or a hobbyist can build for a fraction of the price of commercial equipment, and then control from a PC, wirelessly, or through an AI assistant.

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
| `lab_hub/` | Lab hub (frame controller module) | planned |

Each folder is a self-contained KiCad project. Its `<name>.md` is the source of truth: requirements, architecture, BOM, cost estimate, design notes and tests.

## Shared across the kit

- **Open Lab Frame**: one desktop mainframe (two 3U Eurocard rows, 168 HP) with a 48 V DC backplane. One wall plug, one E-stop, modules plug in and run. The contract is in [FRAME.md](FRAME.md).
- **Wired host link**: galvanically isolated USB-C on every instrument (CDC-ACM, SCPI + CSV/JSON streaming, driverless on Linux, macOS and Windows).
- **Wireless link** (planned): an ESP32 Wi-Fi module per instrument, so a PC can read and control it without a cable.
- **Lab hub** (planned): the frame's controller module; it connects every slot and exposes the instruments to the network.
- **AI integration** (planned): an AI assistant that reads and drives the instruments through the hub or the PC.
- **Overkill variant** (planned): each project documents a higher-end version for builders with a bigger budget.

## Budget

Prototype cost for all ten projects, landed in Romania: about **$4,900** (v1), **$6,100** worst case with a re-spin. The per-project breakdown and the funding sources are in [FUNDING.md](FUNDING.md).

## History

The projects started as separate repositories and were merged here on 2026-11-26 with their full git history (each one under its own folder).

## License

MIT, see [LICENSE](LICENSE).
