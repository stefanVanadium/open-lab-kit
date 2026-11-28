# Firmware notes

## First boot & calibration
1. Connect SWD (`SWDIO`, `SWCLK`, `GND`, `3V3`) with the `CHS4004848` brick disabled (`SKM10C-12` or a `5 V` bench rail powering control logic only).
2. Verify `STM32G431` clock (`25 MHz` HSE → `170 MHz` SYSCLK), `M24C64` probe (`0x50`), `ADS1220` ID/DRDY, `DAC80502` SPI write, and `ST7796S` display init over `8-bit` 8080 parallel.
3. On blank `M24C64` (`CRC32` mismatch), boot in **UN-CALIBRATED SAFE MODE** (fallback nominal gain/offset, max `12 V / 1 A` limit banner on screen until calibrated).
4. Run Python SCPI calibration script over isolated USB-C (`115200` / `921600` baud, `CH343P`):
   - `CAL:UNLOCK <pin>`
   - `CAL:VOLT <point_idx>,<measured_mv>` (4-point piecewise linear fit)
   - `CAL:CURR <point_idx>,<measured_ma>` (4-point fit)
   - `CAL:SAVE` (writes struct `v1` + `CRC32` to `M24C64` pages `0x0000` and backup `0x0100`).

## Hardware limits the firmware must respect
- **Shared `350 W` main output + `400 W` total bus cap:** enforce `V_SET * I_SET <= 350 W` on main terminals, and dynamically trim main `I_LIMIT` if `TPS26750` reports >`60 W` active PD load (`P_MAIN + P_PD <= 380 W`).
- **Pre-regulator tracking headroom (`LM5177`):** always command `V_PRE = clamp(V_OUT + 2.0 V, 3.5 V, 62.0 V)` **before** ramping `DAC_VSET` up, and wait for `V_PRE` slew **after** ramping `DAC_VSET` down (bleed FET/resistor active during downward steps).
- **`LM5177` `60 V` / `80.5 V` OVP2 safety:** never set `ATRK` above `62.0 V` pre-reg equivalent; if `V_OUT > 58.0 V` causes insufficient linear headroom, cap calibrated max output to `58.0–60.0 V` per bring-up test.
- **Linear pass MOSFET thermal protection:** `IPP075N15N3G` (`×2`) dissipates `~20 W` at `10 A × 2 V`, rising sharply during rapid short-circuit transients before `LM5177` slews down. Ramp `12 V` PWM fan from `30%` at `35 °C` to `100%` at `60 °C`; cut output relay `HK4100F` immediately if heatsink NTC > `85 °C` or the `CHS4004848` brick NTC > `75 °C` (check against the CHS400 datasheet baseplate limit).
- **Output disconnect sequencing:** turn `DAC_VSET` and `DAC_ISET` to `0` (`< 2 ms`) before opening/closing `HK4100F` relay so relay contacts never break `10 A` DC under arc.
- **I2C addresses:** `M24C64` `0x50`, `TPS26750` `0x20` (verify strap), `BQ25756` driven autonomously by `TPS26750` (`I2Cc`).
