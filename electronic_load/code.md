# Firmware notes

## First boot & calibration
1. Flash `STM32G431CBT6` over SWD (`25 MHz` HSE → `170 MHz`).
2. Probe `M24C64` (`0x50`), `DAC80502`, `ADS1256` DRDY (`50–1000 SPS` config), and `ST7796S` display.
3. On blank `M24C64`, limit max sink to `10 W` (`1 A`) until calibrated via SCPI (`CAL:VOLT`, `CAL:CURR`, `CAL:SAVE` with `CRC32`).

## Hardware limits the firmware must respect
- **Reverse-polarity & enable sequencing:** keep back-to-back `BSC070N10NS5` input FETs **OFF** whenever `V_DUT < +0.3 V` or `V_DUT > 62.0 V`; zero `DAC80502` `I_SET` (`0 mA`) **before** enabling input FETs to prevent a massive inrush spike.
- **Continuous power & SOA foldback:** enforce `V_DUT * I_TOTAL <= 150 W` continuously (`<= 200 W` for max `30 s` if heatsink NTC `< 55 °C`). Above `62.0 V` or `15.5 A`, trip hardware/software fault and open input FETs within `< 1 ms`.
- **Thermal derating:** fan PWM ramps `30% → 100%` across `35 °C → 65 °C`; linearly derate max power above `70 °C`, hard shutoff at `85 °C`.
- **Battery discharge mode:** sample `V_SENSE` (`4-wire` if connected, else `2-wire`) at `10 Hz`; immediately open input FETs when `V_DUT <= V_CUTOFF` for `500 ms` (debounce transient sag at high pulse loads).
- **CV / CR / CP outer loop rate:** run outer PID at `1–2 kHz` using `ADS1256` / `STM32` fast ADC readback (`I_SET` clamped strictly inside hardware `OCP`/`OPP`).
