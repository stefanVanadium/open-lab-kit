# signal-generator

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![AWG](https://img.shields.io/badge/AWG-2ch%20165MSPS%20(40MHz)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A 2-channel synchronous **Arbitrary Waveform & DDS Signal Generator** (`14-bit / 165 MSPS`, sine up to `40 MHz`, `±10 Vpp` into `50 Ω`) with relay step attenuators and a `100 MHz` reciprocal frequency counter — built as a standalone 2-unit module (110 × 90 × 230 mm per unit) of the Open Lab Kit (`+48 V` SELV bus, CAN-FD, `ESTOP#`; no mains parts in the module; see [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md)).

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the earlier design" width="680">
</p>
<p align="center"><sub>Concept render of the v0.1 standalone desktop shell; a render of the module is pending.</sub></p>

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

## Highlights

- **2 phase-coherent channels**: independent or synchronized `Sine (40 MHz)`, `Square/Pulse (25 MHz)`, `Ramp`, `Noise`, `Sweep`, `AM/FM/PM/PSK`, and custom `32k` arbitrary waveforms
- **Real high-speed AWG hardware**: Lattice `LFE5U-25F` FPGA (`Yosys + nextpnr-ecp5`) + `2× DAC904E` (`14-bit / 165 MSPS`) + `7th-order` elliptic filter
- **Full lab output swing**: `THS3091` (`210 MHz`, `±13.5 V` `TPS7A47/33` LDOs) delivers `±10 Vpp` (`±20 Vpp` Hi-Z) + `±10 V` `16-bit` DC offset (`DAC80502`) + `G6K` `0 / -20 dB` attenuator
- **100 MHz reciprocal frequency counter**: dedicated front BNC + `TLV3501` `4.5 ns` comparator into FPGA
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `8` keys, `M24C64` EEPROM, `ADuM3160` isolated USB-C (`SCPI` + `.arb` upload)
- **Plug-and-play PC / laptop / server telemetry**: SCPI + CSV/JSON through the `base` module (CAN-FD on the coupling faces, Ethernet to the PC), or isolated USB-C directly, driverless on Linux, macOS and Windows (CDC-ACM)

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
| Form factor & Power | 2 units wide (`100 × 160 mm` Mainboard), `+48 V` SELV via the coupling faces, Mean Well `DKMW30G-15` (30 W, `±15 V`), no `230 V` parts |
| Calibration & Isolation | `M24C64` cal + ID EEPROMs, `ADuM3160` isolated USB (`USBTMC`), earth-referenced BNC shells |
| Host / PC link | SCPI over the `base` module (CAN-FD on the faces, Ethernet to the PC) or isolated USB-C (`CH343P` + `ISO7741`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost (`2026-11-28`) | `~$709` (`~€648` / `~3,460 RON`) landed in RO; `~$886` (`~€810`) w/ `25%` re-spin buffer (power module priced separately) — see [signal_generator.md](signal_generator.md#cost-estimate-2026-11-28-open-lab-frame-module-landed-romania) |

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
- [ ] front panel for the 90 mm module height & `100 × 160 mm` Eurocard layout + 7th-order filter simulation
- [ ] Schematic & 4-layer PCB
- [ ] FPGA RTL + Firmware + Calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
