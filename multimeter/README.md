# multimeter

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![DMM](https://img.shields.io/badge/DMM-5.5%20Digits%20True--RMS-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A **5.5-digit (`200,000` counts) True-RMS benchtop multimeter** built around `AD7175-2`, `ADR4525B`, and `AD8436`, featuring `4-wire` Kelvin resistance, `CAT II 300 V` input protection, and full galvanic isolation — built into the shared bench instrument enclosure family.

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 165 × 88 mm angled desktop shell, 3.5" IPS TFT, CAT II shrouded safety jacks). Not final.</sub></p>

## Highlights

- **True 5.5-digit precision (`200,000` counts)**: `AD7175-2` (`24-bit` Σ-Δ ADC) + `ADR4525B` (`2 ppm/°C`) + `0.1% 5 ppm/°C` thin-film dividers (`1 µV` on `200 mV`)
- **Monolithic True-RMS (`AD8436`)**: accurate `AC` and `AC+DC` RMS up to `100 kHz` (crest factor `<= 10`)
- **Full bench functions**: `DC/AC V (200 mV–300 V)`, `DC/AC I (4 mA / 400 mA / 10 A)`, `2W & 4W Kelvin Ω`, `Diode`, `Fast Continuity (<1 ms)`, `Capacitance`
- **CAT II 300 V protection & galvanic isolation**: `10×` series `1 MΩ` HV divider, `MOV` + `GDT` + `PTC`, dual `500 V` HRC ceramic fuses, and `5 mm` isolated barrier (`ISO7741` + `B1212S`)
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`) with large digits + bargraph + Min/Max/Avg, `2× EC11`, `8` keys, `M24C64` EEPROM, isolated USB-C SCPI
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly or via the shared `lab_hub`

## How it works

```
Shrouded Jacks ─► HRC Fuses/MOV/GDT ─► 10MΩ Div / Shunts / 4WΩ ─► ADG1408 + OPA2188 + AD8436 ─► AD7175-2
                                                                                                    │
STM32G431CBT6 ◄────────── 2x ISO7741 SPI Barrier (5 mm PCB Slot) ───────────────────────────────────┘
  └──► 3.5" 480x320 IPS TFT + 2x EC11 + Buzzer + M24C64 + Isolated USB-C SCPI
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration procedures are in **[multimeter.md](multimeter.md)**.

## Specs (planned)

| | |
|---|---|
| Resolution | `5.5` digits (`200,000` counts), `~0.012%` DC accuracy target |
| Ranges | `DC/AC V` (`200 mV–300 V`), `DC/AC I` (`4 mA / 400 mA / 10 A`), `2W/4W Ω` (`200 Ω–100 MΩ`) |
| ADC / Ref / RMS | `AD7175-2` (`24-bit`), `ADR4525B` (`2 ppm/°C`), `AD8436` True-RMS |
| Safety & Isolation | `CAT II 300 V`, dual `500 V` HRC fuses, `ISO7741` floating core |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11`, `8` keys |
| Calibration & AC | `M24C64` EEPROM, isolated USB-C SCPI, `Mean Well IRM-20-12` |
| Host / PC link | Isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) for any PC, laptop, server, or `lab_hub` |
| Est. prototype cost | `~$538` (`~€492` / `~2,625 RON`) landed in RO; `~$672` (`~€614`) w/ `25%` re-spin buffer — see [multimeter.md](multimeter.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
multimeter.md          project documentation (start here)
multimeter.kicad_*     KiCad 10 project
code.md                firmware limits & auto-range safety
lib/                   symbols, footprints, 3D models
datasheets/            datasheets for all 37 chosen parts
multimeter.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] Safety Wave 0 CAT II clearance & HRC fuse layout
- [ ] Schematic & 4-layer PCB
- [ ] Firmware & transfer calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
