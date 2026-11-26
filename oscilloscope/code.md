# Firmware notes

## First boot & FPGA bring-up
1. Power rails check first (`1.1 V`, `1.8 V`, `3.3 V`, `±5 V`) before releasing FPGA `PROGRAMN`.
2. Flash `STM32H743VIT6` via SWD (`25 MHz` HSE → `480 MHz` SYSCLK).
3. Load ECP5 bitstream (`LFE5U-25F`) into `W25Q128JVSIQ` (via SPI master/JTAG bridge from `STM32H743` or Lattice cable), then assert `PROGRAMN` low → verify `DONE` high.
4. Initialize `HMCAD1511` over SPI (`3-wire` or `4-wire`): configure PLL / LVDS drive strength / dual-channel `250–500 MSPS` mode and enable test pattern (`ramp` / `deskew`) to lock ECP5 IDDR bit-slip alignment before switching to normal ADC capture.

## Hardware limits the firmware must respect
- **`HMCAD1511` supply & clock sequencing:** `1.8 V` `AVDD`/`DVDD` must be stable before applying sample clock from ECP5 PLL; never drive CMOS SPI pins above `3.6 V` (`1.8 V` or `3.3 V` IOVDD matched).
- **`LMH6518` absolute input swing:** never exceed `±2.0 V` into `LMH6518` input (`10x` / `100x` `G6K` attenuator relays MUST engage automatically whenever `V/div >= 200 mV/div` or ADC detects sustained rail clipping `> 50 ms`).
- **Relay break-before-make & contact protection:** wait `>= 5 ms` settle time after toggling `G6K-2F-Y-5V` AC/DC or attenuator relays before triggering capture or running auto-zero calibration.
- **USB isolation & grounding:** `ADuM3160` limits USB to **Full Speed (`12 Mbps`)** — transfer compressed waveform decimation buffers (`1–4 kpts` screen frames) continuously and stream deep `32 MB` SDRAM dumps on `SINGLE`/`STOP` requests.
- **MSO input safety:** `SN74LVC8T245` translates `1.8–5.0 V` logic signals to `3.3 V`; never expose MSO header pins to `> 5.5 V` (front series `100 Ω` + `BAV99` protect against brief overshoots only).
- **Display bus (`ST7796S`):** run `STM32H743` FMC `8-bit` 8080 parallel at `<= 25–30 MHz` write cycle to stay inside `ST7796S` write timing (`twc ~33 ns`) while leaving CPU free via MDMA.
