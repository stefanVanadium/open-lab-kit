# Firmware notes

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`) with CAT II input disconnected.
2. Probe `M24C64` (`0x50`) and verify isolated SPI transaction to `AD7175-2` (`ID` register = `0x0CDx`) and `ADG1408` range latches across `ISO7741`.
3. Configure `AD7175-2` for `SINC3 + 50/60 Hz` simultaneous rejection (`5 / 10 / 20 SPS` for `5.5-digit` DC mode, `1 kSPS` fast mode for bargraph & continuity), run internal zero/full-scale self-cal, then store range constants into `M24C64` (`CRC32`).

## Hardware limits the firmware must respect
- **Auto-range hysteresis & relay safety:** switch `TQ2-5V` HV/4W relays ONLY when `ADG1408` connects safe attenuation or before input voltage exceeds `±18 V`; auto-step up to `300 V` range within `< 1 ms` if `AD7175-2` senses `> 95%` full-scale (`> 20.5 V` on `20 V` range) to keep the `OPA2188` buffer well inside `±15 V` supply rails!
- **Current range safety:** never toggle relays while measuring `10 A` (the `10 A` jack goes straight to its `10 mΩ` Kelvin shunt; only the `ADG1408` sense tap switches!).
- **Continuity latch:** sample comparator / fast ADC channel at `>= 2 kHz` and stretch buzzer pulse to `>= 50 ms` so brief probe brushes never miss a beep.
- **Zero-point / REL thermal tracking:** track `AD8436` / `AD7175-2` internal temperature sensor and flag user if temperature drifts `> 5 °C` from calibration temperature.
