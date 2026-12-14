# multimeter

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![DMM](https://img.shields.io/badge/DMM-5.5%20Digits%20True--RMS-informational)
![Status](https://img.shields.io/badge/status-schematic%20power%20%2B%20measure-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

A **5.5-digit (`200,000` counts) True-RMS benchtop multimeter** built around `AD7175-2`, `ADR4525B`, and `AD8436`, featuring `4-wire` Kelvin resistance, `CAT II 300 V` input protection, and full galvanic isolation — a standalone 1–2 unit module (110 × 90 × 230 mm per unit) of the Open Lab Kit (`+48 V` SELV bus, CAN-FD, `ESTOP#`; no mains parts in the module; see [MODULE_INTERFACE.md](../MODULE_INTERFACE.md), [MODULE_GUIDE.md](../MODULE_GUIDE.md)).

> **Interface note (`2026-12-10`):** the module targets `MODULE_INTERFACE.md` v0.2. The `3U × 21 HP` / `DIN 41612` wording in the rest of this README and in `multimeter.md` is superseded. Width: 2 units (220 × 90 mm) proposed, TBD. Display per the 2026-12-10 decision: 4.0" 480 × 480 IPS on 2-unit modules — **the controller and the front-panel interface are not chosen yet** (an SPI `ST7796S` cannot do 480 × 480; RGB panels need a different header).

Current schematic, buck section of the power sheet (`PH`, `BOOT`, `VSENSE`, `COMP`, `SS` and `EN` are drawn as wires):

<p align="center">
  <img src="media/schematic_power_buck.png" alt="Multimeter power sheet, buck section: TPS54331 with boot capacitor, catch diode, inductor and feedback divider" width="900">
</p>

48 V input block added `2026-12-14`: Mean Well `SKM10C-12` (10 W, 36–75 V in,
12 V/833 mA, 1.5 kVDC), 1 A slow fuse, 2.2 µF/100 V input, 22 µF + 100 nF +
10 µF + 10 nF output. The load sum is 3.6 W at 48 V, so 10 W leaves about
2.8× margin; see `multimeter.md` → power budget.

<p align="center">
  <img src="media/schematic_48v.png" alt="48 V to 12 V input block: 1 A slow fuse, SKM10C-12, input and output capacitors, TRIM" width="820">
</p>

True-RMS block added on the `measure` sheet (`AD8436`, datasheet Fig. 40): the gain-stage
buffer output is AC-coupled into the RMS converter, and `K2` selects either the direct buffer
(DC) or the RMS output (AC) at the ADC.

<p align="center">
  <img src="media/schematic_rms.png" alt="AD8436 true-RMS block: input coupling, averaging and crest-factor capacitors, output buffer and +12 V / -12 V rails" width="820">
</p>

<p align="center">
  <img src="enclosure/render/hero_v0.2.png" alt="2-unit v0.2 module shell with the 4.0 inch display window, two encoders, eight keys and four jacks" width="680">
</p>
<p align="center"><sub>2-unit v0.2 shell (219 × 230 × 89 mm) from <a href="enclosure/concept.py">enclosure/concept.py</a>, built on <a href="../module_housing/">module_housing</a>: 4.0" 480 × 480 display window, 2× EC11, 8 keys, 4× 4 mm jacks. Front view: <a href="enclosure/render/front_v0.2.png">front_v0.2.png</a>. Not built yet.</sub></p>

The design files below still describe the earlier frame version; they are updated when this module's sprint starts (see [ROADMAP.md](../ROADMAP.md)).

## Highlights

- **True 5.5-digit precision (`200,000` counts)**: `AD7175-2` (`24-bit` Σ-Δ ADC) + `ADR4525B` (`2 ppm/°C`) + `0.1% 5 ppm/°C` thin-film dividers (`1 µV` on `200 mV`)
- **Monolithic True-RMS (`AD8436`)**: accurate `AC` and `AC+DC` RMS up to `100 kHz` (crest factor `<= 10`)
- **Full bench functions**: `DC/AC V (200 mV–300 V)`, `DC/AC I (4 mA / 400 mA / 10 A)`, `2W & 4W Kelvin Ω`, `Diode`, `Fast Continuity (<1 ms)`, `Capacitance`
- **CAT II 300 V protection & galvanic isolation**: `10×` series `1 MΩ` HV divider, `MOV` + `GDT` + `PTC`, dual `500 V` HRC ceramic fuses, and `5 mm` isolated barrier (`ISO7741` + `B1212S`)
- **Shared family UI**: `4.0"` `480 × 480` IPS (2-unit module, decision `2026-12-10`; controller TBD) with large digits + bargraph + Min/Max/Avg, `2× EC11`, `8` keys, `M24C64` EEPROM, isolated USB-C SCPI
- **Plug-and-play PC / laptop / server telemetry**: SCPI + CSV/JSON through the `base` module (CAN-FD on the coupling faces, Ethernet to the PC), or isolated USB-C directly, driverless on Linux, macOS and Windows (CDC-ACM)

## How it works

```
Shrouded Jacks ─► HRC Fuses/MOV/GDT ─► 10MΩ Div / Shunts ─► ADG1408 ─► OPA2188 gain ─┬─► K2 ─► AD7175-2
                                                                                      └─► AD8436 ─► K2
STM32G431CBT6 ◄────────── 2x ISO7741 SPI Barrier (5 mm PCB Slot) ◄────────────────────────────┘
  └──► 4.0" 480x480 IPS TFT + 2x EC11 + Buzzer + M24C64 + Isolated USB-C SCPI
```

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and calibration procedures are in **[multimeter.md](multimeter.md)**.

## Specs (planned)

| | |
|---|---|
| Resolution | `5.5` digits (`200,000` counts), `~0.012%` DC accuracy target |
| Ranges | `DC/AC V` (`200 mV–300 V`), `DC/AC I` (`4 mA / 400 mA / 10 A`), `2W/4W Ω` (`200 Ω–100 MΩ`) |
| ADC / Ref / RMS | `AD7175-2` (`24-bit`), `ADR4525B` (`2 ppm/°C`), `AD8436` True-RMS |
| Safety & Isolation | `CAT II 300 V`, dual `500 V` HRC fuses, `ISO7741` floating core |
| Display & UI | `4.0"` `480 × 480` IPS (controller and header TBD), `2× EC11`, `8` keys |
| Calibration & power | `M24C64` EEPROM; `+48 V` bus → isolated Mean Well `SKM10C-12` (`10 W`, `1.5 kVDC`) |
| Host / PC link | SCPI over the `base` module (CAN-FD on the faces, Ethernet to the PC) or isolated USB-C (`CH343P` + `ISO7741`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) |
| Est. prototype cost | `~$615` (`~€562` / `~3,001 RON`) landed in RO; `~$769` (`~€703`) w/ `25%` re-spin buffer; the shared power module is not included — see [multimeter.md](multimeter.md#cost-estimate-2026-11-28-open-lab-frame-module-full-landed-romania-budget) |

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
- [x] Schematic: `power`, `protection`, `measure` (incl. `AD8436` true-RMS); `mcu` and `interface` still empty
- [ ] Safety Wave 0 CAT II clearance & HRC fuse layout
- [ ] 4-layer PCB
- [ ] Firmware & transfer calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
