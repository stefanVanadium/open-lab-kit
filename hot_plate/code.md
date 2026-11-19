# Firmware notes (Shared Heater Controller Core)

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`) with `230 V AC` heater disconnected.
2. Probe `M24C64` (`0x50`) and `MAX31856` SPI (`CR0`: `50 Hz` rejection enabled, `K-type`, `4-sample` average).
3. Verify `H11AA1M` zero-cross interrupt pulses (`100 Hz` at `50 Hz` mains) and `WD_HEARTBEAT` charge-pump (`1–5 kHz` square wave required to keep `HF115F` safety contactor energized).
4. Run `PID` step-response autotune and thermocouple offset calibration against an ice-bath / boiling / calibrated probe; store into `M24C64` (`CRC32`).

## Hardware limits the firmware must respect
- **Watchdog charge pump:** toggle `WD_HEARTBEAT` strictly from the verified PID control loop (only when `MAX31856` fault register `SR == 0x00` and `|T_PRIMARY - T_SECONDARY| < 25 °C` during steady-state). Any open/short thermocouple or sensor discrepancy immediately stops `WD_HEARTBEAT`, dropping `HF115F` in hardware.
- **Zero-cross burst firing:** update `BTA24` gate trigger ONLY on `H11AA1M` zero-crossing edges using a `100`-slot Bresenham distributor (`0–100%` power = `0–100` half-cycles/sec).
- **Thermal runaway guard:** if heater duty `> 50%` for `> 20 s` and `dT/dt < 0.2 °C/s` (detached thermocouple!), abort immediately and latch `THERMAL RUNAWAY` fault until power cycle.
- **Cool-down fan:** run `12 V` cooling fan at `100%` during `COOL` phase and whenever `T_PLATE > 55 °C`.
