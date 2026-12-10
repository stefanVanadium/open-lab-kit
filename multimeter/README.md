# multimeter

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![DMM](https://img.shields.io/badge/DMM-5.5%20Digits%20True--RMS-informational)
![Status](https://img.shields.io/badge/status-schematic%20power%20sheet-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A **5.5-digit (`200,000` counts) True-RMS benchtop multimeter** built around `AD7175-2`, `ADR4525B`, and `AD8436`, featuring `4-wire` Kelvin resistance, `CAT II 300 V` input protection, and full galvanic isolation — a module of the [Open Lab Kit](../MODULE_INTERFACE.md) (v0.2 coupling: no frame, `CAN-FD`, `+48 V` SELV bus).

> **Interface note (`2026-12-10`):** the module targets `MODULE_INTERFACE.md` v0.2. The `3U × 21 HP` / `DIN 41612` wording in the rest of this README and in `multimeter.md` is superseded; the module width is TBD (2 units, 220 × 90 mm, proposed).

Current schematic, buck section of the power sheet (`PH`, `BOOT`, `VSENSE`, `COMP` and `SS` are drawn as wires; ERC 0/0):

<p align="center">
  <img src="media/schematic_power_buck.png" alt="Multimeter power sheet, buck section: TPS54331 with boot capacitor, catch diode, inductor and feedback divider" width="900">
</p>

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Pre-frame concept render (v0.1 standalone desktop shell), superseded by <a href="../FRAME.md">FRAME.md</a>. A render of the 3U module is pending.</sub></p>

## Highlights

- **True 5.5-digit precision (`200,000` counts)**: `AD7175-2` (`24-bit` Σ-Δ ADC) + `ADR4525B` (`2 ppm/°C`) + `0.1% 5 ppm/°C` thin-film dividers (`1 µV` on `200 mV`)
- **Monolithic True-RMS (`AD8436`)**: accurate `AC` and `AC+DC` RMS up to `100 kHz` (crest factor `<= 10`)
- **Full bench functions**: `DC/AC V (200 mV–300 V)`, `DC/AC I (4 mA / 400 mA / 10 A)`, `2W & 4W Kelvin Ω`, `Diode`, `Fast Continuity (<1 ms)`, `Capacitance`
- **CAT II 300 V protection & galvanic isolation**: `10×` series `1 MΩ` HV divider, `MOV` + `GDT` + `PTC`, dual `500 V` HRC ceramic fuses, and `5 mm` isolated barrier (`ISO7741` + `B1212S`)
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`) with large digits + bargraph + Min/Max/Avg, `2× EC11`, `8` keys, `M24C64` EEPROM, isolated USB-C SCPI
- **Plug-and-play PC / laptop / server telemetry**: galvanically isolated (`ISO7741`, `5 kVrms`) USB 2.0 over the frame backplane to `lab_hub`, driverless on Linux, macOS and Windows (CDC-ACM, SCPI + CSV/JSON streaming); USB-C directly when the module runs alone in a 1-slot sleeve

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
| Calibration & power | `M24C64` EEPROM; frame `+48 V` backplane → reinforced isolated TRACO `THM 20-4812WI` (`20 W`) |
| Host / PC link | Isolated USB 2.0 (`CH343P` + `ISO7741`, `5 kVrms`) over the `DIN 41612` type F backplane to `lab_hub`, or USB-C when used alone in a 1-slot sleeve; driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost | `~$615` (`~€562` / `~3,001 RON`) landed in RO; `~$769` (`~€703`) w/ `25%` re-spin buffer; the shared frame is costed in [FRAME.md](../FRAME.md) — see [multimeter.md](multimeter.md#cost-estimate-2026-11-28-open-lab-frame-module-full-landed-romania-budget) |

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
