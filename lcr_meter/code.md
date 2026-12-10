# Firmware notes

Pre-schematic: nothing here is written. These are the limits the firmware has to respect, each with its source in [lcr_meter.md](lcr_meter.md).

## Boot
1. `STM32H723` starts from its own flash and keeps `RELAY_EN` low (pull-down on the pin): the DUT relay stays open, all range relays open, DAC output at mid-scale.
2. Read the ID EEPROM (`M24C64`), publish the 64-bit ID, ask the base module for the power class over CAN-FD and stay in the low-power state (≤ 3 W) until it is granted (interface section 2).
3. Load the calibration tables with their CRC; refuse to measure with a bad CRC (flag, not silent defaults).
4. Start the 5 V analog rail, wait for `VMID` and the ADC reference, run the internal ADC calibration, then enable the source.

## Limits
- **DUT relay and E-stop:** the coil is driven by `ESTOP#` AND `RELAY_EN` in hardware. Firmware never relies on itself to open it. Before closing it, measure DC at `Hpot` / `Lpot` and refuse above `1 V` (target, charged part).
- **Source limits:** open-circuit level ≤ `0.5 Vrms`, no DC bias. Null the DC part of both channels with the DAC code.
- **Sample clock:** DAC, ADC1 and ADC2 from the same timer; a whole number of source cycles in the DFT window; `fs_ADC` not an integer multiple of `fs_DAC` in the band of interest (images alias onto the fundamental otherwise, design note 3.6). ADC speed limit `3.6 MS/s` (16 bit, direct channels, DS p155).
- **Windows:** keep both channels between `10%` and `100%` of `0.933 Vrms` (80% of the ±1.65 V range); pick the range from the first reading, step one range at a time, and close the new range relay before opening the old one (two range resistors in parallel for at most about 3 ms), so the I-V amplifier never runs without feedback.
- **Relays:** operate and release `3 ms` max each (DS G6K p2); wait for the I-V amplifier to settle after every change (settling time not estimated).
- **Measurement time:** `max(10 cycles, 10 ms)` per point; at `20 Hz` that is `0.5 s`.
- **Calibration:** open, short and load per range, stored with CRC; the per-range phase table absorbs the ADC1 / ADC2 skew only if the skew is fixed from start to start (not verified). No traceable C or L standard: do not claim C or L accuracy.
- **Out-of-region flag:** outside the regions of R6 and R7 the reading is shown with a flag.

## Host side (planned)
- SCPI over TCP is bridged from CAN-FD by the base module. Command names follow the other instruments (`MEAS:IMP?` style, *not designed*).
- A sweep result is a table of points (f, |Z|, θ, two derived values), about `1.5 kB` for 75 points.
