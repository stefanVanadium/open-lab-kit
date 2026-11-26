# Firmware notes

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`).
2. Probe `M24C64` (`0x50`), `DAC80502`, `ADS1256`, and `ADG1414` SPI daisy-chain.
3. Run `OPEN / SHORT / LOAD` calibration fixtures for LCR mode (`100 Hz`, `1 kHz`, `10 kHz`, `100 kHz`) and DC shunt offsets across `1 Ω / 100 Ω / 10 kΩ`; save to `M24C64` with `CRC32`.

## Hardware limits the firmware must respect
- **Discharge ZIF before auto-pinout scan:** always short DUT pins `(1, 2, 3)` through `10 kΩ` via `ADG1414` for `10 ms` and check `< 0.2 V` residual before starting auto-ID so a charged capacitor never damages the MUX!
- **Pulsed high-current sweep duty cycle:** above `50 mA` collector/drain current, enforce `<= 2 ms` on-time / `>= 40 ms` cool-down per point so `TO-92`/`SOT-23` DUTs never thermally drift or burn.
- **`ADG1414` `±15 V` rail safety:** never command `DAC80502` / `G6K` into `ADG1414` paths when `LM1875` sweep exceeds `±14.5 V`; high-voltage sweeps (`±15 V` to `±24 V`) use the `G6K-2F-Y` relay path only.
- **Thermal limit on `LM1875T`:** monitor `LM1875T` NTC; abort sweeps if temperature exceeds `80 °C`.
