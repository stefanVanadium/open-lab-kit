# logic_analyzer

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Logic analyzer](https://img.shields.io/badge/16%20ch-100%20MS%2Fs-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A **16-channel logic and protocol analyzer** for the Open Lab Kit: 100 MS/s on all channels into a 32 MB SDRAM, adjustable input threshold, inputs protected to +-30 V, captures sent over its own 100 Mbit/s Ethernet, decode of I2C, SPI, UART and CAN in PulseView. It is a **1-unit module** of the [module interface](../MODULE_INTERFACE.md) v0.2: power from the 48 V bus through an isolated DC-DC, CAN-FD for control, probe ground floating from the bus.

Nothing here is built or measured. Everything marked *planned* is a design target with a calculation behind it in [logic_analyzer.md](logic_analyzer.md), not a result.

## How it works (planned)

```
Pod A (8 ch) --> 3:1 divider + clamp --> TLV3502 comparators --+
Pod B (8 ch) --> 3:1 divider + clamp --> TLV3502 comparators --+--> ECP5 LFE5U-25F --> 32 MB SDRAM
                         ^ threshold A / B (MCU DAC)                 |  (sample, trigger, ring buffer)
                                                                     +--> STM32H723 --> RMII --> RJ45
48 V bus --> isolated DC-DC (1.5 kVDC) --> 3.3 V / 2.5 V / 1.1 V       CAN-FD (isolated) <--> bus
```

## Specs (planned)

| | |
|---|---|
| Channels | 16 (2 pods of 8) |
| Sample rate | 100 MS/s on 16 channels; 200 MS/s on up to 8 channels is a stretch goal, not verified |
| Depth | 16,777,216 samples x 16 channels (32 MiB SDRAM): 0.168 s at 100 MS/s |
| Threshold | one per pod, two ranges per pod (decision 2026-12-10): 0 to 7.5 V in 1.83 mV steps (+-75 mV worst case uncalibrated, calculated) and 0 to 25 V in 6.1 mV steps (accuracy not recalculated); inputs protected to +-30 V |
| Input | 300 kohm, about 5 pF target, +-30 V DC continuous, not for mains-referenced signals |
| Trigger | edge, level, 16-bit pattern with mask, pre/post-trigger, shared bus TRIG |
| Decode | I2C, SPI, UART, CAN through the sigrok decoders on the host |
| Link | 100BASE-TX, 32 MiB dump at least 2.7 s; USB 2.0 HS is an option, not chosen |
| Isolation | probe ground isolated from the 48 V bus, 1.5 kVDC DC-DC (datasheet rating) |
| Power from the bus | about 4.3 W estimated, slot budget 20 W |
| Width | 1 unit (109 x 89 mm panel, 230 mm deep) |
| BOM, one board | about $84 of LCSC parts plus the isolated DC-DC ($15 list price, stock 0) and passives; PCB, assembly and shipping not checked (2026-12-10) |

No board render or schematic image yet: the schematic is empty.

## Repo layout

```
logic_analyzer.md          requirements, architecture, BOM, design notes, tests (start here)
logic_analyzer.kicad_*     KiCad 10 project (empty schematic and PCB)
code.md                    gateware / firmware limits
lib/                       symbols and footprints (empty so far)
datasheets/                datasheets of the chosen parts
```

## Status

- [x] Requirements, architecture, BOM v0 checked on JLCPCB/LCSC (2026-12-10)
- [x] Datasheets in `datasheets/`
- [ ] Decide the link option (Ethernet baseline, USB HS option) and the range switch part
- [ ] Simulation: compensated input divider, comparator step response, threshold error budget
- [ ] SDRAM writer at 100 MS/s x 16 bit in simulation
- [ ] Shared bus block (face switches, hot-swap, CAN-FD, E-stop) designed once for all modules
- [ ] Schematic, enclosure fit, PCB
- [ ] libsigrok driver

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers.
