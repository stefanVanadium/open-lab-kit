# LCR Meter

Status: **pre-schematic draft, `2026-12-10`.** Written with an AI assistant from the datasheets in `datasheets/` and JLC/LCSC data read on `2026-12-10`. Nothing here is built, simulated or measured. Whatever was not checked says "not verified". Stefan has not reviewed it yet.

## Goal
An LCR / impedance analyzer module of the Open Lab Kit: it measures \|Z\| and phase of a component at a chosen test frequency from `20 Hz` to `100 kHz` with an auto-balancing bridge and four-terminal (Kelvin) connection, and reports R, L, C, ESR, D and Q (series or parallel model) and frequency sweeps of them. It is a **1-unit** module ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2): power from the 48 V bus through an isolated DC-DC, CAN-FD for control, DUT terminals floating from the bus. It completes [component_tester](../component_tester/component_tester.md): the tester finds out what a part is, this module measures its value at real frequencies (ROADMAP, pro modules table).

## Requirements

Source tags: **DS** = datasheet in `datasheets/` (page of the PDF), **calc** = calculation in Design notes (section number), **IF** = MODULE_INTERFACE.md v0.2, **tgt** = a target chosen here, not derived from a source.

### Measurement

| # | Requirement | Source |
|---|---|---|
| R1 | Measured per point: \|Z\| and phase θ. Derived: R, X, L, C, ESR, D = tan δ, Q, in series or parallel equivalent circuit (user choice), plus G and B | tgt |
| R2 | Test frequency `20 Hz` to `100 kHz`, set by the MCU timers from one `25 MHz` crystal (±30 ppm, LCSC attribute of C117869). Single point, or a logarithmic sweep | ROADMAP (range); tgt |
| R3 | Four terminals: `Hcur`, `Hpot`, `Lpot`, `Lcur`. Voltage across the DUT is taken at `Hpot` and `Lpot`, so lead and contact resistance of the current path do not enter the reading | ROADMAP; calc 3.1 |
| R4 | Test level (open circuit, set in the firmware): `0.1 / 0.25 / 0.5 Vrms`, source resistance `100 ohm`, so the short-circuit current is at most `5 mA rms`. No DC bias in v1 | calc 3.1, 3.6 |
| R5 | Auto-ranging with five current ranges (range resistor `100 ohm … 1 Mohm`) and a ×1 / ×10 voltage gain. \|Z\| windows at `0.5 Vrms`, both channels between 10% and 100% of the ADC window: `1.9 ohm … 5.36 Mohm`; below `1.9 ohm` down to `0.1 ohm` the reading is valid but degraded (resolution `0.1%` from ADC noise alone) | calc 3.1, 3.3 |
| R6 | **Basic accuracy, tgt ±0.5% of \|Z\| and ±0.1° phase** for `100 ohm ≤ Z ≤ 100 kohm` (magnitude), `20 Hz … 10 kHz`, `0.5 Vrms`, after open/short/load calibration. Worst-case sum on paper: `0.57%` before calibration, `0.27%` after (calc 3.4). Phase: amplifier `0.023°` + input RC `0.018°` at `10 kHz` leaves `0.06°` = **16.7 ns** of allowed time skew between the two ADC channels (calc 3.5) | tgt; calc 3.2, 3.4, 3.5 |
| R7 | **At `100 kHz` tgt ±2% of \|Z\| and ±0.5°** for `100 ohm ≤ Z ≤ 10 kohm` (magnitude). Amplifier limit `0.41%` and `0.23°`, input RC `0.18°` (calc 3.2, 3.5); the remaining `0.09°` allow only **2.5 ns** of channel skew. Whether the MCU ADCs reach that is not verified | tgt; calc 3.2, 3.5 |
| R8 | Outside the regions of R6 and R7 the module still measures and flags the reading "outside specified region" (high-impedance ranges lose accuracy with frequency: stray capacitance, `1 Mohm` range about `45 kHz` for 1% at an assumed `0.5 pF`) | calc 3.2 |
| R9 | Sweep: up to `75` log-spaced points `20 Hz … 100 kHz`, `10` cycles or `10 ms` per point (whichever is longer), about **5.4 s** without range changes. Result as a table of points over CAN-FD (about 24 frames of 64 bytes) | calc 3.9 |
| R10 | Open / short / load calibration and a per-range gain and phase table, stored with a CRC in the `M24C64` on the isolated side; transfer calibration against the multimeter module (DC resistance) and against resistor standards. No traceable L or C standard exists in the plan, so **C and L accuracy is not claimed** until one is chosen | tgt; Tests 3 |
| R11 | Range change: relay operate and release `3 ms max` each (DS G6K p2); settling of the I-V amplifier after a change is not estimated | DS G6K p2 |

### Interface and power (IF v0.2)

| # | Requirement | Source |
|---|---|---|
| I1 | **Width 1 unit.** Outer `109 × 230 × 89 mm` (110 × 90 mm grid cell minus the gap), inner width `104 mm` with 2.5 mm walls; front panel `109 × 89 mm`: four terminals at `19.05 mm` pitch need `57.2 mm` plus the connector width, three LEDs, nothing else. Board envelope target `100 × 120 mm`, *not checked in module_housing* | IF 2, 3.1; module_housing/README.md (geometry); calc |
| I2 | Slot budget `20 W`. Estimate from the 48 V bus about **2.8 W** (planning figures, *not verified*); asks for a power class ≤ `5 W` (class definitions do not exist yet, IF 7). Low-power state ≤ `3 W` before the main load is enabled | IF 2; calc 3.8 |
| I3 | CAN-FD node: unique 64-bit ID, switchable termination, PRESENT and ESTOP# in hardware, internal 48 V busbar rated `30 A` through the module, four face switches (left, right, 1 top, 1 bottom). These sit in one shared bus block that is not designed yet (IF 6, step 3); this module lists provisional parts only | IF 4.1, 4.2, 4.4 |
| I4 | Host link: CAN-FD only on the faces; SCPI over TCP is bridged by the base module (IF 4.5). No bulk data: a sweep is about `1.5 kB`. A USB-C service port is *open* (isolation, question 7) | IF 4.4, 4.5; calc 3.9 |
| I5 | **Isolation:** DUT terminals, all analog circuits and the MCU are on the isolated side; only CAN-FD (ISO1042), ESTOP# / TRIG (ISO7741F) and the DC-DC cross. DC-DC `1.5 kVDC` withstand, `100 Mohm` at `500 VDC`, isolation capacitance `1000 pF` typ (DS SKM10C-12 p3); creepage across the barrier ≥ `2.5 mm` (rule used in bench_psu.md, S2) | IF 4.3; DS SKM10C-12 p3; DS ISO1042 p1 |

### Safety

Safety Wave 0 (MODULE_GUIDE / PROJECTS) is not required: no mains, no heater, no Li-ion, no more than 5 A. The items that remain are the exposure of the terminals and the E-stop. Each has a test with the same number in Tests.

| # | Requirement | Source |
|---|---|---|
| S1 | **Isolation of the terminals from the 48 V bus:** insulation resistance terminals ↔ bus ground `> 100 Mohm` at `500 VDC` (board test, the DC-DC alone is rated `1.5 kVDC` by the manufacturer) | DS SKM10C-12 p3 |
| S2 | **Charged capacitor:** the terminals survive a capacitor of up to `100 µF` charged to `30 V` (stored energy `45 mJ`) connected across any two terminals, ten times in a row, with no change of calibration. Larger or higher-voltage capacitors are **not** covered and the label says so | calc 3.7; tgt |
| S3 | **DUT relay default open:** the relay that connects `Hcur` and `Lcur` to the circuit is de-energized at power-up, in the low-power state and while `ESTOP#` is low; the coil is driven through a hardware AND of `ESTOP#` and the MCU enable, no firmware in the path. Release within `10 ms` of `ESTOP#` low (`3 ms` relay max, DS G6K p2, plus driver and isolator; `10 ms` is tgt) | IF 4.6; DS G6K p2; DS ISO7741 p1 |
| S4 | **Source limits:** open-circuit ≤ `0.5 Vrms`, short-circuit ≤ `5 mA rms`, no DC bias source in v1. A DC bias would need its own Safety review | calc 3.1 |
| S5 | **Clamp path:** Hpot / Lpot clamps go to a TVS to ground, not to the 5 V rail, because the LDO cannot sink current: `30 V` through `1 kohm` is `24 mA` (calc 3.7) | calc 3.7 |
| S6 | **Label** next to the terminals: "for de-energized parts, discharge capacitors first, ≤ 30 V, ≤ 100 µF, not rated for any CAT category" | tgt |

## Architecture

```mermaid
flowchart LR
  subgraph FRONT["Front panel: 4 terminals"]
    HC["Hcur"]
    HP["Hpot"]
    LP["Lpot"]
    LC["Lcur"]
  end
  subgraph SRC["Source"]
    DAC["STM32H723 DAC1<br/>12 bit"] --> FIL["filter, level shift<br/>OPA2192"] --> DRV["driver OPA2810"] --> RS["Rs 100 ohm"]
  end
  RS --> KD["K_dut relay<br/>open by default"]
  KD --> HC
  LC --> KD2["K_dut (2nd pole)"] --> IV["I-V amplifier OPA2810<br/>virtual ground = VMID<br/>Rr 100 ohm ... 1 Mohm, 5 relays"]
  HP --> BH["buffer OPA2810"] --> DIFF["difference stage OPA2810<br/>gain x1 / x10 (relay)"]
  LP --> BL["buffer OPA2810"] --> DIFF
  DIFF --> ADC1["ADC1 16 bit"]
  IV --> ADC2["ADC2 16 bit"]
  ADC1 --> DSP["STM32H723: coherent DFT,<br/>Z = V / I, calibration, SCPI"]
  ADC2 --> DSP
  DSP --> DAC
  DSP --- EE["M24C64 ID / cal"]
  subgraph BUS["Bus side: 48 V bus ground"]
    FACES["4 face switches + PRESENT<br/>(shared block, not designed)"] --> HS["hot-swap TPS2490 (provisional)"]
    HS --> BK["MP9486 48 V to 5 V"]
    HS --> DC["isolated DC-DC 48 V to 12 V<br/>1.5 kVDC"]
    BK --> CAN["ISO1042 CAN-FD"]
    BK --> I7["ISO7741F<br/>ESTOP#, TRIG"]
  end
  DC -->|"12 V"| RAILS["ADP7118 5 V_A, LP5907 3.3 V_A,<br/>TPS563201 3.3 V_D, relay coils 12 V"]
  CAN <--> DSP
  I7 -->|"ESTOP#"| AND["AND gate"] --> KD
  DSP -->|"RELAY_EN"| AND
```

### Signal path
- **Source:** the MCU DAC (12 bit, buffer off) feeds a filter and level-shift stage on the `2.5 V` mid-rail `VMID` (REF5025 + buffer). A driver (OPA2810) and `Rs = 100 ohm` put the test signal on `Hcur` through the DUT relay. The amplitude and phase of this source do not enter the result: only the ratio of the two measured signals does (calc 3.1, 3.6).
- **Current channel:** `Lcur` goes through the second pole of the DUT relay into the inverting input of the I-V amplifier, whose non-inverting input is at `VMID`. Feedback is one of five range resistors `100 ohm … 1 Mohm` (one relay each, only one closed). The output is `−I × Rr` around `VMID` and goes to ADC2. Because `Lcur` is a virtual ground, cable capacitance to ground does not shunt the DUT.
- **Voltage channel:** `Hpot` and `Lpot` each go through a series resistor, a clamp and a buffer into a difference stage (gain ×1 or ×10 by a relay) to ADC1. This is the Kelvin sense: the drop on the leads and on the relay contacts of the current path (contact resistance `100 mohm` max, DS G6K p2) is outside the measured voltage.
- **Sampling:** ADC1 and ADC2 are 16-bit channels of the STM32H723 (up to `3.6 MS/s` in 16 bit on direct channels, DS STM32H723 p155) started from the same timer as the DAC, so the sample clock and the source are coherent and the DFT window holds a whole number of cycles. The ADC input has a `0.66` passive divider from the `0…5 V` analog domain (`VMID` 2.5 V → 1.65 V mid-scale) and an RC filter; values *not chosen*, kick-back of the sampling capacitor *not analysed*.
- **Processing:** per point, the firmware computes the complex ratio `Z = V / I` from the fundamental of both channels (digital lock-in over `N` samples, calc 3.3), applies the stored calibration (open, short, load, gain and phase per range) and derives the parameters of R1. About `135 mA` at `400 MHz` is the planning figure of the MCU (calc 3.8); the H723 can run at `550 MHz` if needed.

### Module interface side (IF v0.2)
- 48 V enters through the face switches (shared block) into the internal busbar; a hot-swap controller feeds the module. Current through the module to the next one is `30 A` on the busbar (copper or busbar on this board), not part of the load below.
- **Isolated DC-DC:** a `12 V` `833 mA` module (Mean Well `SKM10C-12` as in bench_psu and logic_analyzer; `36 to 75 V` in, DS p1, p2). It had **stock 0** on LCSC today, so the in-stock alternative `URB4812YMD-10WR3` (EVISUN, `18 to 75 V` in, `12 V / 833 mA`, DS p2, 40 pcs) is listed. Load estimate: `1.33 W` at `12 V` (calc 3.8), `13%` of the rating.
- **CAN-FD:** ISO1042 (CAN transceiver and isolator in one part, MCU on the isolated side), the same choice as in logic_analyzer.md.
- **ESTOP# and TRIG:** ISO7741 **with the F suffix** (default output low when the input side loses power; without F the default is high, DS ISO7741 p1, p27). ESTOP# arrives on the isolated side and is ANDed with the MCU enable in `SN74LVC1G08` before the relay driver. TRIG is not used by the v1 firmware; the channels stay wired for later (trigger a sweep point from another instrument).
- **PRESENT, face switches, CAN termination switch, hot-swap MOSFET:** not chosen here; they belong to the shared bus block.

### Envelope (1 unit, 109 × 89 mm panel)
- Front: four terminals (`Hcur, Hpot, Lpot, Lcur`) and three LEDs (POWER, MEASURING, ESTOP). No display: the user interface is the base module / PC (IF 4.5, §3.1 allows headless 1-unit modules). The front window of the housing model (display and controls, `z = 38 … 76 mm`) is not used.
- Decision (2026-12-10): terminals are **4 × BNC, four-terminal-pair** (`Hcur`, `Hpot`, `Lpot`, `Lcur`), with Kelvin clip and fixture adapters as accessories. Why: the connection is shielded, it is the standard on bench LCR meters, and it gives the best stability at higher frequency (the shield carries the return current; general literature, not verified here). At `19.05 mm` pitch four positions span `57.2 mm` between centres, inside the `104 mm` interior if the connector is ≤ `46.8 mm` wide (104 − 57.2, before any margin); the real width is not checked.
- Rear: fan opening and RP-SMA knockout (closed) as in the housing model.
- Sides, top, bottom: coupling faces. In the 1-unit housing the side bosses are `22.5 mm` deep (module_housing/README.md), so the board stays in front of the region around the site at `y = 160 mm`, as in logic_analyzer.md. The analog front end sits next to the terminals, the digital part and the DC-DC behind it.
- **Inconsistency in the repo, not mine:** MODULE_INTERFACE.md 3.2 puts the sites 160 mm from the front (`70 mm` from the back); logic_analyzer.md quotes 115 mm. This draft follows the housing model and the interface text (160 mm).

### Relation to component_tester
[component_tester.md](../component_tester/component_tester.md) had an LCR block until 2026-12-10, now removed (`STM32G431` DAC, `OPA4192` transimpedance stage, `0.1% TCR5` references, dual 12-bit ADC quadrature, `100 Hz / 1 kHz / 10 kHz / 100 kHz`, 3-pin ZIF socket, two terminals, on a floating ±24 V supply). What this module adds and the tester does not have: four-terminal connection, `20 Hz` to `100 kHz` continuous sweeps, ranges with a ×10 voltage gain, 16-bit ADC channels, a calibration procedure. **Shared:** the method (digital lock-in on a coherent sample clock, ratio of two channels), the calibration data format in the `M24C64`, the SCPI command names (`MEAS:IMP?` style, *not designed*), and the parts `HoAR0805 0.1% TCR5` resistors, `G6K-2F-Y` relay family, `OPA2192` family, `REF5025`, `M24C64`, `BAV99`. **Not shared:** the analog front end and the board. **Decision (2026-12-10):** the LCR block is removed from component_tester (see its "Removed 2026-12-10" note); this module is the only LCR instrument of the kit, and the tester keeps the curve tracer and the auto-pinout. The lock-in and calibration code is written once for this module.

## Components (BOM v0, `2026-12-10`)

LCSC stock and prices from the JLCPCB API `selectSmtComponentList`, queried on `2026-12-10`; the unit price is the tier for the quantity in the Qty column. Value, package and tolerance of each result were compared with the part number and, where the LCSC record has them, with its attributes (the resistors were read value by value). Pinout and land pattern come from the datasheets in `datasheets/`, not from EasyEDA. Datasheets marked "Chinese edition" came from the JLC data-manual links and may be older than the manufacturer's current English edition.

### Signal chain
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| dual op-amp, 70 MHz GBW, JFET input | **OPA2810IDR** | C1849413 | SOIC-8 | 6385 | $2.50 | 3 | extended | 5 of 6 channels used: I-V amplifier, Hpot buffer, Lpot buffer, difference stage, source driver (datasheet p1, p5, p6). Datasheet from JLC is the Chinese ADVANCE INFORMATION edition (Aug 2017), recheck against the current TI English edition |
| precision dual op-amp, 10 MHz, RRIO | **OPA2192IDR** | C110074 | SOIC-8 | 43028 | $1.09 | 1 | extended | DAC filter / level shift and VMID buffer; GBW 10 MHz (datasheet p9). Same family as bench_psu / component_tester (OPA2192, OPA4192) |
| 2.5 V reference | **REF5025AIDR** | C11341 | SOIC-8 | 528 | $0.93 | 1 | extended | VMID source; standard grade, 0.1% initial accuracy, 8 ppm/°C max (datasheet p1, p6); same part as bench_psu |
| Rs and range resistor 100 ohm, 0.1%, 25 ppm | **RT0805BRD07100RL** | C110773 | 0805 | 217178 | $0.0314 | 2 | extended | Yageo RT0805, B = 0.1%, D = 25 ppm/°C (datasheet p2), 1/8 W, 150 V working (p5); value/tolerance/TCR confirmed in the LCSC attributes |
| range resistor 1 kohm | **RT0805BRD071KL** | C110774 | 0805 | 265755 | $0.0350 | 1 | extended | same series |
| range resistor 10 kohm | **RT0805BRD0710KL** | C110775 | 0805 | 604907 | $0.0365 | 1 | extended | same series |
| range resistor 100 kohm | **RT0805BRD07100KL** | C122537 | 0805 | 226276 | $0.0411 | 1 | extended | same series |
| range resistor 1 Mohm | **RT0805BRD071ML** | C706228 | 0805 | 75997 | $0.0725 | 1 | extended | same series; 1 to 1.5 Mohm is inside the 0.1% / 25 ppm range of RT0805 (datasheet p5) |
| difference stage resistors 10 kohm, 0.1%, 5 ppm | **HoAR0805-1/10W-10KR-0.1%-TCR5** | C2912582 | 0805 | 14980 | $0.71 | 4 | extended | same part as multimeter and component_tester; 100 mW, 100 V (LCSC attributes) |
| signal relay DPDT, 12 V coil | **G6K-2F-Y DC12** | C397194 | SMD,10x6.5mm | 21474 | $1.07 | 7 | extended | 5 range relays, 1 gain relay, 1 DUT-disconnect relay. 9.1 mA / 1315 ohm coil, contact resistance 100 mohm max, operate and release 3 ms max (datasheet p2). Same family as component_tester (5 V coil there) |
| relay driver, 7 channels | **ULN2003ADR** | C7512 | SOIC-16 | 371651 | $0.14 | 1 | basic | sink for the 7 coils; datasheet not downloaded |
| AND gate: ESTOP# and MCU enable | **SN74LVC1G08DBVR** | C7666 | SOT-23-5 | 208128 | $0.0470 | 1 | extended | hardware path to the DUT relay; datasheet not downloaded |
| Hpot / Lpot input clamp, dual diode | **BAV99,215** | C2500 | SOT-23 | 1328598 | $0.0108 | 4 | basic | IF 215 mA, IFSM 1 A for 1 ms (datasheet p3); as in multimeter, logic_analyzer |

### MCU
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| MCU, Cortex-M7 550 MHz, 2 x 16-bit ADC, 3 x FDCAN | **STM32H723ZGT6** | C730146 | LQFP-144(20x20) | 1033 | $12.01 | 1 | extended | same part as base and logic_analyzer |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 3642 | $0.15 | 1 | extended | MCU HSE; +-30 ppm (LCSC attribute) |
| ID / calibration EEPROM, 64 kbit | **M24C64-RMN6TP** | C79988 | SOIC-8 | 364862 | $0.17 | 1 | extended | same part as the other modules |

### Isolated-side power
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| 3.3 V digital buck, 12 V in | **TPS563201DDCR** | C116592 | SOT-23-THIN-6 | 116417 | $0.0635 | 1 | extended | 4.5 to 17 V in (datasheet p4); same part as logic_analyzer |
| 5 V analog LDO, low noise | **ADP7118ARDZ-5.0-R7** | C659355 | SOIC-8-EP | 256 | $1.54 | 1 | extended | 11 uVrms 10 Hz to 100 kHz (datasheet p3); Chinese edition |
| 3.3 V analog LDO | **LP5907MFX-3.3/NOPB** | C80670 | SOT-23-5 | 45628 | $0.16 | 1 | extended | VDDA / VREF+ of the MCU; abs max VIN 6 V (datasheet p4). The Tech Public clone C5370990 used in multimeter is not used here |
| ferrite bead, 600 ohm @ 100 MHz | **BLM18AG601SN1D** | C19330 | 0603 | 292856 | $0.0086 | 4 | extended | rail filtering |

### Bus side (provisional: shared block, IF 6 step 3) and isolation
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| isolated CAN-FD transceiver | **ISO1042DWR** | C1848126 | SOIC-16-300mil | 320 | $3.64 | 1 | extended | 5 Mbit/s, +-70 V bus fault protection (datasheet p1); MCU is on the isolated side |
| digital isolator 3 fwd / 1 rev, default LOW (F variant) | **ISO7741FDWR** | C485810 | SOIC-16-300mil | 317 | $1.79 | 1 | extended | ESTOP# in, TRIG in, spare, TRIG out. **F variant on purpose:** without the F suffix the output defaults HIGH when the input side loses power (datasheet p1, p27), which reads as "ESTOP# released" |
| 48 V to 5 V buck (bus side) | **MP9486GN-Z** | C6675210 | SOIC-8-EP | 381 | $2.18 | 1 | extended | LCSC attribute 4.5 to 95 V, datasheet p1 title says 100 V; 1 A |
| hot-swap controller | **TPS2490DGSR** | C139631 | MSOP-10 | 4863 | $3.79 | 1 | extended | 9 to 80 V (datasheet p1); LM5069 of the interface has no stock on LCSC (logic_analyzer.md, same day) |

| What | Part | Source | Price | Qty | Note |
|---|---|---|---|---|---|
| isolated 48 V to 12 V, 10 W | **Mean Well SKM10C-12** | LCSC C6228547, **stock 0** on `2026-12-10` | LCSC list price $15.11, not buyable there | 1 | 36 to 75 V in, 12 V / 833 mA, no-load input 15 mA, full-load 239 mA, 89% (DS p2), 1.5 kVDC, 100 Mohm at 500 VDC, 1000 pF (DS p3). Mouser / DigiKey price *not checked* |
| alt. isolated 48 V to 12 V | **URB4812YMD-10WR3 (EVISUN)** | LCSC C53454428, stock 40 | $5.56 (1+), $4.77 (10+) | 1 | 18 to 75 V in, 12 V / 833 mA, 85 / 87% (DS p2, Chinese), 1500 VDC (DS p1); 40 pcs only; other makers' variants of the same part: C55020077 (40 pcs, $5.22), C54973670 (10 pcs, $6.56) |

Not chosen, not priced (schematic stage): the four face switches (back-to-back MOSFETs, IF 4.2), the hot-swap pass MOSFET (≥ 100 V), PRESENT sensing, the switchable CAN termination, reverse-polarity stage, the TVS clamps to ground for `Hpot / Lpot` and the series protection of `Hcur / Lcur` (pulse-rated resistors, S2), the compensation capacitors (C0G) across the range resistors, the DAC reconstruction filter parts and the ADC input RC, inductor and capacitors of the `TPS563201` buck, decoupling, LEDs, SWD header. The `3 ms` relay times and the `100 mohm` contact resistance come from the datasheet; the open-contact capacitance of the G6K is **not in the datasheet** and decides the high ranges (calc 3.2).

### Alternatives and options (not in the subtotal)
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| dual simultaneous 16-bit SAR ADC (option if the MCU ADC skew or noise is not enough) | **AD7380BCPZ-RL7** | C578426 | LFCSP-16 | 73 | $58.77 | 1 | extended | datasheet *not downloaded*; 73 pcs only |
| same, cheaper | **ADS8354IPWR** | C2670008 | TSSOP-16 | 7 | $29.70 | 1 | extended | 7 pcs only; datasheet *not downloaded* |
| single 16-bit SAR (two needed) | **ADS8860IDGSR** | C2866559 | VSSOP-10 | 722 | $17.14 | 2 | extended | datasheet *not downloaded*; two converters started together do not guarantee channel skew either |
| alt. op-amp for the buffers | **OPA2156IDR** | C1850241 | SOIC-8 | 12490 | $2.19 | | extended | GBW *not read*, datasheet *not downloaded* |
| hot-swap named in the interface | **LM5069** | all variants | | **0** | | | | no stock on LCSC (logic_analyzer.md, same day) |

### External / mechanical (not on LCSC)
| What | Part | Source | Price | Qty | Note |
|---|---|---|---|---|---|
| four-terminal-pair terminals | 4 × BNC jack | **KH-BNC50-3511** (`C2837587`, LCSC; same part as oscilloscope.md and signal_generator.md) | price and stock as in oscilloscope.md (2026-11-19), *not re-checked today* | 4 | decision 2026-12-10 (question 2); 50 Ω PCB-mount right-angle type, its fit as a four-terminal-pair jack and the panel mounting are *not checked* |
| Kelvin clip / fixture adapters (accessories) | clip or probe set with BNC ends, fixture | **not selected** | *not checked* | 1 | accessories, decision 2026-12-10 |
| calibration standards | resistors 0.1% or better, C0G capacitors, a known inductor | **not selected** | *not checked* | | for Tests 3; `HoAR0805-1KR-0.01%-TCR10` (C2912589) had **stock 0** today |
| front panel and shell | module_housing model | | *not checked* | 1 | |

## Cost estimate

BOM only, one board, LCSC quantity-1 / tier prices of `2026-12-10` from the tables above:

| Item | USD |
|---|---:|
| Subtotal of the listed LCSC parts (signal chain, MCU, power, bus side) | 45.84 |
| + Mean Well SKM10C-12 at the LCSC list price (stock 0, not buyable there) | 60.95 |
| or + URB4812YMD-10WR3 EVISUN (C53454428, stock 40) instead | 51.40 |
| Passives, connectors, capacitors, protection not yet listed | 10 (allowance, *not checked*) |
| Option: AD7380BCPZ-RL7 external ADC | +58.77 |

The largest lines are the MCU ($12.01), the relays (7 × $1.07 = $7.46) and the three OPA2810 ($7.50). Not checked today: bare PCB and assembly price (4 layers, 22 extended part types), shipping, VAT and customs, terminals, leads, standards, face switches and the 30 A busbar. This document does not reuse the November landed-cost figures of multimeter.md and component_tester.md.

## Design notes

### 3.1 Auto-balancing bridge and range windows (R3, R4, R5)
- The I-V amplifier holds `Lcur` at `VMID`, so all the DUT current `I` flows through the range resistor `Rr` and the output is `V_I = −I × Rr`. The difference stage gives `V_V = G × (V_Hpot − V_Lpot)`. Then `Z = (V_V / G) / (−V_I / Rr)`, so the impedance is the ratio of two numbers measured with the same ADC and the same clock; amplitude and phase of the source cancel. This is the reason for the topology: source accuracy and its DAC (12 bit, `10.9` ENOB, THD `−78.6 dB` at 1 kHz, DS STM32H723 p172) do not limit the result.
- ADC window: `3.3 V` range, mid-scale `1.65 V`; the design keeps both channels at or below `80%` of the ±1.65 V range: `1.32 V` peak = `0.933 Vrms` (calc). A channel counts as "in window" between `10%` and `100%` of that (`0.093 … 0.933 Vrms`).
- Window of each range at `V_s = 0.5 Vrms` open circuit, `Rs = 100 ohm`, with `I = V_s / (Rs + Z)` and `Z` taken as real:

| Range | Rr | Voltage gain | Z window (both channels in window) |
|---|---|---|---|
| 1 | 100 ohm | ×10 | 1.9 … 22.9 ohm |
| 1 | 100 ohm | ×1 | 22.9 … 436 ohm |
| 2 | 1 kohm | ×1 | 436 … 5 259 ohm |
| 3 | 10 kohm | ×1 | 5.26 … 53.5 kohm |
| 4 | 100 kohm | ×1 | 53.5 … 536 kohm |
| 5 | 1 Mohm | ×1 | 536 kohm … 5.36 Mohm |

  The voltage channel with `G × V_s × Z / (Rs + Z)` between 0.093 and 0.933 V gives the ×10 window; the current channel with `V_s × Rr / (Rs + Z) ≥ 0.093 V` gives the upper end of each range. Each range covers about a decade, so adjacent windows touch and the range can be picked from one reading. Below `1.9 ohm` the voltage channel is under 10% of the window; at `0.1 ohm` and `G = 10` it is `5 mV rms` and the noise limit is `0.1%` (calc 3.3).
- What the \|Z\| window means for parts (calc, `C = 1 / (2π f Z)`, `L = Z / (2π f)`, from `1.9 ohm` and `5.36 Mohm`; the accuracy regions of R6 and R7 are narrower):

| f | C max (Z ≥ 1.9 ohm) | C min (Z ≤ 5.36 Mohm) | L min (Z ≥ 1.9 ohm) | L max (Z ≤ 5.36 Mohm) |
|---|---|---|---|---|
| 20 Hz | 4.2 mF | 1.5 nF | 15 mH | 42 kH |
| 1 kHz | 84 µF | 30 pF | 0.30 mH | 853 H |
| 100 kHz | 0.84 µF | 0.30 pF (stray capacitance decides) | 3.0 µH | 8.5 H |

- At `0.1 ohm` (degraded) the minimum `L` falls to `0.16 µH` at `100 kHz` and `16 µH` at `1 kHz`.

### 3.2 Amplifier error and stray capacitance (R6, R7, R8)
- OPA2810: GBW `70 MHz` (DS p5), open-loop gain `110 dB` at DC (p6), input bias `2 pA` typ and `20 pA` max at 25 °C (p6), `5.7 nV/√Hz` at 100 kHz (p6). Single-pole model: loop gain `T = GBW / (f × NG)`, error ≈ `1 / T` in magnitude and radians.
- Noise gain of the I-V amplifier `NG = 1 + Rr / (Z + Rs)`. Inside the windows of 3.1 it is at most `1 + 1 / 0.536 = 2.87` (`Z = 0.536 Rr` at the lower edge), so `1 / T` is: `0.0041%` at `1 kHz`, `0.041%` at `10 kHz`, `0.41%` at `100 kHz`; phase `0.0023° / 0.023° / 0.23°`.
- The voltage channel at ×10 has `NG = 10`: `1.4%` and `0.8°` at `100 kHz`, `0.14%` at `10 kHz`. That is why R7 stops at `100 ohm` at `100 kHz`. These are systematic and partly calibrated out, but GBW has no min / max in the datasheet table read (only typical), so unit-to-unit spread is **not verified**.
- Stray capacitance across `Rr`: the pole `1 / (2π Rr C)`. For a **1% magnitude error** `ωRC = 0.14`: with an assumed `C = 0.5 pF` (feedback capacitor plus layout; the assumption is not a measurement) this is `44.6 kHz` for `1 Mohm`, `446 kHz` for `100 kohm`. At `100 kHz` on `1 Mohm` `ωRC = 0.31`: `4.6%` and `17°`, hence R8. The G6K open-contact capacitance of the four unused range relays adds to this and is not in the datasheet.
- Feedback capacitor for stability: `Cf = √(Cin / (2π Rr GBW))`; with an assumed total input capacitance (cable and op-amp) `Cin = 20 pF` and `Rr = 1 Mohm` this is `0.21 pF` (calc). Real value from simulation with the measured layout; **not done**.

### 3.3 Noise and resolution (R5)
- ADC (16-bit, STM32H723, 25 MHz ADC clock, single-ended): SNR `77.0 dB`, SINAD `75.2 dB`, ENOB `12.2`, THD `−87 dB`, INL ±`11 LSB` typ (DS p160, characterized on BGA, "the values for LQFP packages might differ"; this module uses LQFP-144).
- Noise per sample at full scale: `(3.3 V / (2√2)) / 10^(77/20) = 1.167 V / 7079 = 165 µV rms` (calc).
- Digital lock-in over `N` samples of a whole number of cycles: amplitude noise `σ_A ≈ σ × √(2 / N)` (peak). `N = 100: 23 µV`, `N = 1000: 7.4 µV`, `N = 10 000: 2.3 µV`. On a channel at `10%` of the window (`0.132 V` peak) that is `0.018%`, `0.0056%`, `0.0018%`. Analog noise (OPA2810 `5.7 nV/√Hz`, Rr thermal noise) is not in this figure and is small beside `165 µV`.
- The ADC is therefore not the accuracy limit in the main windows; its INL is (3.4). Whether the ADC reaches the datasheet SNR with this driver and the real board is **not verified**.

### 3.4 Error budget, \|Z\|, worst case, `10 kHz` (R6)
| Term | Source | Magnitude | Removed by calibration |
|---|---|---|---|
| range resistor tolerance | RT0805 B grade ±0.1% (DS p2) | 0.10% | yes |
| range resistor TCR over ±20 K | 25 ppm/°C × 20 K (DS p2, calc) | 0.05% | no (drifts after calibration) |
| difference stage gain, 4 × 0.1% | HoAR0805 0.1% (LCSC attribute), ratio of two pairs | 0.20% | yes |
| ADC INL on a 10%-of-window signal | ±11 LSB / 65536 / 10% (DS p160, calc) | 0.17% | no (harmonic part averages out in the DFT, not verified) |
| amplifier loop gain at 10 kHz | 1 / T (3.2) | 0.04% | partly |
| ADC noise, N = 1000 | 3.3 | 0.006% | no |
| **Worst-case sum** | | **0.57%** | **0.27% after calibration** |

The root-sum-square is much lower than the linear sum. The target of `0.5%` (R6) is met on paper only **after** calibration of the two gain terms, and is checked by measurement only (Tests 3). Not in the table: temperature drift of the op-amp offset and of the `REF5025` (`8 ppm/°C` max, DS p1; it sets `VMID`, not a gain), thermoelectric voltages at the relays, leakage of the clamps, board leakage on the `1 Mohm` range.

### 3.5 Time skew between the two channels (R6, R7)
- A skew `Δt` between the ADC1 and ADC2 samples is a phase error `360° × f × Δt`: `0.0036°` per ns at `10 kHz`, `0.036°` per ns at `100 kHz`. The allowed values in R6 and R7 (`16.7 ns`, `2.5 ns`) follow from the amplifier and input-RC phase terms above.
- One 16-bit conversion takes `1 / 3.6 MS/s = 278 ns` (DS p155), so converting the channels one after the other without compensation would give `10°` at `100 kHz` (calc). The ADC1 / ADC2 dual (simultaneous) mode is in the reference manual RM0468, which was **not read**; aperture mismatch between the two converters is not in the datasheet. If the skew is fixed and measurable, it is removed in the calibration (a resistor must read `0°`); if it jumps from start to start, the external dual ADC of the options table is needed.
- `Hpot / Lpot` input resistor `1 kohm` with an assumed `5 pF` at the buffer input: pole at `32 MHz`, phase `atan(2π × 100 kHz × 1 kohm × 5 pF) = 0.18°` at `100 kHz` (calc). It sits only in the voltage channel and is calibrated as part of the per-range phase table.

### 3.6 Source: DAC, images, level, DC offset (R4, S4)
- DAC: `12 bit`, settling `2 µs` typ for a full-scale step (DS p169), SNR / THD given at a `1 MHz` update rate (DS p172). At `100 kHz` a `1 MS/s` update gives ten points per cycle, so the output has images at `k × 1 MHz ± f`. THD at `100 kHz` is **not specified** in the datasheet.
- The ratio measurement does not care about harmonics of the source (the DFT keeps the fundamental), but an image that **aliases onto the fundamental in the ADC** goes through the DUT with a different impedance and corrupts the ratio: with `fs_ADC = 3 MS/s` and `fs_DAC = 1 MS/s` the image at `3 × 1 MHz − 100 kHz = 2.9 MHz` folds onto `100 kHz`. Rough size: ZOH gives `f / 2.9 MHz` = `−29 dB`, a filter with a `300 kHz` second-order corner adds `−39 dB`, total about `−68 dB = 0.04%` (calc; the bandwidth of the I-V stage would reduce it further). Rule for the firmware: `fs_ADC` not an integer multiple of `fs_DAC` into the band of interest, or an extra filter pole; to be settled in simulation before the schematic (Status).
- Level: three levels by scaling the DAC amplitude, no analog attenuator. At `0.1 Vrms` only a fraction of the DAC range is used (the stimulus quality does not matter for the ratio); both measurement channels stay at their windows because `Rr` is chosen from the current.
- DC across the DUT: DAC offset at code `0x800` `±8 LSB` with the buffer off (DS p171) = ±`6.4 mV` at `3.3 V` before the gain. Through `Rs = 100 ohm` into an inductor of `1 ohm` DC resistance that is up to about `27 µA` (calc, with the stage gain `0.43` of the level shift, not chosen). The firmware measures the DC part of both channels and nulls it with the DAC code; **not designed**. DC bias as a feature (S4) is not in v1.

### 3.7 Protection and charged capacitors (S2, S5)
- Stored energy `½ C V²` of `100 µF` at `30 V` is `45 mJ` (calc). The path: terminal → DUT relay contact (open when idle, so a part connected before a measurement sees only the `Hpot / Lpot` sense inputs) → protection resistor → clamp. The G6K contact rating is `1 A` at `30 VDC`, `60 VDC` max (DS p2): the 30 V limit of S2 is at that edge on purpose.
- `Hpot / Lpot`: `1 kohm` series resistor plus clamp. With a diode clamp to the 5 V rail, `30 V` gives `(30 − 5 − 0.7) / 1 kohm = 24 mA` into the rail (`BAV99` IF 215 mA, 1 A for 1 ms, DS p3, is fine), but the `ADP7118` cannot sink it and the rail would rise above the `6 V` absolute maximum of the `LP5907` (DS p4). Therefore S5: TVS to ground. Part not chosen; `BAV99` stays as a second stage at the buffer pins.
- `Hcur / Lcur`: protection resistors are **inside** the Kelvin loop (the voltage channel does not see them, the I-V amplifier needs `V_out ≥ I × (Rr + Rp)` headroom). Value and pulse rating *not chosen*; `45 mJ` over a few `100 ohm` is a pulse of milliseconds, which a standard 0805 thick-film resistor may not take (pulse rating **not verified**), so the first board needs a test of S2 before it is trusted. Before closing the DUT relay the firmware measures DC at `Hpot / Lpot` and refuses above `1 V` (tgt).

### 3.8 Power (I2)
| Load | Figure | Source |
|---|---|---|
| STM32H723 at 400 MHz, VOS1, all peripherals on | `135 mA × 3.3 V = 0.446 W` typ, 25 °C (`0.71 W` at 550 MHz VOS0, `215 mA`) | DS STM32H723 p98 (Table 20) |
| 6 op-amp channels OPA2810 | `6 × 3.65 mA × 5 V = 0.110 W` | DS OPA2810 p1 |
| OPA2192 (2 channels) | `2 × 1 mA × 5 V = 0.010 W` | DS OPA2192 p9 |
| REF5025 | `1.2 mA × 5 V = 0.006 W` | LCSC attribute |
| 3 relays energized (DUT, one range, gain) | `3 × 9.1 mA × 12 V = 0.33 W` | DS G6K p2 |
| digital glue, EEPROM, crystal, LEDs | `0.15 W` | planning, **not verified** |
| 5 V_A LDO from 12 V | `25 mA × 12 V = 0.30 W` (calc) | |
| 3.3 V_D buck, efficiency `0.85` | `(0.446 + 0.15) / 0.85 = 0.70 W` | efficiency assumed |
| **On the 12 V rail** | **1.33 W** (`0.11 A`, 13% of `833 mA`) | calc |
| DC-DC: no-load input `15 mA × 48 V = 0.72 W` plus `1.33 W / 0.89` | **2.2 W** from 48 V (conservative, the no-load figure is partly counted twice) | DS SKM10C-12 p2 |
| bus side (ISO1042, ISO7741F, buck, hot-swap) | about `0.6 W` | planning, **not verified** |
| **From the 48 V bus** | **about 2.8 W** | calc |

That is under the `3 W` low-power limit of IF 2 and far under the `20 W` slot budget; the module does not need a separate low-power mode for the analog part, only for the relays and the MCU clock. The relay coils (`0.33 W`) are the part that can be saved by latching relays (*not evaluated*).

### 3.9 Sweep time and data (R9)
- 75 log-spaced points from `20 Hz` to `100 kHz` (`20 / decade` over `3.7` decades). Per point `max(10 cycles, 10 ms)` plus `6 ms` for two relay operations (`3 ms` max each) as an allowance: sum **5.4 s** (calc), without auto-range search. At `20 Hz` one point takes `0.5 s`.
- A sweep result: 75 points × 5 values (f, \|Z\|, θ, and two derived) × 4 bytes = `1.5 kB` = `24` CAN-FD frames of 64 bytes (calc).

### 3.10 Open items that block the schematic
See Status. The three that can change the architecture: ADC channel skew (3.5), image aliasing (3.6), and the clamp and protection parts for S2 (3.7).

### Layout rules (for the schematic stage)
- Analog front end next to the terminals, short `Lcur` trace to the I-V amplifier input, ground guard around the inverting node and the range resistors, no copper under the unused range resistors' relay contacts that couples them to the output.
- Range resistors and the difference-stage resistors away from heat sources (DC-DC, LDO, buck); one thermal zone.
- `VMID` is a star: reference, buffer, I-V amplifier input and ADC divider mid-point from one local point.
- Barrier: ≥ `2.5 mm` creepage between bus side and isolated side, no copper under ISO1042, ISO7741F and the DC-DC body, test pads on both sides.
- Relay coils and the driver on their own local ground return, away from the analog front end.

## Status (`2026-12-10`)

Done:
- [x] Requirements, architecture and envelope for interface v0.2 written (this file)
- [x] BOM v0 checked on the JLCPCB API (`2026-12-10`), stock and price per line, alternatives listed
- [x] 18 datasheets in `datasheets/` (8 downloaded, 10 copied from logic_analyzer), all checked to be PDF files
- [x] KiCad project skeleton (empty schematic and PCB)

Next:
- [ ] Decisions of questions 1, 2, 3, 5 below
- [ ] Python model of the whole chain (range windows, lock-in, aliasing of DAC images, ADC skew) with the numbers of Design notes, before the schematic
- [ ] ngspice: I-V amplifier with OPA2810 model (stability with `Cin`, `Cf`, relay stray capacitance), difference stage, `Hpot / Lpot` input RC
- [ ] Read the STM32H723 reference manual RM0468 for the ADC dual mode and aperture figures
- [ ] Protection parts for S2 and S5 and a pulse test of the first board
- [ ] Shared bus block (face switches, hot-swap, CAN-FD, E-stop) designed once for all modules
- [ ] Hierarchical schematic sheets (`source`, `iv_amp`, `sense`, `adc_mcu`, `power_iso`, `bus_face`, `front_panel`)
- [ ] Enclosure fit in module_housing (1 unit) before placement
- [ ] Re-read the OPA2810, LP5907, ADP7118, ISO1042 and URB4812 numbers in the manufacturers' current English datasheets

### Open questions
1. **component_tester:** decided 2026-12-10: its LCR block is removed; this module covers it (see Architecture, Relation to component_tester).
2. **Terminals:** decided 2026-12-10: 4 × BNC four-terminal-pair, Kelvin clip and fixture adapters as accessories (reasons in Architecture, front panel). BNC is expected to be better at `100 kHz` (the shield carries the return current), which is from the general literature (Keysight "Impedance Measurement Handbook", *not read for this draft*) and not verified here.
3. **ADC:** MCU ADC1 + ADC2 as the baseline, or an external dual ADC from the start (`AD7380` $58.77, 73 pcs; `ADS8354` 7 pcs).
4. **DC bias** (for electrolytic capacitors, ferrites): not in v1. Wanted? It changes S4 and needs a Safety review.
5. **Display:** headless 1-unit module, with the UI on the base module or PC (assumption of this draft).
6. **Test level** `0.1 / 0.25 / 0.5 Vrms` and `Rs = 100 ohm`: enough for the intended parts? Typical LCR meters also offer 5 mV to 1 V; the lower levels need an analog attenuator (not planned).
7. **USB-C service port:** it would put the PC ground on the isolated side (or need an isolator). Not in the BOM.
8. **S2 limit** `100 µF / 30 V`: acceptable, or a different limit?
9. **ISO7741F for ESTOP#:** logic_analyzer.md uses the non-F part; its output defaults HIGH when the bus side loses power (DS p1, p27), which reads as "ESTOP# released". Same check needed in every module that uses ISO7741 for ESTOP#.
10. Power classes and the budget handshake are not defined in the interface (IF 7).
11. Shared bus block: who designs it and when. This module cannot be placed without it.

## Schematic
`lcr_meter.kicad_sch` (empty)

## Software
`code.md`

## Tests

1. **During layout:** ERC 0 errors (`kicad-cli sch erc`); netlist diffed after every edit; DRC 0 errors, unconnected items only while routing is unfinished; creepage ≥ `2.5 mm` across the barrier; the board outline checked in module_housing; simulated step response and stability of the I-V amplifier with the layout capacitances (3.2) before the board is ordered.
2. **Bring-up, safety first:**
   - Ohmmeter bus rail to ground, terminals to bus ground, before any power.
   - **S1 isolation:** `500 VDC` between bus GND and the isolated ground / terminals: **> `100 Mohm`**. The `1.5 kVDC` is the DC-DC maker's rating and is not repeated on the board.
   - First power from a current-limited 48 V supply (`100 mA` limit): input power in the low-power state, then each rail; compare with `2.8 W` (I2).
   - **S3 DUT relay:** after power-up, in reset and with `ESTOP#` low the relay contacts are open (ohmmeter at `Hcur` / `Lcur`). With a `1 kHz` signal running, pull `ESTOP#` low with the MCU held in reset and then with the MCU running: the signal at `Hcur` must stop within `10 ms` on a scope.
   - **S4 source:** open-circuit level at the three settings ≤ `0.5 Vrms` (+10%), short-circuit current ≤ `5 mA rms` (multimeter module, `400 mA` range), no DC component above `10 mV`.
   - **S5 clamp:** `30 VDC` through `1 kohm` on `Hpot` and on `Lpot`, each in turn: the 5 V_A rail stays ≤ `5.5 V` and the channel works again afterwards.
   - **S2 charged capacitor:** `100 µF` charged to `30 V` from a current-limited supply, connected across each pair of terminals through the lead set, ten times; peak current measured; after that a `1 kohm` standard reads the same as before (±`0.1%`) and no relay or clamp is damaged.
   - **S6 label:** present and readable.
3. **Measurement against the calculation:**
   - Resistor standards at `100 ohm, 1 kohm, 10 kohm, 100 kohm` at `20 Hz, 100 Hz, 1 kHz, 10 kHz, 100 kHz`: the impedance magnitude against the DC value read by the multimeter module (R6, R7); phase of the resistors against `0°` (this is the skew test of 3.5: ±`0.1°` up to `10 kHz`, ±`0.5°` at `100 kHz`).
   - Repeatability: 100 readings of the same resistor, `N = 1000`: standard deviation against `0.0056%` at 10% of the window (3.3).
   - Open and short residuals per range; the open-circuit capacitance of the `1 Mohm` range against the assumed `0.5 pF` (3.2); the frequency of 1% error against `44.6 kHz`.
   - Range windows: a resistor at both edges of each window of 3.1.
   - Aliasing: a resistor at `100 kHz` with the ADC clock at `3 MS/s` against a non-multiple clock; the difference against `0.04%` (3.6).
   - Sweep time against `5.4 s` (R9).
   - C and L: C0G capacitors and a known inductor against another LCR meter if one is available; **no traceable standard is planned**, so no accuracy for C and L is claimed (R10).
   - Power: bus input power in idle and sweeping against `2.8 W`.

## Resources
- Datasheets: `datasheets/`. Downloaded from the JLCPCB signed data-manual links on `2026-12-10`: OPA2810IDR (Chinese, ADVANCE INFORMATION, Aug 2017), OPA2192IDR, REF5025AIDR, G6K-2F-Y (family datasheet, covers the 5 V and 12 V coils; saved from the DC5 listing), RT0805BRD07 (RT series, all values), ADP7118ARDZ-5.0 (Chinese), TPS2490DGSR, LP5907MFX-3.3 (Chinese). Copied from logic_analyzer, same files: STM32H723ZGT6, ISO7741DWR (covers the F variant), ISO1042DWR (Chinese), SKM10C-12, URB4812YMD-10WR3 (Chinese), MP9486GN-Z, M24C64-RMN6TP, BAV99, XXCEELNANF-25MHZ, TPS563201DDCR. **Not downloaded:** ULN2003A, SN74LVC1G08, AD7380, ADS8354, ADS8860, OPA2156.
- STM32H723 reference manual RM0468: not downloaded, not read.
- Keysight, Impedance Measurement Handbook (auto-balancing bridge, four-terminal-pair connection): not downloaded, not read.
- Interface: [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2, [MODULE_GUIDE.md](../MODULE_GUIDE.md), housing model [module_housing/](../module_housing/README.md), [ROADMAP.md](../ROADMAP.md)
- Related modules: [component_tester](../component_tester/component_tester.md) (LCR block, ADC and relay family), [multimeter](../multimeter/multimeter.md) (DC reference for calibration), [logic_analyzer](../logic_analyzer/logic_analyzer.md) (same bus-side provisional block)

## KiCad libraries
- `lib/lcr_meter.kicad_sym` + `lib/lcr_meter.pretty` (empty), registered in `sym-lib-table` / `fp-lib-table`
- To fill with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/lcr_meter --project-relative`, then check every symbol pin and footprint against the datasheet
