# DDS Signal Generator

Author: Stefan Jipa

## Goal
A true **2-channel synchronous Arbitrary Waveform & Function Generator (AWG/DDS)** (`165 MSPS`, `14-bit` DAC per channel, sine up to `40 MHz`, `±10 Vpp` into `50 Ω` / `±20 Vpp` Hi-Z) with relay step attenuators and an integrated **`100 MHz` reciprocal frequency counter**, built into the shared bench instrument enclosure family.

## Requirements
- **2 synchronous channels (`CH1`, `CH2`):** phase-locked DDS/AWG generation (independent frequency/amplitude/offset/phase, `I/Q`, differential, or synchronized sweeps & `AM / FM / PM / FSK / Burst` modulation), decided `2026-11-19`
- **True AWG engine (`2026-11-19`):** Lattice ECP5 FPGA (`LFE5U-25F-7BG256I`, open-source `Yosys + nextpnr-ecp5`) driving **`2× DAC904E`** (`14-bit`, `165 MSPS` parallel DACs) from `32k × 14-bit` dual-port BRAM arbitrary LUTs + `100 MHz` low-jitter clock
- **Bandwidth & output stage:**
  - Sine `1 µHz – 40 MHz`, Square/Pulse `1 µHz – 25 MHz` (`< 4 ns` rise time), Ramp/Triangle/Arbitrary up to `10 MHz`
  - **`±10 Vpp` into `50 Ω`** (`±20 Vpp` into Hi-Z) with `±10 V` DC offset via `THS3091` (`±13.5 V` ultra-low-noise rails, `210 MHz`, `250 mA` output drive)
  - `G6K-2F-Y-5V` relay step attenuators (`0 dB / -20 dB`) + output enable relays (`CH1 OUT`, `CH2 OUT`)
- **Built-in `100 MHz` frequency counter:** dedicated front BNC → `TLV3501` (`4.5 ns` comparator) → FPGA reciprocal counter (`Hz`, period, duty cycle, pulse width)
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 M` backplane, `2026-11-26`, see `../FRAME.md`):** replaces the legacy `230 V` `2× Mean Well IRM-15-15` + IEC C14 inlet. Draws up to **`30 W`** from `+48 V` via a non-isolated `48 V → ±15 V` DC-DC (*TBD*, not price-checked) feeding `TPS7A4701`/`TPS7A3301` (`±13.5 V`) ultra-low-noise LDOs — BNC shells are earth-referenced to frame PE (no isolated DC-DC needed). No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `21 HP` (`106.3 mm` wide)** black anodized aluminum front panel (cyan accent ring/strip), top row of the 2-tier 19" subrack; `100 × 160 mm` Eurocard `Mainboard` + `DIN 41612 M` rear connector (`+48 V`, `+5 V_SB`, `USB 2.0`, `I²C` slot EEPROM, `TRIG_A/B`, `REF10M` LVDS, `PPS`, `ESTOP#`). All `3× BNCs` mount directly on Mainboard on the bottom row.
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** + `2× EC11` encoders + `8` tactile keys
- **Calibration, slot ID & arbitrary waveform upload:** `M24C64` calibration EEPROM + `M24C64` slot ID EEPROM on `+5 V_SB`
- **Host connectivity (backplane USB + `lab_hub`):** USB 2.0 (`USBTMC` + `CDC-ACM`, `SCPI` + binary `.arb` upload) routes over `DIN 41612 M` to `lab_hub` (plus `TRIG_A/B` and `10 MHz` LVDS reference); optional isolated USB-C (`ADuM3160` + `B0505S`) for standalone sleeve use.

## Architecture

```
DIN 41612 M Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/10MHz/ESTOP#)
  ├──► Slot ID EEPROM (M24C64 on +5 V_SB) + REF10M/TRIG_A/B ──► ECP5
  └──► Non-isolated 48 V → ±15 V DC-DC (~30 W, TBD; BNC shells PE-referenced)
          ├── (+15 V) ─► TPS7A4701 (+13.5V A) & TPS54331 (5V→3.3/1.8/1.1V + ESP32-S3)
          └── (-15 V) ─► TPS7A3301 (-13.5V A)

100 MHz Osc ─► LFE5U-25F-7BG256I (2x 32k×14b LUT + DDS NCO, PLL 165 MHz)
                 ├── 14-bit Bus CH1 ─► DAC904E ─► 7th-Ord LPF ─► THS4551 ─► THS3091 ─► Atten Relays ─► CH1 BNC (50Ω)
                 ├── 14-bit Bus CH2 ─► DAC904E ─► 7th-Ord LPF ─► THS4551 ─► THS3091 ─► Atten Relays ─► CH2 BNC (50Ω)
                 ├── EXT FREQ BNC ──► TLV3501 (4.5 ns) ──► FPGA Reciprocal Counter
                 └── 16-bit FMC ────► STM32H743VIT6
                                        ├── SPI ─► DAC80502 (CH1/CH2 Offset & Gain Trim)
                                        ├── I2C ─► M24C64 (Cal EEPROM)
                                        ├── 2x15 ─► ST7796S 3.5" + 2x EC11 + 8 keys
                                        └── ADuM3160 + B0505S ─► USB-C (SCPI + ARB Upload)
```

- **Why `LFE5U-25F` + `2× DAC904E` instead of `AD9834` or `AD9954`:** `AD9834` cannot generate true arbitrary waveforms, pulses with variable duty cycle, or `25 MHz` square waves; `AD9954` costs `>$50` per channel (`$100+` for 2 channels) and still lacks arbitrary LUTs. `LFE5U-25F` (`$24.05`) + `2× DAC904E` (`$6.02` each) gives true `14-bit` `165 MSPS` arbitrary waveforms on two phase-coherent channels, plus a `100 MHz` hardware frequency counter, while sharing the exact same `ECP5 + STM32H743` platform and open-source toolchain as `oscilloscope/`!
- **Why `THS3091` (`±13.5 V`) + `TPS7A4701`/`TPS7A3301`:** standard `5 V` op-amps clip at `±3 Vpp` (`±1.5 Vpp` into `50 Ω`). `THS3091` swings `±11.5 V` at `250 mA` (`±10 V` into `50 Ω` across a `50 Ω` back-termination resistor = `±20 Vpp` Hi-Z / `±10 Vpp` into `50 Ω` load) at `210 MHz` bandwidth, powered by `4 µVrms` LDOs filtering the `48 V → ±15 V` rail (*TBD*, `30 W` max, `../FRAME.md`).
- **Why `DAC80502` (`16-bit` dual):** injects clean DC offset (`-10 V` to `+10 V`) into `THS3091`'s summing node independently of the `DAC904E` AC waveform swing, keeping full `14-bit` dynamic range even for tiny `10 mVpp` waveforms riding on a `5 V` DC offset!

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the top row of the 19" desktop mainframe (`100 × 160 mm` Mainboard, rear `DIN 41612 M`, bottom-to-top airflow).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT top-left, `2× EC11` (cyan accent rings) + `8` keys (`CH1`, `CH2`, `WAVE`, `MOD`, `SWEEP`, `COUNTER`, `OUT1`, `OUT2`); bottom row exposes Mainboard `3× KH-BNC50-3511` (`CH1 OUT`, `CH2 OUT`, `FREQ IN`).

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### DDS/AWG Core & Output Stages
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| FPGA (open-source) | **LFE5U-25F-7BG256I** | C1550762 | CABGA-256 | 1083 | $24.05 | 1 | extended |
| bitstream Flash | **W25Q128JVSIQ** | C97521 | SOIC-8-208 | 72474 | $2.26 | 1 | **basic** |
| 100 MHz clock osc | **O93225100MEDA4SI-13** | C496694 | SMD3225-4P | 1888 | $0.64 | 1 | extended |
| 14-bit 165 MSPS DAC | **DAC904E/2K5** | C2679883 | TSSOP-28 | 46 | $6.02 | 2 | extended |
| diff-to-SE / filter drv | **THS4551IRUNR** | C2060364 | QFN-10 (2×2) | 4498 | $4.76 | 2 | extended |
| ±13.5 V 210M output amp | **THS3091DDAR** | C181226 | SOIC-8-EP | 625 | $11.29 | 2 | extended |
| 16-bit offset DAC | **DAC80502DRXR** | C1880990 | WSON-10 | 958 | $8.20 | 1 | extended |
| 2.5 V ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| attenuator / out relays | **G6K-2F-Y-5V** | C2982926 | SMD 10×6.5 | 18749 | $1.12 | 4 | extended |
| 0.1% TCR5 atten net | **HoAR0805-10KR-0.1%-TCR5** | C2912582 | 0805 | 17641 | $0.71 | 4 | extended |
| freq counter comp | **TLV3501AIDR** | C43484 | SOP-8 | 4192 | $3.46 | 1 | extended |
| 50 Ω PCB BNC | **KH-BNC50-3511** | C2837587 | THT RA | 10423 | $0.94 | 3 | extended |

### MCU, Power, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU (480 MHz) | **STM32H743VIT6TR** | C5271084 | LQFP-100 | 283 | $12.10 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB isolator + DC-DC | **ADUM3160BRWZ-RL** + **B0505S-1WR3** | C284149 / C497204 | SOIC-16 / SIP | >34 | $6.32 | 1 | extended |
| USB-C / ESD | **TYPE-C-31-M-12** + **TPD4E05U06DQAR** | C165948 / C138714 | SMD / USON-10 | >15k | $0.43 | 1+3 | extended |
| +13.5 V low-noise LDO | **TPS7A4701RGWT** | C68214 | VQFN-20-EP | 67 | $6.50 | 1 | extended |
| −13.5 V low-noise LDO | **TPS7A3301RGWT** | C68215 | VQFN-20-EP | 101 | $7.46 | 1 | extended |
| +15→5 V & 3.3/1.8/1.1 V | **TPS54331DR** + **TPS563201** (×3) + **LP5907** | C9865 / C116592 / C5370990 | SOIC / SOT23 | >117k | $0.60 | 5 | extended |
| aux iso / glue / NTC | **B1212S-2WR2**, **74HC595D**, **BAV99**, **SS14**, **NCP18XH103** | C2992388 / C5947 / C2500 / C2480 / C13564 | SIP / SO16 / 0603 | >568 | ~$2.40 | 10 | basic + ext |
| encoders / keys / display | **EC11E18244AU** (×2), **K2-1102SP** (×8), **FH12-40S**, **2×15** | C202365 / C83916 / C202114 / C5337168 | THT / SMD | >1100 | $6.73 | 1 set | extended |

### External / Mechanical (non-LCSC)

> **Legacy standalone v1 — superseded by `../FRAME.md` (`2026-11-26`):** Do not order the per-module `2× Mean Well IRM-15-15` or IEC C14 inlet below; replacement `DIN 41612 M` and non-isolated `48 V → ±15 V` DC-DC are *TBD*.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| ±15 V quiet supplies | **Mean Well IRM-15-15** | TME / DigiKey | ~$8 | 2 | Stacked as `+15 V` & `-15 V` |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch |
| cables / IEC C14 | BNC-BNC 50 Ω leads, IEC C14 fused/switched inlet | Local / TME | ~$12 | 1 | |

## Who solders what

### JLC (assembly — **Standard PCBA** for `0.8 mm` BGA `LFE5U-25F`) — ~11 extended types (~$33 fees + ~$17 Standard)
`LFE5U-25F-7BG256I`, `O93225100MEDA4SI-13`, `XXCEELNANF-25MHZ`, `THS4551IRUNR` (×2), `THS3091DDAR` (×2), `DAC80502DRXR`, `HoAR0805-10KR-0.1%-TCR5` (×4), `TPS7A4701RGWT`, `TPS7A3301RGWT`, `TPD4E05U06DQAR` (×3), `NCP18XH103F03RB`, plus `basic` (`W25Q128JVSIQ`, `74HC595D`, `BAV99`, `SS14`, passives + C0G filter caps).

### Me (iron + flux)
`STM32H743VIT6TR`, `DAC904E/2K5` (×2 TSSOP-28), `ADUM3160`, `TLV3501`, `REF5025`, `M24C64`, `TPS54331`, `TPS563201` (×3), `LP5907`, `G6K-2F-Y` (×4), `FH12-40S`, `KH-BNC50-3511` (×3), `B0505S`, `B1212S`, `EC11` (×2), `2×15` header.

## Cost estimate (`2026-11-25`, full landed Romania budget)

> **Open Lab Frame update (`2026-11-26`, `../FRAME.md`):** Per-module `2× Mean Well IRM-15-15` and IEC C14 inlet are removed in favor of the `3U Eurocard` `+48 V` backplane (`DIN 41612 M` + non-isolated `48 V → ±15 V` DC-DC, all *TBD*, not price-checked yet). The legacy standalone v1 table below is retained for reference until `FRAME.md` parts are price-checked on LCSC/TME.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L controlled-impedance `0.8 mm` BGA) + 5× Front Panel (`168×72 mm`, 2L) | 48 | 234 |
| Standard PCBA setup + stencil + `0.8 mm` BGA surcharge (2 Mainboards) | 32 | 156 |
| Extended feeder loading (`~11` types × `$3`) | 33 | 161 |
| LCSC BOM (`~$136`/board + `5%` passives/attrition spares) × `2` boards | 286 | 1,396 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 35 | 171 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 11 | 54 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 100 | 488 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **574** | **2,801** |

### 2. External hardware, enclosure & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| `2×` Mean Well `IRM-15-15` (`~$19`) + `3.5"` `ST7796S` TFT (`~$7`) + `2×` `50 Ω` BNC-BNC leads + IEC C14 (`~$13`) (net) | 39 | 190 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 12 | 59 |
| Standard `185×165×88 mm` PETG-CF/ASA 3D-printed shell + matte FR4 front/rear panels + M3 brass inserts/standoffs/feet (landed) | 28 | 137 |
| Shielded RF inductors for 7th-order `65 MHz` elliptic LPF, internal mains wiring, EMI shielding, solder/flux (landed) | 16 | 78 |
| **Subtotal — External, enclosure & consumables (1 unit landed)** | **111** | **542** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **685** | **626** | **3,343** | 1 working unit + 1 spare assembled Mainboard, 3D-printed shell, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **856** | **782** | **4,177** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |
| **C. Sheet-metal Al enclosure upgrade** | **750** | **685** | **3,660** | Scenario A + `~$65` (`~317 RON`) bent aluminum shell via JLCCNC (5-pc batch amortized, incl. `6%` Al duty + `21%` VAT) |

*Notes:* Standard PCBA required for `LFE5U-25F` `0.8 mm` BGA. JLC+LCSC batch (~$399 goods) exceeds €150 IOSS limit → formal Romanian customs clearance + DHL/FedEx brokerage included. Batching shared parts across the instrument/rework families (Mean Well PSUs from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** integrates an **`ESP32-S3-MINI-1`** (`LCSC: TBD`, rough estimate `+$4–$6` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out and shielded SPI/UART link to `STM32H743`) — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`signal-generator.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`HTTP REST`** for uploading custom arbitrary waveform `.csv`/`.npy` tables over Wi-Fi, and **`WebSocket`** live frequency-counter readout. Includes a front-panel RF mute switch to keep ultra-clean RF/audio phase-noise floors free of 2.4 GHz spurs.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C (USBTMC) or Wi-Fi LAN for synchronized stimulus-response measurements — e.g., automated Bode/FRA sweeps paired with `oscilloscope` or filter characterization with `multimeter`.
- **AI integration (`MCP` / automated stimulus):** exposes typed **MCP** tools (`siggen_set_waveform`, `siggen_upload_arb`, `siggen_configure_sweep`, `siggen_set_modulation`, `siggen_read_counter`, `siggen_output_enable`) via PC bridge or `lab_hub`. An AI agent can synthesize custom sensor/fault waveforms (e.g., noisy automotive cranking, CAN glitches, ECG/audio test bursts), upload them directly to the FPGA AWG memory, and run closed-loop Bode/THD sweeps with `oscilloscope`.

## Overkill Variant (Pro / High-Budget Spec)
For RF engineers, audio THD+N labs, or high-speed digital stimulus benches beyond the `~$685` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Sample Rate & Resolution** | `2× DAC904E` (`14-bit`, `165 MSPS`), `40 MHz` sine | **`2× AD9172` / `DAC38RF82`** (**`16-bit`, `1.2–2.5 GSPS`**) for `500 MHz` sine / `200 MHz` arbitrary waveforms with `-85 dBc` SFDR |
| **Clock & Phase Noise** | Local `25 MHz` crystal + FPGA PLL | **`10 MHz` ultra-low-phase-noise OCXO** (`< -160 dBc/Hz` floor) + **`LMX2594`** fractional-N synthesizer + rear `10 MHz` Ref In/Out BNCs |
| **Output Stage & Attenuation** | `THS3091` (`±10 Vpp` into `50 Ω`), `0/-20 dB` | Stepped **`0` to `-70 dB`** RF relay attenuator (`10 dB` steps) + dedicated ultra-low-distortion audio path (`OPA1612`, `< -115 dBc` THD+N) |
| **Arbitrary Memory & FPGA** | Lattice ECP5 `LFE5U-25F` | **Zynq-7020 / Kintex-7** + **`1 GB` DDR3** (`> 64 Mpts` deep arbitrary memory + hardware IQ/OFDM/chirp/PRBS modulator) |
| **Isolation & Interface** | `3.5"` TFT + isolated USB-C + Wi-Fi | Galvanically isolated **per-channel floating outputs**, `5"` IPS + LXI Gigabit Ethernet + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$685` | **`~$2,200–$3,400`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **`THS3091` thermal & load short protection:** `THS3091` feeds the BNC through a series `50 Ω` (`2× 100 Ω 1206` in parallel, `0.5 W` total) back-termination resistor, which inherently limits worst-case continuous short-circuit output current safely. Keep generous copper pour on `THS3091`'s SOIC-8-EP thermal pad (`-13.5 V` or GND per datasheet — verify `THS3091DDAR` PowerPAD potential in `datasheets/THS3091DDAR.pdf` before routing!).
- **7th-order elliptic reconstruction filter:** place tightly matched `C0G` capacitors (`1%`–`2%`) and shielded inductors right between `DAC904E` and `THS4551` (`~65 MHz` cutoff for `165 MSPS` clock) to eliminate Nyquist images cleanly.
- **Test pads:** `+15V`, `-15V`, `+13.5V_A`, `-13.5V_A`, `+3V3_D`, `+1V8`, `+1V1_FPGA`, `DAC904_CLK`, `CH1_FILT`, `CH2_FILT`, `TRIG_CMP_OUT`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`2ch 165 MSPS` AWG, `LFE5U-25F + DAC904E + THS3091`, `100 MHz` counter)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`)
- [x] `34/34` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Verify `THS3091DDAR` PowerPAD connection in `datasheets/THS3091DDAR.pdf` (`V-` vs isolated)
- [ ] Design & simulate 7th-order `65 MHz` elliptic LPF values
- [ ] Hierarchical schematic sheets (`mains_rails`, `fpga_ecp5`, `dac_lpf_out` ×2, `freq_counter`, `mcu_iso`, `front_panel`)

## Schematic
`signal_generator.kicad_sch`

## Software
`code.md`

## Tests
1. **Safety Wave 0 & hot-plug:** verify PE continuity from front panel and BNC shells to `DIN 41612 M` pin `P8` (`< 0.1 Ω`), verify slot ID `M24C64` reads on `+5 V_SB`, and confirm hot-plug inrush stays below the slot eFuse limit.
2. **Amplitude, flatness & SFDR (`oscilloscope`):** sweep `1 kHz` to `40 MHz` into a `50 Ω` termination; verify `0 dB` and `-20 dB` attenuators, `±10 V` offset range, and THD `< -55 dBc` at `1 MHz`.
3. **Frequency counter check:** verify `TLV3501` trigger threshold and reciprocal counter accuracy against a `10 MHz` / `100 MHz` reference oscillator; store clock ppm trim & per-channel gain/offset into `M24C64`.

## Resources
- Datasheets: `datasheets/` (all 34 LCSC parts)
- TI DAC904 & THS3091: https://www.ti.com/product/DAC904
- Repo: https://github.com/stefanVanadium/signal-generator

## KiCad libraries
- `lib/signal_generator.kicad_sym` + `lib/signal_generator.pretty` + `lib/signal_generator.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/signal_generator --project-relative`
