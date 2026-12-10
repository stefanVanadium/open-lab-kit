> **Note (`2026-12-10`):** the Open Lab Frame was replaced by directly coupled modules ([MODULE_INTERFACE.md](MODULE_INTERFACE.md)). Steps below that mention the frame, its backplane or `lab_hub` now mean the base module and the coupling interface. `bench_psu` has its schematic and simulation done.

# Roadmap

The kit is still **pre-schematic**: no board has been built yet. The order below puts one working, tested module first, because a working module is worth more to the project (and to sponsors) than more modules on paper. Everything after phase 1 is a plan, not a commitment.

## Phase 1: the v1 kit (now)

| Step | What | Done when |
|---|---|---|
| 1 | [`bench_psu`](bench_psu/) as the first module: schematic, PCB, order, bring-up | it passes the Tests section of `bench_psu.md` |
| 2 | [Open Lab Frame](FRAME.md) backplane + `lab_hub` (14 HP) | a module plugs in, gets 48 V through its eFuse and enumerates over USB |
| 3 | The other six bench instruments, one at a time | each passes its own Tests section |
| 4 | The three rework tools on the shared heater controller | each passes its own Tests section, including the thermal and mains-safety tests |
| 5 | ESP32 Wi-Fi link, SCPI over USB / Wi-Fi, AI assistant through the hub | an AI assistant can read and set every instrument in the frame |

The budget in [README.md](README.md#budget) and [FUNDING.md](FUNDING.md#budget) covers phase 1 only.

## Phase 2: architecture options under study

These change the v1 design, so they are decided (or rejected) before the schematics they touch are drawn.

- **One mixed-signal module instead of two.** `oscilloscope` and `signal_generator` both need a fast ADC / DAC next to an FPGA. One 28–35 HP module (scope + arbitrary waveform generator + logic analyzer, in the spirit of the Red Pitaya or ADALM2000) could be cheaper and more capable than two separate modules. Decision: `ARCH:` task, before either schematic starts.
- **Headless modules.** Today every module has its own 3.5" TFT, encoders and MCU-driven UI. A headless variant keeps only status LEDs and a few keys on the panel, and moves the UI to one large screen on the hub, the PC or the AI assistant. It saves a display, its driver and part of the panel per module (*saving not price-checked*). It could be the v1 / overkill split: headless in v1, full panels in the overkill variant.

## Phase 3: pro modules (third row)

A third 3U row adds 84 HP, which is exactly four 21 HP modules (see the slot map in [FRAME.md](FRAME.md#slot-map-168-hp-exactly-full)). These modules target university and semiconductor labs, and they are the core of the *pro / overkill lab* pitch in [FUNDING.md](FUNDING.md). Status of every row: **idea**, no BOM, no price check; the specs are targets, not decisions.

| Module | What it does | Target spec | Why it is worth it | Difficulty |
|---|---|---|---|---|
| `smu` (source-measure unit) | four-quadrant source and measure: sources or sinks voltage / current and measures both at the same time | ±20 V / ±1 A, current ranges down to µA with nA resolution, 4-wire sense | the standard instrument of semiconductor characterisation; does the job of a precision PSU, an electronic load and a curve tracer in one | high (precision analog, ranging, guarding) |
| `lcr_meter` (LCR / impedance analyzer) | measures L, C, R, ESR, D and Q at a chosen test frequency, with sweeps | 20 Hz – 100 kHz, 4-wire Kelvin, auto-balancing bridge | completes `component_tester` with real component values at real frequencies | medium–high |
| `logic_analyzer` (logic / protocol analyzer) | captures digital signals and decodes buses | 16 channels, ≥ 100 MS/s with on-board buffer, decodes I²C, SPI, UART, CAN | cheap (FPGA + buffer), used daily, and easy for an AI assistant to read; could merge into the mixed-signal module (phase 2) | low–medium |
| `vna` (vector network / spectrum analyzer) | measures S-parameters of filters, antennas and matching networks; spectrum view | range to be set (NanoVNA-class to start) | adds an RF bench to the lab; fits the wireless angle of the kit | high (RF layout, calibration) |

Not a slot, but on the same list: the **hub's overkill reference** (OCXO, or a GPS-disciplined oscillator) on the existing `REF10M` and `PPS` lines, so every instrument in the frame runs from one traceable clock.

### What the frame must allow for, decided before the backplane is laid out

- **Backplane signals.** The four modules above need USB 2.0, the trigger bus, the 10 MHz reference and PPS, which the backplane already has ([FRAME.md](FRAME.md#backplane-connector)). No analog bus is planned: the instrument modules float, and an analog line between slots would bridge their isolation. Pins 22–23 stay reserved; if a pro module needs more (for example a third trigger or a start-sync line), it takes them from there.
- **Power budget.** The 1 kW supply has about 25 % margin with eight slots ([FRAME.md](FRAME.md#power-budget-draft-from-each-modules-current-design)). A third row adds about 100 W (`smu` ~40–60 W, the other three < 20 W each, *rough estimate, not price-checked*). Recheck the budget before the third row is built.
- **Third row hardware.** Another 84 HP subrack, backplane and four more slot eFuses: not in the frame budget.
