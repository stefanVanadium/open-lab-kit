# signal-generator

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![AWG](https://img.shields.io/badge/AWG-2ch%20165MSPS%20(40MHz)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A 2-channel synchronous **Arbitrary Waveform & DDS Signal Generator** (`14-bit / 165 MSPS`, sine up to `40 MHz`, `±10 Vpp` into `50 Ω`) with relay step attenuators and a `100 MHz` reciprocal frequency counter — built into the shared bench instrument enclosure family.

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 165 × 88 mm angled desktop shell, 3.5" IPS TFT, 3× BNC). Not final.</sub></p>

## Highlights

- **2 phase-coherent channels**: independent or synchronized `Sine (40 MHz)`, `Square/Pulse (25 MHz)`, `Ramp`, `Noise`, `Sweep`, `AM/FM/PM/PSK`, and custom `32k` arbitrary waveforms
- **Real high-speed AWG hardware**: Lattice `LFE5U-25F` FPGA (`Yosys + nextpnr-ecp5`) + `2× DAC904E` (`14-bit / 165 MSPS`) + `7th-order` elliptic filter
- **Full lab output swing**: `THS3091` (`210 MHz`, `±13.5 V` `TPS7A47/33` LDOs) delivers `±10 Vpp` (`±20 Vpp` Hi-Z) + `±10 V` `16-bit` DC offset (`DAC80502`) + `G6K` `0 / -20 dB` attenuator
- **100 MHz reciprocal frequency counter**: dedicated front BNC + `TLV3501` `4.5 ns` comparator into FPGA
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `8` keys, `M24C64` EEPROM, `ADuM3160` isolated USB-C (`SCPI` + `.arb` upload)
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ADUM3160` + `B0505S`) native USB-C works driverless on Linux, macOS, and Windows (USBTMC + CDC-ACM, SCPI + CSV/JSON streaming) directly or via the shared `lab_hub`

## How it works

```
100 MHz Osc ─► LFE5U-25F FPGA ─┬─ CH1: DAC904E ─► LPF ─► THS4551 ─► THS3091 ─► Relays ─► 50Ω BNC
                               ├─ CH2: DAC904E ─► LPF ─► THS4551 ─► THS3091 ─► Relays ─► 50Ω BNC
EXT FREQ BNC ─► TLV3501 ───────┘
STM32H743VIT6 ◄── FMC ──► LFE5U-25F | 2x15 ─► 3.5" TFT + UI | ADuM3160 ─► Isolated USB-C
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration tests are in **[signal_generator.md](signal_generator.md)**.

## Specs (planned)

| | |
|---|---|
| Channels / Sample rate | `2` synchronous channels, `14-bit` `165 MSPS` (`DAC904E`) |
| Frequency range | Sine `1 µHz – 40 MHz`, Square/Pulse `25 MHz`, Arbitrary `32k` pts |
| Output swing / Offset | `±10 Vpp` (`50 Ω`) / `±20 Vpp` (`Hi-Z`), `±10 V` offset, `0 / -20 dB` attenuator |
| Frequency counter | Up to `100 MHz` (`TLV3501` + FPGA reciprocal counter) |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `8` keys |
| Calibration & AC | `M24C64` EEPROM, `ADuM3160` isolated USB-C, `2× Mean Well IRM-15-15` |
| Host / PC link | Isolated USB-C (`ADUM3160` + `B0505S`, `2.5 kVrms`), driverless USBTMC + CDC-ACM (SCPI + CSV/JSON) for any PC, laptop, server, or `lab_hub` |
| Est. prototype cost | `~$685` (`~€626` / `~3,343 RON`) landed in RO; `~$856` (`~€782`) w/ `25%` re-spin buffer — see [signal_generator.md](signal_generator.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
signal_generator.md          project documentation (start here)
signal_generator.kicad_*     KiCad 10 project
code.md                      firmware limits & calibration
lib/                         symbols, footprints, 3D models
datasheets/                  datasheets for all 34 chosen parts
signal_generator.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] Enclosure CAD (`enclosure/`) + 7th-order filter simulation
- [ ] Schematic & 4-layer PCB
- [ ] FPGA RTL + Firmware + Calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
