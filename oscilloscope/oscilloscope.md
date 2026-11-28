# Oscilloscope

Author: Stefan Jipa

## Goal
A serious 2-channel digital storage & mixed-signal bench oscilloscope (`50–100 MHz` class, `500 MSPS/ch` dual or `1 GSPS` single-channel, plus `8-channel` logic analyzer and `EXT TRIG`) built into the shared bench instrument enclosure family.

## Requirements
- **Analog channels:** `2` BNC channels (`CH1`, `CH2`) + `1` `EXT TRIG` BNC + front `1 kHz / 3.3 V` probe compensation square-wave loop, decided `2026-11-19`
- **Bandwidth & sample rate:** `50–100 MHz` analog bandwidth target (`100 MHz` front-end with `20 MHz` selectable BW limit in VGA), `500 MSPS/ch` dual-channel / `1 GSPS` single-channel via `HMCAD1511` (`8-bit`, interleaved 4-core), decided `2026-11-19`
- **Vertical & input specs:** `1 MΩ // ~15 pF` standard scope input, `1 mV/div – 10 V/div`, `AC / DC / GND` coupling relays, compensated `1x / 10x / 100x` front-end attenuators, `±40 V` continuous / `±300 V` transient CAT I/II clamped input protection
- **Mixed-Signal (MSO):** `8-channel` digital logic analyzer on a front `2×5` `2.54 mm` header (`1.8 V – 5.0 V` level-translated into FPGA, time-correlated with analog waveforms), decided `2026-11-19`
- **Deep capture memory:** `256 Mbit` (`32 MB`) external SDRAM (`W9825G6KH-6`) attached to Lattice ECP5 FPGA for deep single-shot captures & fast hardware triggering
- **Open-source FPGA toolchain:** Lattice ECP5 (`LFE5U-25F-7BG256I`, supported end-to-end by **Yosys + nextpnr-ecp5**)
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 F` backplane, `2026-11-28`, see `../FRAME.md`):** draws up to **`30 W`** from `+48 V` via a Mean Well `SKM30C-12` (`48 V → 12 V`, 30 W) — BNC shells are earth-referenced to frame PE, same as commercial bench scopes (no isolated DC-DC needed). No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `28 HP` (`141.9 mm` wide)** black anodized aluminum front panel (cyan accent ring/strip), top row of the 2-tier 19" subrack
  - **2-PCB modular split:** `Front Panel` UI PCB + **`100 × 160 mm` Eurocard `Mainboard`** (4-layer controlled-impedance RF/LVDS stackup) with rear `DIN 41612 type F` connector (`Harting 09061486901`; `+48 V`, `+5 V_SB`, `USB 2.0`, `I²C` slot EEPROM, `TRIG_A/B`, `REF10M` LVDS, `PPS`, `ESTOP#`). High-frequency `CH1 / CH2 / EXT TRIG` BNCs solder directly onto the Mainboard and protrude through the bottom row of the front panel.
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** driven over `8-bit` 8080 parallel FMC/GPIO from `STM32H743` for smooth `60 FPS` waveform rendering + `3× EC11` encoders (`CH1`, `CH2`, `Timebase/Trigger`) + `8` tactile keys
- **Calibration & slot ID from day one:** `M24C64` calibration EEPROM storing per-range DC offset, gain, attenuator trim, and `HMCAD1511` interleave calibration + `M24C64` slot ID EEPROM on `+5 V_SB`
- **Host connectivity (backplane USB + `lab_hub`):** USB 2.0 (`USBTMC` + `CDC-ACM`, `SCPI` + live `JSON`/`CSV`) routes directly over `DIN 41612 F` to `lab_hub` (plus `TRIG_A/B` and `10 MHz` LVDS reference); optional isolated USB-C (`ADuM3160` + `B0505S`) for standalone sleeve use.

## Architecture

```
BNC CH1/CH2 ─► Relay AC/DC (G6K) ─► Relay 10x/100x Atten (G6K) ─► BAV99 Clamp
   ─► ADA4817-1 (1 GHz FET Buffer) ─► LMH6518 (900 MHz SPI VGA + 20/100M BW)
   ─► THS4551 (150 MHz FDA) ──► HMCAD1511 (500 MSPS×2 / 1 GSPS×1, 8-bit LVDS)
                                      │ (8-lane DDR LVDS + LCLK/FCLK)
EXT TRIG BNC ─► TLV3501 (4.5 ns) ─────┼──► Lattice ECP5 (LFE5U-25F-7BG256I) ◄─ 100 MHz Osc
MSO 8-ch 2x5 ─► SN74LVC8T245 ─────────┘       ├── W9825G6KH-6 (32 MB SDRAM)
                                              ├── W25Q128 (Bitstream Flash)
                                              └── 16-bit FMC ──► STM32H743VIT6 (480 MHz)
                                                                    ├── 2x15 header ─► ST7796S 3.5" + 3x EC11 + 8 keys
                                                                    ├── I2C ─► M24C64 (Cal EEPROM) + DAC (Offset)
                                                                    └── USB FS ─► ADuM3160 + B0505S ─► USB-C (USBTMC)

DIN 41612 F Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/10MHz/ESTOP#)
   ├──► Slot ID EEPROM (M24C64 on +5 V_SB) + REF10M/TRIG_A/B ──► ECP5
   └──► Mean Well SKM30C-12 (48 V → 12 V, 30 W; BNC shells PE-referenced)
           ├──► TPS54331 (5.0 V D) ─► TPS563201 ×3 (3.3 V D + ESP32-S3, 1.8 V ADC/IO, 1.1 V ECP5 Core)
           └──► TPS65131 (±6.0 V) ─► TPS7A4701 (+5.0 V A) & TPS7A3301 (-5.0 V A) + LP5907 (3.3 V A)
```

- **Why `HMCAD1511` + `LFE5U-25F` instead of `STM32H743` internal ADCs or `AD9288-80`:** `STM32H743` internal ADCs cap at `~7.2 MSPS` interleaved (`~2 MHz` practical BW). `AD9288-80` tops at `80 MSPS/ch`, whereas `HMCAD1511` (`$26.41`, `100` stock) gives **`500 MSPS/ch` in 2-ch mode (`1 GSPS` in 1-ch mode)** and is the exact ADC family used in commercial `100 MHz` scopes (Rigol DS1054Z class). `LFE5U-25F-7BG256I` (`-7` speed grade) supports `800 Mbps` DDR LVDS per pin, handles `HMCAD1511` at `250–400 MSPS/ch` cleanly, has `1 Mb` block RAM + `32 MB` SDRAM interface, and compiles with 100% open-source `Yosys + nextpnr-ecp5`.
- **Why `ADA4817-1` + `LMH6518` + `THS4551`:** oscilloscope front-ends need `~1 TΩ / 1.5 pF` input impedance (`ADA4817-1`, `1 GHz` FET-input op-amp) so the `1 MΩ` divider works from DC to `100 MHz`; `LMH6518` provides SPI-controlled `-2 dB` steps + hardware `20 MHz / 100 MHz` anti-aliasing filters in one chip; `THS4551` drives the differential `1.8 V` `HMCAD1511` input cleanly.
- **Why `TPS7A4701` & `TPS7A3301` (`±5 V`) behind `TPS65131`:** switching boost-inverter rails carry `20–50 mVpp` ripple that shows up directly on `1 mV/div` scope traces. Ultra-low-noise LDOs (`~4 µVrms`) drop the front-end noise floor below `0.5 LSB`.
- **Power budget (`../FRAME.md`):** **`30 W` max** from `+48 V` backplane (`~12–15 W` typical: `HMCAD1511` `~0.6 W`, `LFE5U-25F` `~1.0 W`, `2× AFE` `~1.5 W`, `STM32H743` `~0.8 W`, `ST7796S` backlight `~0.6 W`, `ESP32-S3`, relays, SDRAM).

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`28 HP` (`141.9 mm` wide)** Eurocard plug-in module in the top row of the 19" desktop mainframe. Bottom-to-top frame airflow.
- **Front Panel (`3U × 28 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT (`ST7796S`) top-left, `3× EC11` encoders (cyan accent rings) + `8` tactile keys + `2×5` MSO header + `1 kHz` probe comp lug; bottom row exposes `3× KH-BNC50-3511` (`CH1`, `CH2`, `EXT TRIG`) mounted directly on the Mainboard.
- **Mainboard PCB (`100 × 160 mm` Eurocard, 4-layer controlled impedance):** front edge holds shielded AFE cans (`CH1`, `CH2`, `EXT TRIG`); center holds `HMCAD1511`, `LFE5U-25F`, `W9825G6KH-6`, `STM32H743`; rear edge holds `DIN 41612 type F` backplane connector (`Harting 09061486901`), Mean Well `SKM30C-12` (`48 V → 12 V`, 30 W), and `M24C64` slot ID EEPROM.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9).

### Analog Front-End & Digitizer
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 50 Ω PCB BNC | **KH-BNC50-3511** | C2837587 | THT RA | 10423 | $0.94 | 3 | extended |
| signal relays | **G6K-2F-Y-5V** | C2982926 | SMD 10×6.5 | 18749 | $1.12 | 4 | extended |
| 1 GHz FET buffer | **ADA4817-1ARDZ-R7** | C207502 | SOIC-8-EP | 13529 | $9.10 | 2 | extended |
| 900 MHz SPI VGA | **LMH6518SQ/NOPB** | C701921 | WQFN-16-EP | 33 | $18.90 | 2 | extended |
| 150 MHz FDA driver | **THS4551IRUNR** | C2060364 | QFN-10 (2×2) | 4498 | $4.76 | 2 | extended |
| 1 GSPS/500M×2 ADC | **HMCAD1511TR** | C661813 | QFN-48-EP | 100 | $26.41 | 1 | extended |
| EXT TRIG comparator | **TLV3501AIDR** | C43484 | SOP-8 | 4192 | $3.46 | 1 | extended |
| input clamp diodes | **BAV99,215** | C2500 | SOT-23 | 1622879 | $0.01 | 8 | **basic** |

### FPGA, Memory, MCU & Isolation
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| FPGA (open-source) | **LFE5U-25F-7BG256I** | C1550762 | CABGA-256 | 1083 | $24.05 | 1 | extended |
| 32 MB SDRAM | **W9825G6KH-6** | C62246 | TSOP-54 | 10199 | $5.36 | 1 | extended |
| bitstream Flash | **W25Q128JVSIQ** | C97521 | SOIC-8-208 | 72474 | $2.26 | 1 | **basic** |
| 100 MHz low-jitter osc | **O93225100MEDA4SI-13** | C496694 | SMD3225-4P | 1888 | $0.64 | 1 | extended |
| MCU (480 MHz) | **STM32H743VIT6TR** | C5271084 | LQFP-100 | 283 | $12.10 | 1 | extended |
| 25 MHz MCU crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| 8-ch MSO translator | **SN74LVC8T245PWR** | C27643 | TSSOP-24 | 62986 | $0.33 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB isolator | **ADUM3160BRWZ-RL** | C284149 | SOIC-16-300 | 7902 | $5.30 | 1 | extended |
| isolated 5 V DC-DC | **B0505S-1WR3** | C497204 | SIP | 34 | $1.02 | 1 | extended |
| USB-C connector | **TYPE-C-31-M-12** | C165948 | SMD | 501900 | $0.19 | 1 | extended |
| high-speed ESD | **TPD4E05U06DQAR** | C138714 | USON-10 | 15557 | $0.08 | 3 | extended |

### Power & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 12 V → 5 V buck | **TPS54331DR** | C9865 | SOIC-8 | 346905 | $0.29 | 1 | extended |
| 5 V → 3.3/1.8/1.1 V | **TPS563201DDCR** | C116592 | SOT-23-6 | 117588 | $0.07 | 3 | extended |
| ±6 V boost/inverter | **TPS65131RGER** | C87663 | QFN-24-EP | 88 | $3.49 | 1 | extended |
| +5 V low-noise LDO | **TPS7A4701RGWT** | C68214 | VQFN-20-EP | 67 | $6.50 | 1 | extended |
| −5 V low-noise LDO | **TPS7A3301RGWT** | C68215 | VQFN-20-EP | 101 | $7.46 | 1 | extended |
| 3.3 V analog LDO | **LP5907MFX-3.3** | C5370990 | SOT-23-5 | 176565 | $0.10 | 1 | extended |
| LED/relay shift reg | **74HC595D,118** | C5947 | SO-16 | 316854 | $0.10 | 1 | **basic** |
| Schottky protection | **SS14** | C2480 | SMA | 1240813 | $0.02 | 2 | **basic** |
| rotary encoders | **EC11E18244AU** | C202365 | THT | 3180 | $2.32 | 3 | extended |
| tact buttons | **K2-1102SP-A4SC-04** | C83916 | SMD 6×6 | 53969 | $0.06 | 8 | extended |
| TFT FPC connector | **FH12-40S-0.5SH(55)** | C202114 | 40P 0.5 mm | 11033 | $0.69 | 1 | extended |
| B2B header + socket | **2.54-2*15P** + **PM254-2-15-Z-8.5** | C5337168 / C2897416 | THT 2.54 mm | >1100 | $0.92/pair | 1 | extended |

### External / Mechanical (non-LCSC, checked `2026-11-28`)

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 48 V → 12 V DC-DC (30 W) | **Mean Well `SKM30C-12`** | TME (`2026-11-28`) | $39.11 | 1 | 36–75 V in, 12 V / 2.5 A out (in stock) |
| backplane connector (male) | **Harting `09061486901`** | TME (`2026-11-28`) | $5.60 | 1 | DIN 41612 Type F, 48-pin, 90° THT, 6 A/pin |
| slot ID EEPROM | **M24C64-RMN6TP** (`C79988`) | LCSC API (`2026-11-28`) | $0.17 | 1 | Non-isolated side on `+5 V_SB` (63k stock) |
| front panel (`3U × 28 HP`) | Black anodized 2 mm Al PCB | JLCPCB | ~$15 | 1 | *rough estimate, not price-checked* |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch, 8-bit 8080 mode |
| probes & EMI shields | `2× 100 MHz` P6100 1x/10x probes, AFE EMI tin shields | AliExpress / TME | ~$23 | 1 | Solder-on tin cans over AFE |

## Who solders what

### JLC (assembly — **Standard PCBA** for `0.8 mm` BGA `LFE5U-25F`) — ~12 extended types (~$36 fees + ~$17 Standard)
`LFE5U-25F-7BG256I`, `W9825G6KH-6`, `O93225100MEDA4SI-13`, `XXCEELNANF-25MHZ`, `ADA4817-1ARDZ-R7` (×2), `LMH6518SQ` (×2), `THS4551IRUNR` (×2), `HMCAD1511TR`, `TPS65131RGER`, `TPS7A4701RGWT`, `TPS7A3301RGWT`, `TPD4E05U06DQAR` (×3), plus `basic` (`W25Q128JVSIQ`, `74HC595D`, `BAV99`, `SS14`, passives including `C0G` front-end caps).

### Me (iron + flux)
| Part | Package | Difficulty |
|---|---|---|
| `STM32H743VIT6TR` | LQFP-100 0.5 mm | medium (drag solder + flux + wick) |
| `SN74LVC8T245PWR` | TSSOP-24 | medium |
| `ADUM3160` / `TLV3501` / `TPS54331` / `M24C64` | SOIC-16 / SOIC-8 | easy |
| `TPS563201` / `LP5907` / `G6K-2F-Y` | SOT-23-6 / SMD | easy |
| `FH12-40S-0.5SH(55)` / `TYPE-C-31-M-12` | 0.5 mm FPC / SMD | medium |
| `KH-BNC50-3511` / `B0505S` / `EC11` / B2B / MSO header | THT | easy |

## Cost estimate (`2026-11-28`, Open Lab Frame module, landed Romania)

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`; ECB `2026-11-27` `1 EUR = $1.0957`, `1 GBP = $1.312` for distributor conversions). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

*Note: priced at the old `168×125 mm` board; the `100×160 mm` Eurocard is smaller, re-quote TBD.*

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L controlled-impedance `0.8 mm` BGA) + 5× Front Panel (`168×72 mm`, 2L) | 48 | 234 |
| Standard PCBA setup + stencil + `0.8 mm` BGA surcharge (2 Mainboards) | 32 | 156 |
| Extended feeder loading (`~12` types × `$3`) | 36 | 176 |
| LCSC BOM (`~$176`/board + `5%` passives/attrition spares) × `2` boards | 370 | 1,806 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 35 | 171 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 13 | 63 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 118 | 576 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **681** | **3,323** |

### 2. External hardware, front panel & consumables (1 complete unit, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Mean Well `SKM30C-12` (`$39.11`, TME `2026-11-28`) + Harting `09061486901` DIN-F male (`$5.60`, TME) + `M24C64` (`$0.17`, LCSC) + `3.5"` `ST7796S` TFT (`~$7`) + `2× 100 MHz` P6100 probes (`~$8`) + AFE EMI tin shields (`~$15`, old $16 minus ~$1 simple C14) (net) | 75 | 366 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 16 | 78 |
| Romania VAT (`21%` on external hardware + shipping) | 19 | 93 |
| `3U × 28 HP` black anodized Al PCB front panel (JLCPCB, *rough estimate, not price-checked*, landed) | 15 | 73 |
| Coax/shielding tape, MSO header cable, solder/flux consumables (landed) | 16 | 78 |
| **Subtotal — External, front panel & consumables (1 unit landed)** | **141** | **688** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **822** | **751** | **4,011** | 1 working Open Lab Frame module + 1 spare assembled Mainboard, all taxes/customs/shipping included |
| **B. Worst-case / re-spin budget (`+25%`)** | **1,028** | **939** | **5,017** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* Section 1 is still priced at the old `168×125 mm` board (`100×160 mm` Eurocard is smaller, re-quote TBD). Highest BOM unit cost due to `HMCAD1511`, `LFE5U-25F`, `2× LMH6518`, `2× ADA4817`, and `STM32H743`. Exceeds €150 IOSS threshold → formal Romanian customs clearance + DHL/FedEx brokerage. Shared frame infrastructure is priced separately in `../FRAME.md`. Batching shared parts across the kit (Mean Well DC-DCs & Harting DIN-F from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** integrates an **`ESP32-S3-MINI-1`** (`LCSC: TBD`, rough estimate `+$4–$6` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out and shielded SPI/UART link to `STM32H743`) — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes **mDNS (`oscilloscope.local`)**, **`SCPI-over-TCP` (`:5025`)**, and binary **`WebSocket`** waveform/FFT streaming (`60 fps` decimated traces or full `32 MB` deep-memory dumps on demand) so any PC/tablet can inspect captures wirelessly. Includes a front-panel RF mute switch to keep the `1 mV/div` AFE noise floor clean during sensitive probing.
- **Smart Lab Hub (`lab_hub`) integration:** connects to `lab_hub` via isolated USB-C (USBTMC) or Wi-Fi LAN for cross-instrument workflows — e.g., automated Bode plots paired with `signal_generator`, or load-step transient capture triggered by `electronic_load` and `bench_psu`.
- **AI integration (`MCP` / automated debugging):** exposes typed **MCP** tools (`scope_configure_channel`, `scope_set_trigger`, `scope_capture_waveform`, `scope_measure_stats`, `scope_decode_protocol`, `scope_fft_peaks`) via PC bridge or `lab_hub`. An AI assistant can auto-set timebase/trigger, decode `SPI/I2C/UART/CAN` captures, flag ringing/ground-bounce/EMI spikes, and correlate them directly against schematic nets.

## Overkill Variant (Pro / High-Budget Spec)
For advanced hobbyists or university RF/high-speed labs willing to scale beyond the `~$822` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Channels & Bandwidth** | 2 analog ch (`100 MHz` BW) + 8-ch MSO | **4 analog ch (`500 MHz` BW)** with switchable `1 MΩ / 50 Ω` active termination + **16-ch MSO** (`500 MSPS`) |
| **ADC & Resolution** | `HMCAD1511` (`8-bit`, `1 GSPS` single / `500 MSPS` dual) | **`2× ADC12DJ3200`** or **`TI ADC12J1600`** (**`12-bit` hardware HD**, `2–4 GSPS` interleaved) for true low-noise FFT & power-integrity analysis |
| **FPGA & Memory** | Lattice ECP5 `LFE5U-25F` + `32 MB` SDRAM | **AMD/Xilinx Zynq UltraScale+ (`ZU3EG`)** or **Kintex-7** + **`2–4 GB` DDR4** (`> 100 Mpts` deep memory, hardware real-time FFT + persistence phosphor grading) |
| **Front-End & Shielding** | `ADA4817-1` + `LMH6518` on 4L FR4 | Custom **6–8L Rogers/Isola hybrid PCB**, CNC-milled RF shield cans per channel, **10 MHz OCXO** external ref in/out (`BNC`) |
| **Connectivity & UI** | `3.5"` non-touch TFT + isolated USB-C + Wi-Fi | `7"` `1024×600` capacitive IPS + **10 Gbps USB-C / 1 GbE LXI** + HDMI out + Wi-Fi 6 |
| **Est. Landed Prototype Cost** | `~$822` | **`~$2,800–$4,200`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **LVDS length matching:** route all `HMCAD1511` differential pairs (`D[0..7]±`, `LCLK±`, `FCLK±`) as `100 Ω` differential pairs matched within `±2 mm` directly to ECP5 LVDS banks over an unbroken GND plane.
- **AFE capacitance & impedance:** remove inner GND/power planes directly under the `1 MΩ` input node, `ADA4817-1` summing junction, and `G6K` relay pads to keep parasitic input capacitance `< 15 pF`.
- **EMI shielding:** surround `CH1`, `CH2`, and `EXT TRIG` AFE islands with grounded via fences and a solder-on sheet-metal shield can footprint.
- **BGA escape:** `LFE5U-25F-7BG256I` is `0.8 mm` pitch — verify JLC `4-layer` via-in-pad vs dog-bone rules (`0.2/0.4 mm` or `0.15/0.3 mm` micro-vias depending on JLC stackup).
- **Test pads:** `+12V_IN`, `+5V_D`, `+3V3_D`, `+1V8_ADC`, `+1V1_FPGA`, `+5V_A`, `-5V_A`, `CH1_VOUT_BUF`, `CH2_VOUT_BUF`, `HMCAD_CLK`, `FPGA_JTAG`, `STM_SWD`.

## Status (`2026-11-19`)

Done:
- [x] Requirements & architecture defined (`2ch + MSO + EXT TRIG`, `HMCAD1511` + `LFE5U-25F` + `STM32H743`)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`), soldering split and cost estimated
- [x] `35/35` datasheets saved in `datasheets/`
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Buy 3.5" `ST7796S` TFT, `SKM30C-12`, Harting `09061486901`, and probes; lock `3U × 28 HP` front-panel cutouts
- [ ] Prototype & verify ECP5 ↔ `HMCAD1511` LVDS timing in `Yosys + nextpnr-ecp5`
- [ ] Hierarchical schematic sheets (`mains_power`, `afe_ch` ×2, `adc_hmcad`, `fpga_ecp5_sdram`, `mcu_usb_iso`, `mso_trig`, `front_panel`)
- [ ] Verify EasyEDA QFN/BGA footprints (`HMCAD1511`, `LFE5U-25F`, `LMH6518`, `THS4551`) against `datasheets/`

## Schematic
`oscilloscope.kicad_sch`

## Software
`code.md`

## Tests

### Safety Wave 0 & Power Sequencing
1. **Frame PE & hot-plug check:** verify PE continuity from the anodized front panel and BNC shells to `DIN 41612 F` PE pin (`< 0.1 Ω`), verify slot ID `M24C64` reads on `+5 V_SB`, and confirm hot-plug inrush stays below the backplane slot eFuse trip limit.
2. Verify all power rails unloaded before inserting/flashing FPGA & H7: `+3V3_D`, `+1V8_ADC`, `+1V1_FPGA`, `+5V_A (±0.05 V)`, `-5V_A (±0.05 V)`.
3. Verify galvanic isolation across `ADuM3160` (`> 10 MΩ` DC between BNC shell / AGND and USB-C VBUS/GND).

### Front-End, Trigger & Bandwidth Calibration
1. Confirm `1 kHz / 3.3 V` probe compensation loop on both channels and adjust capacitive trimmers for flat square wave at `1x` and `10x`.
2. Feed `signal_generator` sine sweep (`100 kHz – 100 MHz`, `50 Ω` terminated) to measure `-3 dB` analog bandwidth (`20 MHz` BW filter ON vs full bandwidth).
3. Calibrate per-gain DC offset & gain factors across `LMH6518` steps + `HMCAD1511` 4-core interleave skew/gain; store into `M24C64`.

## Resources
- Datasheets: `datasheets/` (all 35 LCSC parts)
- ADI HMCAD1511: https://www.analog.com/en/products/hmcad1511.html
- TI LMH6518 + ADA4817 scope front-end app notes: https://www.ti.com/product/LMH6518
- Lattice ECP5 open-source toolchain (`Yosys` + `nextpnr-ecp5` + `prjtrellis`): https://github.com/YosysHQ/prjtrellis
- Repo: https://github.com/stefanVanadium/oscilloscope

## KiCad libraries
- `lib/oscilloscope.kicad_sym` + `lib/oscilloscope.pretty` + `lib/oscilloscope.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/oscilloscope --project-relative`
