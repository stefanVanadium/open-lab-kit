# Firmware notes

Pre-schematic: nothing here is written. These are the limits the firmware has to respect, each with its source in [vna.md](vna.md).

## Boot
1. `STM32H723` starts from its own flash and keeps `RF_EN` low (pull-down on the pin): the enable pins of all RF LDOs stay low through the AND with `ESTOP#`, so synthesizers, gain blocks and mixers are unpowered (S4).
2. Read the ID EEPROM (`M24C64`), publish the 64-bit ID, ask the base module for the power class over CAN-FD and stay in the low-power state (≤ 3 W) until it is granted (interface section 2).
3. Load the calibration tables with their CRC; refuse to report corrected data with a bad CRC (flag, not silent defaults).
4. Raise `RF_EN` only when the RF rails are requested by a sweep; program the synthesizers while the LDOs are on, then start the ADC.

## Limits
- **Reference:** one 26 MHz TCXO for all three synthesizers; TX and LO of a band come from the same chip family and the same reference, LO = TX + 10 kHz (vna.md 3.1).
- **ADF4351:** fPFD = 26 MHz, fractional mode limit 32 MHz, MOD = 2600 so the step is 10 kHz / D (DS ADF4351 p3, p21); write order of the registers, band-select time (80 µs, DS p13) and lock time before sampling: **not read yet**. Output power steps -4 / -1 / +2 / +5 dBm (DS p13, p17).
- **Si5351:** two synthesizers below 112.5 MHz, no limit of unique frequencies there; above 112.5 MHz at most two distinct frequencies (DS p16, not used in the low band). Output disable is not relied on for E-stop; the LDO enable is.
- **Mixers:** only the REF mixer and the selected TEST mixer are on (PWDN high on the other, < 10 mW, DS AD8342 p16). Switch the IF SPDT only while the mixer of the new channel has settled (time not estimated).
- **Sampling:** ADC1 (REF) and ADC2 (TEST) simultaneous at 400 kS/s (3.6 MSPS maximum, DS STM32H723 p1); N = 4000 samples, 100 IF periods, Hann window, DFT at the measured IF (the MCU crystal and the TCXO differ by tens of ppm, vna.md 3.4).
- **Overload:** keep the port levels below the mixer limits (+10 dBm rating, S2); never raise the synthesizer level while a port is unterminated at 1.5 GHz without the level plan of vna.md 3.2.
- **Calibration:** SOL on port 1 and thru + loads for S21 (one-path two-port). Standards are user supplied; store error terms with CRC per frequency list; invalidate them when the sweep grid changes.
- **Spectrum mode (planned):** TX off (RF_EN for the TX synthesizer low), LO swept, report every carrier twice (image at ±2 × IF) unless the user selects a filter; no absolute level claim without a calibrated gain table (vna.md 3.6).

## Host side (planned)
- SCPI over TCP is bridged from CAN-FD by the base module. Command names follow the other instruments (not designed).
- A sweep result is a table of points (f, S11, S21), 16 kB for 1001 points (vna.md 3.7).
