# Roadmap

Updated `2026-12-10`. The kit is a set of standalone modules that couple to each other ([MODULE_INTERFACE.md](MODULE_INTERFACE.md), draft v0.2). The 19" frame of the earlier plan is gone ([FRAME.md](FRAME.md) is kept for history). Every module is planned here; they are built one at a time, following [MODULE_GUIDE.md](MODULE_GUIDE.md), with `bench_psu` as the example.

## Decisions that apply to every module

- **Grid unit 110 × 90 × 230 mm (W × H × D)**, modules are 1, 2 or 3 units wide. The earlier docs size modules as 3U × 21/28 HP (128 mm tall); each module re-checks its front panel against the 90 mm height in step 1 of its plan. A 3.5" TFT (about 85 × 55 mm) fits a 1-unit front panel only with the controls beside or below it in a very tight layout, so instruments with a 3.5" TFT plus encoders are 2 units unless their step-1 panel sketch shows otherwise.
- **Display (decision 2026-12-10):** modules 2 units wide or more use one **4.0" square 480 × 480 IPS** display; 1-unit modules with a display use **3.5" 480 × 320 IPS** (a 4" display does not fit a 1-unit panel with its controls, see `module_housing/render/screens/comparison.png`). Exact display part and interface: chosen in the first module that uses it.
- **Bus:** 48 V, CAN-FD, `ESTOP#`, `TRIG` through the coupling faces. The old backplane USB, I²C slot EEPROM, `TRIG_A/B` and `REF10M` are gone. Modules that move a lot of data (oscilloscope, later logic analyzer and VNA) get their own Ethernet or USB-C.
- **Isolation:** every instrument stays floating from the bus, as before (isolated DC-DC from 48 V, isolated USB where a module has USB).
- **Safety Wave 0** (written and approved before any schematic) for: battery_tester (Li-ion, > 5 A), electronic_load (heat, > 5 A), multimeter (CAT II 300 V), and the rework station (230 V, heaters).
- **Prices and stock** in the module docs are from `2026-11-19`. Re-check them at the start of each module's plan.
- Decision (2026-12-10): stock is orientative at the pre-schematic stage. Low stock is noted, not a blocker; stock is rechecked before ordering, and volume production would go through supplier contracts.

## Order

| # | Module | Width | From bus | Status (`2026-12-10`) | Depends on |
|---|---|---|---|---|---|
| 0 | Interface + housing | – | – | v0.2 spec, CAD with checks; contact samples requested | CFE BP38111 reply, two-module test |
| 1 | [`bench_psu`](bench_psu/) | 2 | 350 W (300 W out) | schematic + simulation done | interface v1 for its face/bus sheet |
| 2 | [`base`](base/) (power + hub) | 3 | feeds 1 kW | planned | interface v1; needed by every module, so it is designed right after bench_psu |
| 3 | [`multimeter`](multimeter/) | 2 | 10 W | schematic: power/protection/measure (incl. `AD8436`, 48→12); interface/mcu empty (`multimeter/OPEN_ISSUES.md`) | Safety Wave 0 (CAT II) |
| 4 | [`electronic_load`](electronic_load/) | 2 | 25 W (sinks 150 W from the DUT) | requirements + BOM | heatsink size decides width |
| 5 | [`oscilloscope`](oscilloscope/) | 2 | 30 W | requirements + BOM | Ethernet for captures |
| 6 | [`signal_generator`](signal_generator/) | 2 | 30 W | requirements + BOM | shared trigger/reference decision |
| 7 | [`component_tester`](component_tester/) | 2 | 30 W | requirements + BOM | Safety Wave 0 (floating ±24 V) |
| 8 | [`battery_tester`](battery_tester/) | 2 | 150 W | requirements + BOM | Safety Wave 0 (Li-ion) |
| 9 | Rework station, 3-in-1 (soldering iron + hot air + hot plate; folders [`soldering_iron`](soldering_iron/), [`hot_air_gun`](hot_air_gun/), [`hot_plate`](hot_plate/) stay until its sprint) | own housing | 230 V, one mains inlet, not on the bus | requirements + BOM (per tool) | shared heater core |
| 10+ | Pro modules (logic analyzer, VNA, SMU, LCR, ...) | | | ideas | after the v1 set works |

The order puts the base module second because no other module can be tested on the bus without it, and the lower-risk instruments (multimeter, load, scope) before the Li-ion and mains ones.

## Shared bus block

Every module carries the same bus side: face PCBs, face switches gated by `PRESENT`, hot-swap/eFuse from 48 V, isolated DC-DC, isolated CAN-FD, `ESTOP#`/`TRIG` buffers, switchable CAN termination, ID EEPROM. It is designed **once**, as a reusable KiCad sheet, when bench_psu replaces its `backplane` sheet, and every other module copies it. Use the ISO7741**F** (outputs default low on input power loss, datasheet p27) for `ESTOP#`, so a dead bus side reads as "stopped", not "released". Part choice is open: LM5069 vs TPS2490 (LCSC stock differs by variant; check on the day).

## Per-module plan

Each module runs the same steps from [MODULE_GUIDE.md](MODULE_GUIDE.md): requirements and envelope → BOM refresh → schematic → simulation → enclosure fit → PCB → tests → docs. Below is only what is specific.

### 1. bench_psu
- Done: schematic, CV/CC loop design with simulation (SIM-1, SIM-2).
- Next: Monte Carlo on the final loop; replace the `backplane` sheet with the module face/bus sheet (CAN-FD, `PRESENT`, face switches, hot-swap); enclosure fit in the 2-unit shell; PCB (Stefan).

### 2. base (power + hub)
- New module. 230 V inlet, certified 48 V / 1 kW supply (Mean Well `UHP-1000-48` class), E-stop, power budget manager.
- STM32H723 hub: CAN-FD ↔ Ethernet (SCPI over TCP), USB-C, pre-certified Wi-Fi module with an external antenna.
- Safety Wave 0 (mains).
- To decide: Wi-Fi module; the 1 kW supply (UHP-1000-48, 240 mm long) needs 3 units.

### 3. multimeter
- 5.5-digit, CAT II 300 V, AD7175-2. Cosmin started it on `2026-12-10`.
- Specific: CAT II creepage, clearance and HRC fuses in Requirements and Tests; input protection simulated; isolation barrier across the whole board.
- Fix in the doc: it still lists "mains wiring" in the cost table while the README says no mains parts.
- Width: 1 unit if the panel sketch fits, else 2.

### 4. electronic_load
- 0–60 V, 0–15 A, 150 W, three MOSFET channels each with its own loop.
- Specific: thermal design first (heatsink and fan decide 1 or 2 units; 2 assumed); loop simulation like bench_psu (CC/CV/CR/CP); MOSFET SOA in linear mode.

### 5. oscilloscope
- 2 ch, 500 MSPS, HMCAD1511 + ECP5 FPGA + STM32H743.
- Specific: Ethernet for captures (the doc has ESP32-S3 Wi-Fi + isolated USB only); front-end simulation (bandwidth, step response, overload); the most complex PCB of the set, so it comes after the simpler ones.

### 6. signal_generator
- 2 ch DDS/AWG, DAC904 + FPGA.
- Specific: the doc relies on the backplane 10 MHz reference and `TRIG_A/B`, which the interface dropped. Decide: shared reference over a front/rear SMA cable, or none. Output stage and filter simulation.

### 7. component_tester
- Curve tracer ±24 V / ±600 mA with auto-pinout. The LCR bridge was removed on `2026-12-10`; `lcr_meter` covers it.
- Specific: Safety Wave 0 for the floating ±24 V sweep; sweep amplifier SOA and loop stability.

### 8. battery_tester
- 1S–6S analyzer, 5 A charge, 10 A discharge, AC IR.
- Specific: Safety Wave 0 (Li-ion, > 5 A); fuses, reverse polarity, cell-voltage limits in hardware; shares the BQ25756/BQ76952 pair with the `powerbank` project.

### 9. Rework station (3-in-1)
- Decision (2026-12-10): the three rework tools (soldering iron, hot air gun, hot plate) become ONE 3-in-1 rework station module with the shared heater controller core (STM32G431, MAX31856, zero-cross, triac or MOSFET, independent over-temperature cut-off) and one mains inlet with fuse. The folders `soldering_iron/`, `hot_air_gun/`, `hot_plate/` stay as they are until the station's sprint, which merges them.
- It is not on the 48 V bus: the old frame's switched `REWORK` mains outlet no longer exists, so the station has its own IEC inlet. It may join CAN-FD later through a coupling face for logging, without power.
- Safety Wave 0 for the station (230 V, heaters). Width, housing and the split of the heater power between the three tools are open.

## Phase 3: pro modules

They target university and semiconductor labs and are the core of the *pro lab* pitch in [FUNDING.md](FUNDING.md). Each is being taken to the pre-schematic stage (requirements, architecture, BOM with checked LCSC codes) so they are ready to start when the v1 set works. They must fit the interface and the power budget (MODULE_INTERFACE.md §2 keeps 5 reserve slots).

| Module | What it does | Target spec | Why it is worth it | Difficulty |
|---|---|---|---|---|
| `smu` (source-measure unit) | four-quadrant source and measure: sources or sinks voltage / current and measures both at the same time | ±20 V / ±1 A, current ranges down to µA with nA resolution, 4-wire sense | the standard instrument of semiconductor characterisation; does the job of a precision PSU, an electronic load and a curve tracer in one | high (precision analog, ranging, guarding) |
| `lcr_meter` (LCR / impedance analyzer) | measures L, C, R, ESR, D and Q at a chosen test frequency, with sweeps | 20 Hz – 100 kHz, 4-wire Kelvin, auto-balancing bridge | completes `component_tester` with real component values at real frequencies | medium–high |
| `logic_analyzer` (logic / protocol analyzer) | captures digital signals and decodes buses | 16 channels, ≥ 100 MS/s with on-board buffer, decodes I²C, SPI, UART, CAN | cheap (FPGA + buffer), used daily, and easy for an AI assistant to read; could merge into the mixed-signal module (phase 2) | low–medium |
| `vna` (vector network / spectrum analyzer) | measures S-parameters of filters, antennas and matching networks; spectrum view | range to be set (NanoVNA-class to start) | adds an RF bench to the lab; fits the wireless angle of the kit | high (RF layout, calibration) |

Also on the list: a shared reference clock (OCXO or GPS-disciplined) over a cable, since the bus no longer carries `REF10M`; and the phase-2 question of one mixed-signal module (scope + AWG + logic analyzer) instead of separate ones, decided before the oscilloscope or signal generator schematic starts.
