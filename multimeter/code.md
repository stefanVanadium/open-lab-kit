# Firmware notes

## First boot & calibration
1. Flash `STM32H7B0VBT6` over SWD (`25 MHz` HSE → `280 MHz`) with CAT II input disconnected.
2. Probe `M24C64` calibration (`0x50`) and module ID (`0x51`), then verify isolated SPI transaction to `AD7175-2` (`ID` register = `0x0CDx`) and `ADG1408` range latches across `ISO7741`.
3. Configure `AD7175-2` for `SINC3 + 50/60 Hz` simultaneous rejection (`5 / 10 / 20 SPS` for `5.5-digit` DC mode, `1 kSPS` fast mode for bargraph & continuity), run internal zero/full-scale self-cal, then store range constants into `M24C64` (`CRC32`).
4. Display: `DM-TFT40-389` (ST7701S), RGB565 over LTDC, 3-wire SPI init, `2×25` front header; backlight `18.6 V / 40 mA` through the front-panel boost, PWM on `LCD_BL`.

## Control shift register (`U15`/`U16`, 2× `74HC595`)
- 3 wires cross the barrier through `U14`: `CTRL_SER` (DS), `CTRL_SRCLK` (SHCP), `CTRL_RCLK` (STCP).
- Chain: `U14.OUTA` → `U15.DS`; `U15.Q7S` → `U16.DS`; `U16.Q7S` unused (no-connect). Clocks common; `~MR` = `+5VA`, `~OE` = `GNDA`.
- Mapping (`2026-12-14`): `U15.Q0..Q7` = `CTRL_K1`, `CTRL_K2`, `CTRL_K3`, `FUNC_A0`, `FUNC_A1`, `FUNC_A2`, `GAIN_A0`, `GAIN_A1`; `U16.Q0` = `GAIN_A2`.
- Shift order: after 9 clocks the first bit sent lands in `U16.Q0`, the last in `U15.Q0`. Send `GAIN_A2` first, then `GAIN_A1`, `GAIN_A0`, `FUNC_A2..A0`, `CTRL_K3..K1`; `CTRL_K1` is the last bit. Latch with `CTRL_RCLK`, then `~OE` is already low.

## Range/function multiplexers (`U6` input, `U5` gain)

`ADG1408` truth table (datasheet Table 9): `EN = 1` (tied to `+5VA`), address `A2 A1 A0`:

| Code `A2 A1 A0` | `U6` input (`FUNC_A`) | `U5` gain (`GAIN_A`) |
|---|---|---|
| `000` | `S1` = `DIV` (voltage / Ohms) | `S1` = 1 (`RF1` 0R; with mux Ron ≈ 1.005) |
| `001` | `S2` = `SENSE_MA` (400 mA shunt) | `S2` = 10.09 (`RF2` 9.09 k) |
| `010` | `S3` = `SENSE_10A` (10 A shunt) | `S3` = 101 (`RF3` 100 k) |
| `011` | `S4` = `MA_4M` (4 mA shunt, fixed `2026-12-14`) | `S4` = 25 (`RF4` 24 k) |
| `100` | unused | `S5` = 62.9 (`RF5` 61.9 k) |
| `101..111` | unused (`S6..S8` free for Ohms/diode etc.) | unused |

Relay states (`CTRL_K1..K3`, de-energised = NC):

| Relay | De-energised (0) | Energised (1) |
|---|---|---|
| `K1` range | 300 V leg `R300` 84.5 k | 20 V tap `R20` 1.43 M |
| `K2` ADC select | DC `OUT_BUF` | AC `RMS_OUT` (`AD8436`) |
| `K3` mA range | 400 mA shunt `RS_MA` 100 mΩ (`U6.S2`) | 4 mA shunt `R4MA` 10 Ω (`U6.S4`) |

Examples: 200 mV = `FUNC_A 000` + `GAIN_A 010`; 20 V = `000` + `000`; 10 A = `010` + `011`;
400 mA = `001` + `100`; 4 mA = `011` + `100`. `COM` is tied to `GNDA` by `R381` 0R
(star point, added `2026-12-14`).

## Hardware limits the firmware must respect
- **Auto-range hysteresis & relay safety:** switch `TQ2-5V` HV/4W relays ONLY when `ADG1408` connects safe attenuation or before input voltage exceeds `±18 V`; auto-step up to `300 V` range within `< 1 ms` if `AD7175-2` senses `> 95%` full-scale (`> 20.5 V` on `20 V` range) to keep the `OPA2188` buffer well inside `±15 V` supply rails!
- **Current range safety:** never toggle relays while measuring `10 A` (the `10 A` jack goes straight to its `10 mΩ` Kelvin shunt; only the `ADG1408` sense tap switches!).
- **Continuity latch:** sample comparator / fast ADC channel at `>= 2 kHz` and stretch buzzer pulse to `>= 50 ms` so brief probe brushes never miss a beep.
- **Zero-point / REL thermal tracking:** track `AD8436` / `AD7175-2` internal temperature sensor and flag user if temperature drifts `> 5 °C` from calibration temperature.

## MCU pin map (`U17`, STM32H7B0VBT6, LQFP-100)
LTDC / SPI2 / I2C1 / encoder pins follow the verified `bench_psu` map.

| Function | Pins |
|---|---|
| LTDC RGB565 | `R3..R7` = PA15, PA5, PA9, PE1, PE15; `G2..G7` = PA6, PC9, PB10, PB11, PC7, PD3; `B3..B7` = PD10, PE12, PA3, PB8, PB9; `PCLK` PE14, `DE` PE13, `HSYNC` PC6, `VSYNC` PA4. AF (DS13196 Table 8–12): LTDC = AF14 **except** PA15 `LCD_R3` = AF9 and PC9 `LCD_G3` = AF10 |
| Display init / control | `LCD_SPI_SCK` PB13, `LCD_SPI_MISO` PB14, `LCD_SPI_MOSI` PB15 (SPI2, AF5), `LCD_SPI_CS` PD11 (GPIO), `LCD_RST#` PD15 (GPIO), `LCD_BL` PA2 (GPIO/PWM) |
| Front panel encoders | `ENC_V_A` PD12, `ENC_V_B` PD13, `ENC_V_SW` PC13; `ENC_I_A` PE9, `ENC_I_B` PE11, `ENC_I_SW` PE10 |
| Front panel keys | `KEY_0..7` = PE0, PE2, PE3, PE4, PE5, PE6, PE7, PE8 (active low to GND on panel) |
| AD7175-2 SPI (via `U13`/`U14`) | `SPI_SCLK` PB3, `SPI_DOUT` (MISO) PB4, `SPI_DIN` (MOSI) PB5 (SPI1, AF5); `SPI_CS` PB12 (GPIO, software CS) |
| Control barrier (`U14`) | `CTRL_SER` PB0, `CTRL_SRCLK` PB1, `CTRL_RCLK` PB2 |
| EEPROMs on shared `I2C1` | `U21` calibration (`0x50`) + `U48` module ID (`0x51`); `I2C1_SCL` PB6, `I2C1_SDA` PB7 (AF4, `2×4.7 k` pull-ups); both powered from `+3V3` |
| USB-C UART (`U19`/`U20`) | `MCU_UART_TX` PD5 (USART2_TX, AF7), `MCU_UART_RX` PD6 (USART2_RX, AF7) |
| CAN-FD (`interface`) | `FDCAN_RX` PA11, `FDCAN_TX` PA12 (FDCAN1, AF9); `ISO1042DWR` on `interface` (bus side `+5V_SB`) |
| Bus control (`interface`) | `TERM_EN` PA0 (out, CAN split-termination switch), `ESTOP#_ISO` PA1 (in), `TRIG_A_ISO` PA7 (in); `BRICK_RC` hardware only (`PS3.6` RC) |
| SWD / boot | `SWDIO` PA13, `SWCLK` PA14 (AF0), `NRST` (100 nF; internal 40 k pull-up), `BOOT0` (10 k pulldown); `J5.6` (SWO) NC |
| Clock / core | `OSC_IN` PH0, `OSC_OUT` PH1 (`Y1` 25 MHz, 12 pF); `VCAP1/2` pins 48/73 → `C110/C111` 2.2 µF; `VDD` ×5, `VDDA`, `VREF+`, `VBAT` from `+3V3` |

## Front panel header `J7` (`2×25`, 2.54 mm)
| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | `+5V` | 2 | `+5V` |
| 3 | `GND` | 4 | `GND` |
| 5 | `+3V3` | 6 | `LCD_HSYNC` |
| 7 | `LCD_PCLK` | 8 | `GND` |
| 9 | `LCD_DE` | 10 | `LCD_R4` |
| 11 | `LCD_VSYNC` | 12 | `LCD_R6` |
| 13 | `LCD_R3` | 14 | `GND` |
| 15 | `LCD_R5` | 16 | `LCD_G3` |
| 17 | `LCD_R7` | 18 | `LCD_G5` |
| 19 | `LCD_G2` | 20 | `LCD_G7` |
| 21 | `LCD_G4` | 22 | `GND` |
| 23 | `LCD_G6` | 24 | `LCD_B4` |
| 25 | `GND` | 26 | `LCD_B6` |
| 27 | `LCD_B3` | 28 | `GND` |
| 29 | `LCD_B5` | 30 | `LCD_SPI_CS` |
| 31 | `LCD_B7` | 32 | `LCD_SPI_MISO` |
| 33 | `LCD_SPI_SCK` | 34 | `KEY_7` |
| 35 | `LCD_SPI_MOSI` | 36 | `ENC_V_B` |
| 37 | `LCD_RST#` | 38 | `ENC_I_B` |
| 39 | `LCD_BL` | 40 | `ENC_I_SW` |
| 41 | `ENC_V_A` | 42 | `KEY_0` |
| 43 | `ENC_I_A` | 44 | `KEY_1` |
| 45 | `ENC_V_SW` | 46 | `KEY_2` |
| 47 | `KEY_4` | 48 | `KEY_3` |
| 49 | `KEY_6` | 50 | `KEY_5` |

## USB-C (`J6`, isolated side on `+5V_ISO`/`GND_ISO`)
- `J6` DP1+DP2 → `USB_DP_CON`, DN1+DN2 → `USB_DN_CON`; `U18` USBLC6 sits in series (`USB_DP`/`USB_DN` to `U19.7/8`), `CC1/CC2` each `5.1 k` to `GND_ISO`, shield `EH ×4` to `GND_ISO`.
- `U19` CH343P: `VDD5` = `+5V_ISO`, `V3` (`V3_ISO`) decoupled by `C115`, feeds `VIO` and `U20.VCC2`; `VBUS` detects `USB_VBUS`; `UD+`/`UD-` = `USB_DP/DN`; `TXD` → `UART_ISO_TX` → `U20.IND`; `U20.OUTA` → `UART_ISO_RX` → `RXD`; `DTRTNOW/RTS/CTS/DSR/DCD/RI/ACT` NC (no auto-boot circuit; use `BOOT0`/`NRST` or SWD).
- `U20` ISO7741 forward: `INA` = `MCU_UART_TX` → `OUTA` = `UART_ISO_RX`; unused `INB/INC` tied to `GND`, `OUTB/OUTC` NC; side 1 on `+3V3`/`GND`, side 2 on `V3_ISO`/`GND_ISO`.

## DM-TFT40-389 panel mapping (datasheet VIPF=0101, MDT=0 → RGB565)
- FPC 45-pin: 1–4 resistive touch (unused), 5–6 GND, 7 `VCI` 3.3 V, 8 `IOVCC` 3.3 V, 9 `SDO` (optional / NC), 10 `SDI`, 11 `SCL`, 12 `CS`, 13 `RESET`, 14–37 `DB23..DB0`, 38 `DE`, 39 `PCLK`, 40 `HSYNC`, 41 `VSYNC`, 42 NC, 43 `LEDK`, 44 NC, 45 `LEDA`.
- Panel backlight: `LEDA/LEDK` 18.6 V / 40 mA typ. from the front-panel boost (`+5V` from `J7` pins 1–2).
- 16-bit RGB565 (`VIPF[3:0]=0101`, `MDT=0`): panel data pins are `DB20..DB16` = R4..R0, `DB13..DB8` = G5..G0, `DB4..DB0` = B4..B0; unused `DB23..DB21`, `DB15..DB14`, `DB7..DB5` tied to GND (or IOVCC).
- Front-panel PCB wires the header (`LCD_R3..R7`, `LCD_G2..G7`, `LCD_B3..B7` = LTDC RGB565 MSB-aligned bits) to those FPC pins: `LCD_R3..R7` → `DB16..DB20`, `LCD_G2..G7` → `DB8..DB13`, `LCD_B3..B7` → `DB0..DB4`. `LCD_SPI_*` → `SCL`/`SDI`/`CS`/`SDO`; `LCD_RST#` → `RESET`; `LCD_BL` → boost enable/PWM.
- Init sequence must set `C3h` (DE mode, `DE/Sync=0`) and the RGB interface colour format (`VIPF`/`MDT`) to match.
