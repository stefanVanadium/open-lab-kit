# Firmware notes

## First boot & calibration
1. Flash `STM32H7B0VBT6` over SWD (`25 MHz` HSE → `280 MHz`) with CAT II input disconnected.
2. Probe `M24C64` (`0x50`) and verify isolated SPI transaction to `AD7175-2` (`ID` register = `0x0CDx`) and `ADG1408` range latches across `ISO7741`.
3. Configure `AD7175-2` for `SINC3 + 50/60 Hz` simultaneous rejection (`5 / 10 / 20 SPS` for `5.5-digit` DC mode, `1 kSPS` fast mode for bargraph & continuity), run internal zero/full-scale self-cal, then store range constants into `M24C64` (`CRC32`).
4. Display: `DM-TFT40-389` (ST7701S), RGB565 over LTDC, 3-wire SPI init, `2×25` front header; backlight `18.6 V / 40 mA` through the front-panel boost, PWM on `LCD_BL`.

## Control shift register (`U15`/`U16`, 2× `74HC595`)
- 3 wires cross the barrier through `U14`: `CTRL_SER` (DS), `CTRL_SRCLK` (SHCP), `CTRL_RCLK` (STCP).
- `U16.Q7S` → `U15.DS`; the clocks are common; `~MR` = `+5VA`, `~OE` = `GNDA`.
- Mapping (`2026-12-14`): `U15.Q0..Q7` = `CTRL_K1`, `CTRL_K2`, `CTRL_K3`, `FUNC_A0`, `FUNC_A1`, `FUNC_A2`, `GAIN_A0`, `GAIN_A1`; `U16.Q0` = `GAIN_A2`.
- The first bit shifted in ends at `U15.Q7` after 16 clocks; the firmware must use this order.

## Hardware limits the firmware must respect
- **Auto-range hysteresis & relay safety:** switch `TQ2-5V` HV/4W relays ONLY when `ADG1408` connects safe attenuation or before input voltage exceeds `±18 V`; auto-step up to `300 V` range within `< 1 ms` if `AD7175-2` senses `> 95%` full-scale (`> 20.5 V` on `20 V` range) to keep the `OPA2188` buffer well inside `±15 V` supply rails!
- **Current range safety:** never toggle relays while measuring `10 A` (the `10 A` jack goes straight to its `10 mΩ` Kelvin shunt; only the `ADG1408` sense tap switches!).
- **Continuity latch:** sample comparator / fast ADC channel at `>= 2 kHz` and stretch buzzer pulse to `>= 50 ms` so brief probe brushes never miss a beep.
- **Zero-point / REL thermal tracking:** track `AD8436` / `AD7175-2` internal temperature sensor and flag user if temperature drifts `> 5 °C` from calibration temperature.
