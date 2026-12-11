# Firmware notes

## STM32G431CBT6 pin map (LQFP-48, schematic `mcu` sheet, `2026-12-10`)

Clock: HSI 16 MHz → PLL 170 MHz (no crystal). `VREF+` = `REF5025` 2.500 V.

| Pin | Port | Net | Function |
|---:|---|---|---|
| 2 | PC13 | `TRIP` | input, hardware latch state (1 = tripped) |
| 3 | PC14 | `PRE_FLT#` | input, LM5177 fault (open drain, low = fault) |
| 4 | PC15 | `ESTOP#_ISO` | input, bus E-stop through ISO7741F |
| 5 | PF0 | `OUT_SW` | input, front-panel output toggle (also hard-wired to the output AND gate) |
| 6 | PF1 | `TRIG_A_ISO` | input, bus trigger through ISO7741F |
| 8 | PA0 | `V_SENSE` | ADC (60 V = 2.5 V) |
| 9 | PA1 | `I_SENSE` | ADC (10 A = 2.5 V) |
| 10 | PA2 | `OUT_EN` | output enable (AND with `OUT_SW` and `TRIP#` in hardware) |
| 11 | PA3 | `TRIP_RST` | pulse high to clear the latch |
| 12 | PA4 | `DAC_CS#` | GPIO, DAC80502 chip select |
| 13–15 | PA5–PA7 | `SPI1_SCK/MISO/MOSI` | DAC80502 + ADS1220 |
| 16 | PB0 | `NTC1` | ADC, heatsink NTC (also hardware OTP at 85 °C) |
| 17 | PB1 | `NTC2` | ADC, brick NTC |
| 18 | PB2 | `NTC3` | ADC, LM5177 / inductor NTC |
| 22 | PB10 | `LCD_CS#` | GPIO |
| 25 | PB11 | `TERM_EN` | GPIO, CAN termination on, through ISO7741F (display reset is tied to `NRST`) |
| 26 | PB12 | `SR_LATCH` | GPIO, 74HC595 / 74HC165 latch on the front panel |
| 27–29 | PB13–PB15 | `SPI2_SCK/MISO/MOSI` | TFT (ST7796S, SPI) + shift registers |
| 30, 31 | PA8, PA9 | `I2C2_SDA/SCL` | M24C64 calibration EEPROM (`0x50`) |
| 32 | PA10 | `FAN_PWM` | TIM1_CH3, 12 V fan through AO3400 |
| 33 | PA11 | `FDCAN_RX` | FDCAN1_RX (AF9) ← ISO1042 |
| 34 | PA12 | `FDCAN_TX` | FDCAN1_TX (AF9) → ISO1042 |
| 37, 38 | PA13, PA14 | SWD | |
| 39 | PA15 | `ADC_CS#` | GPIO |
| 40 | PB3 | `ADC_DRDY#` | EXTI, ADS1220 data ready |
| 41, 42 | PB4, PB5 | `ENC_I_A/B` | TIM3 encoder mode |
| 43, 44 | PB6, PB7 | `ENC_V_A/B` | TIM4 encoder mode |
| 45 | PB8-BOOT0 | `LCD_BL` | backlight PWM / GPIO; 10 kΩ pull-down keeps BOOT0 low |
| 46 | PB9 | `LCD_DC` | GPIO |

ADC channel numbers: check against RM0440 / the datasheet pin table before writing the ADC driver.

## Front panel header (2×15, 2.54 mm, contract)
`1,2 +5V · 3,4,6,13,16,22,29,30 GND_D · 5 +3V3_D · 7 SPI2_SCK · 8 SPI2_MOSI · 9 LCD_CS# · 10 LCD_DC · 11 NRST (display reset) · 12 LCD_BL · 14 SPI2_MISO (74HC165 keys) · 15 SR_LATCH · 17,18 ENC_V_A/B · 19,20 ENC_I_A/B · 21 OUT_SW · 23–28 reserved`

## First boot & calibration
1. Connect SWD with the brick disabled (`ESTOP#` low); power the floating side from a bench supply on `+12V_AUX`.
2. Check `M24C64` (`0x50`), `ADS1220` ID / DRDY, `DAC80502` SPI write, `ST7796S` init over SPI2.
3. **DAC80502 init order:** set `REF-PWDWN = 1` (internal reference off: the external `REF5025` drives `VREFIO`), then `REF-DIV = 1`, `BUFF-GAIN = 1` → outputs `0–2.5 V`. Both outputs power up at zero (`RSTSEL = AGND`).
4. On a blank `M24C64` (`CRC32` mismatch), boot in **UN-CALIBRATED SAFE MODE** (nominal gain/offset, `12 V / 1 A` limit banner until calibrated).
5. SCPI calibration over CAN-FD through the base module (`ISO1042`): `CAL:UNLOCK <pin>`, `CAL:VOLT <idx>,<mV>`, `CAL:CURR <idx>,<mA>`, `CAL:SAVE` (struct `v1` + `CRC32` at `0x0000`, backup at `0x0100`).

## Hardware behaviour the firmware relies on
- **The latch starts tripped.** After the rails are good and the self-test passes, pulse `TRIP_RST`. Read `TRIP` continuously; on a trip, set `OUT_EN = 0`, zero both DACs, show the cause (compare `V_SENSE`, `I_SENSE`, `NTC1` with the thresholds) and wait for a user reset.
- **Tracking is hardware.** `V_PRE` follows `V_OUT + 2 V` without the MCU. Firmware only enables the output and sets `VSET` / `ISET`.
- **Power limit:** enforce `V_SET × I_SET ≤ 350 W` in firmware (the hardware limits are `63 V` / `11 A`).
- **Output switch:** open it (`OUT_EN = 0`) only after ramping `ISET` to 0, so the MOSFET pair switches at near-zero current.
- **Fan:** `FAN_PWM` 30 % at 35 °C → 100 % at 60 °C (heatsink NTC). Firmware foldback from 70 °C, hardware trip at 85 °C.
