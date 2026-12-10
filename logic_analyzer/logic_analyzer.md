# Logic Analyzer

Author: Stefan Jipa (pre-schematic draft prepared with an AI assistant on `2026-12-10`; every number below carries its source, anything else is marked "not verified")

## Goal
A 16-channel logic and protocol analyzer module of the Open Lab Kit: `100 MS/s` on all 16 channels into an on-board 32 MB SDRAM, adjustable input threshold, protected inputs, decoding of I2C, SPI, UART and CAN through the sigrok decoders on the host. It is a **1-unit** module ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2) with its own 100 Mbit/s Ethernet for the captures. Probe ground floats from the 48 V bus (isolated DC-DC), so it adds no ground loop to the DUT.

## Requirements

Source tags: **DS** = datasheet in `datasheets/` (page of the PDF), **calc** = calculation shown in Design notes, **IF** = MODULE_INTERFACE.md, **tgt** = a target chosen here, not derived from a source.

### Capture
- **R1 Channels:** 16, in two pods of 8 (CH0 to CH7, CH8 to CH15), digital only (tgt, ROADMAP phase 3 table).
- **R2 Sample rate:** **100 MS/s on all 16 channels, sustained into SDRAM** (tgt, ROADMAP). Memory bandwidth needed 200 MB/s of 300 MB/s at the planned 150 MHz SDRAM clock, 67% (332 MB/s at the 166 MHz rating, 60%; calc 3.1). **200 MS/s on up to 8 channels** is a stretch goal, same memory bandwidth, *planned, not verified* (the ECP5 input registers accept 250 MHz DDR clocks, DS LFE5U p66, but the comparator and the SDRAM controller are not shown to follow).
- **R3 Capture depth:** 16,777,216 samples x 16 channels (32 MiB SDRAM, DS W9825G6KH p6 and calc 3.1): 0.168 s at 100 MS/s, 1.68 s at 10 MS/s. Pre-trigger share set in the FPGA ring buffer.
- **R4 Signal rate:** square wave up to **25 MHz** at 100 MS/s (4 samples per period, calc). The comparator itself toggles to 80 MHz (DS TLV3502 p6, tested at VS = 5 V; the module runs it at 3.3 V, *tpd and fMAX at 3.3 V not read*).
- **R5 Trigger (FPGA, hardware):** rising / falling edge, level and 16-bit pattern with mask on any channel, pre/post-trigger position, external trigger in and out through bus pin S5 `TRIG` (IF 4.1). I2C START and SPI chip-select triggers are *planned* (pattern sequence of 2 stages).
- **R6 Channel skew:** < 2 ns between channels from the comparators (calc 3.3 from DS TLV3502 p6: tpd 4.5 ns typ, 6.4 ns max at 25 °C, 20 mV overdrive). Trace-length matching in the PCB is a separate rule (Design notes).

### Input stage
- **R7 Threshold:** two independent thresholds (one per pod), **0 V to 7.5 V at the probe in 1.83 mV steps** (3 x 12-bit DAC with VREFBUF = 2.5 V, DS STM32H723 p173 and p169; calc 3.2). Decision (2026-12-10): each 8-channel bank (pod) has two ranges, selected per bank: **0 to 7.5 V** (3:1 divider, as above) and **0 to 25 V** (about 10:1, 6.1 mV steps, calc 3.2), so 12 V and 24 V logic work. How the second ratio is switched: see 3.2.
- **R8 Threshold accuracy:** in the 0 to 7.5 V range, worst case **+-75 mV uncalibrated at 25 to 30 °C** (calc 3.2: DAC TUE +-12 LSB, comparator offset +-6.5 mV, hysteresis, divider and reference tolerance; temperature drift not included, *not verified*). Target after calibration against the multimeter module: +-30 mV (tgt, not derived). In the 0 to 25 V range the DAC and comparator terms scale by about 10/3, so roughly +-0.25 V uncalibrated (*not recalculated*).
- **R9 Hysteresis:** 6 mV at the comparator = 18 mV at the probe (DS TLV3502 p5, calc 3.2).
- **R10 Input impedance:** 300 kohm to probe ground in the 0 to 7.5 V range (about 222 kohm in the 0 to 25 V range, calc 3.2), about 5 pF with the compensated divider (calc 3.2; the capacitance is a design target that needs a trim, *not simulated*).
- **R11 Input protection (safety):** every channel survives **+-30 V DC continuous** against probe ground in both ranges (decision 2026-12-10, so 24 V logic with margin): series 200 kohm, BAV99 clamps, clamp current 0.13 mA per channel in the 3:1 range, none at +30 V in the 10:1 range because node N stays at 3.0 V (calc 3.2). Not rated for mains-referenced signals or any CAT category; the label says so.
- **R12 Pulse width:** shortest pulse reliably seen is 2 samples, 20 ns at 100 MS/s (tgt).

### Host and decode
- **R13 Link:** 100BASE-TX Ethernet, RJ45 on the rear wall (IF 4.4: bulk data goes through the module's own Ethernet, not through the faces). A 32 MiB dump takes at least 2.7 s at the 12.5 MB/s line rate (calc 3.4).
- **R14 sigrok / PulseView:** captures reach PulseView through a libsigrok driver for this module (*not written*). Decoders for I2C, SPI, UART and CAN exist in libsigrokdecode (sigrok wiki list, read `2026-12-10`); decode runs on the host, not in the module. CAN decode sees the logic-level RX/TX of a transceiver, not the differential bus.
- **R15 Control:** SCPI over TCP port 5025 for settings and a binary stream for sample data (tgt, same convention as the other instruments; the bridge to CAN-FD is the base module's job, IF 4.5).

### Interface and power (IF v0.2)
- **R16 Width:** 1 unit. Outer 109 x 230 x 89 mm (module_housing/README.md, geometry), inner width 104 mm with 2.5 mm walls (calc). Front panel 109 x 89 mm: two 2x10 headers and four LEDs fit (calc 3.5). Board envelope target 100 x 120 mm, *not checked in module_housing* (Design notes).
- **R17 Power:** budget slot 20 W (IF 2). Estimate from the 48 V bus about **4.3 W** (calc 3.6, several lines are planning figures, *not verified*). Requests power class <= 10 W (class definitions do not exist yet, IF 7). Low-power state <= 3 W before the main load is enabled (IF 2): FPGA unconfigured and comparators idle; *the figure of the unconfigured FPGA is not verified*.
- **R18 Bus:** CAN-FD node with a unique 64-bit ID (EEPROM + MCU UID), switchable termination, ESTOP# and PRESENT handling in hardware, internal 48 V busbar rated 30 A through the module and four face switches (2 sides, 1 top, 1 bottom site) as in IF 4.1 and 4.2. These live on one shared bus block that every module needs and that is not designed yet (IF 6, step 3); this module only lists provisional parts for it.
- **R19 Isolation (safety):** probe ground and all FPGA / MCU / Ethernet circuits are isolated from the 48 V bus: **1.5 kVDC** through the DC-DC (DS SKM10C-12 p3, 1 minute), isolated CAN-FD transceiver (DS ISO1042 p7: VIOTM 7071 Vpk, VIORM 1500 Vpk, creepage and clearance > 8 mm in the DW package), digital isolator for ESTOP# / TRIG (ISO7741, same as the multimeter). The RJ45 magnetics isolate the Ethernet side (HR911105A isolation rating *not read*, the datasheet table is an image). PCB creepage across the barrier >= 2.5 mm, the rule used in bench_psu (bench_psu.md, S2).
- **R20 ESTOP# (safety):** the module has no output stage. On ESTOP# low (hardware, through the isolator) the TRIG output is forced high-impedance by a gate, with no firmware in the path. Status shown on the panel LED.
- Safety Wave 0 is not required: no 230 V, no heater, no Li-ion, no more than 5 A (MODULE_GUIDE.md section 1: mains, heaters, Li-ion above one cell, above 5 A, high voltage on probe inputs). The isolation barrier and the input limit above are still requirements with tests (Tests 1 and 2).

## Architecture

```mermaid
flowchart LR
  subgraph FRONT["Front panel"]
    PA["Pod A 2x10<br/>CH0-CH7"]
    PB["Pod B 2x10<br/>CH8-CH15"]
  end
  PA --> INA["3:1 divider + BAV99 clamp x8"] --> CA["TLV3502 x4"]
  PB --> INB["3:1 divider + BAV99 clamp x8"] --> CB["TLV3502 x4"]
  subgraph ISO["Isolated side: probe ground"]
    CA --> FPGA["ECP5 LFE5U-25F<br/>sample 100 MHz, trigger,<br/>ring buffer, FMC slave"]
    CB --> FPGA
    FPGA <--> SDR["W9825G6KH-6<br/>32 MB SDRAM, 150 MHz"]
    FLASH["W25Q128JV<br/>bitstream"] --> FPGA
    OSC["100 MHz osc"] --> FPGA
    FPGA <-->|"FMC 16-bit sync"| MCU["STM32H723ZGT6<br/>SCPI, control, Ethernet MAC"]
    MCU -->|"DAC1 OUT1/OUT2<br/>buffer off, VREF+ 2.5 V"| CA
    MCU -->|"threshold B"| CB
    MCU -->|RMII| PHY["LAN8720AI"] --> RJ["HR911105A RJ45"]
    MCU --- EE["M24C64 ID/cal"]
  end
  subgraph BUS["Bus side: 48 V bus ground"]
    FACES["4 face switches + PRESENT<br/>(shared block, not designed)"] --> HS["hot-swap TPS2490 (provisional)"]
    HS --> BK["MP9486 48 V to 5 V"]
    HS --> DC["SKM10C-12 48 V to 12 V<br/>1.5 kVDC isolated"]
    BK --> CAN["ISO1042 isolated CAN-FD"]
    BK --> I7["ISO7741<br/>ESTOP#, TRIG"]
  end
  DC -->|"12 V"| BUCKS["TPS563201 x3<br/>3.3 V, 2.5 V, 1.1 V"] --> ISO
  CAN <--> MCU
  I7 <--> FPGA
```

### Data path
- **Sampling:** the 16 comparator outputs go straight to FPGA pins in one 3.3 V bank (the ECP5 allows VCCIO up to 3.465 V, DS LFE5U p48, and LVCMOS33 inputs). One 100 MHz oscillator drives a PLL; the capture clock is 100 MHz (100 MS/s) and the SDRAM clock 150 MHz (PLL VCO range 400 to 800 MHz, DS LFE5U p72, so 600 MHz / 4 = 150 MHz; 166 MHz is the part rating, so no more than 166 MHz).
- **Memory:** 16 bits per sample go to a block-RAM FIFO and then to the SDRAM as a ring buffer; the trigger freezes the write pointer after the post-trigger count. 1,008 kbit of block RAM (DS LFE5U p11) are enough for the FIFO that rides over refresh.
- **Readout:** the STM32H723 reads the SDRAM contents through the FPGA over the FMC in synchronous PSRAM mode (up to 137 MHz at 3.3 V, DS STM32H723 p135), then sends it as TCP over RMII Ethernet. The FPGA acts as a slave memory; this FPGA design is *not written*.
- **Threshold:** the MCU DAC1 has two channels; with the buffer off the output range is 0 to VREF+ (DS STM32H723 p169) and the output impedance 10.3 to 16 kohm, so each channel drives 8 comparator inputs (input current 2 pA, DS TLV3502 p5) plus a 100 nF capacitor. VREF+ comes from the internal VREFBUF at 2.5 V (VDDA >= 2.8 V needed, DS p173).

### Link options (decision needed)
| Option | Parts | Line rate | Isolation | Added cost | State |
|---|---|---|---|---|---|
| **A (baseline): MCU MAC + RMII PHY** | STM32H723 + LAN8720AI + HR911105A | 100 Mbit/s = 12.5 MB/s (calc) | RJ45 magnetics (rating not read) | PHY and RJ45 are in the BOM ($2.71) | in this draft |
| B: W5500 over SPI | W5500 (C32843, $2.71) | SPI up to 80 MHz (DS W5500 p2), so at most 10 MB/s of SPI (calc) | magnetics | MCU could be an STM32G431 (no FMC), FPGA link by SPI | not chosen; simpler, slower |
| C: FPGA MAC (LiteEth) with a gigabit RGMII PHY | PHY and GbE magnetics not selected | 125 MB/s (calc) | magnetics | FPGA LUTs used by the MAC not checked | *not checked*; upgrade path |
| D: USB 2.0 HS to the PC | STM32H723 USBHS (ULPI) + USB3320C-EZK-TR (C132156) + ADuM3165BRSZ-RL (C7457605, $16.85, stock 1441) | 480 Mbit/s = 60 MB/s (calc) | isolator needed, because probe ground floats | about $20 more | isolator and PHY datasheets *not downloaded*; HS isolator exists per web search `2026-12-10`; ULPI use on the H723 not checked |

The order of magnitude decides: a full 32 MiB dump is 2.7 s on A, 0.56 s on D (calc, line rate only, real throughput not verified). A is the baseline because it needs no isolator and keeps every part already used in the kit (STM32H723 from the base module).

### sigrok / PulseView
- The libsigrok driver for the Openbench Logic Sniffer uses the SUMP protocol over a **serial** port, supports 32 channels, and its 200 MHz demux mode "will not work right now" (sigrok wiki, `2026-12-10`). Using it for this module needs a serial transport (USB CDC, not in option A) or a host-side TCP to serial bridge.
- The clean route is a **new libsigrok driver** for a TCP data stream, upstreamed later. Not started. Until then captures can be saved as raw 16-bit files and imported to PulseView as raw binary.

### Module interface side (IF v0.2)
- 48 V enters through the face switches (shared block) into the module's internal busbar, and the hot-swap controller feeds the module's own load. Current through the module to the next one is 30 A on the busbar, which is a copper pour or a busbar on this board, not part of the 4.3 W load.
- **Isolated DC-DC:** SKM10C-12 (36 to 75 V in, 12 V / 833 mA, 89%, 1.5 kVDC, DS p2 and p3) gives the isolated 12 V. Load 12 V side: 2.78 W / 0.85 / 12 V = 0.27 A, 33% of the rating (calc 3.6).
- **CAN-FD:** ISO1042 puts CAN transceiver and isolator in one part (VCC2 4.5 to 5.5 V, DS p5; 5 Mbit/s CAN-FD), supply from the 5 V bus-side buck. The interface names TCAN1462 (C22445414, 25 pcs); ISO1042 replaces it because the MCU is on the isolated side.
- **ESTOP# and TRIG:** ISO7741 (3 forward, 1 reverse): ESTOP# in, TRIG in and one spare forward (DS ISO7741 p1: three forward, one reverse channel); TRIG out reverse. The TRIG output gate with ESTOP# is a single open-drain gate (74LVC1G07, C7829, stock 35,944 on `2026-12-10`, not in the BOM yet).
- **PRESENT, face switches, termination switch:** not chosen here. They belong to the shared bus block (IF 6, step 3; IF 7 question 6).

### Envelope (1 unit, 109 x 89 mm panel)
- Front: two 2x10 right-angle headers (body 25.4 +-0.4 x 5.0 mm, DS 2541WR drawing), cut-outs about 27 x 7 mm each (calc, 1 mm clearance, mating IDC socket size *not checked*), four LEDs (POWER, ARMED, TRIGGERED, ESTOP). Nothing else.
- Rear: RJ45 (HR911105A, outline *not read*), RP-SMA knockout stays closed (IF 3.4), fan opening as in the housing model.
- Sides, top, bottom: coupling faces (IF 3.2). In the 1-unit housing the side bosses are 22.5 mm deep each (module_housing/README.md), leaving about 59 mm between them (calc: 104 - 2 x 22.5) around the site at y = 160 mm, over 67 to 71 mm of depth (boss footprint 66.6 x 70.6 mm; which side runs along the depth was not checked). The board therefore stays in front of that region: about 100 x 120 mm.

## Components (BOM v0, `2026-12-10`)

LCSC stock and prices from the JLCPCB API `selectSmtComponentList`, queried on `2026-12-10`; the unit price is the tier for the quantity in the Qty column. Value and package of each result were compared with the part number and, where noted, the datasheet. Pinout and land pattern come from the datasheets in `datasheets/`, not from EasyEDA.

### Probe inputs (16 channels)
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| dual comparator, 4.5 ns | **TLV3502AIDR** | C131165 | SOIC-8 | 1456 | $2.76 | 8 | extended | dual: 2 channels per part (datasheet p5, p6) |
| input clamp, dual diode | **BAV99,215** | C2500 | SOT-23 | 1328623 | $0.0108 | 16 | basic | 1 per channel |
| 0.1% 25 ppm/°C divider resistor 100 k | **HoAR0603-100KR-0.1%-TCR25** | C2912578 | 0603 | 1841 | $0.0743 | 48 | extended | 3 per channel (2 in series = R1, 1 = R2) |
| probe header 2x10, right angle | **2541WR-2x10P** | C5383093 | THT 2.54 mm | 1727 | $0.0823 | 2 | extended | plain pin header, not shrouded; 8 signals + 12 GND per pod |

### FPGA and memory
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| FPGA | **LFE5U-25F-7BG256I** | C1550762 | CABGA-256 | 775 | $24.02 | 1 | extended | same part as oscilloscope |
| 32 MB SDRAM, 166 MHz | **W9825G6KH-6** | C62246 | TSOP-54 | 4674 | $5.35 | 1 | extended | 0 to 70 °C grade; -6I is C97572 at `$8.46` |
| FPGA config flash, 128 Mbit | **W25Q128JVSIQ** | C97521 | SOIC-8-208 | 71062 | $2.20 | 1 | basic |  |
| 100 MHz oscillator | **O93225100MEDA4SI-13** | C496694 | SMD3225-4P | 1862 | $0.64 | 1 | extended | sample clock source |

### MCU, Ethernet and ID
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| MCU | **STM32H723ZGT6** | C730146 | LQFP-144 | 1033 | $12.01 | 1 | extended | same part as the base module |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 3642 | $0.15 | 2 | extended | MCU HSE and PHY |
| ID / calibration EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 364867 | $0.17 | 1 | extended | on the isolated side, MCU I2C |
| 10/100 Ethernet PHY, RMII | **LAN8720AI-CP-TR** | C17146 | QFN-24-EP | 17963 | $1.00 | 1 | extended | industrial grade |
| RJ45 with magnetics + LEDs | **HR911105A** | C12074 | THT | 114001 | $1.71 | 1 | extended | 0 to 70 °C per LCSC attribute |

### Isolated power
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| 3.3 V / 2.5 V / 1.1 V buck | **TPS563201DDCR** | C116592 | SOT-23-6 | 116417 | $0.0635 | 3 | extended | 12 V in; 3.3 V, 2.5 V (VCCAUX), 1.1 V (VCC) |
| ferrite bead, 600 ohm @ 100 MHz | **BLM18AG601SN1D** | C19330 | 0603 | 292856 | $0.0086 | 4 | extended | analog 3.3 V and VCCAUX filtering |

| What | Part | Source | Price | Qty | Note |
|---|---|---|---|---|---|
| isolated 48 V to 12 V, 10 W | **Mean Well SKM10C-12** (as in bench_psu) | LCSC C6228547, **stock 0** on `2026-12-10` | LCSC list price $15.11, not buyable there | 1 | datasheet: 36 to 75 V in, 12 V / 833 mA, 89%, 1.5 kVDC, 1 A time-lag fuse recommended on 48 V models (p3). bench_psu.md quotes about $18 from an aggregator; Mouser / DigiKey price *not checked* |

### Bus side (provisional: shared block, IF 6 step 3)
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| 48 V to 5 V buck (bus side) | **MP9486GN-Z** | C6675210 | SOIC-8-EP | 381 | $2.18 | 1 | extended | 4.5 to 95 V in, 1 A (datasheet p3) |
| isolated CAN-FD transceiver | **ISO1042DWR** | C1848126 | SOIC-16-300 | 320 | $3.64 | 1 | extended | 5 Mbit/s, +-70 V bus fault protection (datasheet p1) |
| digital isolator, 3 fwd / 1 rev | **ISO7741FDWR** | C485810 | SOIC-16-300 | 8219 | $1.23 | 1 | extended | ESTOP# in, TRIG in, one spare, TRIG out |
| hot-swap controller | **TPS2490DGSR** | C139631 | MSOP-10 | 4863 | $3.79 | 1 | extended | 9 to 80 V per LCSC attribute; datasheet not downloaded |

Not chosen, not priced: the four face switches (back-to-back MOSFETs, IF 4.2), the hot-swap pass MOSFET (>= 100 V), PRESENT sensing, the switchable CAN termination, the reverse-polarity stage. LM5069, named in IF 4.2, had **no stock** on LCSC on `2026-12-10` in any variant; TPS2490DGSR is the in-stock candidate (its datasheet is not downloaded).

### Alternatives and options (not in the subtotal)
| What | Part | LCSC | Package | Stock | Unit price | Qty | Type | Note |
|---|---|---|---|---|---|---|---|---|
| alt. comparator (cost) | **MX3502S** | C19269867 | SOP-8L | 17045 | $0.32 | 8 | extended | second source claim: same datasheet numbers as TLV3502 (hysteresis 6 mV, 5 ns); not checked in hardware |
| alt. isolated 48 V to 12 V, in stock | **URB4812YMD-10WR3 (EVISUN)** | C53454428 | DIP 25.4x25.4 | 40 | $5.56 | 1 | extended | 18 to 75 V in, 1500 VDC (datasheet in Chinese); 40 pcs only |
| option B: Ethernet over SPI | **W5500** | C32843 | LQFP-48 | 20590 | $2.71 | 1 | extended | SPI up to 80 MHz (datasheet p2) |
| option D: USB HS isolator | **ADUM3165BRSZ-RL** | C7457605 | SSOP-20 | 1441 | $16.85 | 1 | extended | datasheet not downloaded; speed claim from web search, not checked |
| option D: ULPI PHY | **USB3320C-EZK-TR** | C132156 | QFN-32-EP | 19115 | $1.52 | 1 | extended | datasheet not downloaded |
| hot-swap named in interface | **LM5069MM-2** | C3717478 | VSSOP-10 | 0 | $3.42 | 1 | extended | **stock 0** on 2026-12-10, all LM5069 variants |
| CAN transceiver named in interface | **TCAN1462DRQ1** | C22445414 | SOIC-8 | 25 | $1.37 | 1 | extended | 25 pcs only |

### External / mechanical (not on LCSC)
| What | Part | Source | Price | Qty | Note |
|---|---|---|---|---|---|
| probe cables | 2x10 IDC ribbon with 8 signal clips + ground clips, per pod | not selected | *not checked* | 2 | the 12 ground pins per pod are for one ground lead per signal |
| IDC sockets 2x10 | not selected | | *not checked* | 2 | |
| front panel and shell | module_housing model | | *not checked* | 1 | |

Passives, ceramic and bulk capacitors, inductors for the three buck converters, LEDs, JTAG / SWD headers, load capacitors for the crystals and the compensation capacitors of the input divider are not listed yet (schematic stage). Allowance, *not checked*: $8.

## Cost estimate

BOM only, one board, LCSC quantity-1 prices of `2026-12-10` from the tables above:

| Item | USD |
|---|---:|
| Subtotal of the listed LCSC parts (inputs, FPGA, MCU, Ethernet, bucks, bus side) | 84.42 |
| + Mean Well SKM10C-12 at the LCSC list price (stock 0, not buyable there) | 99.54 |
| or + URB4812YMD-10WR3 EVISUN (C53454428, stock 40) instead | 89.98 |
| Passives and connectors not yet listed | 8 (allowance, not checked) |
| Cost-down option: MX3502S in place of TLV3502AIDR (8 x $0.324 against 8 x $2.7556) | -19.45 |

Not checked today: bare PCB and assembly price (4-layer, BGA 0.8 mm, extended-part fees), shipping, VAT and customs, probe cables, face switches and the 30 A busbar. The oscilloscope.md and multimeter.md landed-cost method (Romania, VAT, customs) can be applied once those inputs exist; this document does not reuse their November figures. The three largest lines are the comparators (22.05), the FPGA (24.02) and the MCU (12.01).

## Design notes

### 3.1 SDRAM bandwidth (R2, R3)
- W9825G6KH-6: 256 Mbit, 8192 x 512 x 16 per bank, 4 banks (DS p6), 166 MHz at CL3 (p3), 0 to 70 °C for the -6 grade (p3). Size: 2^28 bit = 33,554,432 B = 16,777,216 16-bit samples.
- Peak bandwidth at the 166 MHz rating: 166 MHz x 2 B = 332 MB/s; needed at 100 MS/s x 16 bit = 200 MB/s, 60.2%. At the planned 150 MHz clock (PLL, 600 MHz / 4): 300 MB/s, **66.7%**.
- Refresh: 8192 cycles per 64 ms = one per 7.81 us (DS p3), tRC 60 ns (DS p15) gives 0.8% of the time. Row changes: 512 columns per row, one precharge and activate (tRCD 15 ns, DS p15; tRP *assumed 15 ns, not read*) per 512 writes, about 1%. Together under 3%, so the margin to 100% stays about 30%. A 133 MHz SDRAM clock would give 266 MB/s and 75%, which also fits.
- The write controller, its FIFO depth and a read-while-capture scheme are *not designed*. If the 100 MS/s sustained write fails in simulation, the fallback is a rate of 80 MS/s or run-length coding of unchanged samples.
- IDD4 (burst) max 85 mA at 3.3 V = 0.28 W (DS p14).

### 3.2 Input stage (R7 to R11)
- Per channel: R1 = 2 x 100 kohm in series, R2 = 100 kohm to probe ground, k = R2 / (R1 + R2) = 1/3. All three are the same part (C2912578, 0.1%, 25 ppm/°C, 100 mW, 75 V per LCSC attribute) so the ratio follows the part tolerance, not 3 different values. Zin = 300 kohm at DC.
- Node N between R1 and R2 goes to the comparator input and to a BAV99 clamp to 3.3 V and ground. BAV99: VF <= 715 mV at 1 mA, Cd <= 1.5 pF per diode (DS BAV99 p4, node capacitance up to 3 pF). Comparator input capacitance 2 pF (DS TLV3502 p5).
- **Clamp current at +30 V:** (30 - 3.3 - 0.7) / 200 kohm = 0.13 mA; at -30 V: (30 - 0.7) / 200 kohm = 0.147 mA (0.7 V is the VF figure above rounded up). 16 channels at +30 V push 2.1 mA into the analog 3.3 V rail, which the comparators' own 16 x 3.2 mA (DS p5) absorb. Each 100 kohm resistor sees about 13 V, 1.7 mW.
- **Without compensation** R1 || R2 = 66.7 kohm with about 5 pF of node capacitance gives a pole at 1 / (2 pi x 66.7 kohm x 5 pF) = 477 kHz, a 0.73 us rise time: unusable at 100 MS/s. A divider needs C1 = C2 / 2 (C1 across R1, C2 total at N). With C2 = 15 pF (parasitics plus an NP0 capacitor) C1 = 7.5 pF and the input sees C1 x C2 / (C1 + C2) = 5 pF. Placement tolerance of C2 decides the edge shape: trimming with footprints for two capacitor values on the first board, then simulation (*not done*).
- **Threshold chain:** V_th(probe) = 3 x V_DAC, V_DAC = code / 4096 x 2.5 V. Step 0.610 mV x 3 = 1.83 mV; full scale 7.498 V.
- **Second range, 0 to 25 V (decision 2026-12-10):** ratio 10:1 with the same 200 kohm series resistance (R1) and a shunt R2' of about 22.2 kohm: V_th = 10 x V_DAC, step 6.1 mV, full scale 24.99 V. R2' = R2 (100 kohm) in parallel with a 28.7 kohm resistor (E96, gives 22.3 kohm, ratio 9.97) per channel, so eight 28.7 kohm resistors (one per channel of the bank) go from node N to a common bank net, and that net is connected to probe ground by **one analog switch per bank, or a jumper** (part TBD, must stay within the 0 to 3.3 V node range; its on-resistance and leakage enter the ratio error). The range is set per bank, so the threshold DAC code of that bank is scaled by the firmware. Node N reaches 3.0 V at +30 V, below the 3.3 V clamp. The compensation capacitors C1 / C2 (calc below) are tuned for the 3:1 ratio; the 10:1 ratio needs C1 = C2 / 9 and an extra switched capacitor or a compromise, *not designed, not simulated*.
- **Error budget at the probe, worst case, 25 to 30 °C (R8):**

| Term | Source | At the DAC / comparator | At the probe (x 3) |
|---|---|---|---|
| DAC total unadjusted error, buffer off | DS STM32H723 p171: +-12 LSB | +-7.3 mV | +-22 mV |
| comparator input offset | DS TLV3502 p5: +-6.5 mV max | +-6.5 mV | +-19.5 mV |
| comparator hysteresis (half of 6 mV) | DS TLV3502 p5 | +-3 mV | +-9 mV |
| divider ratio, 3 resistors at 0.1% | calc: (1 + 2 x 1.001 / 0.999) = 3.004, +0.13% | | +-10 mV at 7.5 V |
| VREFBUF at 30 °C | DS STM32H723 p173: 2.4980 to 2.5035 V | -0.08% / +0.14% | -6 / +10.5 mV at 7.5 V |
| **Sum** | | | **about +-71 mV at 7.5 V, +-55 mV at 1.5 V; rounded to +-75 mV** |

VREFBUF temperature coefficient (VREFINT plus 100 ppm/°C) and resistor TCR are not in the sum; VREFINT drift was *not read*.
- Absolute maximum at the comparator input: (V-) - 0.3 V to (V+) + 0.3 V and 10 mA (DS TLV3502 p4); the clamps keep N within 0.7 V of the rails. The datasheet lists the common-mode range as (V-) - 0.2 V to (V+) - 0.2 V (p5); the design keeps N at 0 to 2.5 V.

### 3.3 Comparator timing (R6)
- tpd 4.5 ns typ, 6.4 ns max at 25 °C, 100 mV step, 20 mV overdrive (DS p6); 7.5 ns typ, 10 ns max at 5 mV overdrive. With a 3.3 V signal through the 1/3 divider the swing at N is 1.1 V, so overdrive is hundreds of mV, not 5 mV. Rise and fall delay skew 0.5 ns (p6).
- Channel-to-channel skew bound: 6.4 - 4.5 = 1.9 ns, below one sample period (10 ns). tpd versus temperature, supply and load (DS Figures 3 to 7) were *not read*; it is the first thing to check on the board.

### 3.4 Link rates (R13)
- 100BASE-TX: 100 Mbit/s / 8 = 12.5 MB/s. 33,554,432 B / 12.5 MB/s = 2.68 s, before TCP/IP overhead.
- STM32H723 FMC, synchronous, 3.3 V: FMC_CLK up to 137 MHz at 20 pF (DS p135); 16 bits at 100 MHz = 200 MB/s, far above the Ethernet rate, so Ethernet is the limit.
- LAN8720A: "the Ethernet component current is typically 41 mA in 100BASE-TX" (DS p53).

### 3.5 Panel
Header body 25.4 mm (+-0.4) wide, 5.0 mm (+-0.15) tall (DS 2541WR drawing). Two headers side by side need 2 x 27 = 54 mm of the 109 mm panel width; the rest is for LEDs and the label.

### 3.6 Power (R17)
| Load | Figure | Source |
|---|---|---|
| 16 comparators | 16 x 5 mA max x 3.3 V = 0.26 W | DS TLV3502 p5 (5 mA max per device, taken per channel to be safe) |
| SDRAM | 85 mA x 3.3 V = 0.28 W | DS W9825G6KH p14 |
| Ethernet PHY | 41 mA x 3.3 V = 0.14 W | DS LAN8720A p53 |
| FPGA | 1.5 W | planning figure, **not verified** (needs the Lattice power estimator after synthesis) |
| STM32H723 at 550 MHz | 0.5 W | planning figure, **not verified** (DS Table 20 not read) |
| flash, EEPROM, oscillator, LEDs | 0.1 W | planning figure, not verified |
| **Load total** | **2.78 W** | |
| 3.3 V / 2.5 V / 1.1 V bucks | efficiency 0.85 assumed | not verified |
| SKM10C-12 | efficiency 89% typ at full load, 15 mA no-load input current at 48 V | DS p2; efficiency at 3 W load (33% of rating) is lower, *not read* |
| bus side (ISO1042 side 2, ISO7741, buck) | about 0.6 W | planning figure, not verified |
| **From the 48 V bus** | 2.78 / 0.85 / 0.89 + 0.6 = **about 4.3 W** | calc |

### Open questions
1. Link choice (option A to D) and who needs USB: A is the baseline; ask whether a PC without a switch nearby is a use case.
2. Gigabit (option C) or the 2 x slower option B for a cheaper first board.
3. Is a 1-unit board of 100 x 120 mm feasible with the 30 A busbar and four face switches? Run it in module_housing before placement.
4. Threshold range: decided 2026-12-10: a second range 0 to 25 V per bank for 12 V and 24 V logic (3.2). Open: the switch part and the compensation of the second ratio.
5. Do the probes need a ground lead per signal (current plan: 12 ground pins on each header) or is a pod ground enough?
6. Power classes and the budget handshake are not defined in the interface (IF 7).
7. One shared bus block: who designs it, and when. This module cannot be placed without it.

### Layout rules (for the schematic stage)
- Each pod's 8 comparators, dividers and clamps sit in one block near the header, with the comparator ground returned to probe ground at one point.
- The threshold nodes get a 100 nF capacitor at the comparators, not at the DAC; the VREF+ pin has the 1 uF (0.5 to 1.5 uF, DS H723 p173) capacitor.
- Route comparator outputs to the FPGA with equal length (target +-5 mm, tgt) over an unbroken ground plane; the SDRAM bus follows the usual 166 MHz rules (length match within 10 mm, tgt).
- BGA 0.8 mm pitch, ECP5 caBGA-256: check JLC via-in-pad / dog-bone rules before the stack-up (the same open item as in oscilloscope.md).
- Barrier: >= 2.5 mm creepage between bus side and probe side, no copper under ISO1042, ISO7741 and the SKM10C-12 body, test pads on both sides of the barrier.

## Status (`2026-12-10`)

Done:
- [x] Requirements, architecture and envelope for interface v0.2 written (this file)
- [x] BOM v0 checked on the JLCPCB API (`2026-12-10`), stock and price per line, alternatives listed
- [x] 22 datasheets in `datasheets/` (15 downloaded, 7 copied from the multimeter and oscilloscope folders), all verified as PDF
- [x] KiCad project skeleton (empty schematic and PCB)

Next:
- [x] Second threshold range 0 to 25 V per bank decided (`2026-12-10`, question 4)
- [ ] Decide the link option (open question 1); choose the range switch part
- [ ] Pre-schematic simulation: compensated divider and comparator step response (ngspice), Monte Carlo on the threshold error budget
- [ ] FPGA proof: SDRAM writer at 100 MS/s x 16 bit with refresh, in simulation (Yosys + nextpnr-ecp5 for timing), before any PCB
- [ ] Face / bus block (shared) specified and designed once for all modules
- [ ] Hierarchical schematic sheets (`inputs_pod`, `fpga_sdram`, `mcu_ethernet`, `power_iso`, `bus_face`, `front_panel`)
- [ ] Enclosure fit in module_housing (1 unit) before placement
- [ ] libsigrok driver design

## Schematic
`logic_analyzer.kicad_sch` (empty)

## Software
`code.md`

## Tests

1. **During layout:** ERC 0 errors (`kicad-cli sch erc`); netlist diffed after every edit; DRC 0 errors, unconnected items only while routing is unfinished; creepage >= 2.5 mm checked across the barrier; comparator output length differences <= 5 mm; BGA fan-out checked against the JLC rules; module board outline checked in module_housing.
2. **Bring-up, safety first:**
   - Ohmmeter bus rail to ground, probe ground to bus ground, before any power.
   - **Isolation (R19):** insulation resistance between bus GND and probe GND, 500 VDC, **> 100 Mohm** (the SKM10C-12 figure, DS p3); the 1.5 kVDC / 1 minute figure belongs to the DC-DC (manufacturer rating, DS p3) and is not repeated on the board; the board is tested at 500 VDC only.
   - First power from a current-limited 48 V supply (100 mA limit): input current at idle against the estimate (R17), then each rail.
   - **Input limit (R11):** each channel in turn at +30 V and -30 V from a current-limited supply through 100 ohm; measure the clamp current (expect 0.13 and 0.147 mA in the 3:1 range), the 3.3 V analog rail rise, and the channel working again afterwards; repeat in the 0 to 25 V range (expect no clamp current at +30 V).
   - **ESTOP# (R20):** pull ESTOP# low with the module armed and a trigger pattern met: TRIG out must stay high-impedance on a scope; release and see it work again.
3. **Measurement against the calculation:**
   - Threshold: for 10 codes from 0.5 V to 7 V, measure the threshold at the probe with the multimeter module and compare with R8 (+-75 mV), before and after calibration.
   - **Second range (R7):** per bank in the 0 to 25 V range, for 10 codes from 2 V to 24 V measure the threshold at the probe with the multimeter module; a 12 V and a 24 V square wave on all channels of the bank captured with correct period; both banks set to different ranges at the same time, with no interaction.
   - Rate: 10 MHz and 25 MHz square waves from the signal generator on all 16 channels, all captured at 100 MS/s with correct period (R2, R4); then a 16-bit counter pattern for 16,777,216 samples with no missing or doubled code (R3, SDRAM bandwidth of 3.1).
   - Skew: one square wave on all 16 inputs through equal leads, measure the edge position spread against the 1.9 ns bound (R6).
   - Divider compensation: step response at 3.3 V, rise time and overshoot at the comparator input against R10.
   - Dump time of a full 32 MiB capture over Ethernet against 2.68 s plus overhead (R13).
   - Protocol decode: I2C 400 kHz, SPI 10 MHz, UART 115200 and CAN 1 Mbit/s from a test board, decoded in PulseView (R14).
   - Power: bus input power in the idle, armed and capturing states against the 4.3 W estimate and the 3 W idle limit (R17).

## Resources
- Datasheets: `datasheets/`. Downloaded from the JLCPCB signed data-manual links on `2026-12-10`: LFE5U-25F, W9825G6KH-6, STM32H723ZGT6, TLV3502AIDR, MX3502S, LAN8720AI-CP-TR, W25Q128JVSIQ, SKM10C-12, URB4812YMD-10WR3, HR911105A, W5500, 2541WR-2x10P, ISO1042DWR, MP9486GN-Z, TCAN1462. Copied from the multimeter and oscilloscope folders: ISO7741FDWR, M24C64-RMN6TP, BAV99, XXCEELNANF-25MHZ, HoAR0603-100KR-0.1%-TCR25, TPS563201DDCR, O93225100MEDA4SI-13. **Not downloaded:** TPS2490, ADuM3165, USB3320C, 74LVC1G07, LM5069.
- `HR911105A.pdf` and `URB4812YMD-10WR3.pdf` have a garbled or non-English text layer, their numbers were not read.
- sigrok: https://sigrok.org/wiki/Openbench_Logic_Sniffer and https://sigrok.org/wiki/Protocol_decoders (read `2026-12-10`)
- Lattice ECP5 and ECP5-5G family data sheet (FPGA-DS-02012) in `datasheets/LFE5U-25F-7BG256I.pdf`
- Interface: [MODULE_INTERFACE.md](../MODULE_INTERFACE.md) v0.2, [MODULE_GUIDE.md](../MODULE_GUIDE.md), housing model [module_housing/](../module_housing/README.md)
- Same FPGA, SDRAM, oscillator and flash as [oscilloscope](../oscilloscope/oscilloscope.md); the two modules may share a gateware base.

## KiCad libraries
- `lib/logic_analyzer.kicad_sym` + `lib/logic_analyzer.pretty` (empty), registered in `sym-lib-table` / `fp-lib-table`
- To fill with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/logic_analyzer --project-relative`, then check every symbol pin and footprint against the datasheet
