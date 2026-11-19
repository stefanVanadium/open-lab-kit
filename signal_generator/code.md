# Firmware notes

## First boot & calibration
1. Verify power rails (`±13.5 V_A`, `5 V`, `3.3 V`, `1.8 V`, `1.1 V`) before releasing ECP5 `PROGRAMN`.
2. Flash `STM32H743VIT6` (`SWD`), load ECP5 bitstream into `W25Q128JVSIQ`, confirm `DONE` high.
3. Calibrate per-channel `DAC904` amplitude scale, `DAC80502` DC offset zero/gain, `-20 dB` relay attenuator exact factor, and `100 MHz` crystal ppm offset into `M24C64` (`CRC32`).

## Hardware limits the firmware must respect
- **`THS3091` thermal & swing limits:** cap `|V_AC_PEAK + V_DC_OFFSET| <= 11.0 V` at the `THS3091` output (`±5.5 V` into `50 Ω` / `±11 V` Hi-Z) to avoid op-amp saturation distortion on `±13.5 V` rails; derate or disable outputs if `THS3091` board NTC > `85 °C`.
- **Relay switching transient:** mute `DAC904` digital amplitude (`0`) for `5 ms` around toggling `G6K-2F-Y` output enable or `-20 dB` attenuator relays to prevent contact wear and glitch spikes on sensitive DUTs.
- **Load impedance scaling:** display automatically doubles/halves shown Vpp/Vrms depending on user-selected `50 Ω` vs `Hi-Z` mode (does not change hardware DAC swing — only readout scaling).
- **`FREQ IN` protection:** `TLV3501` input clamps at `±5 V` via `BAV99` + series limiting resistor; firmware alerts user on over-amplitude/clipping if input duty/latch saturates.
