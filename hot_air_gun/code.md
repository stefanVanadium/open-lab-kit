# Firmware notes (Shared Heater Controller Core)

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`) with `230 V AC` wand heater unplugged.
2. Verify `MAX31856` SPI read, `24 V` blower PWM sweep (`25 kHz` on `BSC070N10NS5`), blower current sense (`OPA2188`), cradle reed switch polarity, and `H11AA1M` zero-cross sync.
3. Run PID autotune at `30%`, `60%`, and `100%` airflow (gain scheduling vs blower PWM!) and store PID coefficients + thermocouple offset in `M24C64` (`CRC32`).

## Hardware limits the firmware must respect
- **Cradle & cooldown state machine:** when cradle reed switch goes active (`WAND_IN_CRADLE`), immediately command `heater_duty = 0%`, stop `WD_HEARTBEAT` (or hold `HF115F` open), and hold `fan_pwm = 100%` until `T_NOZZLE <= 80 °C` (minimum `30 s` cooldown), then spin fan down to `0%` (`SLEEP`).
- **Minimum safe airflow:** clamp minimum active-heating `fan_pwm >= 20%` and verify measured blower current `> 50 mA` before enabling `BTA24` zero-cross bursts.
- **Nozzle thermocouple offset:** store per-nozzle offset compensation in `M24C64` (narrow `3 mm` nozzle restricts flow and elevates internal wand TC vs air jet exit temp).
