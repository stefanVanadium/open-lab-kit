# lcr_meter

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![LCR meter](https://img.shields.io/badge/LCR-20%20Hz%20to%20100%20kHz-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

An **LCR / impedance analyzer** for the Open Lab Kit: auto-balancing bridge with four-terminal (Kelvin) connection, test frequency 20 Hz to 100 kHz, and L, C, R, ESR, D, Q readings and frequency sweeps. It is a **1-unit module** of the [module interface](../MODULE_INTERFACE.md) v0.2: power from the 48 V bus through an isolated DC-DC, CAN-FD for control, DUT terminals floating from the bus. It completes [component_tester](../component_tester/): the tester identifies a part, this module measures its value at real frequencies.

Nothing here is built, simulated or measured. Everything marked *planned* is a design target with a calculation behind it in [lcr_meter.md](lcr_meter.md), not a result.

## How it works (planned)

```
STM32H723 DAC -> filter -> driver -> Rs 100 ohm -> relay -> Hcur ---[ DUT ]--- Lcur -> relay -> I-V amplifier (Rr, 5 ranges) -> ADC2
                                                   Hpot ---+-----------+--- Lpot
                                                           +-> buffers -> difference stage (x1 / x10) -> ADC1
ADC1 + ADC2 (same timer as the DAC) -> digital lock-in -> Z = V / I -> calibration -> R, L, C, ESR, D, Q
48 V bus -> isolated DC-DC (1.5 kVDC) -> 5 V analog, 3.3 V digital, relay coils     CAN-FD (isolated) <-> bus
```

The two measured signals are digitized by the same clock and only their ratio is used, so the amplitude and phase of the source drop out.

## Specs (planned)

| | |
|---|---|
| Frequency | 20 Hz to 100 kHz, single point or log sweep (75 points about 5.4 s, calculated) |
| Terminals | 4 × BNC four-terminal-pair: Hcur, Hpot, Lpot, Lcur (decision 2026-12-10); Kelvin clip and fixture adapters as accessories |
| Test level | 0.1 / 0.25 / 0.5 Vrms open circuit, 100 ohm source, at most 5 mA rms |
| Range | 1.9 ohm to 5.36 Mohm in five ranges (calculated), 0.1 ohm degraded |
| Accuracy (target, not verified) | ±0.5% and ±0.1° for 100 ohm to 100 kohm up to 10 kHz after calibration; ±2% and ±0.5° at 100 kHz for 100 ohm to 10 kohm. Worst-case sum on paper 0.57% before and 0.27% after calibration |
| ADC | STM32H723 internal 16-bit, two channels; the channel skew allowed is 16.7 ns at 10 kHz and 2.5 ns at 100 kHz, not verified |
| Isolation | terminals isolated from the 48 V bus, DC-DC 1.5 kVDC (datasheet rating); not rated for any CAT category |
| Protection | de-energized parts only; survives 100 uF charged to 30 V (target, not tested) |
| E-stop | DUT relay opens in hardware when ESTOP# goes low, target 10 ms |
| Power from the bus | about 2.8 W estimated, slot budget 20 W |
| Width | 1 unit (109 x 89 mm panel, 230 mm deep), headless: the UI is on the base module or the PC |
| BOM, one board | about $46 of LCSC parts plus the isolated DC-DC ($15 list price, stock 0, or $5.56 in stock from another maker) and passives; PCB, assembly and shipping not checked (2026-12-10) |

No board render or schematic image yet: the schematic is empty.

## Repo layout

```
lcr_meter.md          requirements, architecture, BOM, design notes, tests (start here)
lcr_meter.kicad_*     KiCad 10 project (empty schematic and PCB)
code.md               firmware limits
lib/                  symbols and footprints (empty so far)
datasheets/           datasheets of the chosen parts
lcr_meter.tex         printable writeup (skeleton)
```

## Status

- [x] Requirements, architecture, BOM v0 checked on JLCPCB/LCSC (2026-12-10)
- [x] Datasheets in `datasheets/`
- [x] component_tester overlap (LCR block removed from it) and terminal type (4 × BNC) decided, `2026-12-10`
- [ ] Decide the other open questions (ADC, DC bias)
- [ ] Model in Python and ngspice: range windows, DAC image aliasing, I-V amplifier stability
- [ ] Shared bus block (face switches, hot-swap, CAN-FD, E-stop) designed once for all modules
- [ ] Schematic, enclosure fit, PCB
- [ ] Firmware and calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers.
