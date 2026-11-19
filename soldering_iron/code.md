# Firmware notes (Shared Heater Controller Core)

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`) with handpiece unplugged.
2. Verify `M24C64` (`0x50`), `ADS1220` (`DRDY` & internal temp sensor for CJC), `AP33772S` I2C PD status, and `INA240A1` zero offset.
3. Calibrate `C245` and `T12` thermocouple conversion factors (`µV/°C`) at `200 / 300 / 400 °C` and store separate PID + gain profiles in `M24C64` (`CRC32`).

## Hardware limits the firmware must respect
- **Mandatory `2 ms` thermocouple blanking & bootstrap window:** NEVER exceed `90%` PWM duty (`18 ms` ON / `2 ms` OFF in every `20 ms` frame). Sample `ADS1220` starting `500 µs` **after** turning off `BSC070N10NS5` so `OPA2188` and `BAV99` recover fully from the `24–28 V` inductive flyback edge.
- **Open-cartridge / fault guard:** if `ADS1220` reads open-circuit saturation OR `INA240` measures `< 50 mA` while FET is ON, immediately disable PWM (`NO CARTRIDGE` banner) — hot-swapping `C245` tips must never arc!
- **Stand sleep & auto-off:** when `TIP_SLEEP` pulls low, drop setpoint immediately to `180 °C`; if docked `> 10 min`, set setpoint to `0 °C` (`OFF`).
- **Peak current scaling on `28 V` PD:** if running on USB-C PD (`AP33772S`) with a `2.5 Ω` `C245` tip, limit max PWM duty to `75%` or check `AP33772S` negotiated `I_MAX` (`<= 5 A` avg, or `100 W` cap) so the PD brick never trips OCP.
