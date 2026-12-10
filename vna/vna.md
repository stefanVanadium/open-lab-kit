# VNA (vector network analyzer)

Status: **pre-schematic draft, 2026-12-10.** Written with an AI assistant from the datasheets in `datasheets/` and JLC/LCSC data read on 2026-12-10. Nothing here is built, simulated or measured. Whatever was not checked says "not verified". Stefan has not reviewed it yet. Page numbers are PDF page numbers of the files in `datasheets/`.

## Goal
A two-port vector network analyzer module of the Open Lab Kit, in the class of the NanoVNA: it measures S11 (reflection at port 1) and S21 (transmission from port 1 to port 2), magnitude and phase, from **50 kHz to 1.5 GHz**, with short-open-load-thru (SOLT) calibration. A simple spectrum view on port 2 is planned as a secondary function. It is a **1-unit** module ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2): power from the 48 V bus through an isolated DC-DC, CAN-FD for control, RF ports floating from the bus. It is a "pro module" of the [ROADMAP](../ROADMAP.md) (RF layout and calibration are the risk).

The architecture follows the S-A-A-2 / NanoVNA V2 idea (two ADF4350-class synthesizers plus a Si5351, an AD8342 mixer, an op-amp baseband stage; measures on the fundamental, no harmonics). That description comes from a web search summary of the S-A-A-2 user guide ([UG1101](https://www.randl.com/man2/nanovna/saa2n.pdf), **not read**); no schematic of it was found. The circuit below is this project's own concept and is not a copy.

## Requirements

Source tags: **DS** = datasheet in `datasheets/` (PDF page), **calc** = calculation in Design notes (section number), **IF** = MODULE_INTERFACE.md v0.2, **web** = web search summary, original not read, **tgt** = a target chosen here, not derived from a source.

### Measurement

| # | Requirement | Source |
|---|---|---|
| R1 | Frequency range **50 kHz to 1.5 GHz**. Low band 50 kHz to 35 MHz from the Si5351 (2.5 kHz to 200 MHz, DS Si5351 p1); high band 35 MHz to 1.5 GHz from two ADF4351 (35 MHz to 4400 MHz, DS ADF4351 p1). The receiver mixer works from "near dc" to 3.8 GHz (DS AD8342 p16). 1.5 GHz is a choice: the mixer and synthesizers go higher, the resistive bridge and the FR-4 board do not (S-A-A-2 reviews report the bridge degrading above about 3 GHz, web, not verified) Decision (2026-12-10): the range 50 kHz to 1.5 GHz is confirmed. | tgt; DS; 3.1 |
| R2 | S11 and S21, complex (magnitude, phase), forward direction only (like the NanoVNA). S22 and S12 by turning the DUT around; no reversing switch in v1 | tgt |
| R3 | Sweep: 2 to 1001 points, linear or logarithmic. High-band frequencies lie on a grid of 10 kHz / D (D = 1 to 64 is the ADF4351 output divider), because the LO is always TX + IF with IF = 10 kHz and the fractional modulus is chosen for it; the Si5351 grid of the low band is not verified | calc 3.1 |
| R4 | Source level at port 1 into a matched load: about **-4.5 dBm** from the ADF4351 at its +5 dBm setting (DS ADF4351 p13), four steps of 3 dB from the synthesizer setting; low band level set by the level plan. Not verified, not simulated | calc 3.2 |
| R5 | **Dynamic range of S21, calibrated, averaged, 150 Hz noise bandwidth: ≥ 70 dB up to 1 GHz, ≥ 60 dB from 1 GHz to 1.5 GHz.** The noise limit on paper is far higher (about 134 dB mixer-limited, about 110 dB ADC-limited, calc 3.5), so the real limit is crosstalk and LO leakage, which cannot be calculated here. For comparison the S-A-A-2 user guide is quoted at 70 dB below 1.5 GHz, calibrated (web) | tgt; calc 3.5; web |
| R6 | Reflection after SOL calibration: **effective directivity ≥ 30 dB up to 500 MHz, ≥ 20 dB up to 1.5 GHz** (return-loss floor of the measurement). Directivity of the bare bridge is limited to about 41 dB by the standard resistor values alone (calc 3.2); parasitics of 0603 parts and layout are not quantified | tgt; calc 3.2 |
| R7 | Measurement time per point: 10 ms (4000 samples at 400 kS/s, 100 IF periods) plus synthesizer settling after each retune (ADF4351 lock time **not read**). 101 points: at least 1.0 s. 1001 points: at least 10 s | calc 3.4 |
| R8 | Calibration: SOLT, one-path two-port (reflection standards open, short, load on port 1; thru and load on port 2). Standards are the user's own SMA parts, not in the BOM. Error terms stored with a CRC in the `M24C64` on the isolated side. The correction model itself is textbook (error-term model); no source was read for this draft | tgt |
| R9 | Spectrum view (**planned, optional**): port 2 as a swept receiver, TX off, resolution bandwidth set by the DFT length (100 Hz to 10 kHz). Ideal noise floor at 1 kHz RBW about -130 dBm (calc 3.6). It has no preselector: image at ±2 × IF and LO harmonic responses appear, so it is a single-carrier / filter view, not a general spectrum analyzer. Decision (2026-12-10): the spectrum view stays in v1 with these limits | tgt; calc 3.6 |
| R10 | Port impedance 50 ohm, return loss on port 2 better than 30 dB at low frequency (50 ohm shunt termination in parallel with the 1 kohm mixer input: 47.6 ohm, Γ = 0.025). Port 1 source impedance 50.2 ohm by design | calc 3.2, 3.3 |

### Interface and power (IF v0.2)

| # | Requirement | Source |
|---|---|---|
| I1 | **Width 1 unit.** Outer 109 × 230 × 89 mm (110 × 90 grid cell minus the gap), inner width 104 mm (2.5 mm walls), front panel 109 × 89 mm. Front: two SMA ports at 40 mm pitch (barrel 6.5 mm wide, body 13.5 mm long, DS BWSMA p1), three LEDs (POWER, SWEEP, ESTOP). No display: the user interface is the base module or the PC (IF 3.1 allows headless 1-unit modules). Board envelope target 100 × 140 mm, *not checked in module_housing* | IF 3.1; DS BWSMA p1; module_housing/README.md; calc |
| I2 | Slot budget 20 W (IF 2). Estimate from the 48 V bus **about 5 W** (calc 3.7, planning figures, *not verified*); asks for a power class ≤ 10 W (class definitions do not exist yet, IF 7). Low-power state ≤ 3 W before the RF part is enabled | IF 2; calc 3.7 |
| I3 | CAN-FD node: unique 64-bit ID, switchable termination, PRESENT and ESTOP# in hardware, internal 48 V busbar rated 30 A through the module, four face switches (left, right, 1 top, 1 bottom). These sit in the shared bus block that is not designed yet (IF 6 step 3); this module lists provisional parts only | IF 4.1, 4.2, 4.4 |
| I4 | Host link: CAN-FD only; SCPI over TCP is bridged by the base module (IF 4.5). A full 1001-point S11 + S21 sweep is 16 kB (8 bytes per complex value), about 35 ms of pure CAN-FD frame time at 5 Mbit/s (calc 3.7); the bridging time in the base module is not estimated. No USB-C in v1 (open question 6) | IF 4.4, 4.5; calc 3.7 |
| I5 | **Isolation:** the whole RF and measurement part (including the SMA shells) is on the isolated side; only CAN-FD (ISO1042), ESTOP# / TRIG (ISO7741F) and the DC-DC cross. DC-DC 1.5 kVDC withstand, 100 Mohm at 500 VDC, 1000 pF (DS SKM10C-12 p3); creepage across the barrier ≥ 2.5 mm (rule of bench_psu.md, S2) | IF 4.3; DS SKM10C-12 p3; DS ISO1042 p1 |

### Safety

Safety Wave 0 (PROJECTS / MODULE_GUIDE) is not required: no mains, no heater, no Li-ion, less than 5 A. What remains is the exposure of the ports (overload, DC, ESD) and the E-stop. Each item has a test with the same number in Tests.

| # | Requirement | Source |
|---|---|---|
| S1 | **Isolation of the ports from the 48 V bus:** insulation resistance SMA shells ↔ bus ground **> 100 Mohm at 500 VDC** (board test; the DC-DC alone is rated 1.5 kVDC by the manufacturer) | DS SKM10C-12 p3 |
| S2 | **RF overload:** rated input at each port **+10 dBm** continuous (mixer abs max 12 dBm, DS AD8342 p6; port 2 feeds the mixer through a 50 ohm shunt termination without attenuator, so the margin is 2 dB). Higher levels (active DUTs, amplifiers) need an external attenuator; the label says so | DS AD8342 p6; tgt |
| S3 | **DC at the ports:** each port is blocked by a series capacitor before everything else (ESD diode, termination, mixer). Rated **±25 V DC**; the capacitor is chosen with at least 50 V rating (not selected). No DC bias source in v1 (bias-tee not planned) | tgt; calc 3.3 |
| S4 | **E-stop in hardware:** with ESTOP# low, or while the MCU enable is low (reset, low-power state), the enable pins of the RF LDOs (synthesizers, gain blocks, mixers) are pulled low by an AND gate, no firmware in the path. All RF outputs off within **10 ms** of ESTOP# low (tgt; LP5907 and synthesizer turn-off times not read) | IF 4.6; DS LP5907 p1; tgt |
| S5 | **ESD at the ports:** a 0.13 pF ESD diode per port behind the dc-block capacitor (component rating IEC 61000-4-2 ±8 kV contact, DS TPD1E0B04 p4). The module itself is **not** tested to IEC 61000-4-2; the label says "ESD sensitive, discharge the DUT and cable before connecting" | DS TPD1E0B04 p4, p5; tgt |
| S6 | **Label** next to the ports: "max +10 dBm, no DC, ESD sensitive" | tgt |

## Architecture

```mermaid
flowchart LR
  REF["26 MHz TCXO"] --> SI["Si5351<br/>50 kHz to 35 MHz"]
  REF --> TXS["ADF4351 TX<br/>35 MHz to 1.5 GHz"]
  REF --> LOS["ADF4351 LO<br/>35 MHz to 1.5 GHz"]
  SI --> TXN["TX node<br/>(LPF 40 MHz on Si5351 path,<br/>resistive combiner)"]
  TXS --> TXN
  SI --> LON["LO node = TX + 10 kHz"]
  LOS --> LON
  TXN --> SPL["2-way resistive splitter<br/>6 dB"]
  SPL --> RM["REF mixer<br/>AD8342"]
  SPL --> BR["reflection bridge<br/>R1 16.9, R2 24.9, R3 75"]
  BR --> P1(("PORT 1"))
  BR -->|"diagonal, differential"| T1["TEST1 mixer<br/>(S11)"]
  P1 -.->|"DUT"| P2(("PORT 2"))
  P2 --> T2["TEST2 mixer<br/>(S21, 50 ohm shunt)"]
  LON --> L3["3-way resistive splitter<br/>(+ gain block, level plan)"]
  L3 --> RM
  L3 --> T1
  L3 --> T2
  RM --> IFR["IF amp + LPF<br/>OPA2192"]
  T1 --> IF1["IF amp + LPF"]
  T2 --> IF2["IF amp + LPF"]
  IF1 --> MUX["SPDT"]
  IF2 --> MUX
  IFR --> ADC1["ADC1 16 bit"]
  MUX --> ADC2["ADC2 16 bit"]
  ADC1 --> MCU["STM32H723<br/>DFT at 10 kHz, calibration,<br/>synthesizer control"]
  ADC2 --> MCU
  MCU --> SI
  MCU --> TXS
  MCU --> LOS
  MCU --- EE["M24C64 ID / cal"]
  subgraph BUS["Bus side: 48 V bus ground"]
    FACES["4 face switches + PRESENT<br/>(shared block, not designed)"] --> HS["hot-swap LM5069 (provisional)"]
    HS --> BK["MP9486 48 V to 5 V"]
    HS --> DC["isolated DC-DC 48 V to 12 V<br/>1.5 kVDC"]
    BK --> CAN["ISO1042 CAN-FD"]
    BK --> I7["ISO7741F<br/>ESTOP#, TRIG"]
  end
  DC -->|"12 V"| RAILS["TPS563201 3.3 V / 5 V,<br/>LP5907 3.3 V x4"]
  CAN <--> MCU
  I7 -->|"ESTOP#"| AND["AND gate"] --> LDOEN["LDO enables of all RF rails"]
  MCU -->|"RF_EN"| AND
```

### Signal path
- **Reference:** one 26 MHz TCXO (±1.5 ppm, DS 1XXD26000MAA p1) feeds the Si5351 (XA clock input, DS Si5351 p23) and both ADF4351 (REFIN, DS ADF4351 p3). TX and LO of a band come from the same reference, so the IF is exact and phase drift of the reference cancels in the ratio.
- **Transmit:** low band (50 kHz to 35 MHz) from the Si5351 through a low-pass filter of about 40 MHz cut-off (square wave output, harmonics), high band (35 MHz to 1.5 GHz) from the ADF4351 on its fundamental or divided output. The two paths join in a resistive combiner; the unused source is switched off (Si5351 output disable in software, ADF4351 `CE` pin / RF mute). A 2-way resistive splitter (3 × 16.9 ohm, loss 6.02 dB) sends one branch to the REF mixer and one to the bridge.
- **Reflection bridge (S11):** a resistive Wheatstone bridge with R1 = 16.9 ohm (to the DUT), R2 = 24.9 ohm and R3 = 75 ohm. Port 1 is the node between R1 and the DUT. The bridge diagonal (between port 1 and the R2/R3 midpoint) is the differential input of the TEST1 mixer. Port 1 source impedance and null are calculated in 3.2.
- **Transmission (S21):** the signal that passes the DUT from port 1 to port 2 enters TEST2 through a dc-block capacitor and a 50 ohm shunt termination.
- **Why three mixers and no RF switch:** a NanoVNA uses one TEST mixer behind an RF switch. The switch candidates of the LCSC search start at 10 MHz (PE4259, DS p1) and degrade below it, so they cannot serve a path that starts at 50 kHz. Three mixers (REF, TEST1, TEST2) avoid the switch; only one TEST mixer is powered at a time (power-down < 10 mW, DS AD8342 p16) and their IF signals are joined by a low-frequency SPDT switch after the IF amplifiers. Cost: one more mixer ($7.59) and its LO branch.
- **LO:** LO = TX + 10 kHz from the Si5351 or the second ADF4351. A 3-way resistive splitter (3 × 24.9 ohm, loss 9.54 dB) feeds the three mixers. Mixer LO range is -10 to +4 dBm, nominal 0 dBm (DS AD8342 p7); the level plan with the GALI-39+ gain block (gain 21.1 dB at 1 GHz, DS p2) is open (3.2).
- **IF and sampling:** each mixer has open-collector differential outputs that need a dc path to 5 V (DS AD8342 p7, p16); a difference stage and a low-pass filter (OPA2192) bring the 10 kHz IF into the ADC range. REF goes to ADC1, the selected TEST channel to ADC2, both 16-bit channels of the STM32H723 in simultaneous mode at 400 kS/s (3.6 MSPS max, DS STM32H723 p1). The MCU computes the complex ratio TEST/REF from the 10 kHz bin of a 4000-sample DFT, applies the calibration, and programs the synthesizers.

### Frequency plan (summary of 3.1)
| Band | TX and LO source | Notes |
|---|---|---|
| 50 kHz to 35 MHz | Si5351 CLK0 (TX), CLK1 (LO) | 2.5 kHz minimum output (DS Si5351 p1, p16); both below 112.5 MHz, so the "two unique frequencies above 112.5 MHz" limit does not apply (p16) |
| 35 MHz to 1.5 GHz | ADF4351 A (TX), ADF4351 B (LO) | fundamental VCO 2200 to 4400 MHz, divider 1 to 64 down to 34.375 MHz (DS ADF4351 p3, p20) |

### Module interface side (IF v0.2)
- 48 V enters through the face switches (shared block) into the internal busbar; a hot-swap controller feeds the module. Current through the module to the next one is 30 A on the busbar (copper or busbar on this board), not part of the load below.
- **Isolated DC-DC:** a 12 V 833 mA module (Mean Well `SKM10C-12` as in bench_psu, logic_analyzer, lcr_meter; 36 to 75 V in). It has **stock 0** on LCSC today, so the in-stock alternative `URB4812YMD-10WR3` (EVISUN, 18 to 75 V in, 40 pcs) is listed. Load estimate 3.8 W at 12 V (3.7), about 38% of the 10 W rating.
- **CAN-FD:** ISO1042 (CAN transceiver and isolator in one part, MCU on the isolated side), same choice as lcr_meter.md and logic_analyzer.md.
- **ESTOP# and TRIG:** ISO7741 with the **F suffix** (default output low when the input side loses power). ESTOP# arrives on the isolated side and is ANDed with the MCU enable in `SN74LVC1G08` before the LDO enable pins (S4). TRIG is not used by the v1 firmware; the channels stay wired.
- **PRESENT, face switches, CAN termination switch, hot-swap MOSFET:** not chosen here; they belong to the shared bus block.

### Envelope (1 unit, 109 × 89 mm panel)
- Front: two SMA ports (`BWSMA-KE-P001`, 6.5 mm body, mounted on the front edge of the board, panel holes sized from the datasheet drawing, which was not read for dimensions) and three LEDs. Nothing else; no display. The front window of the housing model (display and controls, z = 38 to 76 mm) is not used.
- Rear: fan opening and RP-SMA knockout (closed) as in the housing model.
- Sides, top, bottom: coupling faces. In the 1-unit housing the side bosses are 22.5 mm deep (module_housing/README.md), so the board stays in front of the region around the site at y = 160 mm; the RF part sits at the front next to the ports, the MCU and the DC-DC behind it.
- Height: SMA body 6.5 mm is the tallest RF part; DC-DC module height and shield cans were **not checked** (shield cans not selected).

## Components (BOM v0, 2026-12-10)

LCSC stock and prices are from the JLCPCB API `selectSmtComponentList`, queried on 2026-12-10; the unit price is the tier for the quantity in the Qty column. Value, package and tolerance of every result were compared with the part number and, for resistors, with the LCSC attributes. Pinout and land pattern come from the datasheets in `datasheets/`, not from EasyEDA. Datasheets marked "Chinese edition" came from the JLC data-manual links and may be older than the manufacturer's current English edition. Quantities of passives and gain blocks are provisional until the schematic.

### Synthesis and reference
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| clock generator, 50 kHz to 35 MHz band | **SI5351A-B-GTR** | C504891 | MSOP-10 | 9867 | $1.1906 | 1 | extended | Si5351A-B-GT, 3 clock outputs, XTAL only (DS p4); the `R` suffix of the LCSC listing is the reel packing of the same device. 2.5 kHz to 200 MHz (DS p1); at most two distinct frequencies above 112.5 MHz at once (DS p16); 22 mA typ / 35 mA max core current with 3 outputs (DS p8). Reference clock into XA: DS Figure 14 (p23), `VIN_XA` max 1.3 V (p13) |
| PLL + VCO synthesizer, 35 MHz to 1.5 GHz band (TX, LO) | **ADF4351BCPZ-RL7** | C71362 | LFCSP-32(5x5) | 1043 | $14.4106 | 2 | extended | Reel version (RL7) of ADF4351BCPZ; the non-reel `C654681` has 214 pcs at $14.4973. 35 MHz to 4400 MHz, 3.0 to 3.6 V (DS p1); output -4 / -1 / +2 / +5 dBm into 50 ohm (DS p13, p17); REFIN 10 to 250 MHz, at least 0.7 Vpp ac-coupled (DS p3); PFD 32 MHz max in fractional mode (DS p3, p21); `CE` pin powers it down (DS p7). Chinese edition of the datasheet |
| 26 MHz TCXO, common reference | **1XXD26000MAA** | C135223 | SMD2016-4P | 15217 | $0.5855 | 1 | extended | Listing: KDS, 26 MHz, +-1.5 ppm, 1.7 to 3.6 V, 1.5 mA (LCSC attributes). Datasheet saved is the KDS `DSB/DSA ... SDN` family sheet: +-0.5 ppm over -40 to +85 C, clipped sine 0.8 Vpp min DC-coupled, phase noise -130 dBc/Hz at 1 kHz for 26 MHz (DS p1). That `1XXD26000MAA` is the 2016-size 26 MHz member of that family is **not confirmed** |

### Receiver, bridge and level plan
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| mixer, LF to 3.8 GHz (REF, TEST1, TEST2) | **AD8342ACPZ-REEL7** | C182567 | QFN-16(3x3) | 5 | $7.5913 | 3 | extended | Only **5** pieces in stock. LF to 3.8 GHz, 5 V at 98 mA (DS p1, p4), RF input differential, high impedance, ac-coupled (DS p16), LO -10 to +4 dBm (DS p7), RF input abs max 12 dBm (DS p6), power-down < 10 mW (DS p16). No second source known for the LF part (Design notes 3.8) |
| gain block | **GALI-39+** | C2683444 | SOT-89-3 | 335 | $2.9224 | 2 | extended | DC to 7 GHz, gain 20.8 dB at 0.1 GHz and 21.1 dB at 1 GHz, 35 mA at 3.5 V device voltage, input abs max 13 dBm (DS p2). Count and place decided by the level plan (3.2) |
| IF amplifier / filter | **OPA2192IDR** | C110074 | SOIC-8 | 43028 | $1.0875 | 3 | extended | 5.5 nV/rtHz at 1 kHz, 10 MHz GBW (DS p1). Same part as bench_psu, lcr_meter. Three dual packages = one per receiver channel (difference stage + low-pass); topology not designed |
| IF channel select | **TMUX1219DBVR** | C2869838 | SOT-23-6 | 4203 | $0.2077 | 1 | extended | SPDT analog switch, joins the TEST1 / TEST2 IF signals into one ADC channel. On-resistance 5 ohm max at 5 V supply, 1.08 to 5.5 V supply, 250 MHz bandwidth (DS p4, p5, p6); the datasheet covers the DBV and DCK packages. Signal-path leakage and charge injection not read |
| 49.9 ohm 0.1% | **RT0603BRD0749R9L** | C861434 | 0603 | 30981 | $0.0292 | 8 | extended | Yageo RT0603, thin film, 0.1%, 25 ppm/C (LCSC attributes; DS RT0603BRD07). Terminations (REF, S21 input), splitter / pad resistors; count provisional |
| 24.9 ohm 0.1% | **RT0603BRD0724R9L** | C136966 | 0603 | 3441 | $0.0301 | 1 | extended | 24.9 ohm 0.1% thin film: bridge arm R2 (3.2) |
| 75 ohm 0.1% | **RT0603BRD0775RL** | C705794 | 0603 | 1574 | $0.0321 | 1 | extended | 75 ohm 0.1% thin film: bridge arm R3 (3.2) |
| 16.9 ohm 1% | **0603WAF169JT5E** | C22886 | 0603 | 3601 | $0.0011 | 4 | extended | UNI-ROYAL, **16.9 ohm** 1% thick film (value read in the LCSC attributes; `0603WAF1690T5E` C22889 is 169 ohm). 3 for the 2-way TX splitter, 1 for bridge arm R1. The 0.1% 16.9 ohm Yageo part (C861160) has stock 0 |
| 24.9 ohm 1% | **0603WAF249JT5E** | C22916 | 0603 | 63045 | $0.0017 | 3 | extended | 24.9 ohm 1% thick film: the three arms of the 3-way LO splitter (R = Z0 (N-1)/(N+1) = 25 ohm for N = 3) |

### Ports
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| SMA edge-mount connector | **BWSMA-KE-P001** | C496550 | SMD | 76333 | $0.4040 | 2 | extended | SMA female, PCB-end (edge) mount, "Offset Pin", 0 to 6 GHz, 50 ohm (LCSC attributes); 13.5 x 6.5 x 6.5 mm (DS p1, p4). Footprint from the datasheet drawing, not from EasyEDA. Body 6.5 mm: the only part above 5 mm |
| port ESD diode | **TPD1E0B04DPLR** | C913830 | X2-SON-2(0.3x0.6) | 14907 | $0.2113 | 2 | extended | 0.13 pF typ, 0.15 pF max per line (DS p5); IEC 61000-4-2 +-8 kV contact, +-9 kV air (DS p4, a component rating); clamp 10.1 V at 5 A (DS p8). Chinese edition. One per port, behind the dc-block capacitor (3.5) |

### MCU
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| MCU | **STM32H723ZGT6** | C730146 | LQFP-144(20x20) | 1033 | $12.0050 | 1 | extended | 2 x 16-bit ADC, up to 3.6 MSPS (DS p1); 16-bit ENOB 12.2 (single-ended) / 13.2 (differential) bits, SNR 77 / 81 dB (DS p160, characterised on BGA, LQFP may differ). Same part as base, lcr_meter, logic_analyzer |
| MCU crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 3642 | $0.1489 | 1 | extended | 25 MHz, +-30 ppm (LCSC attribute), MCU HSE |
| ID / calibration EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 364862 | $0.1703 | 1 | extended | ID and calibration EEPROM, same part as the other modules |

### Isolated-side power
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| 3.3 V low-noise LDO | **LP5907MFX-3.3/NOPB** | C80670 | SOT-23-5 | 45628 | $0.1631 | 4 | extended | 250 mA max (DS p4), low noise, enable pin. Four: one per ADF4351 (about 133 mA max each, 3.4), one for Si5351 and analog 3.3 V, one for ADC VDDA. Enable pins are driven by ESTOP# AND the MCU enable (S4) |
| buck | **TPS563201DDCR** | C116592 | SOT-23-THIN-6 | 116373 | $0.0635 | 2 | extended | 4.5 to 17 V in (see lcr_meter.md); 3.3 V digital and 5 V rail. Switching frequency vs the IF band: **not checked** |

### Bus side (provisional, shared block) and isolation
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| isolated CAN-FD | **ISO1042DWR** | C1848126 | SOIC-16-300mil | 320 | $3.6370 | 1 | extended | Isolated CAN-FD, MCU on the isolated side (same choice as lcr_meter, logic_analyzer). Chinese edition |
| ESTOP# / TRIG isolator | **ISO7741FDWR** | C485810 | SOIC-16-300mil | 317 | $1.7924 | 1 | extended | F variant on purpose: outputs default low when the input side loses power (interface, ROADMAP shared bus block) |
| bus-side buck | **MP9486GN-Z** | C6675210 | SOIC-8-EP | 381 | $2.1831 | 1 | extended | 48 V to 5 V, bus side, 1 A (as in lcr_meter.md) |
| hot-swap controller | **LM5069MMX-1/NOPB** | C2653599 | VSSOP-10 | 3209 | $8.1636 | 1 | extended | -1 latches off after a fault, -2 restarts (DS p1, as read in base.md); 9 to 80 V. This is the part the interface names (IF 4.2) and the one base.md uses; stock 3209 on 2026-12-10. Provisional, shared bus block, MOSFET and sense resistor not chosen |
| AND gate | **SN74LVC1G08DBVR** | C7666 | SOT-23-5 | 208122 | $0.0470 | 1 | extended | ESTOP# AND MCU enable, to the enable pins of the RF LDOs. 1.65 to 5.5 V supply (DS p5) |
| isolated 48 V to 12 V, 10 W | **SKM10C-12** | C6228547 | DIP,25.4x25.4mm | 0 | $15.1138 | 1 | extended | Mean Well SKM10C-12, 36 to 75 V in, 12 V 833 mA, 1.5 kVDC, 100 Mohm at 500 VDC (DS p1-p3, as read in lcr_meter.md). **Stock 0**, price is the list price |
| same, in-stock alternative | **URB4812YMD-10WR3** | C53454428 | Plugin,25.4x25.4mm | 40 | $5.5569 | 1 | extended | EVISUN, 18 to 75 V in, 12 V / 833 mA, 1500 VDC (DS p1-p2, Chinese). 40 pcs only. Other makers of the same code: C55020077 (40 pcs, $5.2184), C54973670 (10 pcs, $6.5627), C5369760 (1 pc, $8.2405) |

Not chosen, not priced (schematic stage): the four face switches and the hot-swap pass MOSFET and sense resistor (shared block), PRESENT sensing, the switchable CAN termination, reverse-polarity stage, the dc-block capacitors at the ports (≥ 50 V rating, S3), the RF coupling capacitors (3.3), the TX / LO low-pass filters (inductors, C0G capacitors), IF filter capacitors, ferrite beads, inductors and capacitors of the two bucks, decoupling, LEDs, SWD header, shield cans, the 26 MHz clock buffer if the REFIN level is marginal (3.4).

### Alternatives and rejected options (not in the subtotal)
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| mixer, 10 MHz to 6 GHz | **ADL5801ACPZ-R7** | C496495 | LFCSP-24(4x4) | 132 | $47.8696 | | extended | RF 10 to 6000 MHz (DS p3); not usable below 10 MHz, so it cannot replace the AD8342 at 50 kHz; $47.87 here against a $15.23 one-piece listing of the non-reel part C967400 (2 pcs). Price spread not understood |
| mixer | **LTC5510IUF#TRPBF** | C688646 | QFN-16-EP(4x4) | 15 | $12.8587 | | extended | datasheet **not downloaded**; RF range not read |
| passive mixer | **ADE-1+** | C2942210 | SMD-6P,7.9x5.6mm | 112 | $9.7581 | | extended | LO +7 dBm, RF/LO 0.5 to 500 MHz (DS p1): a passive option for the low band only, needs a stronger LO than the AD8342 |
| RF SPDT switch | **PE4259-63** | C470892 | SC-70-6 | 5261 | $1.1203 | | extended | 10 MHz to 3.0 GHz, linearity degrades below 10 MHz, 25 kHz max switching rate (DS p1-p3): **rejected** for an RF path that has to start at 50 kHz (3.1) |
| RF SPDT switch | **SKY13351-378LF** | C129189 | DFN-6-EP(1x1) | 11259 | $0.7082 | | extended | datasheet **not downloaded**; frequency range not read |
| gain / phase detector | **AD8302ARUZ-RL7** | C408900 | TSSOP-14 | 1142 | $29.5636 | | extended | datasheet **not downloaded**; scalar-plus-phase option (3.8), phase sign ambiguity from general knowledge, not verified |
| synthesizer | **ADF4350BCPZ** | C578982 | LFCSP-32(5x5) | 44 | $11.9642 | | extended | datasheet **not downloaded**; lowest output frequency not read |
| gain block | **MAR-6SM+** | C6587070 | SMD-4P | 641 | $2.3435 | | extended | datasheet **not downloaded** |
| hot-swap controller | **TPS2490DGSR** | C139631 | MSOP-10 | 4863 | $3.7940 | | extended | 9 to 80 V (DS p1). Used in lcr_meter.md; the interface and base.md use LM5069 |

### External / mechanical (not on LCSC)
| What | Part | Source | Price | Qty | Note |
|---|---|---|---|---|---|
| calibration standards | SMA open, short, 50 ohm load, thru | **not selected** | *not checked* | 1 set | needed for R8; no LCSC part compared |
| test cables | SMA to SMA, two | **not selected** | *not checked* | 2 | |
| precision attenuators | 10 dB, 20 dB SMA (for S2 and R5 tests) | **not selected** | *not checked* | 2 | |
| front panel and shell | module_housing model | | *not checked* | 1 | |

## Cost estimate

BOM only, one board, LCSC quantity-1 / tier prices of 2026-12-10 from the tables above:

| Item | USD |
|---|---:|
| Synthesis and reference (Si5351, 2 × ADF4351, TCXO) | 30.60 |
| Receiver, bridge, level plan (3 × AD8342, 2 × GALI-39+, 3 × OPA2192, switch, resistors) | 32.39 |
| Ports (2 × SMA, 2 × ESD diode) | 1.23 |
| MCU, crystal, EEPROM | 12.32 |
| Isolated-side power (4 × LP5907, 2 × TPS563201) | 0.78 |
| Bus side (ISO1042, ISO7741F, MP9486, LM5069, AND gate) | 15.82 |
| **Subtotal LCSC parts without the isolated DC-DC** | **93.15** |
| + URB4812YMD-10WR3 EVISUN (C53454428, stock 40) | 98.71 |
| or + Mean Well SKM10C-12 at the LCSC list price (stock 0, not buyable there) | 108.26 |
| Passives, capacitors, inductors, connectors, LEDs, shield cans not yet listed | 15 (allowance, *not checked*) |

The largest lines are the two ADF4351 ($28.82), the three AD8342 ($22.77) and the MCU ($12.01). Not checked today: bare PCB and assembly price (4 layers, 24 extended part types (every LCSC part in the table is extended)), shipping, VAT and customs, calibration standards, cables, the 30 A busbar and the face switches. The November landed-cost method of multimeter.md is not reused.

## Design notes

### 3.1 Frequency plan and the 10 kHz IF (R1, R3)
- IF = LO - TX = 10 kHz (tgt). A real (not I/Q) mixer has an image at LO + IF; in S-parameter mode the DUT sees only TX, so the image does not matter. In spectrum mode it does (3.6).
- **ADF4351 grid:** RFOUT = fPFD (INT + FRAC/MOD) / D (DS ADF4351 p21, eq. 3). With REFIN = 26 MHz, R = 1: fPFD = 26 MHz (limit 32 MHz in fractional mode, p3, p21). MOD = 2600 gives fPFD / MOD = 10 kHz at D = 1, so the channel step at the output is 10 kHz / D and a 10 kHz offset is exactly D steps: TX and LO land on the grid. MOD range is 2 to 4095 (p21). Fractional spurs from this choice were not analysed.
- **Output divider:** 34.375 MHz minimum at VCO 2200 MHz with D = 64 (DS ADF4351 p3). The band to 1.5 GHz uses D = 2 at 1.5 GHz (VCO 3.0 GHz) down to D = 64 at 35 MHz.
- **Si5351:** both outputs far below 112.5 MHz; 2.5 kHz minimum (DS Si5351 p1). 50 kHz is a factor 20 above the minimum. Quantisation of a 10 kHz offset at 50 kHz in the multisynth (b/c fractions), jitter at the lowest frequencies and phase noise of the square wave are **not verified**.
- **Crossover** at 35 MHz is the ADF4351 limit (DS p1). A different crossover (for example 100 MHz, nearer the Si5351 limit of two frequencies above 112.5 MHz) would need a higher cut-off of the Si5351 low-pass filter.

### 3.2 Bridge, splitters and level plan (R4, R6, R10)
Hand calculation, **not simulated**; values from `RT0603` / `0603WAF` parts of the BOM.
- **2-way resistive splitter:** R = Z0 / 3 = 16.67 ohm (16.9 ohm used); each output is a 50 ohm Thevenin source with open-circuit voltage V0 / 2, so the available power per output is Pa / 4, **-6.02 dB**. N-way: R = Z0 (N-1) / (N+1); for N = 3 R = 25 ohm (24.9 used), loss 9.54 dB.
- **Bridge port impedance:** with a 50 ohm source at the top node T, arms R1 = 16.9 (T to port 1 node X, DUT to ground), R2 = 24.9 and R3 = 75 (T to Y to ground): Zport = R1 + (50 ‖ (R2 + R3)) = 16.9 + (50 ‖ 99.9) = **50.22 ohm**. Balance at ZL = 50 ohm needs Vx = Vy: ZL / (R1 + ZL) = 0.747 against R3 / (R2 + R3) = 0.751.
- **Diagonal voltage** Vd = Vx - Vy, as a fraction of the Thevenin source V1 of the bridge (nodal analysis of the circuit above): open circuit (Γ = +1) **+0.1661**, short (Γ = -1) **-0.1684**, matched 50 ohm **-0.0015**, 100 ohm +0.0543, 25 ohm -0.0572. Vd is a ratio of two linear functions of ZL, hence a bilinear function of Γ, which the three-term SOL error model absorbs (general result, no source read).
- **Directivity from the nominal values alone:** the null at 50 ohm is 0.0015 against 0.1661 at open, **-40.9 dB**. That is the limit that rounding to E96 / E24 values puts on the bare bridge, before resistor tolerance (0.1% thin film for R2, R3 and the 49.9 ohm parts; the 16.9 ohm parts are 1%), 0603 parasitics and layout. SOL calibration removes a stable directivity error, not a drifting one.
- **Power at the ports** with the ADF4351 at +5 dBm available (Pa = 3.16 mW): after the splitter -6.02 dB, through the bridge a further -3.52 dB (open-circuit port voltage is 2/3 of V1 because the bridge loads the source with R2 + R3 = 100 ohm in series with Rs = 50 ohm: ratio 4/9) = **-4.54 dBm** at port 1 into a matched load; at the TEST2 input (thru, 50 ohm shunt) the same -4.5 dBm. At full reflection Vd = 0.166 × V1, with V1 = 0.56 V peak: 93 mV peak, equivalent to **-10.6 dBm** in 50 ohm. The REF mixer sees V0 / 4 = 0.28 V peak, **-1.1 dBm** equivalent. All are far below the 8.3 dBm input P1dB of the mixer (DS AD8342 p5) and below the 12 dBm absolute maximum (p6).
- **LO level:** +5 dBm from an ADF4351 minus a combiner (6 dB) and a 3-way splitter (9.54 dB) gives about -10.5 dBm per mixer, at the lower edge of the -10 to +4 dBm LO range (DS AD8342 p7). A gain block (GALI-39+, 21 dB at 1 GHz, P1dB spec at 7 GHz only, input abs max 13 dBm, DS p2) before the splitter fixes that; its placement and the pad that keeps it below compression are the open part of the level plan. The Si5351 square wave into 50 ohm is about +10 dBm in the fundamental by my arithmetic (3.3 V swing, 50 ohm output impedance, DS Si5351 p8) and needs about 10 dB of attenuation; *not verified*.
- **Si5351 harmonics** (odd harmonics of a square wave) are removed by a 7th-order low-pass at about 40 MHz; its design is open. A broadband mixer converts harmonics of TX with harmonics of LO at 3 × IF, 5 × IF, which the DFT at 10 kHz rejects; mixing products between TX harmonics and the LO fundamental land far from the IF. Not simulated.

### 3.3 Port coupling, dc block and ESD (S3, S5, R10)
- **Mixer input:** differential, 1 kohm ‖ 0.4 pF at 238 MHz (DS AD8342 p4), internally biased at 2.4 V and **must** be ac-coupled (p4, p16). The datasheet characterises a 100 ohm termination, which gives return loss better than 10 dB only (p17); with a 50 ohm shunt termination the input is 50 ‖ 1000 = 47.6 ohm, Γ = 0.0246, return loss **32 dB** at low frequency. Table 6 (p17, RF 250 MHz, LO 300 MHz): 50 ohm shunt gives gain 0.66 dB, IIP3 25.4 dBm, P1dB 10.8 dBm, **NF 14 dB**. The input capacitance (0.4 pF, falling with frequency) and the package parasitics at 1.5 GHz are not part of that table.
- **Low-frequency corner:** the coupling capacitor and the 47.6 ohm input form a high-pass with fc = 1 / (2π R C). C = 1 µF gives fc = 3.3 kHz: 0.02 dB and 3.8° at 50 kHz (the phase is calibrated out). 1 nF, the value on the datasheet's evaluation board (DS AD8342 p21), would put fc at 3.3 MHz and cut the low band off. A 1 µF capacitor is not usable at 1.5 GHz (self-resonance); a parallel stack (1 µF, 10 nF, 100 pF, 1 pF-class) or a purpose-made dc-block is needed. Values and parts: schematic stage.
- **ESD diode:** 0.13 pF typ, 0.15 max (DS TPD1E0B04 p5). At 1.5 GHz the reactance is 1 / (2π × 1.5 GHz × 0.13 pF) = 816 ohm; as a shunt on a 50 ohm line that is a reflection of about 0.03, **return loss about 30 dB**, which is comparable to the bridge and not negligible against the 20 dB directivity of R6 at 1.5 GHz but is a repeatable term the calibration removes. The diode sits behind the dc-block capacitor, so DC never reaches it; its clamp voltage is 10.1 V at 5 A (p8) and the mixer's 12 dBm limit is a power limit, not a voltage one: whether a 10 V clamp spike is safe for the mixer input is **not verified**.

### 3.4 Sampling, DFT and sweep time (R7)
- fs = 400 kS/s = 40 samples per IF period; N = 4000 samples = 10 ms = 100 IF periods; bin spacing 100 Hz. With a Hann window the noise bandwidth is 1.5 bins, **150 Hz**. ADC clock and TCXO are different clocks (MCU crystal ±30 ppm against ±1.5 ppm): a 30 ppm error on a 10 kHz IF is 0.3 Hz, 0.3% of a bin, negligible; the firmware computes the DFT at the measured IF.
- 16-bit ADC at 400 kS/s is far below the 3.6 MSPS limit (DS STM32H723 p1). Accuracy: ENOB 12.2 bit single-ended and 13.2 bit differential, SNR 77 / 81 dB (DS p160, characterised on BGA, LQFP may differ). Input drive, anti-alias filter and sampling-capacitor kick-back are not designed.
- ADF4351 settling: lock time and band-select time were not read. Band select takes 10 cycles of a band-select clock that must stay at or below 125 kHz, so **80 µs** per retune (DS p13). Loop filter and lock time are **not designed**; the "at least 1.0 s for 101 points" of R7 excludes them.
- **REFIN level:** the TCXO output is a clipped sine of at least 0.8 Vpp (DS TCXO p1) and the ADF4351 wants at least 0.7 Vpp ac-coupled (DS p3): 0.1 V margin. A clock buffer, or a cleaner level, may be needed; open.

### 3.5 Noise and dynamic range (R5)
- Thermal noise: -174 dBm/Hz + 10 log(150 Hz) = -152.2 dBm. Mixer NF 14 dB (DS AD8342 p17, 250 MHz) gives **-138 dBm** at the input; against the thru level of -4.5 dBm that is **134 dB** ideal. NF at other frequencies is not given for the 50 ohm termination; the 12.2 / 12.5 dB values of p5 are for the 100 ohm characterisation.
- The ADC limit: SNR 77 to 81 dB (DS STM32H723 p160) over the 200 kHz Nyquist band, DFT noise bandwidth 150 Hz, processing gain 10 log(200 kHz / 150 Hz) = 31 dB, so about **108 to 112 dB** if the IF signal is at ADC full scale. The gain plan between mixer and ADC is not designed, so this is an upper bound. Op-amp noise (OPA2192, 5.5 nV/√Hz at 1 kHz, DS p1) over 150 Hz is 67 nV rms, not limiting against the ADC.
- Both numbers are far above R5. What limits real VNAs of this kind is crosstalk between the TX and the TEST2 path (through the board, the supply and the ground) and LO leakage; the AD8342 gives LO to RF input leakage of -55 dBc and RF to IF leakage of -32 dBc at 238 MHz only (DS p5). These cannot be calculated; R5 is a target to be measured (Tests 3).

### 3.6 Spectrum view (R9)
- Ideal noise floor at 1 kHz RBW: -174 + 30 = -144 dBm, plus NF 14 dB = **-130 dBm**. ADC, IF noise, phase noise of the LO (ADF4351 closed loop figures in DS p4 and p9, e.g. -110 dBc/Hz at 100 kHz offset at 4.4 GHz carrier) and spurs come on top. Not computed.
- The mixer is real: signals at LO ± IF both appear at the IF, so every carrier shows twice, 20 kHz apart. LO harmonics (3 × LO of the Si5351 square wave) add responses. There is no preselector and no step attenuator in v1. The function is therefore limited to a known single carrier or the output of a filter. Which RBW the DFT gives (1 / T) and the time per frequency step are as in 3.4.

### 3.7 Power and CAN load (I2, I4)
Planning figures from the datasheets (typ), not measured. Efficiency of 85% for each conversion step is a planning figure, not from a datasheet (the SKM10C-12 gives 89% at full load, DS p2, as read in lcr_meter.md).
| Block (load at its own rail) | Estimate | Source |
|---|---|---|
| 2 mixers on (REF + one TEST), 5 V × 98 mA | 0.98 W | DS AD8342 p1, p4 |
| 2 × ADF4351 at 3.3 V: (21 + 70 + 21) mA typ = 112 mA each (133 mA max) | 0.74 W (0.88 W max) | DS ADF4351 p3 |
| Si5351, 3 outputs, 22 mA at 3.3 V | 0.07 W | DS Si5351 p8 |
| 2 gain blocks, 35 mA from 5 V through a bias resistor | 0.35 W | DS GALI-39+ p2 |
| STM32H723, about 135 mA at 400 MHz (planning figure of lcr_meter.md, not verified) | 0.45 W | lcr_meter.md |
| op-amps, TCXO, EEPROM, LEDs | 0.1 W | estimate |
| LDO loss, 5 V to 3.3 V on about 0.9 W of 3.3 V RF and analog load | 0.5 W | calc |
| **Isolated side, at the rails** | **3.2 W** | sum |
| Through the two bucks (85%): on the 12 V rail | 3.8 W | |
| Through the isolated DC-DC (85%): from the 48 V bus | 4.4 W | |
| Bus side (CAN-FD, isolators, MP9486 buck), directly from 48 V | 0.4 W | estimate |
| **From the 48 V bus, total** | **about 4.8 W, call it 5 W** | |

The 20 W slot budget of the interface is four times that. ADF4351 current depends on the output power setting (DS p3, "programmable").
- **CAN load:** 1001 points × (S11, S21) × 8 bytes = 16 kB = 251 frames of 64 bytes. Frame time at 1 Mbit/s arbitration, 5 Mbit/s data: arbitration phase about 29 bits at 1 Mbit/s = 29 µs, data phase about 560 bits at 5 Mbit/s = 112 µs (my arithmetic, field sizes from general CAN-FD knowledge, not from a source in this repo): about 141 µs per frame, **35 ms** per full sweep on an idle bus.

### 3.8 Receiver options considered
- **AD8342 (chosen):** the only mixer of the search that is specified from "near dc" up (DS AD8342 p16) and in stock. Stock **5** pieces; no second source for the low band. Active mixers draw 98 mA at 5 V each.
- **ADL5801:** RF from 10 MHz (DS p3), so no help below that. $47.87 in stock 132.
- **ADE-1+:** passive, RF 0.5 to 500 MHz, LO +7 dBm (DS p1): usable only for the low band and needs a stronger LO.
- **AD8302** (gain and phase detector): scalar magnitude plus phase, one chip, $29.56; not chosen because a phase detector gives the phase magnitude only (sign ambiguity, general knowledge, datasheet not read) and because the AD8342 matches the S-A-A-2 architecture; open (question 3).
- **RF switch** (PE4259 and others): see Signal path. PE4259 has a 25 kHz maximum switching rate (DS p3), not a problem at point rates of 10 ms, but the 10 MHz lower limit is.

### 3.9 Layout risks (the RF part of the schematic stage must address each)
1. **Crosstalk TX → TEST2** across the board decides R5. Plan: separate ground areas for TX, LO and receiver, via fences, shield cans (not selected), no shared supply traces.
2. **Bridge directivity** (R6): 41 dB paper limit (3.2); symmetry of the layout of R1, R2, R3, the 0603 parasitics at 1.5 GHz, and the stub from the mixer pad to the bridge diagonal are not quantified. A simulation of the bridge with the real pad geometry (ngspice or an EM tool) is the first step of the RF layout.
3. **50 ohm lines:** line width on the chosen JLC stack-up (4 layers), dielectric thickness and ground reference layer **not checked**; take it from the JLC impedance calculator on the day of layout.
4. **SMA edge-launch footprint:** from the datasheet drawing, with the board thickness the connector expects (not read; "offset pin" per LCSC attributes). EasyEDA footprints and 3D models of connectors are often offset.
5. **LO leakage to ports:** LO to RF input leakage -55 dBc at 286 MHz (DS AD8342 p5): at 0 dBm LO that is -55 dBm at the TEST inputs, which can radiate out of port 2 or back through the bridge. Isolation of the LO distribution and the gain blocks matters.
6. **Supply:** one LDO per ADF4351 so VCO supply noise does not couple between TX and LO; ferrite beads (e.g. BLM18AG601 as in lcr_meter.md) on mixer and gain-block supplies; the buck's switching frequency against the 10 kHz IF band: **not checked**.
7. **Reference distribution:** one 26 MHz TCXO to three synthesizers: trace length, isolation, and the 0.1 V amplitude margin of 3.4.
8. **Digital noise:** the MCU at 400 MHz and its supplies away from the mixers; ADC input filter close to the MCU, mixer-to-ADC path analog-only.
9. **Mechanical:** ports at the front edge, SMA shells bonded to a clean ground; the shell is the module's ground and floats from the bus (I5).

### 3.10 Open items that block the schematic
Questions 1, 2, 3 and 4 below; the level plan of 3.2; the IF output coupling at 10 kHz (see below).
- **IF coupling at 10 kHz:** the AD8342 IF outputs are open collectors that need dc bias at 5 V (DS p7), "optimised for driving a 100 ohm load" through a 2:1 transformer in the characterisation (DS p16, p19). A transformer at 10 kHz is not available (the TC2-1T of the evaluation board is an RF part), so the options are pull-up resistors (headroom and gain loss: 58 mA through a resistor moves the output below 5 V) or inductive bias with ac coupling (large inductors at 10 kHz). Which one works with a 10 kHz IF, and at what gain, was not found in the datasheet and has to be simulated or measured.

## Status (2026-12-10)

Done:
- [x] Requirements, architecture and envelope for interface v0.2 written (this file)
- [x] BOM v0 checked on the JLCPCB API (2026-12-10), stock and price per line, alternatives listed
- [x] 26 datasheets in `datasheets/` (13 downloaded from the JLC data-manual links, 13 copied from lcr_meter and base), each checked to be a PDF file
- [x] KiCad project skeleton (empty schematic and PCB)

Next:
- [ ] Decide the open questions below
- [ ] Python model of the chain (bridge, level plan, IF gain, DFT, aliasing) with the numbers of 3.2 to 3.5; then ngspice of the bridge and the IF stage
- [ ] Read the ADF4351 loop filter design and lock time (ADIsimPLL or the datasheet equations), the AD8342 IF-port section (p18 to p19) and the Si5351 output-frequency limits at 50 kHz
- [ ] English editions of the ADF4351, TPD1E0B04 and ISO1042 datasheets (the saved ones are Chinese editions)
- [ ] Shared bus block (face switches, hot-swap, CAN-FD, E-stop) designed once for all modules
- [ ] Hierarchical schematic sheets (`synth`, `tx_bridge`, `rx_mixers`, `if_adc`, `mcu`, `power_iso`, `bus_face`, `ports`)
- [ ] Enclosure fit in module_housing (1 unit) before placement
- [ ] Re-read the ADF4351, TPD1E0B04, ISO1042 and URB4812 numbers in the manufacturers' current English datasheets

### Open questions
1. **Range:** decided 2026-12-10: 50 kHz to 1.5 GHz confirmed.
2. **Mixer stock:** decision (2026-12-10): the AD8342 stock (5 pieces on LCSC) is noted, not a blocker; stock is rechecked before ordering. If that check fails: order from Mouser / DigiKey (price not checked), or redesign the receiver around ADL5801 (from 10 MHz) plus a separate low band?
3. **Receiver architecture:** three AD8342 + IF mux (this draft), the NanoVNA single TEST mixer behind a switch with a high band only, or the AD8302 scalar-plus-phase detector (cheap, less capable)?
4. **IF output coupling** at 10 kHz (3.10): resistor pull-ups or inductor bias; may force a higher IF.
5. **Spectrum view:** decided 2026-12-10: stays in v1, with the image and harmonic limits of 3.6.
6. **USB-C service port:** it would put the PC ground on the isolated side (or need an isolator). Not in the BOM.
7. **Reverse measurement (S22, S12):** a switch in the TX path (LF-capable) would add it; not in v1.
8. **Calibration standards:** buy a ready SOLT kit, or build them on a small board in the kit?
9. **Power classes** and the budget handshake are not defined in the interface (IF 7).
10. **Shared bus block:** who designs it and when. This module cannot be placed without it.
11. **ISO7741F for ESTOP#:** logic_analyzer.md uses the non-F part; its output defaults high when the bus side loses power (DS p1, p27), which reads as "released". Same check in every module.

## Schematic
`vna.kicad_sch` (empty)

## Software
`code.md`

## Tests

1. **During layout:** ERC 0 errors (`kicad-cli sch erc`); netlist diffed after every edit; DRC 0 errors, unconnected items only while routing is unfinished; creepage ≥ 2.5 mm across the barrier; the board outline and the SMA positions checked in module_housing; bridge and TX path simulated with the real pad geometry before the board is ordered (3.9 item 2).
2. **Bring-up, safety first:**
   - Ohmmeter bus rail to ground, SMA shells to bus ground, before any power.
   - **S1 isolation:** 500 VDC between bus GND and the isolated ground / SMA shells: **> 100 Mohm**.
   - First power from a current-limited 48 V supply (100 mA limit): input power in the low-power state, then each rail; compare with the 5 W estimate (I2) at full sweep.
   - **S4 E-stop:** with a 1 GHz sweep running, pull ESTOP# low with the MCU in reset and then with the MCU running: RF at port 1 (a spectrum or power meter through a 20 dB attenuator) must be gone within **10 ms**. Also: no RF at power-up before the MCU sets RF_EN.
   - **S3 DC at the ports:** 25 VDC from the bench_psu (current limit 10 mA) through a series 1 kohm on each port, 10 s: the port S-parameters after the test equal those before it within the measurement repeatability.
   - **S2 RF overload:** +10 dBm at 100 MHz and at 1 GHz on each port for 60 s, then the same S-parameter check. Needs an RF generator with +10 dBm at 1 GHz that is **not in the kit** (Stefan's equipment: not verified).
   - **S5 ESD diode in circuit:** S21 of a thru and S11 of a load measured with and without the diode populated: the difference at 1.5 GHz against the 30 dB return loss of 3.3. The module is not ESD-gun tested.
   - **S6 label:** present and readable.
3. **Measurement against the calculation:**
   - **Levels:** port 1 level into a 50 ohm load against -4.5 dBm (3.2); TEST2 level on a thru against -4.5 dBm; bridge diagonal at open and short against ±0.166 × V1 (probe the diagonal through a high-impedance probe).
   - **Null of the bridge:** 50 ohm load on port 1, diagonal level against the 0.0015 × V1 of 3.2, over 50 kHz to 1.5 GHz.
   - **Dynamic range (R5):** thru calibration, then both ports terminated with 50 ohm loads: S21 floor at 150 Hz noise bandwidth against 70 dB and 60 dB; steps of 10 dB and 20 dB attenuators on the thru for linearity.
   - **Directivity (R6):** SOL calibration, then a second 50 ohm load as a DUT: its |S11| is the effective directivity, against 30 dB / 20 dB.
   - **Repeatability:** 100 sweeps of a load and a thru, standard deviation of |S| and phase at 3 frequencies.
   - **IF and DFT:** IF measured on the ADC samples against 10 kHz; image and 3 × IF responses against 3.1.
   - **Frequency grid:** TX and LO counted on another instrument at 5 frequencies in each band; offset against 10 kHz.
   - **Sweep time** against the 10 ms per point of R7, with ADF4351 lock time measured.
   - **Power:** bus input power in idle and sweeping against 5 W.
   - **Against a reference:** a known 10 dB attenuator and a filter measured on another VNA if one is available (no such instrument is part of the plan).

## Resources
- Datasheets: `datasheets/`. Downloaded from the JLCPCB signed data-manual links on 2026-12-10: AD8342ACPZ-REEL7, ADF4351BCPZ (Chinese), Si5351A-B-GT, PE4259-63, ADE-1+, GALI-39+, 1XXD26000MAA (KDS family sheet), BWSMA-KE-P001, TPD1E0B04DPLR (Chinese), ADL5801ACPZ-R7, RT0603BRD07, TMUX1219DBVR, SN74LVC1G08DBVR. Copied from lcr_meter: STM32H723ZGT6, OPA2192IDR, ISO1042DWR, ISO7741DWR, TPS2490DGSR, MP9486GN-Z, URB4812YMD-10WR3, SKM10C-12, M24C64-RMN6TP, LP5907MFX-3.3, TPS563201DDCR, XXCEELNANF-25MHZ. Copied from base: LM5069.
- S-A-A-2 / NanoVNA V2 user guide UG1101: https://www.randl.com/man2/nanovna/saa2n.pdf (**not read**; architecture and 70 dB figure are from a search summary)
- NanoVNA overview and version comparison: https://nanorfe.com/nanovna-versions.html (**not read**)
- ADF4351 loop filter design: ADIsimPLL (not used yet); Si5351 AN619 (register map): not downloaded.
- Interface: [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2, [MODULE_GUIDE.md](../MODULE_GUIDE.md), housing model [module_housing/](../module_housing/README.md), [ROADMAP.md](../ROADMAP.md)
- Related modules: [lcr_meter](../lcr_meter/lcr_meter.md) (same bus-side provisional block, ADC and MCU choice), [base](../base/base.md) (LM5069, power classes), [multimeter](../multimeter/multimeter.md) (DC reference)

## KiCad libraries
- `lib/vna.kicad_sym` + `lib/vna.pretty` (empty), registered in `sym-lib-table` / `fp-lib-table`
- To fill with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/vna --project-relative`, then check every symbol pin and footprint against the datasheet
