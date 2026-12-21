# Firmware notes

## STM32H7B0VBT6 pin map (LQFP-100, schematic `mcu` sheet, `2026-12-11`)

Clock: HSE 25 MHz crystal (`XXCEELNANF-25MHZ`, 2 × 12 pF) → PLL1 280 MHz; PLL3 gives the LTDC pixel clock (~18 MHz for 480 × 480 at 60 Hz, check the ST7701S porches). `VREF+` = `REF5025` 2.500 V. Supply: LDO, `VCAP1/2` 2.2 µF each. Every alternate function below is on a pin that has it in ST's open pin data (`STM32H7B0VBTx.xml`); the AF numbers come from CubeMX / DS13196 Table 8 when the firmware is written. `PB3`/`PB4` (SPI1) are JTAG pins: debug is SWD only.

| Pin | Port | Net | Function |
|---:|---|---|---|
| 1 | PE2 | `PRE_FLT#` | input, LM5177 fault (open drain, low = fault) |
| 2 | PE3 | `ESTOP#_ISO` | input, bus E-stop through ISO7741F |
| 3 | PE4 | `OUT_SW` | input, front-panel output toggle (also hard-wired to the output AND gate) |
| 4 | PE5 | `TRIG_A_ISO` | EXTI, bus trigger through ISO7741F |
| 5 | PE6 | `TERM_EN` | GPIO, CAN termination on, through ISO7741F |
| 7 | PC13 | `TRIP` | input, hardware latch state (1 = tripped) |
| 12 | PH0 | `OSC_IN` | HSE 25 MHz crystal |
| 13 | PH1 | `OSC_OUT` | HSE 25 MHz crystal |
| 15 | PC0 | `V_SENSE` | ADC1_INP10 (60 V = 2.5 V) |
| 16 | PC1 | `I_SENSE` | ADC1_INP11 (10 A = 2.5 V) |
| 23 | PA1 | `BUZ_PWM` | TIM2_CH2 PWM to the buzzer driver (100 Ω gate resistor, 100 kΩ pull-down) |
| 24 | PA2 | `LCD_BL` | TIM5_CH3 PWM to the backlight driver on the front panel; 100 kΩ pull-down |
| 25 | PA3 | `LCD_B5` | LTDC_B5 |
| 28 | PA4 | `LCD_VSYNC` | LTDC_VSYNC |
| 29 | PA5 | `LCD_R4` | LTDC_R4 |
| 30 | PA6 | `LCD_G2` | LTDC_G2 |
| 32 | PC4 | `NTC3` | ADC1_INP4, LM5177 / inductor NTC |
| 34 | PB0 | `NTC1` | ADC1_INP9, heatsink NTC (also hardware OTP at 85 °C) |
| 35 | PB1 | `NTC2` | ADC1_INP5, brick NTC |
| 39 | PE9 | `ENC_I_A` | TIM1_CH1 encoder |
| 41 | PE11 | `ENC_I_B` | TIM1_CH2 encoder |
| 42 | PE12 | `LCD_B4` | LTDC_B4 |
| 43 | PE13 | `LCD_DE` | LTDC_DE |
| 44 | PE14 | `LCD_PCLK` | LTDC_CLK |
| 45 | PE15 | `LCD_R7` | LTDC_R7 |
| 46 | PB10 | `LCD_G4` | LTDC_G4 |
| 47 | PB11 | `LCD_G5` | LTDC_G5 |
| 51 | PB12 | `SR_LATCH` | GPIO, 74HC595 / 74HC165 latch |
| 52 | PB13 | `SPI2_SCK` | SPI2: ST7701S 3-wire init (9-bit) + 74HC595 / 74HC165 |
| 53 | PB14 | `SPI2_MISO` | SPI2, 74HC165 keys |
| 54 | PB15 | `SPI2_MOSI` | SPI2, to ST7701S SDI and 74HC595 |
| 55 | PD8 | `OUT_EN` | output enable (AND with OUT_SW and TRIP# in hardware) |
| 56 | PD9 | `TRIP_RST` | pulse high to clear the latch; never hold it high, SET and RESET high together release `TRIP#` |
| 57 | PD10 | `LCD_B3` | LTDC_B3 |
| 58 | PD11 | `LCD_CS#` | GPIO, ST7701S chip select |
| 59 | PD12 | `ENC_V_A` | TIM4_CH1 encoder |
| 60 | PD13 | `ENC_V_B` | TIM4_CH2 encoder |
| 62 | PD15 | `LCD_RST#` | GPIO, ST7701S reset, 10 kΩ pull-up |
| 63 | PC6 | `LCD_HSYNC` | LTDC_HSYNC |
| 64 | PC7 | `LCD_G6` | LTDC_G6 |
| 65 | PC8 | `FAN_PWM` | TIM3_CH3, 12 V fan through AO3400 |
| 66 | PC9 | `LCD_G3` | LTDC_G3 |
| 68 | PA9 | `LCD_R5` | LTDC_R5 |
| 70 | PA11 | `FDCAN_RX` | FDCAN1_RX ← ISO1042 |
| 71 | PA12 | `FDCAN_TX` | FDCAN1_TX → ISO1042 |
| 72 | PA13 | `SWDIO` | SWD |
| 76 | PA14 | `SWCLK` | SWD |
| 77 | PA15 | `LCD_R3` | LTDC_R3 |
| 78 | PC10 | `EXP_TX` | USART3_TX, expansion header `J17` |
| 79 | PC11 | `EXP_RX` | USART3_RX, expansion header `J17` |
| 80 | PC12 | `EXP_EN` | GPIO, expansion header `J17` enable |
| 83 | PD2 | `EXP_DET` | GPIO input, expansion header `J17` detect (10 kΩ pull-up to `+3V3_D`, plug-in board pulls low) |
| 84 | PD3 | `LCD_G7` | LTDC_G7 |
| 85 | PD4 | `DAC_CS#` | GPIO, DAC80502 chip select |
| 86 | PD5 | `ADC_CS#` | GPIO, ADS1220 chip select |
| 87 | PD6 | `ADC_DRDY#` | EXTI, ADS1220 data ready |
| 89 | PB3 | `SPI1_SCK` | SPI1, DAC80502 + ADS1220 |
| 90 | PB4 | `SPI1_MISO` | SPI1 |
| 91 | PB5 | `SPI1_MOSI` | SPI1 |
| 92 | PB6 | `I2C1_SCL` | I2C1: calibration EEPROM 0x50, module ID EEPROM 0x51 |
| 93 | PB7 | `I2C1_SDA` | I2C1 |
| 95 | PB8 | `LCD_B6` | LTDC_B6 |
| 96 | PB9 | `LCD_B7` | LTDC_B7 |
| 98 | PE1 | `LCD_R6` | LTDC_R6 |

Unused (no connect): pins 8, 9, 17, 18, 22, 31, 33, 36, 37, 38, 40, 61, 67, 69, 81, 82, 88, 97.

## Front panel header (2×25, 2.54 mm, `PZ254V-12-50P`, contract)
`1 +5V · 2 +5V · 3 GND_D · 4 GND_D · 5 +3V3_D · 6 GND_D · 7 LCD_PCLK · 8 GND_D · 9 LCD_DE · 10 LCD_HSYNC · 11 LCD_VSYNC · 12 GND_D · 13 LCD_R3 · 14 LCD_R4 · 15 LCD_R5 · 16 LCD_R6 · 17 LCD_R7 · 18 GND_D · 19 LCD_G2 · 20 LCD_G3 · 21 LCD_G4 · 22 LCD_G5 · 23 LCD_G6 · 24 LCD_G7 · 25 GND_D · 26 GND_D · 27 LCD_B3 · 28 LCD_B4 · 29 LCD_B5 · 30 LCD_B6 · 31 LCD_B7 · 32 GND_D · 33 SPI2_SCK · 34 SPI2_MOSI · 35 SPI2_MISO · 36 LCD_CS# · 37 LCD_RST# · 38 LCD_BL · 39 SR_LATCH · 40 GND_D · 41 ENC_V_A · 42 ENC_V_B · 43 ENC_I_A · 44 ENC_I_B · 45 OUT_SW · 46 GND_D · 49 GND_D · 50 GND_D · 47, 48 reserved`

Display: `DM-TFT40-389` (4.0" 480 × 480, `ST7701S`, 45-pin FPC). RGB565 uses panel bits R3–R7, G2–G7, B3–B7 (the mapping to the panel's DB23–DB0 is done on the front panel PCB, ST7701S RGB mode set over SPI). The backlight is 18.6 V / 40 mA (its datasheet, 5.4): its boost LED driver goes on the front panel PCB, driven by `LCD_BL`.

## Expansion header `J17` (2×5, 2.54 mm, DNP)
`1 +3V3_D · 2 +5V · 3 GND_D · 4 EXP_TX (PC10, USART3_TX) · 5 EXP_RX (PC11, USART3_RX) · 6 I2C1_SCL · 7 I2C1_SDA · 8 EXP_EN (PC12) · 9 EXP_DET (PD2, pulled up on the mainboard, low = plug-in board present) · 10 GND_D`. Buzzer: `BUZ_PWM` (PA1, TIM2_CH2).

## First boot & calibration
1. Connect SWD with the brick disabled (`ESTOP#` low); power the floating side from a bench supply on `+12V_AUX`.
2. **DAC80502 init order:** set `REF-PWDWN = 1` (internal reference off: the external `REF5025` drives `VREFIO`), then `REF-DIV = 1`, `BUFF-GAIN = 1` → outputs `0–2.5 V`. Both outputs power up at zero (`RSTSEL = AGND`). Make this the first DAC transaction. Keep output inhibited until PSU-05 is validated.
3. Check `M24C64` (`0x50`), `ADS1220` ID / DRDY, `DAC80502` SPI write, `ST7701S` init over SPI2 (3-wire, 9-bit), then LTDC on.
4. On a blank `M24C64` (`CRC32` mismatch), boot in **UN-CALIBRATED SAFE MODE** (nominal gain/offset, `12 V / 1 A` limit banner until calibrated).
5. SCPI calibration over CAN-FD through the base module (`ISO1042`): `CAL:UNLOCK <pin>`, `CAL:VOLT <idx>,<mV>`, `CAL:CURR <idx>,<mA>`, `CAL:SAVE` (struct `v1` + `CRC32` at `0x0000`, backup at `0x0100`).

## Hardware behaviour the firmware relies on
- **The latch starts tripped.** After the rails are good and the self-test passes, pulse `TRIP_RST`. Read `TRIP` continuously; on a trip, set `OUT_EN = 0`, zero both DACs, show the cause (compare `V_SENSE`, `I_SENSE`, `NTC1` with the thresholds) and wait for a user reset.
- **Tracking is hardware.** `V_PRE` follows `V_OUT + 2 V` without the MCU. Firmware only enables the output and sets `VSET` / `ISET`.
- **Power limit:** enforce `V_SET × I_SET ≤ 300 W` continuous (up to 350 W for a short time only) in firmware (the hardware trips are about `62 V` / `11 A`).
- **Output switch:** open it (`OUT_EN = 0`) only after ramping `ISET` to 0, so the MOSFET pair switches at near-zero current.
- **Fan:** `FAN_PWM` 30 % at 35 °C → 100 % at 60 °C (heatsink NTC). Firmware foldback from 70 °C, hardware trip at 85 °C.

## Validation backlog

Track these requirements with the [hardware review](bench_psu.md#review-backlog-2026-12-21). The existing behaviour above describes design intent. Firmware changes and measurements are still pending.

- [ ] **PSU-01–03** Keep OUT_EN low through boot, watchdog and reset. Inhibit reset during an active fault, require a deliberate restart and record the latched cause. Verify that a stuck reset or hung MCU cannot defeat hardware shutdown. A normal ISET ramp must never delay emergency shutdown.
- [ ] **PSU-04–05** Validate PC0/PC1 acquisition after any input isolation. Capture VREF_2V5, DAC startup, ADC codes and protection thresholds before and after the first SPI write, including brownouts and failed initialization. Keep outputs disabled on any failed self-test.
- [ ] **PSU-06, PSU-08–09** Enforce the measured V/I envelope on front panel, presets and remote commands. Calibrate local and remote voltage, shunt and external current separately over temperature. Reject unattainable limits. Check zero, minimum usable current, range transitions and full-scale headroom before claiming 10 A.
- [ ] **PSU-13–14** Report residual terminal voltage after OUTPUT OFF and show DISCHARGING until below the validated threshold. Detect invalid sense readings. Verify the indication against an independent meter and check restart with a charged load.
- [ ] **PSU-15** Qualify fan startup, tach loss, sensor open/short and thermal foldback with the selected fan interface. Keep 350 W disabled until duration, cooldown and temperature limits are tested. Verify that presets and remote control cannot bypass derating.
