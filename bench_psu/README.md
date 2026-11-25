# bench-psu

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Power](https://img.shields.io/badge/Output-0--60V%20%2F%2010A%20(350W)-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A serious programmable lab bench power supply (`0–60 V / 0–10 A`, `350 W` max) with a tracking switching pre-regulator, low-ripple linear post-regulator, and an auxiliary `140 W` USB-C PD 3.1 EPR port — built into the shared bench instrument enclosure family.

<p align="center">
  <img src="enclosure/out/hero_v0.1.png" alt="Concept render of the v0.1 enclosure, front and back" width="680">
</p>
<p align="center"><sub>Estimated v0.1 concept model (185 × 210 × 88 mm angled desktop shell, 3.5" IPS TFT, 4mm banana jacks, USB-C PD 140W). Not final.</sub></p>

## Highlights

- **0–60 V / 0–10 A (350 W power-limited)**: covers `5 V` logic up to `48 V` industrial / `14S` battery packs inside the SELV touch-safe limit
- **Tracking pre-reg + linear post-reg**: `LM5177` 4-switch buck-boost tracks `V_OUT + 2 V` ahead of dual `IPP075N15N3G` linear pass FETs for `<1 mVrms` ripple and crisp CC/CV response
- **Built-in 140 W USB-C PD 3.1 port**: `TPS26750` + `BQ25756` EPR/PPS source right on the front panel
- **24-bit readback + 16-bit control**: `DAC80502` + `ADS1220` + `INA240A1` + `REF5025`, calibrated in `M24C64` EEPROM from day one
- **4-wire remote sense** (`+S / -S`) compensating lead drop up to `10 A`
- **230 V AC mains powered safely**: IEC C14 fused/switched inlet + PE earth + certified `Mean Well EPP-400-48` & `IRM-10-12` modules inside
- **Shared family UI**: `3.5"` `480×320` IPS TFT (`ST7796S`, non-touch), dual `EC11` rotary encoders, tactile keys, and isolated USB-C SCPI
- **Plug-and-play PC / laptop / server telemetry (USB / USB-C)**: galvanically isolated (`ISO7741` + `B0505S`, `5 kVrms`) USB-C works driverless on Linux, macOS, and Windows (CDC-ACM, SCPI + CSV/JSON streaming) directly or via the shared `lab_hub`

## How it works

```
230 V AC ─ IEC C14 ─┬─ Mean Well EPP-400-48 (48V) ─┬─ LM5177 (buck-boost) ─ linear FETs ─ + / - / +S / -S
                    │                              └─ TPS26750 + BQ25756 ── USB-C PD 140W
                    └─ Mean Well IRM-10-12 (12V) ─── Fan + STM32G431 + 3.5" TFT + ISO7741 USB-C
```

`STM32G431CBT6` commands the 16-bit `DAC80502` for `V_SET` / `I_SET`, sets `LM5177` tracking voltage (`V_OUT + 2 V`), reads true 4-wire output voltage/current via `ADS1220`, and logs/calibrates over an `ISO7741` + `B0505S` isolated USB-C SCPI link.

Full architecture, BOM with live JLCPCB stock/prices, cost estimate, and bring-up/calibration tests are in **[bench_psu.md](bench_psu.md)**.

## Specs (planned)

| | |
|---|---|
| Main output | `0.00–60.00 V`, `0.000–10.000 A`, `350 W` continuous max |
| Auxiliary output | USB-C PD 3.1 EPR (`5–28 V`, up to `5 A` / `140 W`, PPS) |
| Topology | `LM5177` tracking pre-reg + `OPA454` / `IPP075N15N3G` linear stage |
| Display & UI | `3.5"` `480×320` IPS TFT (`ST7796S`), `2× EC11` encoders, `6` tactile keys |
| Calibration | `M24C64` I2C EEPROM (`CRC32`), SCPI calibration over isolated USB-C |
| AC input | `230 V AC` via fused IEC C14 (`Mean Well EPP-400-48` + `IRM-10-12`) |
| Host / PC link | Isolated USB-C (`CH343P` + `ISO7741` + `B0505S`, `5 kVrms`), driverless CDC-ACM (SCPI + CSV/JSON) for any PC, laptop, server, or `lab_hub` |
| Est. prototype cost | `~$655` (`~€599` / `~3,196 RON`) landed in RO; `~$819` (`~€748`) w/ `25%` re-spin buffer — see [bench_psu.md](bench_psu.md#cost-estimate-2026-11-25-full-landed-romania-budget) |

## Repo layout

```
bench_psu.md          project documentation (start here)
bench_psu.kicad_*     KiCad 10 project
code.md               firmware architecture, calibration & hardware limits
lib/                  symbols, footprints, 3D models (generated from LCSC parts)
enclosure/            build123d v0.1 CAD, STEP & concept renders
datasheets/           datasheets for chosen parts
bench_psu.tex         printable writeup
```

## Status

- [x] Requirements, architecture, full BOM (`2026-11-19`)
- [x] KiCad libraries (`lib/`) + datasheets (`datasheets/`)
- [ ] Enclosure CAD & display verification (`enclosure/`)
- [ ] Safety Wave 0 checklist + Schematic
- [ ] PCB layout (4-layer Mainboard + 2-layer Front Panel)
- [ ] Firmware & EEPROM calibration

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers. Footprints and 3D models in `lib/` were generated from EasyEDA/LCSC data.
