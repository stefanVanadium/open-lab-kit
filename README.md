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

Estimated landed prototype cost in Romania (parts, PCBs/PCBA, enclosure, shipping, customs and 21 % VAT), from the per-project BOMs checked on 2026-11-25. **Scenario A** is the first build; **scenario B** adds 25 % for a board re-spin.

| Project | A — v1 | B — worst case |
|---|---:|---:|
| `bench_psu` | $655 / €599 / 3,196 RON | $819 / €748 / 3,997 RON |
| `oscilloscope` | $795 / €727 / 3,880 RON | $994 / €908 / 4,851 RON |
| `electronic_load` | $438 / €400 / 2,137 RON | $548 / €501 / 2,674 RON |
| `battery_tester` | $438 / €400 / 2,137 RON | $548 / €501 / 2,674 RON |
| `component_tester` | $466 / €426 / 2,274 RON | $582 / €532 / 2,840 RON |
| `signal_generator` | $685 / €626 / 3,343 RON | $856 / €782 / 4,177 RON |
| `multimeter` | $538 / €492 / 2,625 RON | $672 / €614 / 3,279 RON |
| `hot_plate` | $283 / €259 / 1,381 RON | $354 / €324 / 1,728 RON |
| `hot_air_gun` | $266 / €243 / 1,298 RON | $332 / €303 / 1,620 RON |
| `soldering_iron` | $326 / €298 / 1,591 RON | $408 / €373 / 1,991 RON |
| **All 10** | **$4,890 / €4,469 / 23,863 RON** | **$6,113 / €5,586 / 29,831 RON** |
| All 10, batched orders (~15 % off) | ~$4,156 / ~€3,798 / ~20,284 RON | ~$5,196 / ~€4,748 / ~25,357 RON |

These figures are **preliminary**: they still assume one mains supply per instrument. The [Open Lab Frame](FRAME.md) replaces those with one shared 48 V supply, a backplane and isolated DC-DC converters, and is being re-priced. The lab hub is not included yet.

Each project also documents an **overkill variant** for the future: a higher-end version for labs or builders who need better specs and have the budget for it (see the *Overkill Variant* section in each `<name>.md`).

Funding sources: [FUNDING.md](FUNDING.md).

## History

The projects started as separate repositories and were merged here on 2026-11-26 with their full git history (each one under its own folder).

## License

MIT, see [LICENSE](LICENSE).
