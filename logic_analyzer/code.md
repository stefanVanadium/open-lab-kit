# Gateware and firmware notes

Pre-schematic: nothing here is written. These are the limits the gateware and firmware have to respect, each with its source in [logic_analyzer.md](logic_analyzer.md).

## Boot
1. `STM32H723` starts from its own flash, enables VREFBUF at 2.5 V (needs VDDA >= 2.8 V, datasheet p173) and sets both thresholds before the comparators are used. The DAC buffer stays off (range 0 to VREF+, output impedance 10.3 to 16 kohm).
2. The module asks the base module for its power class over CAN-FD and stays in the low-power state (<= 3 W) until it is granted. The FPGA is configured only after the grant (interface section 2).
3. Read the ID EEPROM (`M24C64`), publish the 64-bit ID, configure the ECP5 from `W25Q128JV` or from the MCU, then start the SDRAM controller.

## Limits
- **SDRAM write rate:** 16 bits at 100 MS/s = 200 MB/s. At 150 MHz the controller has 300 MB/s peak; refresh (8192 cycles per 64 ms) and row changes must fit in the remaining 33%. Do not raise the sample rate above 100 MS/s on 16 channels without run-length coding or fewer channels.
- **SDRAM clock:** never above 166 MHz (-6 grade, 0 to 70 °C).
- **Threshold range:** the usable probe range is 0 to 7.498 V (12-bit code x 2.5 V / 4096 x 3). Show the value in volts at the probe, not DAC counts.
- **Calibration:** per-pod gain and offset correction stored in the EEPROM with a CRC; the uncalibrated worst case is +-75 mV.
- **E-stop:** the TRIG output is gated in hardware by ESTOP#. Firmware must not be the only thing that holds TRIG off.
- **FMC readout:** FMC synchronous mode up to 137 MHz at 3.3 V (datasheet p135); the FPGA is a slave memory. Stop the capture before reading the SDRAM; reading while capturing is not designed.
- **Ethernet:** 100BASE-TX line rate 12.5 MB/s limits the dump, not the FMC.

## Host side (planned)
- SCPI over TCP port 5025 for settings (rate, channels, threshold, trigger, arm).
- A binary stream of 16-bit samples for the data, wrapped by a new libsigrok driver. PulseView then uses the I2C, SPI, UART and CAN decoders of libsigrokdecode. Not written.
