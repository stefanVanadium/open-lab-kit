# Source-Measure Unit (SMU)

Author: Stefan Jipa

> Pre-schematic draft, 2026-12-10. Requirements, architecture and BOM were drafted with an AI assistant from the datasheets in `datasheets/` and from distributor data checked on 2026-12-10. Nothing here is simulated, built or measured. Values marked *not verified* have no source yet. Review by the team is pending.

## Goal
A bench **four-quadrant source-measure unit** as a **2-unit module** of the Open Lab Kit ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2): it sources or sinks voltage or current and measures both at the same time, with **±20 V / ±1 A**, **seven current ranges from 1 A down to 1 µA**, **4-wire sense** and a **guard** terminal, floating from the 48 V bus. It does the job of a precision supply, an electronic load and a curve tracer on one DUT (ROADMAP.md, phase 3).

## Requirements

Basis column: **datasheet** (file in `datasheets/`, page or table), **calc** (the calculation is in Design notes), **listing** (JLC part listing, 2026-12-10; datasheet not downloaded), **target** (a number we choose; not yet error-budgeted or simulated).

### Function
| ID | Requirement | Basis |
|---|---|---|
| F1 | Output: **±20 V** at the SENSE terminals and **±1 A** at the FORCE terminals, in all four quadrants. Source power up to 20 W. | ROADMAP.md smu row; headroom calc N1 (includes the rail tolerance) |
| F2 | Modes: *source V, limit I* and *source I, limit V*, each with simultaneous measurement of V and I (one ADC per quantity). | architecture |
| F3 | **Seven current ranges**, full scale 1 A, 100 mA, 10 mA, 1 mA, 100 µA, 10 µA, 1 µA, one shunt per range (table below). | calc N5 |
| F4 | Current **source** step, 18-bit DAC: 7.6 pA on the 1 µA range, 7.6 nA on 1 mA, 7.6 µA on 1 A (2 × full scale / 2^18). | calc N5 |
| F5 | Current **measurement** noise from the ADC alone: 0.23 pA rms on 1 µA, 2.3 nA on 10 mA (0.229 µVrms at 20 SPS, sinc4, gain 1, divided by the shunt). **nA resolution is met with margin on every range up to 10 mA**; below 10 µA the limit is leakage and bias current, not the ADC (leakage note in Design notes). | ADS1262 Table 8-1 p.26; calc N5 |
| F6 | Voltage source: ±20 V, step 153 µV (40 V / 2^18). Voltage measure: ±20 V range, read-out noise ≤ 3 µV rms (0.229 µV × 10 divider = 2.3 µV, ADC only). | calc N5, N6 |
| F7 | Limits (compliance): V limit 0–20 V and I limit 0–full scale of the range, 16-bit (DAC80502): 305 µV and 15 ppm of range steps. Hardware current limit of the power stage at 1.30 A, independent of firmware (S4). | DAC80502 (16-bit, dual); OPA548 p.5 equation; calc N3 |
| F8 | Accuracy target after calibration at 23 ± 5 °C, **V and I, source and measure: ±(0.05 % of reading + 0.02 % of range)** on ranges ≥ 100 µA; on 10 µA and 1 µA add **±100 pA** (leakage and bias; may not hold, see the leakage note and Q7). Calibration constants in the `M24C64` on the floating side. | **target**; not error-budgeted (planned: `sim/error_budget.py`) |
| F9 | Settling after a voltage step into a 1 kΩ load: 0.1 % in ≤ 1 ms. Stable with 0 to 10 µF on the output. | **target**; needs the loop model (planned `sim/`) |
| F10 | Sink (quadrants 2 and 4) is power-limited: stage dissipation ≤ 25 W, so sink current ≤ 25 W / (24 V + |V|): 1.0 A up to |V| = 1 V, 0.57 A at 20 V. Source (quadrants 1 and 3) has the full 1 A at 20 V. Decision (2026-12-10): the 0.57 A sink limit at 20 V stays for v1; a tracking pre-regulator is a v2 option. | calc N2; Q2 |

Current ranges (FS = full-scale current, shunt in the return leg, so the shunt voltage is almost at ground):

| Range | Shunt | V at FS | Shunt dissipation at FS | ADC noise ÷ shunt (rms) | Source step (18-bit) |
|---|---|---|---|---|---|
| 1 A | 0.5 Ω (2 × 1 Ω parallel) | 0.50 V | 0.50 W | 458 nA | 7.63 µA |
| 100 mA | 10 Ω | 1.00 V | 0.10 W | 22.9 nA | 763 nA |
| 10 mA | 100 Ω | 1.00 V | 10 mW | 2.29 nA | 76.3 nA |
| 1 mA | 1 kΩ | 1.00 V | 1.0 mW | 229 pA | 7.63 nA |
| 100 µA | 10 kΩ | 1.00 V | 0.10 mW | 22.9 pA | 763 pA |
| 10 µA | 100 kΩ | 1.00 V | 0.010 mW | 2.29 pA | 76.3 pA |
| 1 µA | 1 MΩ | 1.00 V | 0.0010 mW | 0.229 pA | 7.63 pA |

### Safety
Every item has a test in the Tests section (number in brackets).

| ID | Requirement | Basis |
|---|---|---|
| S1 | **SELV only.** Bus 48 V; terminals never above ±24 V with respect to LO (rails ±24 V); nothing above 60 V DC anywhere in the module. No mains parts. [T1] | MODULE_INTERFACE.md §4.3; calc N1 |
| S2 | **E-stop in hardware.** ESTOP# low opens the output relay and pulls the OPA548 E/S pin low, with no firmware in the path. Output open-circuit ≤ 10 ms after ESTOP# falls. [T4] | TQ2SA release time max 4 ms (TQ datasheet, SMD specifications table); OPA548 E/S p.6; the 10 ms is a **target** |
| S3 | **Safe at power-up and on any loss of power.** Output relay is a normally-open relay on the floating rail, so it is open without power. The relay and E/S enable only after the MCU has set all ranges and the hardware E-stop-OK is true. The E-stop channel uses ISO7741F (default output low), so a dead isolator input means "stop". [T3, T4] | ISO7741 datasheet p.1 (default output high, F variant low); TQ2 normally-open contacts |
| S4 | **Hardware current limit** from the OPA548: RCL = 41.2 kΩ gives 1.30 A, 30 % above full scale, independent of firmware. [T5] | OPA548 p.5 equation; calc N3 |
| S5 | **Thermal.** Heatsink NTC trips at 85 °C and disables the output (latched, cleared by firmware reset); firmware foldback of the sink limit from 70 °C; OPA548 internal thermal shutdown as the last stage. [T6] | OPA548 p.6 (thermal shutdown); the 85 / 70 °C values are copied from bench_psu S5, **target** |
| S6 | **Isolation barrier** between bus side and SMU circuit: ISO7741 (5000 Vrms rating) and the isolated 24 V modules (1600 VDC test voltage, **functional insulation**, THN 30WI datasheet). Both sides are SELV, so the barrier removes ground loops and is not a shock barrier. ≥ 50 MΩ at 100 V DC between GND_BUS and LO, with ≥ 2.5 mm creepage across it (as bench_psu S2). [T2] | ISO7741 p.1; THN 30WI datasheet (safety and insulation rows); bench_psu.md S2 |
| S7 | **External voltage on the terminals** is limited to ±30 V (relay switching rating 30 V DC), printed on the front panel. A bidirectional TVS (SMBJ26CA, 28.9 V min breakdown) sits on the amplifier side of the output relay. [T7] | TQ2SA: 2 A 30 V DC (TQ datasheet); SMBJ26CA listing C83332 |
| S8 | **Hot-plug and face switches** as MODULE_INTERFACE.md §4.1–4.2: no contact switches current while mating; the module draws ≤ 3 W until it has been granted its power class. [T8] | MODULE_INTERFACE.md |
| S9 | **Protection against the module's own faults:** 3 A slow fuse in the bus tap, hot-swap controller with current limit and inrush control (LM5069). | LM5069 datasheet p.1 (9–80 V) |

### Interface and power
| ID | Requirement | Basis |
|---|---|---|
| P1 | Implements MODULE_INTERFACE **v0.2**. 2 units wide. | MODULE_INTERFACE.md §2 |
| P2 | Maximum draw from the 48 V bus: **34.2 W** (calculated); power class requested from the base module: **40 W**. MODULE_INTERFACE.md §2 reserves 60 W for `smu` (Q3). Bus current at 48 V: 0.71 A. | calc N4 |
| P3 | Boots in a low-power state (≤ 3 W: MCU, CAN and isolators only; the isolated 24 V modules and the power stage off, through the remote on/off pin of the THN 30WI: off at 0–1.2 V, 2 mA max idle current, datasheet) and asks for its class over CAN-FD. | MODULE_INTERFACE.md §2 |
| P4 | Isolated from the bus: 2 × isolated 24 V → ±24 V rails, SPI and E-stop through ISO7741. | architecture |

### Envelope
| ID | Requirement | Basis |
|---|---|---|
| M1 | Front panel **219 × 89 mm** (2 units: 2 × 110 − 2 × 0.5, 90 − 2 × 0.5), depth 230 mm. | housing.py `module_dims`, MODULE_INTERFACE.md §3.1 |
| M2 | Front: 3.5" TFT, 2 encoders, 6 keys, 5 jacks (FORCE HI, FORCE LO, SENSE HI, SENSE LO, GUARD). Back: heatsink with the OPA548 next to the 60 mm fan, USB-C (MODULE_INTERFACE.md §1 goal 1 and §3.1). Fit check below. | calc N7 |
| M3 | Heat: 25 W continuous at the OPA548, heatsink RθHA ≤ 1.7 °C/W with forced air from the 60 mm back fan, at 50 °C air inside the module (assumed). | calc N2 |

## Architecture

```mermaid
flowchart LR
  subgraph BUS["Bus side, GND_BUS"]
    F["6 face sites + face switches"] --> HS["LM5069 hot-swap + 3 A fuse"]
    HS --> BK["TPS54360 buck to 5 V, LP5907 3.3 V"]
    BK --> MCU["STM32G431 + FDCAN + TCAN1462V + USB-C"]
    MCU --- ID["M24C64 slot ID"]
    F -- "CANH / CANL" --> MCU
    F -- "ESTOP#" --> ISOF["ISO7741F"]
  end
  HS --> DC1["THN 30-4815WI, +24 V"]
  HS --> DC2["THN 30-4815WI, -24 V"]
  MCU -- "SPI, DRDY, START" --> ISO["3 x ISO7741"]
  subgraph SMU["Floating SMU circuit, ground = LO"]
    ISO --> DAC["AD5781 18-bit +-10 V, DAC80502 limits"]
    ISO --> ADCV["ADS1262, V"]
    ISO --> ADCI["ADS1262, I"]
    ISO --> DRV["TPIC6B595 relay driver"]
    DAC --> LOOP["CV / CC analog loop, OPA2188"]
    LOOP --> PA["OPA548 power stage, +-24 V"]
    PA --> RLY["output relay + 7 range relays"]
    RLY --> OUT["FORCE HI"]
    OUT -. "SENSE HI / LO" .-> SB["ADA4522 buffers, 1:10 divider"]
    SB --> ADCV
    SB --> LOOP
    SB --> GD["guard driver"]
    RLY --> SH["return-leg shunt to LO"]
    SH --> ADCI
    SH --> LOOP
    ISOF -- "estop ok" --> PA
    ISOF -- "estop ok" --> RLY
  end
  DC1 --> PA
  DC2 --> PA
  DC1 --> LDO["TPS7A47 / TPS7A33 LDOs: +-15 V, +5 V, +-2.5 V"]
  DC2 --> LDO
```

- **Power stage.** A single OPA548 (3 A, 8–60 V) from stacked isolated 24 V modules (+24 V, LO, −24 V), gain 2 in the loop, so a ±10 V loop signal gives ±20 V. It has an adjustable hardware current limit and an enable pin. Rails ±24 V, because 20 V + the stage drop + the shunt drop must fit (N1).
- **Loop.** Two analog integrators (OPA2188) as in the bench_psu CV/CC loop, one on the sensed voltage, one on the shunt voltage, selected by a diode-OR so the loop that would reach its limit first takes over. The setpoint from the AD5781 is routed to the V loop (*source V*) or the I loop (*source I*); the other loop gets the limit from the DAC80502 (positive and negative limit from one magnitude).
- **Return-leg shunt.** The seven shunts sit between LO and the module ground. Their voltage (≤ 1 V) is almost at ground, so no difference amplifier with a ±20 V common mode is needed and a plain ADC input and loop input can read it. The price: the DUT low side moves by up to ±1 V with the load current (compensated by SENSE LO).
- **Range relays.** Each range is one DPDT relay (TQ2SA): pole A connects the shunt into the return leg, pole B connects that shunt's Kelvin tap to the sense line, so the contact resistance (75 mΩ max initial at 1 A, TQ datasheet) is outside the measurement. Ranges are never changed with the output closed (code.md).
- **Voltage sense.** SENSE HI and SENSE LO go through ADA4522 buffers (supply up to 55 V, so ±24 V is fine) with the input bias current as the only error on the DUT; then a 1:10 divider of 10 identical 10 kΩ 0.1 % / 5 ppm/°C resistors feeds the voltage ADC (±2 V into a ±2.5 V full scale) and the V loop. The same buffer output drives the **guard** (through a series resistor).
- **Guard.** Guard ring around the SENSE HI buffer input, the high-ohm shunts and the output relay contacts, driven by the SENSE HI buffer, and the GUARD jack. Planned, details at layout (Q7).
- **Measurement.** Two ADS1262 (32-bit, PGA, 38.4 kSPS max), both on one 2.5 V reference (REF5025A), START tied together so V and I are converted at the same time.
- **Bus side.** STM32G431 with FDCAN, TCAN1462V transceiver, slot-ID EEPROM, E-stop and TRIG inputs; the floating side is reached through ISO7741 (SPI, DRDY, START) and ISO7741F (E-stop OK, default low).

### Interface side (MODULE_INTERFACE.md v0.2)
| Signal / feature | In this module |
|---|---|
| `+48V_BUS` / `GND_BUS` (P1–P4) | internal bus of 30 A copper through the module (§4.2); tap through 3 A fuse → LM5069 hot-swap (`BSC070N10NS5` pass FET) → buck and the two isolated modules |
| Face sites | 6 (2-unit module: 2 top, 2 bottom, 1 left, 1 right), one face switch each, closed only when that face's `PRESENT` is true. **Face-switch part not chosen** (MODULE_INTERFACE.md §7 item 6) |
| `CANH` / `CANL` | TCAN1462V → FDCAN1 of the STM32G431; switchable 120 Ω termination decided by `PRESENT` |
| `ESTOP#` | bus side → ISO7741F (default low) → floating-side logic → OPA548 E/S (referenced to V−, needs a level shifter: E/S enable threshold (V−) + 2.4 V, datasheet p.6) and output relay driver, hardware only |
| `TRIG` | open-drain on the bus side to an MCU timer; sweep start / sync with the other instruments |
| `SGND` | same net as GND_BUS, separate pad for CAN and TRIG return |
| Power class | requests 40 W (P2); boots at ≤ 3 W |
| Isolation | floating from the bus; LO is not tied to PE or to GND_BUS |
| Bulk data / PC link | sweeps over CAN-FD through the base module, or USB-C (STM32G431 USB device, TYPE-C-31-M-12 + USBLC6-2SC6); no Ethernet in this module (*decision, to be confirmed by the sweep rate*) |

### Envelope check against the 219 × 89 mm panel (N7)
Placeholders in `module_housing/housing.py`: wall 2.5 mm, display window z 38–76 mm (38 mm tall), air slots z 8–20 mm, 60 mm fan on the back wall. Panel layout for `smu`, left to right:
- TFT 85 × 55 mm (size from ROADMAP.md; *the exact module outline is not verified*): 85 mm wide, 55 mm tall.
- Two EC11 encoders and 6 keys: about 50 mm wide.
- A **vertical column of 5 jacks**, 5 × 15 mm = 75 mm tall, about 30 mm wide.
- Sum with margins: 85 + 50 + 30 + 30 = 195 mm ≤ 219 mm, and 75 mm ≤ 89 mm tall.

So 2 units fit, and 1 unit (110 mm) does not. Two **conflicts with the housing placeholders:** the display window (38 mm tall) is smaller than the TFT (55 mm), and the air slots at z 8–20 mm take the strip where the jack column needs room. Both are placeholders in housing.py and must change for this module; the jacks and the intake slots do not share a column here because the intake goes to the left of the TFT (*not drawn, to be checked in the housing model*).

Board and heatsink: the module interior is 214 × 84 mm in cross-section (219 − 5, 89 − 5) and about 225 mm deep. MODULE_INTERFACE.md §7 item 3 and the housing check show a 160 × 100 mm board fits only along X with 3 mm clearance. The `smu` board is estimated at **150 × 90 mm** (*estimate, not verified*): two 25.4 × 25.4 mm DC-DC modules, the OPA548 on a heatsink at the back next to the fan, 8 relays, 2 ADCs. To be checked in `module_housing` before placement (MODULE_GUIDE.md §5).

## Components (BOM v1, 2026-12-10)

LCSC stock and price checked on **2026-12-10** with the JLC API (`selectSmtComponentList`, qty 1–9 tier). Every code was matched to the part number, value and package in the listing. The API labels every part below as extended. Quantities are first estimates and are fixed at the schematic. Passives that are not range-defining (decoupling, pull-ups, gate resistors, bus filters), connectors, the CAN choke and the face-switch MOSFETs are **not in this BOM yet**.

| Block | What | Part | LCSC | Package | Stock | Price (qty 1–9) | Qty | Line | Type | Notes |
|---|---|---|---|---|---|---|---:|---:|---|---|
| Source | 18-bit source DAC (±10 V, with external refs) | **AD5781ARUZ-REEL7** | C650269 | TSSOP-20 | 77 | $51.85 | 1 | $51.85 | extended | alt. 20-bit AD5791BRUZ C578299 |
| Source | 16-bit dual DAC, V-limit and I-limit | **DAC80502DRXR** | C1880990 | WSON-10(2.5x2.5) | 315 | $10.0672 | 1 | $10.07 | extended | same part as bench_psu |
| Source | 5 V reference for the ±10 V DAC refs (3 ppm/°C max, high grade) | **REF5050IDR** | C24696 | SOIC-8 | 79 | $2.8275 | 1 | $2.83 | extended |  |
| Measure | 32-bit ADC, one for V and one for I (simultaneous) | **ADS1262IPW** | C122460 | TSSOP-28 | 268 | $16.131 | 2 | $32.26 | extended |  |
| Measure | 2.5 V reference for both ADCs (8 ppm/°C max, standard grade) | **REF5025AIDR** | C11341 | SOIC-8 | 528 | $0.9322 | 1 | $0.93 | extended | same part as bench_psu |
| Measure | zero-drift op-amp, 55 V supply: SENSE+/SENSE- buffers, guard driver | **ADA4522-2ARZ-R7** | C403697 | SOIC-8 | 13943 | $3.6665 | 2 | $7.33 | extended | datasheet not downloaded |
| Loop | dual zero-drift op-amp: CV/CC integrators, ref scaling, DAC buffer | **OPA2188AIDR** | C17271 | SOIC-8 | 37975 | $0.9567 | 4 | $3.83 | extended | count fixed at schematic |
| Power stage | power op-amp, 3 A, 60 V, with current limit and enable pin | **OPA548T** | C138712 | TO-220-7 | 10 | $24.8882 | 1 | $24.89 | extended | TO-220-7 on heatsink; low stock |
| Ranges | DPDT signal relay, 5 V coil: 7 range relays + 1 output relay | **TQ2SA-5V-Z** | C22686 | SMD,14x9mm | 6170 | $1.6174 | 8 | $12.94 | extended | 5.6 mm high (TQ datasheet p.1) |
| Ranges | relay driver, 8 outputs, 150 mA, open-drain shift register | **TPIC6B595DWR** | C7094 | SOIC-20-300mil | 2120 | $1.2494 | 1 | $1.25 | extended |  |
| Shunt | 1 A range: 2 x 1 Ω in parallel = 0.5 Ω, 0.1 %, 25 ppm/°C | **AR12BTC0010** | C37635729 | 2512 | 8830 | $0.153 | 2 | $0.31 | extended | 2512 |
| Shunt | 100 mA range: 10 Ω, 0.1 %, 25 ppm/°C | **RT1206BRD0710RL** | C309661 | 1206 | 90460 | $0.1008 | 1 | $0.10 | extended |  |
| Shunt | 10 mA range: 100 Ω, 0.1 %, 25 ppm/°C | **RT0805BRD07100RL** | C110773 | 0805 | 217178 | $0.0314 | 1 | $0.03 | extended |  |
| Shunt | 1 mA range: 1 kΩ, 0.1 %, 25 ppm/°C | **HoAR0805-1/8W-1KR-0.1%-TCR25** | C5123594 | 0805 | 1579 | $0.096 | 1 | $0.10 | extended |  |
| Shunt | 100 µA range: 10 kΩ, 0.1 %, 25 ppm/°C | **RT0805BRD0710KL** | C110775 | 0805 | 604299 | $0.0365 | 1 | $0.04 | extended |  |
| Shunt | 10 µA range: 100 kΩ, 0.1 %, 25 ppm/°C | **RT0805BRD07100KL** | C122537 | 0805 | 226276 | $0.0411 | 1 | $0.04 | extended |  |
| Shunt | 1 µA range: 1 MΩ, 0.1 %, 25 ppm/°C | **RT1206BRD071ML** | C309662 | 1206 | 68910 | $0.0714 | 1 | $0.07 | extended | same part as multimeter |
| Measure | V sense divider 1:10, 10 identical 10 kΩ 0.1 % 5 ppm/°C (ratio from matched parts) | **HoAR0805-1/10W-10KR-0.1%-TCR5** | C2912582 | 0805 | 14980 | $0.7098 | 10 | $7.10 | extended |  |
| Control | MCU, bus side, FDCAN | **STM32G431CBT6** | C529355 | LQFP-48(7x7) | 3717 | $4.1832 | 1 | $4.18 | extended | LQFP-48 |
| Control | 25 MHz crystal for the MCU | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 3642 | $0.1489 | 1 | $0.15 | extended |  |
| Control | slot ID EEPROM (bus side) and calibration EEPROM (floating side) | **M24C64-RMN6TP** | C79988 | SOIC-8 | 364862 | $0.1703 | 2 | $0.34 | extended |  |
| Interface | CAN-FD transceiver, 3.3 V logic | **TCAN1462VDRBRQ1** | C5215833 | SON-8(3x3) | 5957 | $1.9183 | 1 | $1.92 | extended | MODULE_INTERFACE §4.4 |
| Interface | hot-swap controller, 9–80 V | **LM5069MM-2/NOPB** | C111822 | VSSOP-10-0.5mm | 13272 | $4.9764 | 1 | $4.98 | extended | MODULE_INTERFACE §4.2; -1 / -2 option to be chosen |
| Interface | hot-swap pass MOSFET, 100 V | **BSC070N10NS5** | C534364 | TDSON-8(5x6) | 29540 | $0.5512 | 1 | $0.55 | extended | same part as bench_psu |
| Isolation | digital isolator, 4 ch, 5 kVrms (SPI to ADC/DAC) | **ISO7741DWR** | C571196 | SOIC-16-300mil | 8219 | $1.2347 | 3 | $3.70 | extended | channel count fixed at schematic |
| Isolation | digital isolator, default-low variant (E-stop path) | **ISO7741FDWR** | C485810 | SOIC-16 | 317 | $1.7924 | 1 | $1.79 | extended |  |
| Power | isolated 48 V → 24 V, 30 W, 18–75 V in (two, stacked to ±24 V) | **THN 30-4815WI** | C5797372 | DIP,25.4x25.4mm | 10 | $110.0892 | 2 | $220.18 | extended | 25.4 x 25.4 x 10.2 mm (1.0" x 1.0" x 0.4") |
| Power | bus side 48 V → 5 V buck, 60 V in | **TPS54360DDAR** | C44377 | SOIC-8-EP | 49744 | $0.6771 | 1 | $0.68 | extended |  |
| Power | bus side 3.3 V LDO | **LP5907MFX-3.3/NOPB** | C80670 | SOT-23-5 | 45628 | $0.1631 | 2 | $0.33 | extended |  |
| Power | floating side LDO, positive (+15 V, +5 V, +2.5 V) | **TPS7A4701RGWR** | C90084 | VQFN-20-EP(5x5) | 31 | $12.4548 | 2 | $24.91 | extended | count fixed at schematic |
| Power | floating side LDO, negative (-15 V, -2.5 V) | **TPS7A3301RGWR** | C90082 | VQFN-20-EP(5x5) | 7171 | $6.0737 | 2 | $12.15 | extended | count fixed at schematic |
| Protection | bidirectional TVS, 26 V standoff, on the amp side of the output relay | **SMBJ26CA** | C83332 | DO-214AA | 26274 | $0.1495 | 2 | $0.30 | extended |  |
| Protection | 3 A slow fuse, module tap | **0452003.MRL** | C99550 | 2410 | 22373 | $0.2857 | 1 | $0.29 | extended |  |
| Protection | heatsink NTC 10 kΩ | **NCP18XH103F03RB** | C13564 | 0603 | 324248 | $0.036 | 1 | $0.04 | extended |  |
| Protection | dual comparator: OTP and E-stop-ok latch | **TLV3202AIDR** | C129325 | SOIC-8 | 3311 | $0.9813 | 1 | $0.98 | extended |  |
| Front panel | rotary encoder, V and I setpoint | **EC11E18244AU** | C202365 | Plugin | 1206 | $2.3598 | 2 | $4.72 | extended | 24.5 mm high (lib model of multimeter) |
| Front panel | tactile key | **K2-1102SP-A4SC-04** | C83916 | SMD-4P,6x6mm | 51515 | $0.0575 | 6 | $0.35 | extended |  |
| Front panel | 2 x 15 header to the front-panel PCB | **PM254-2-15-Z-8.5** | C2897416 | Plugin,P=2.54mm | 3909 | $0.6084 | 1 | $0.61 | extended |  |
| Interface | USB-C receptacle (PC link, MODULE_INTERFACE.md §1 goal 1) | **TYPE-C-31-M-12** | C165948 | SMD | 202950 | $0.1868 | 1 | $0.19 | extended | same part as multimeter |
| Interface | USB ESD protection | **USBLC6-2SC6** | C7519 | SOT-23-6L | 2376 | $0.1731 | 1 | $0.17 | extended | same part as multimeter |

**LCSC subtotal at qty 1–9 prices: $439.45** (40 lines; the two isolated 24 V modules are $220.18 of it).

### Alternatives and stock risks (checked 2026-12-10)
| Part | Alternative | Why |
|---|---|---|
| AD5781ARUZ-REEL7 (77 in stock, $51.85) | AD5791BRUZ, C578299, 248 in stock, $124.82 | 20-bit instead of 18-bit (Q4); AD5781BRUZ (C578297) has 7 in stock and AD5781BRUZ-REEL7 (C650270) has 0 |
| OPA548T (C138712, **10** in stock) | OPA548FKTWT (C2687965, 184 in stock, $56.85) | DDPAK for a PCB mount; cannot take 25 W without a heatsink on the board, so it is a fallback only. OPA547 (500 mA) and OPA549 (0 in stock) do not fit |
| THN 30-4815WI (**10** in stock, $110.09 each) | TRACO TEN 40-4815WIR (C6552549, 0 in stock, $78.46); THN 30-4825WI (±24 V, 625 mA per rail, datasheet) is too small | 40 W, 1.67 A (listing); not available today |
| TPS7A4701RGWR (31 in stock) | TPS7A4701RGWT C68214 (15 in stock, $9.94), LT3045 C514420 (374 in stock, $7.94; **20 V max input**, so only after the ±15 V stage) | stock |

### External parts, not on LCSC (price **not checked**)
| What | Part / source | Notes |
|---|---|---|
| 3.5" 480×320 TFT | ST7796S module, AliExpress | as multimeter and bench_psu; ~$7 in multimeter.md (2026-11-25), not re-checked |
| 5 safety jacks, 4 mm, shrouded | FORCE HI / LO, SENSE HI / LO, GUARD; TME or DigiKey | no part chosen; LCSC search "4mm banana socket" returned nothing on 2026-12-10 |
| Heatsink for TO-220-7 | RθHA ≤ 1.7 °C/W with forced air, mounted at the back | no part chosen (N2); TI's example in the OPA548 datasheet uses Aavid 530002B02500G at 2.5 °C/W, which is not enough here |
| Fan | 60 mm, 12 V, back wall | as in the housing model; 12 V rail not planned yet |
| Front panel | aluminium or PCB panel 219 × 89 mm | no quote |

## Cost estimate

| Item | Amount | Source |
|---|---|---|
| LCSC parts above | **$439** | JLC API, 2026-12-10 |
| Extended-part fee, 40 types × $3 | ~$120 | the $3 per type of multimeter.md, **not re-checked** |
| Passives, connectors, face-switch MOSFETs not in the BOM yet | ~$30–50 | *rough estimate, not verified* |
| PCB 150 × 90 mm, 4 layers, 5 pcs | not quoted | |
| TFT, jacks, heatsink, fan, panel | not price-checked | |

So a first prototype is **at least about $559** before the PCB and the external parts. 62 % of the LCSC subtotal is the two isolated modules and the AD5781 (Q4, Q5). Taxes, shipping and customs are not estimated here (multimeter.md has the Romanian assumptions).

## Design notes

### Calculations (referenced above)
- **N1 Rails and headroom.** OPA548 output swing (datasheet p.5, two values per condition, the lower-headroom first value used): (V+) − 2.4 V at 0.6 A and (V+) − 4.1 V at 3 A; (V−) + 1.3 V at −0.6 A and (V−) + 3.7 V at −3 A. Linear interpolation to 1 A (*estimate*): 2.7 V on the positive side, 1.7 V on the negative side. Largest output at 1 A with ±24 V rails and 0.5 V across the 1 A shunt: +24 − 2.7 − 0.5 = **+20.8 V**; −24 + 1.7 + 0.5 = −21.8 V. With the tolerance of the 24 V module (THN 30WI datasheet: set accuracy ±1 % max, line 0.2 % max, load 0.2 % max, together ±0.34 V) the rail is at least 23.66 V, so the largest output is 23.66 − 2.7 − 0.5 = **+20.46 V**. That leaves **0.46 V** for the lead drop of the 4-wire connection (HI and LO force leads together, so ≤ 0.46 Ω in total at 1 A, 0.23 Ω per lead) (Q1). The module is rated for 80 °C operating temperature with derating that depends on the model (*the derating note was not read*).
- **N2 Dissipation and heatsink.** The OPA548 dissipates I × (V_supply − |V_out|) on the conducting side. Source at Vout ≈ 0 into a short: 1 A × 24 V = **24 W**; source at +20 V: 1 A × 4 V = 4 W. Sink at +20 V: the sink transistor goes to the −24 V rail, 1 A × 44 V = **44 W** (the load supplies 20 W, the −24 V module 24 W). The datasheet SOA figure is 50 W (§8.2.1.2.4), so 44 W is inside the SOA but not continuous on any heatsink we can fit. F10 limits stage dissipation to **25 W** (design value). Heatsink: the datasheet's example (22.5 W, 40 °C, TJ ≤ 125 °C) needs RθHA < 2.5 °C/W, which implies RθJC + RθCH = (125 − 40) / 22.5 − 2.5 = 1.28 °C/W (derived). For 25 W and 50 °C air inside the module (assumed): RθHA ≤ (125 − 50) / 25 − 1.28 = **1.72 °C/W**; at 40 °C air 2.12 °C/W. With the 2.5 °C/W heatsink of the datasheet example the limit would be (125 − 50) / (2.5 + 1.28) = 19.8 W.
- **N3 Hardware current limit.** OPA548 p.5: ILIM = 15000 × 4.75 / (13750 Ω + RCL). For 1.30 A: RCL = 71250 / 1.3 − 13750 = 41.06 kΩ → E96 41.2 kΩ → 71250 / 54950 = **1.2965 A**. The datasheet gives the tolerance only at 2.5 A (±100 mA typ, ±250 mA max), so the tolerance at 1.3 A is **not verified**.
- **N4 Bus power.** Rail load (one rail at a time at 1 A): 24 W. OPA548 quiescent 20 mA max per rail × 48 V = 0.96 W (datasheet p.6). Analog LDO inputs, assuming 100 mA on +24 V and 50 mA on −24 V (*assumed, not verified*): 3.6 W. Floating total 28.6 W; the loaded rail carries 1 + 0.02 + 0.1 = 1.12 A, inside the 1.25 A of the module (datasheet). At 92 % typical efficiency (THN 30WI datasheet, models table): 31.0 W. Bus side (MCU, CAN, isolators, buck): 1.2 W (*assumed*). Fan: 2 W (*assumed, fan not chosen*). **Total 34.2 W**, 0.71 A at 48 V.
- **N5 Current ranges.** Shunt = FS / V(FS); step = 2 × FS / 2^18; ADC noise ÷ R from ADS1262 Table 8-1 p.26 (ADC1, 20 SPS, sinc4, gain 1, VREF 2.5 V: 0.229 µVrms, 1.285 µVpp). Johnson noise of 1 MΩ at 300 K: √(4kT/R) = 0.129 pA/√Hz (calc), so over a 5 Hz bandwidth about 0.3 pA, comparable to the ADC noise. ADS1262 INL 3 ppm typ / 12 ppm max, gain drift 0.5 ppm/°C typ / 4 max (ADC1, PGA bypassed, Electrical Characteristics); offset drift 1 nV/°C (p.1).
- **N6 Voltage measure.** ±20 V ÷ 10 = ±2 V into an ADC with ±2.5 V full scale (VREF 2.5 V, PGA bypassed). ÷ 8 would put ±20 V exactly at full scale, with no room, hence 1:10. Noise 0.229 µV × 10 = 2.3 µV rms referred to the input.
- **N7 Envelope.** In the Envelope section.

### Other notes
- **Leakage is the limit below 10 µA, not the ADC.** ADA4522-2 input bias: the listing shows 50 pA and 250 pA (typ and max not distinguished; datasheet not downloaded); that current is taken from the DUT through SENSE HI and is not in the shunt. Relay contacts and the PCB add more. Rules: guard ring, no flux residue (wash and bake), no ESD or TVS device on the DUT side of the output relay (the SMBJ26CA listing gives 1 µA maximum leakage at 26 V standoff; our 1 µA range cannot tolerate that), and a zero-offset calibration of every range at start-up with the output open. **Open relay contacts:** the TQ2SA insulation between open contacts is only guaranteed ≥ 1000 MΩ at 500 V (TQ datasheet, SMD table), which at 1 V is 1 nA per open range, up to 6 nA on the 1 µA range with six open ranges, at the guaranteed minimum. Typical values are probably much better (*not verified*); if not, guard the open contacts with pole B or use reed relays. The ±100 pA of F8 holds only if the measured leakage is ≥ 10× better than that minimum.
- **Relay minimum load.** The TQ2 reference minimum switching capacity is 10 µA at 10 mV (TQ datasheet, specifications table). The 1 µA and 10 µA ranges run below it; the contacts are Ag + Au clad, but reliability at these levels is **not verified**. Alternative to evaluate: low-leakage analog switches or reed relays (*no part checked*).
- **Why the shunt is in the return leg.** A high-side shunt sees ±20 V of common mode: with a difference amplifier of CMRR 90 dB the error at 20 V is 0.63 mV on a 1 V full scale, i.e. 0.06 % of range or 0.6 nA on the 1 µA range (*example calculation, no part chosen*), and it depends on the output voltage. In the return leg the common mode is ≤ 1 V.
- **Why a power op-amp and not a discrete stage.** `bench_psu.md` found on 2026-12-10 that OPA454, OPA452, ADA4700 and LTC6090 had no stock on LCSC; the OPA548 has 10, so it is the one option with a built-in current limit and enable that is stocked at all (stock risk, Q6). Its input offset (±2 mV typ, ±10 mV max) and bias current (−100 nA typ, −500 nA max) do not matter, because the OPA2188 integrators close the loop around it.
- **Rail tracking.** A tracking pre-regulator as in bench_psu (stage dissipation ≤ 2 V × 1 A) would give the full 1 A sink at every voltage and cut the heatsink, but it needs a second power stage per rail. Not planned for v1 (decision 2026-12-10); it is the v2 option for F10 (Q2).
- **SOA and short circuit.** At a hard short in CC mode the stage dissipates 24 W continuously; the 50 W SOA covers the sink corner for a short time only. The hardware limit and the NTC bound it; the firmware must not hold a 44 W sink corner (code.md).
- **Quadrants.** Q1: +V, +I (source). Q2: +V, −I (sink). Q3: −V, −I (source). Q4: −V, +I (sink).
- **Not planned in v1:** pulse mode below 1 ms, a 100 nA range, a triax connector, ±200 V. Each needs a different power stage or connector.

### Open questions
1. **Rails.** ±24 V leave 0.46 V for the leads at +20 V, 1 A (N1). Rails of ±26–28 V would give margin and still fit the 60 V of the OPA548, but there is no 28 V module checked, and the LDO dissipation changes. The THN 30WI has an output trim of −10 % to +20 % (datasheet, "Output Voltage Adjustment" row; external resistor, application note not read), which could give 26 V, but 26 V × 1.12 A = 29 W is at the 30 W rating of the module.
2. **Sink at high |V|.** Decision (2026-12-10): F10 stays as written for v1 (0.57 A sink at 20 V); the tracking pre-regulator is a v2 option.
3. **Power class.** 34.2 W calculated against 60 W in MODULE_INTERFACE.md §2. Decision (2026-12-10): the module requests 40 W and MODULE_INTERFACE.md §2 lists `smu` at 40 W.
4. **DAC.** 18-bit AD5781 ($52) or 20-bit AD5791 ($125). Needs the AD5781 / AD5791 datasheet (not downloaded: analog.com refused the download on 2026-12-10), including the supply range and the recommended output amplifier.
5. **Isolated 24 V modules.** $110 each and 10 in stock (listing); look for a cheaper 30 W / 24 V / 48 V-input module with distributor prices. THN 30WI input range is 18–75 V; the bus voltage range is not given in MODULE_INTERFACE.md.
6. **OPA548 stock** is 10 pieces. Second source for a 1 A power amplifier with enable and current limit (e.g. discrete stage).
7. **Leakage and guard.** Guard layout, jack type (4 mm against triax), cleaning process, relay leakage; measured on a test board before the schematic is frozen?
8. **Voltage range 2 V** for low-voltage devices (needs a divider bypass; not in v1).
9. **Housing.** Display window and air slots for this panel (Envelope).
10. **Calibration.** The kit's multimeter targets 0.012 % and has no pA reference. A pA-level check needs an external reference source (not in the kit).
11. **Face switches** (MODULE_INTERFACE.md §7 item 6) and the 12 V fan rail.
12. **Sweep rate.** Whether CAN-FD plus USB-C is enough for long sweeps (needs a sweep-rate requirement).

## Status (2026-12-10)

Done:
- [x] Requirements, architecture, envelope check, calculations N1–N7 (this file)
- [x] BOM v1: 40 lines checked on LCSC on 2026-12-10 (stock, price, matching of value and package)
- [x] Datasheets of the key parts in `datasheets/` (23 files; not the analog.com parts AD5781, AD5791, ADA4522-2, see Q4; not the SMBJ26CA, AR12BTC0010 and RT/HoAR resistors)
- [x] KiCad project skeleton (empty schematic and PCB, library tables)

Next:
- [ ] Review of the requirements and the open questions (team)
- [ ] Panel layout and board outline in `module_housing` (M1, M2)
- [ ] `sim/`: loop model with phase and gain margin over load 0–10 µF and ranges , SOA and heat of the OPA548, error budget (F8)
- [ ] Leakage test board for the guard, relays and the ADA4522 input (Q7)
- [ ] Hierarchical schematic sheets: `backplane` (faces, hot-swap, CAN), `power_in` (THN, LDOs), `source` (DAC, refs), `loop`, `power_stage`, `ranges`, `measure`, `guard`, `mcu_iso`, `front_panel`
- [ ] Safety Wave 0: not required by the ROADMAP list (SELV, ≤ 1 A, no heaters); the safety rows above still need approval before the schematic

## Schematic
`smu.kicad_sch` (empty)

## Software
`code.md`

## Tests

### 1. During layout
- ERC 0 errors, DRC 0 errors (unconnected items only while routing is open); netlist diff after every schematic change.
- Creepage ≥ 2.5 mm across the isolation slot; no copper under the ISO7741 bodies (S6).
- Kelvin: SENSE HI and SENSE LO routed separately from the FORCE paths; shunt Kelvin taps at the resistor pads.
- Guard ring continuous around the SENSE HI buffer input and the 100 kΩ / 1 MΩ shunts, no solder mask opening on guarded traces that are not guarded on the other side.
- Test points on ±24 V, ±15 V, +5 V, +2.5 V, VREF, the loop outputs and the shunt tops.
- Board and heatsink fit in the housing model (≥ 3 mm clearance) and the 3D model of the OPA548 against the datasheet drawing (≤ 0.1 mm).

### 2. Bring-up (before power: ohmmeter rail to ground; first power from a current-limited 48 V supply, ≤ 100 mA, then function by function)
- **T1 Rails and SELV:** measure +24 V, −24 V, ±15 V, +5 V at no load and at 1 A; no node above 60 V DC; terminals ≤ ±24 V (S1).
- **T2 Isolation:** ≥ 50 MΩ at 100 V DC between GND_BUS and LO; no connection between them (S6).
- **T3 Power-up state:** output relay open, E/S low and the output open-circuit at power-up, after a reset, and after a bus power loss (S3).
- **T4 E-stop:** pull ESTOP# low with 20 V at 1 A on the output; record the delay to open circuit on a scope, ≤ 10 ms (S2); output stays off after release until firmware enables it.
- **T5 Hardware current limit:** disable the firmware limit, short the output in *source V* at 5 V: current ≤ 1.3 A (S4); measure the real limit.
- **T6 Thermal:** short the output 10 min at the 24 W corner, then sink 0.57 A at +20 V for 30 min: heatsink and OPA548 case temperature, NTC trip at 85 °C (S5), foldback from 70 °C.
- **T7 External voltage:** apply ±30 V from `bench_psu` with the output off and the relay open; no damage; then re-run the leakage check (S7).
- **T8 Hot-plug** as the interface two-module test (S8).

### 3. Measurement against the calculation
Same cases as `sim/` once it exists, with the calculated number next to the measured one:
- **Quadrants:** resistive load ±20 V / ±1 A source; sink with `bench_psu` as the source, F10 curve (N2).
- **Noise:** short on SENSE and open FORCE, 1000 samples at 20 SPS on every range; compare with the table in F5 (ADC) and the Johnson estimate (N5).
- **Leakage and offset** on 10 µA and 1 µA with the output open, at 23 °C and after 24 h at 60 % RH: residual after zero calibration ≤ 100 pA (F8).
- **Accuracy:** transfer calibration of V and I against the kit's `multimeter` (0.012 % target) and an external reference; record error against F8.
- **Step response** into 1 kΩ, with 100 nF and 10 µF: settling and phase margin compared with the loop model (F9).

## Resources
- Datasheets: `datasheets/` (see list in README.md)
- `../MODULE_INTERFACE.md` v0.2, `../MODULE_GUIDE.md`, `../ROADMAP.md` (smu row), `../bench_psu/bench_psu.md` (loop, safety style), `../multimeter/multimeter.md`
- TI OPA548: https://www.ti.com/product/OPA548 (SBOS070D; SOA bulletin SBOA022 is cited by the datasheet)
- TI ADS1262: https://www.ti.com/product/ADS1262 (SBAS661C)
- ADI AD5781 / AD5791: https://www.analog.com/en/products/ad5781.html (datasheet not downloaded)
- Repo: https://github.com/stefanVanadium/open_lab_kit

## KiCad libraries
- `lib/smu.kicad_sym` + `lib/smu.pretty` + `lib/smu.3dshapes` (empty), registered in `sym-lib-table` / `fp-lib-table`
- To be generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/smu --project-relative`, then the pinout and land pattern checked against the datasheet.
