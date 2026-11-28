# oscilloscope

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Scope](https://img.shields.io/badge/DSO-2ch%20%2B%208ch%20MSO%20(500MSPS)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A 2-channel + 8-channel mixed-signal bench oscilloscope (`500 MSPS/ch` dual / `1 GSPS` single, `50–100 MHz` analog bandwidth) powered by `HMCAD1511`, a Lattice `ECP5` FPGA, and `STM32H743` — built as a `3U × 28 HP` Eurocard plug-in module for the [Open Lab Frame](../FRAME.md).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Pre-frame concept render" width="680">
</p>
<p align="center"><sub>Pre-frame concept render (superseded by <a href="../FRAME.md">FRAME.md</a>); new render pending.</sub></p>

## Highlights

- **2 analog channels + EXT TRIG + 8-ch MSO logic analyzer**: simultaneous analog and `1.8–5.0 V` digital debugging
- **Real high-speed front-end**: `G6K-2F-Y` AC/DC & 10x/100x attenuator relays, `ADA4817-1` `1 GHz` FET buffer, `LMH6518` SPI VGA, `THS4551` FDA
- **Fast digitizer + deep memory**: `HMCAD1511` (`500 MSPS/ch` dual, `1 GSPS` single) into `LFE5U-25F` FPGA (open-source `Yosys + nextpnr-ecp5`) + `32 MB` SDRAM
- **Ultra-low-noise analog rails**: `TPS7A4701` / `TPS7A3301` `±5 V` LDOs behind `TPS65131`
- **Galvanically isolated USB-C (USBTMC)**: `ADuM3160` + `B0505S-1WR3` prevents ground loops to your PC
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`, `60 FPS` parallel bus), `3× EC11` encoders, `8` tactile keys, `1 kHz` probe comp loop
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ADUM3160` + `B0505S`) native USB-C works driverless on Linux, macOS, and Windows (USBTMC + CDC-ACM, SCPI + CSV/JSON streaming) directly or via the shared `lab_hub`

## How it works

```
BNC CH1/CH2 ─ Relays ─ ADA4817 ─ LMH6518 ─ THS4551 ─► HMCAD1511 ─► LFE5U-25F FPGA ◄─ 32 MB SDRAM
MSO 8-ch ──── SN74LVC8T245 ────────────────────────────────────────►       │
                                                                    STM32H743VIT6 ─► 3.5" TFT + Isolated USB-C
```

`LFE5U-25F` deserializes high-speed LVDS samples from `HMCAD1511` + `8` MSO channels, handles hardware triggering and deep `32 MB` SDRAM buffering, while `STM32H743` (`480 MHz`) renders `60 FPS` waveforms to the `3.5"` `ST7796S` display and serves `USBTMC`/`SCPI`.

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration procedures are in **[oscilloscope.md](oscilloscope.md)**.

## Specs (planned)

| | |
|---|---|
| Analog channels | `2` (`CH1`, `CH2`) + `EXT TRIG` (`1 MΩ // ~15 pF`), `1 mV/div – 10 V/div` |
| Bandwidth / Sample rate | `50–100 MHz` class, `500 MSPS/ch` (`2ch`) / `1 GSPS` (`1ch`) |
| Logic Analyzer (MSO) | `8` digital channels (`1.8–5.0 V` tolerant) |
| Memory / FPGA / MCU | `32 MB` SDRAM + `LFE5U-25F` (`Yosys/nextpnr`) + `STM32H743VIT6` |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `3× EC11`, `8` keys |
| Form factor & Power | `3U × 28 HP` Eurocard (`100 × 160 mm` Mainboard), `+48 V` SELV via `DIN 41612 F` (`Harting 09061486901`), Mean Well `SKM30C-12` (30 W), no `230 V` parts |
| Calibration & Isolation | `M24C64` cal + slot ID EEPROMs, `ADuM3160` isolated USB (`USBTMC`), earth-referenced BNC shells |
| Host / PC link | Backplane USB 2.0 to `lab_hub` (`DIN 41612 F`, plus `TRIG_A/B` & `10 MHz` ref) or isolated USB-C (`ADuM3160` + `B0505S`, `2.5 kVrms`), driverless USBTMC + CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost (`2026-11-28`) | `~$822` (`~€751` / `~4,011 RON`) landed in RO; `~$1,028` (`~€939`) w/ `25%` re-spin buffer (frame priced separately in [FRAME.md](../FRAME.md)) — see [oscilloscope.md](oscilloscope.md#cost-estimate-2026-11-28-open-lab-frame-module-landed-romania) |

## Repo layout

```
oscilloscope.md          project documentation (start here)
oscilloscope.kicad_*     KiCad 10 project
code.md                  firmware & FPGA bring-up notes
lib/                     symbols, footprints, 3D models (generated from LCSC parts)
datasheets/              datasheets for all 35 chosen parts
oscilloscope.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] `3U × 28 HP` front panel & `100 × 160 mm` Eurocard layout (`../FRAME.md`)
- [ ] ECP5 ↔ HMCAD1511 LVDS RTL timing verification
- [ ] Schematic & 4-layer controlled-impedance PCB
- [ ] Firmware & front-end calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
