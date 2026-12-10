# smu

![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![SMU](https://img.shields.io/badge/SMU-%C2%B120%20V%20%2F%20%C2%B11%20A-informational)
![Status](https://img.shields.io/badge/status-pre--schematic-orange)
![License](https://img.shields.io/badge/license-MIT-green)

A four-quadrant **source-measure unit** for the Open Lab Kit: it sources or sinks voltage or current and measures both at the same time, **±20 V / ±1 A**, seven current ranges from 1 A down to 1 µA, 4-wire sense and a guard terminal. A 2-unit module of the kit ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2), floating from the 48 V bus.

**Status: pre-schematic.** Requirements, architecture and BOM are written; the schematic and PCB are empty, nothing is simulated or built. Everything below is planned.

## How it works (planned)

```
FORCE HI ◄─ output relay ◄─ OPA548 (3 A, ±24 V, hardware current limit, enable)
FORCE LO ─► range relay + shunt (1 A … 1 µA, in the return leg) ─► LO (circuit ground)
SENSE HI/LO ─► ADA4522 buffers ─► 1:10 divider ─► ADS1262 (V) and the CV loop     guard ◄─ buffer
shunt top ──────────────────────────────────────────► ADS1262 (I) and the CC loop
AD5781 18-bit ±10 V (setpoint) + DAC80502 (V and I limits) ─► OPA2188 CV/CC loop ─► OPA548
══════════════ isolation: 3 × ISO7741 + ISO7741F (E-stop), 2 × THN 30-4815WI (±24 V) ═══════════════
48 V bus (6 face sites, hot-swap LM5069) ─ STM32G431 + FDCAN (TCAN1462V) + USB-C
```

Full requirements, calculations, BOM with LCSC stock and prices from 2026-12-10, open questions and tests are in **[smu.md](smu.md)**.

## Specs (planned)

| | |
|---|---|
| Output | ±20 V at the sense terminals, ±1 A at the force terminals, four quadrants; sink power-limited (stage dissipation ≤ 25 W: 1 A up to 1 V, 0.57 A at 20 V) |
| Current ranges | 1 A, 100 mA, 10 mA, 1 mA, 100 µA, 10 µA, 1 µA (seven shunts) |
| Resolution | source: 18-bit DAC, 153 µV and 7.6 pA on the 1 µA range (calculated); measure: ADC noise 0.23 pA rms on 1 µA, 2.3 µV rms on 20 V (calculated from the datasheet, ADC only) |
| Accuracy | target ±(0.05 % reading + 0.02 % range) after calibration; **not error-budgeted, not verified**; ±100 pA offset on 10 µA and 1 µA is a target that leakage may break |
| Sense / guard | 4-wire sense, driven guard (planned) |
| Safety | SELV only; hardware E-stop to output relay and power stage; hardware current limit 1.3 A; thermal trip; output limited to ±30 V external |
| Power | up to 34.2 W from the 48 V bus (calculated), power class 40 W requested; isolated from the bus |
| Parts | AD5781, DAC80502, ADS1262 × 2, OPA548, OPA2188, ADA4522-2, TQ2SA relays, STM32G431, TCAN1462V, ISO7741 |
| Size | 2 units, 219 × 89 mm front panel |
| LCSC parts subtotal | $439 at qty 1–9 (2026-12-10); PCB and external parts not quoted |

## Repo layout

```
smu.md                 project documentation (start here)
smu.kicad_*            KiCad 10 project (empty)
code.md                firmware limits and range-change rules
lib/                   symbols, footprints, 3D models (empty, to be generated)
datasheets/            datasheets of the key parts (23 files)
```

Datasheets not in `datasheets/`: AD5781 / AD5791 and ADA4522-2 (analog.com refused the automated download on 2026-12-10), SMBJ26CA, AR12BTC0010 and the RT / HoAR resistors.

## Status

- [x] Requirements, architecture, calculations, BOM (2026-12-10)
- [x] Datasheets and KiCad project skeleton
- [ ] Review of the open questions in smu.md (rails, sink derating, DAC, isolated modules)
- [ ] Panel and board fit in the module housing model
- [ ] Loop model, SOA and heat, error budget
- [ ] Schematic, PCB, bring-up

## License

[MIT](LICENSE) for design files and documentation. Datasheets in `datasheets/` belong to their manufacturers.
