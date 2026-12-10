# base

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Module](https://img.shields.io/badge/module-power%20%2B%20hub-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

The **base module** of the Open Lab Kit: it turns 230 V mains into the 48 V / 1 kW bus that every other module takes its power from, and it is the hub of the kit (CAN-FD bus master, power budget manager, E-stop, Ethernet / USB-C / Wi-Fi to the PC). Every kit has one. Bus, E-stop and CAN-FD are defined in [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) (§4.5, §4.6).

**Status: pre-schematic.** Requirements, a draft of the mains safety items, the architecture and a BOM with JLC/LCSC data of `2026-12-10` are written. There is no schematic, no PCB and nothing has been built or measured. Whatever is not checked says "not verified" in [base.md](base.md).

## What it does (planned)

- **Power:** IEC inlet with fuse and switch, a certified Mean Well `UHP-1000-48` (48 V, 21 A, 1008 W), then a hot-swap stage (`LM5069-1`, 2 mΩ shunt, latch-off after a fault) and one face switch per coupling site.
- **E-stop:** a latching button opens the bus and switches the supply off in hardware, without the MCU. `ESTOP#` from any module does the same to the bus.
- **Budget manager:** modules ask for a power class over CAN-FD; the base grants it only if the total stays under the cap (1000 W at 180 VAC or more, 700 W below), and logs bus voltage and current.
- **Hub:** `STM32H723ZGT6`; CAN-FD (`TCAN1462V`); Ethernet 10/100 (`LAN8742AI` + RJ45 with magnetics) with SCPI over TCP bridged to the modules; USB-C full speed; Wi-Fi through a pre-certified `ESP32-C6-MINI-1U` module and an external RP-SMA antenna.

## Specs (planned)

| | |
|---|---|
| Mains | 90–264 VAC; full 1000 W only at 180 VAC or more |
| Bus | 48.0 V, 21 A (supply rating); hot-swap limit 24.3–30.8 A (calc, LM5069 datasheet) |
| Protection | LM5069 UVLO/OVLO window 42–56 V (target), circuit breaker, latch-off; hardware E-stop |
| Logic supply | supply's isolated `+12V-AUX` (0.5 A), estimated load 0.35 A |
| MCU | STM32H723ZGT6, Cortex-M7 550 MHz, 3 × FDCAN, Ethernet MAC |
| Links | CAN-FD 1 / 5 Mbit/s, Ethernet 10/100, USB-C FS, Wi-Fi 6 (2.4 GHz) |
| Variants | decision 2026-12-10: base EU (230 VAC, IEC C14) and base US (115 VAC, IEC C20, 700 W cap below 180 VAC); fan runs from 48 V (part TBD) |
| Size | 3 units, 329 × 230 × 89 mm (the 240 mm supply does not fit the 2 units of the interface draft) |
| LCSC parts, qty 1 | about `$36.95` (partial); the supply is about `$256.50` (not verified live); other costs not checked |

## Repo layout

```
base.md                project documentation (start here)
base.kicad_*           KiCad 10 project (empty)
code.md                firmware limits
lib/                   symbols and footprints (empty, to be generated)
datasheets/            datasheets of the chosen parts
base.tex               printable writeup (empty)
```

## Status

- [x] Requirements, Safety Wave 0 draft, architecture, BOM v1 (`2026-12-10`)
- [x] Datasheets in `datasheets/`
- [x] Safety Wave 0 (SW1–SW10) approved by the team, `2026-12-10` (open values inside it stay open)
- [ ] Width decision (2 or 3 units)
- [ ] Hot-swap sizing, libraries, schematic
- [ ] PCB, firmware, tests

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers.
