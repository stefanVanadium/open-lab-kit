# vna

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![VNA](https://img.shields.io/badge/VNA-50%20kHz%20to%201.5%20GHz-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A **two-port vector network analyzer** for the Open Lab Kit, in the class of the NanoVNA: S11 and S21, magnitude and phase, 50 kHz to 1.5 GHz, SOLT calibration, and a simple spectrum view on port 2 (planned, with limits). It is a **1-unit module** of the [module interface](../MODULE_INTERFACE.md) v0.2: power from the 48 V bus through an isolated DC-DC, CAN-FD for control, RF ports floating from the bus. It is a "pro module" of the [ROADMAP](../ROADMAP.md): the RF layout and the calibration are the risk.

Nothing here is built, simulated or measured. Everything marked *planned* is a design target with a calculation behind it in [vna.md](vna.md), not a result.

## How it works (planned)

```
26 MHz TCXO ─┬─► Si5351 (50 kHz to 35 MHz)      ┐
             ├─► ADF4351 TX (35 MHz to 1.5 GHz) ├─► TX ─► 2-way splitter ─► REF mixer (AD8342)
             └─► ADF4351 LO = TX + 10 kHz       ┘                      └─► bridge ─► PORT 1 ─► DUT ─► PORT 2 ─► TEST2 mixer (S21)
                                                                            └─► diagonal ─► TEST1 mixer (S11)
LO ─► 3-way splitter ─► REF, TEST1, TEST2 mixers ─► 10 kHz IF ─► OPA2192 ─► STM32H723 ADC1 / ADC2 (16 bit, 400 kS/s)
STM32H723: DFT at 10 kHz, TEST / REF ratio, SOLT correction, synthesizer control, CAN-FD
48 V bus ─► isolated DC-DC (1.5 kVDC) ─► 5 V, 3.3 V rails              CAN-FD (isolated) ◄─► bus
```

Both signals of a ratio come from the same reference and the same sample clock, so reference drift cancels. Three mixers replace the RF switch of a NanoVNA, because the switch candidates start at 10 MHz (PE4259, datasheet p1) and the path has to start at 50 kHz.

## Specs (planned)

| | |
|---|---|
| Frequency | 50 kHz to 1.5 GHz; Si5351 below 35 MHz, 2 × ADF4351 above (35 MHz to 4400 MHz capable, datasheet p1) |
| Parameters | S11 and S21, forward only; S22 / S12 by turning the DUT around |
| Sweep | 2 to 1001 points, 10 ms per point plus synthesizer settling (101 points: at least 1.0 s) |
| Source level | about -4.5 dBm at port 1 from the ADF4351 at +5 dBm (calculated, not simulated) |
| Dynamic range (target, not verified) | S21 ≥ 70 dB to 1 GHz, ≥ 60 dB to 1.5 GHz, calibrated, 150 Hz bandwidth. On paper the noise limit is about 134 dB (mixer) and about 110 dB (ADC): crosstalk will be the limit |
| Reflection (target, not verified) | effective directivity ≥ 30 dB to 500 MHz, ≥ 20 dB to 1.5 GHz after SOL; the bare bridge is limited to about 41 dB by standard resistor values |
| Receiver | 3 × AD8342 active mixers (LF to 3.8 GHz), IF 10 kHz, STM32H723 internal 16-bit ADCs |
| Calibration | SOLT, one-path two-port; standards are the user's own, not in the BOM |
| Isolation | ports and RF ground isolated from the 48 V bus, DC-DC 1.5 kVDC (datasheet rating) |
| Port ratings (target) | +10 dBm, ±25 V DC, ESD diode 0.13 pF; module not tested to IEC 61000-4-2 |
| E-stop | RF supplies switched off in hardware when ESTOP# goes low, target 10 ms |
| Power from the bus | about 5 W estimated, slot budget 20 W |
| Width | 1 unit (109 × 89 mm panel, 230 mm deep): two SMA ports and three LEDs, headless, the UI is on the base module or the PC |
| BOM, one board | about $93 of LCSC parts plus the isolated DC-DC ($5.56 in stock from another maker, or $15.11 list for the Mean Well part, stock 0) and passives; the AD8342 has 5 pieces in stock; PCB, assembly and shipping not checked (2026-12-10) |

No board render or schematic image yet: the schematic is empty.

## Repo layout

```
vna.md              requirements, architecture, BOM, design notes, tests (start here)
vna.kicad_*         KiCad 10 project (empty schematic and PCB)
code.md             firmware limits
lib/                symbols and footprints (empty so far)
datasheets/         datasheets of the chosen parts
vna.tex             printable writeup (skeleton)
```

## Status

- [x] Requirements, architecture, BOM v0 checked on JLCPCB/LCSC (2026-12-10)
- [x] Datasheets in `datasheets/`
- [x] Range 50 kHz to 1.5 GHz confirmed, spectrum view stays in v1, mixer stock not a blocker (`2026-12-10`)
- [ ] Decide the other open questions (receiver architecture, IF coupling)
- [ ] Python model and ngspice: bridge, level plan, IF stage
- [ ] Shared bus block (face switches, hot-swap, CAN-FD, E-stop) designed once for all modules
- [ ] Schematic, enclosure fit, PCB
- [ ] Firmware and calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers.
