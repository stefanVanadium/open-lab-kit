# Bench Power Supply

Author: Stefan Jipa

## Goal
A serious, low-ripple programmable lab bench power supply (`0–60 V / 0–10 A`, `350 W` max) plus a dedicated `140 W` USB-C PD 3.1 output, built into the shared bench instrument enclosure family with EEPROM calibration from day one.

## Requirements
- **Output range (main channel):** `0.00–60.00 V`, `0.000–10.000 A`, continuous power-limited to **`350 W`** (e.g., `60 V @ 5.8 A` or `35 V @ 10 A`), decided `2026-11-19`
- **Dedicated auxiliary output:** **USB-C PD 3.1 EPR up to `140 W` (`28 V / 5 A`, PPS)** on the front panel — folds the parked USB-PD decoy/source project into `bench_psu/` (`PROJECTS.md`), decided `2026-11-19`
- **Low-ripple architecture:** switching pre-regulator tracking `V_OUT + 2.0 V` followed by a linear MOSFET post-regulator (`<1 mVrms` target ripple, fast hardware CC/CV loop), decided `2026-11-19`
- **4-wire remote sense:** front `+S / -S` banana terminals (internally tied via `100 Ω` resistors to `+ / -` when unconnected)
- **Frame-powered (`+48 V` SELV + `+5 V_SB` via `DIN 41612 F` backplane, `2026-11-26`, see `../FRAME.md`):** replaces the per-module mains supply and inlet of the standalone design. Draws up to **`400 W`** from the frame's shared `+48 V` SELV bus through a **`~400 W` isolated `48 V → 48 V` DC-DC brick (Cosel `CHS4004848`, price-checked `2026-11-28`)** so main PSU outputs remain fully floating, plus an isolated `12 V` aux rail (Mean Well `SKM10C-12`) for fan/control. No `230 V` parts inside the module.
- **Open Lab Frame `3U Eurocard` module (`2026-11-26`, `../FRAME.md`):**
  - **`3U` (`128.4 mm` tall) × `21 HP` (`106.3 mm` wide)** black anodized aluminum front panel (yellow accent ring/strip), sliding into the bottom row of the 2-tier 19" subrack; optional 1-slot standalone sleeve with external `48 V` brick.
  - **2-PCB modular split:** `Front Panel` PCB behind the `21 HP` faceplate + **`100 × 160 mm` Eurocard `Mainboard`** with rear `DIN 41612 type F` connector (`+48 V`, `+5 V_SB`, `USB 2.0`, `I²C`, `TRIG_A/B`, `REF10M`, `PPS`, `ESTOP#`, `PWR_EN`). High-current `10 A` paths go directly from Mainboard lugs/busbars to the bottom-row front banana jacks.
  - **Shared display:** **3.5" 480×320 IPS TFT (`ST7796S`, non-touch)** + physical `EC11` rotary encoders (V & I) + tactile keys + physical Output ON/OFF toggle
- **Calibration, slot ID & PC control from day one:** `M24C64` calibration EEPROM on the floating MCU side, plus a non-isolated **`M24C64` slot ID EEPROM** on `+5 V_SB` (backplane `I²C`); galvanically isolated USB link (`ISO7741DWR` + `CH343P`) routed through the backplane to `lab_hub`.
- **Safety requirements (Safety Wave 0):**
  - `60 V` stays within the DC SELV touch-safe ceiling; **no `230 V` parts inside the module**
  - Per-slot hot-swap eFuse on backplane + hardware `ESTOP#` / `PWR_EN` from frame cut input power independently of firmware/AI
  - Hardware output relay disconnect (`HK4100F` / back-to-back FETs), reverse-polarity clamp diode (`SS510`), over-temperature foldback/cutoff via dual NTCs (`NCP18XH103F03RB`)
- **Host connectivity (backplane USB + `lab_hub`):** galvanically isolated USB 2.0 (`CH343P` + `ISO7741DWR`, `5 kVrms`, moved to the backplane interface) connects automatically to `lab_hub` over `DIN 41612 F` (exposing `SCPI` + live `JSON`/`CSV` readout and `TRIG_A/B` sync), with optional standalone USB-C when used in a 1-slot sleeve.

## Architecture

```
DIN 41612 F Backplane (+48 V SELV, +5 V_SB, USB/I2C/TRIG/ESTOP#)
   ├──► Slot ID EEPROM (M24C64, non-isolated on +5 V_SB) + ISO7741DWR (USB/TRIG barrier)
   ├──► Isolated 48 V → 48 V Brick (CHS4004848, 403 W) ──► FLOATING 48 V BUS
   │       ├──► LM5177 (4-switch buck-boost, 4x BSC070N10NS5, 0.8–62 V tracking)
   │       │       └──► Linear post-reg (2x IPP075N15N3G + OPA454 CV/CC loop)
   │       │               └──► 2x 10 mΩ Kelvin shunt (5 mΩ) ─► Relay ─► + / - / +S / -S
   │       └──► BQ25756 (4x BSC070N10NS5, 10 µH) ◄──► TPS26750 ──► Front USB-C PD 140 W
   └──► Isolated 48 V → 12 V Aux DC-DC (SKM10C-12, 10 W)
           ├──► 12 V PWM cooling fan (if needed beyond frame fan tray)
           └──► TPS54331 (5 V) ──┬──► AMS1117-3.3 (digital + TFT + ESP32-C6)
                                 └──► LP5907-3.3 (clean analog)

STM32G431CBT6 (Mainboard)
  ├── SPI1 ──► DAC80502 (16-bit V_SET, I_SET) + ADS1220 (24-bit V_SENSE / I_SENSE)
  ├── DAC/PWM ──► LM5177 ATRK (tracks V_OUT + 2.0 V)
  ├── I2C1 ──► M24C64 (EEPROM calibration) + TPS26750 (PD status/budget)
  ├── ADC ──► 3x NTC (heatsink, CHS4004848 brick, PD) +INA240A1 (fast current monitor)
  ├── 2x15 header ──► Front Panel (ST7796S 3.5" 8-bit 8080, 2x EC11, 6 keys, LEDs)
  └── USART ──► ISO7741DWR + B0505S-1WR3 ──► CH343P ──► Isolated USB-C (SCPI/logging)
```

- **Why isolated `48 V → 48 V` brick (Cosel `CHS4004848`, `403 W`) + `LM5177`:** the frame's shared `+48 V` bus is earthed (PELV), so `bench_psu` uses an isolated DC-DC brick to keep its output terminals fully floating (preventing ground loops with `electronic_load` or `oscilloscope`). **`LM5177`** (`3.5–60 V` rec., `85 V` abs max, `80.5 V` OVP2 ceiling) is a 4-switch buck-boost controller that bucks smoothly from `48 V` down to `3.3 V` **and** boosts seamlessly from `48 V` up to `62.0 V` so the linear stage keeps `~2.0 V` headroom even at `60.0 V` output.
- **Why `LM5177` + `2× IPP075N15N3G` linear post-regulator instead of pure switching:** pure buck-boost converters produce `15–40 mVpp` switching ripple and slow capacitive load overshoot. Tracking `V_PRE = V_OUT + 2.0 V` via `LM5177`'s `ATRK` pin caps linear pass dissipation at `~20 W` total (`10 W` per TO-220 MOSFET at `10 A`) while delivering `<1 mVrms` noise and sub-`50 µs` CC limiting.
- **Why `OPA454` (`100 V` op-amp) + `INA240A1` (`-4 V` to `+80 V` CM):** normal `36 V` op-amps fail on a `60 V` rail. `OPA454` handles `100 V` directly for the CV/CC gate drive and tracking offset, while `INA240A1` measures high-side current across `2× 10 mΩ` Kelvin shunts (`5 mΩ`, `0.5 W` at `10 A`) up to `80 V` common-mode with high PWM rejection.
- **Why `TPS26750` + `BQ25756` for the `140 W` USB-C PD output:** reused directly from `powerbank/`; TI's standalone PPS/EPR source control works natively with `BQ25756`, and swapping `TPN2R304PL` (`40 V`) for **`BSC070N10NS5`** (`100 V`, `7 mΩ`) lets `BQ25756` buck safely from the `48 V` main bus (note `BQ25756` is rated up to `70 V` abs max / `60 V` operating).
- **Power budget (`../FRAME.md`):** max **`400 W`** draw from the `+48 V` backplane (shared dynamically between `350 W` main output and `140 W` USB-C PD). Isolated `12 V` aux keeps MCU, TFT, Wi-Fi, and protection alive even during output short circuits.

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the bottom row of the 19" desktop mainframe (optional 1-slot standalone sleeve with external `48 V` brick). Bottom-to-top frame fan-tray airflow (supplemental local fan TBD in `ARCH:`).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `3.5"` `480×320` IPS TFT (`ST7796S`) top-left, dual `EC11` encoders (`V` and `I`, yellow accent rings) + `6` tactile keys (`ON/OFF`, `LOCK`, `PRESET 1–3`, `MENU`) + `USB-C PD 140 W` port; bottom row aligned with all frame modules: `4× 4 mm` banana sockets (`+OUT`, `-OUT`, `+SENSE`, `-SENSE` on `19.05 mm` pitch) wired directly to Mainboard copper lugs.
- **Mainboard PCB (`100 × 160 mm` Eurocard, 4-layer, 2 oz outer copper):** rear edge carries `DIN 41612 type F` connector + non-isolated `M24C64` slot EEPROM + `ISO7741DWR` barrier; center holds the `~400 W` isolated `48 V → 48 V` brick (Cosel `CHS4004848`), `LM5177`, `BQ25756`, and `2× IPP075N15N3G` on an extruded heatsink oriented for bottom-to-top airflow.

## Components (BOM v1)

JLC prices / stock checked on `2026-11-19` (qty 1–9). Extended parts incur ~$3 JLC setup fee per unique type assembled by JLC.

### Power & Regulation
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| pre-reg buck-boost | **LM5177DCPR** | C7425536 | HTSSOP-38 | 2564 | $6.38 | 1 | extended |
| buck-boost / PD FETs | **BSC070N10NS5** (100 V, 7 mΩ) | C534364 | TDSON-8 (5×6) | 20466 | $0.57 | 8 | extended |
| main inductor | **SER2915H-103KL** (10 µH, >20 A) | C19276042 | SMD 27.9×19.8 | 57 | $10.01 | 1 | extended |
| linear pass FETs | **IPP075N15N3G** (150 V) | C501517 | TO-220-3 | 13318 | $1.45 | 2 | extended |
| shunt (`5 mΩ` eff.) | **WSL2512R0100FEA** (10 mΩ, 1%) | C844901 | 2512 | 12818 | $0.36 | 2 | extended |
| USB-C PD 3.1 ctrl | **TPS26750SRSMR** | C42166327 | VQFN-32-EP | 74 | $3.38 | 1 | extended |
| USB-C PD buck-boost | **BQ25756RRVR** | C19272232 | VQFN-36 (5×6) | 3347 | $4.89 | 1 | extended |
| PD inductor | **TMPC1265HP-100MG-D** (10 µH) | C305223 | SMD 13.5×12.5 | 4597 | $0.72 | 1 | extended |
| PD input shunt | **LR2512-22R002F4** (2 mΩ) | C108929 | 2512 | 11634 | $0.13 | 1 | extended |
| PD out shunt | **LR2512-22R005F4** (5 mΩ) | C108931 | 2512 | 18806 | $0.13 | 1 | extended |
| PD VBUS TVS | **SMB15J28AX** | C3038081 | SMB | 1540 | $0.15 | 1 | extended |
| aux 48→5 V (backup) | **LMR36520ADDAR** | C2879422 | SO-8-EP | 2430 | $1.21 | 1 | extended |
| 12 V → 5 V buck | **TPS54331DR** | C9865 | SOIC-8 | 346905 | $0.29 | 1 | extended |
| 3.3 V digital LDO | **AMS1117-3.3** | C6186 | SOT-223 | 1337340 | $0.20 | 1 | **basic** |
| 3.3 V analog LDO | **LP5907MFX-3.3** | C5370990 | SOT-23-5 | 176565 | $0.10 | 1 | extended |
| reverse/clamp diode | **SS510** (100 V, 5 A) | C65010 | SMA | 227882 | $0.05 | 2 | extended |
| output relay | **HK4100F-DC5V-SHG** | C12072 | DIP | 29186 | $0.52 | 1 | extended |
| HV bulk caps | **NXA 100V 100µF** | C350115 | THT 10×20 | 1150 | $0.29 | 3 | extended |
| out bulk caps | **NXB 63V 470µF** | C165665 | THT 12.5×25 | 2196 | $0.49 | 2 | extended |

### Analog & Precision Loop
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| 100 V loop op-amp | **OPA454AIDDAR** | C50636 | SOIC-8-EP | 251 | $8.11 | 2 | extended |
| 16-bit dual DAC | **DAC80502DRXR** | C1880990 | WSON-10 (2.5×2.5) | 958 | $8.20 | 1 | extended |
| 80 V CM current amp | **INA240A1PWR** | C93965 | TSSOP-8 | 4043 | $3.17 | 1 | extended |
| 24-bit readback ADC | **ADS1220IPWR** | C48263 | TSSOP-16 | 13000 | $2.49 | 1 | extended |
| 2.5 V precision ref | **REF5025AIDR** | C11341 | SOIC-8 | 22708 | $0.91 | 1 | extended |
| NTC thermistor | **NCP18XH103F03RB** (10k) | C13564 | 0603 | 255884 | $0.05 | 3 | extended |

### Control, Isolation & UI
| What | Part | LCSC | Package | Stock | Price | Qty | Type |
|---|---|---|---|---|---|---|---|
| MCU | **STM32G431CBT6** | C529355 | LQFP-48 (7×7) | 5152 | $4.77 | 1 | extended |
| 25 MHz crystal | **XXCEELNANF-25MHZ** | C117869 | SMD3225-4P | 4002 | $0.15 | 1 | extended |
| cal EEPROM | **M24C64-RMN6TP** | C79988 | SOIC-8 | 92991 | $0.17 | 1 | extended |
| USB-UART | **CH343P** | C2846043 | TQFN-16-EP | 14736 | $1.00 | 1 | extended |
| digital isolator | **ISO7741DWR** | C571196 | SOIC-16-300mil | 11808 | $1.53 | 1 | extended |
| isolated 5 V DC-DC | **B0505S-1WR3** | C497204 | SIP | 34 | $1.02 | 1 | extended |
| USB-C SCPI port | **TYPE-C-31-M-12** | C165948 | SMD | 501900 | $0.19 | 1 | extended |
| USB-C PD out port | **TYPE-C-31-M-17** | C283540 | SMD (power-only) | 9423 | $0.20 | 1 | extended |
| USB ESD | **USBLC6-2SC6** | C7519 | SOT-23-6L | 30510 | $0.16 | 1 | extended |
| LED/IO expander | **74HC595D,118** | C5947 | SO-16 | 316854 | $0.10 | 1 | **basic** |
| glue diodes | **SS14 / B5819W / BAV99** | C2480 / C8598 / C2500 | SMA / SOD123 / SOT23 | >850k | $0.01–0.03 | 8 | **basic** |
| rotary encoders | **EC11E18244AU** | C202365 | THT | 3180 | $2.32 | 2 | extended |
| tact buttons | **K2-1102SP-A4SC-04** | C83916 | SMD 6×6 | 53969 | $0.06 | 6 | extended |
| TFT FPC connector | **FH12-40S-0.5SH(55)** | C202114 | 40P 0.5 mm | 11033 | $0.69 | 1 | extended |
| B2B header + socket | **2.54-2*15P** + **PM254-2-15-Z-8.5** | C5337168 / C2897416 | THT 2.54 mm | >1100 | $0.92/pair | 1 | extended |

### External / Mechanical (non-LCSC)

Open Lab Frame module (`../FRAME.md`): no mains parts in the module. Prices checked on `2026-11-28` unless the row says otherwise.

| What | Part | Source | Price | Qty | Notes |
|---|---|---|---|---|---|
| 48 V → 48 V isolated brick (403 W) | **Cosel `CHS4004848`** (quarter brick, `36–76 V` in, `2.25 kVAC`) | DigiKey UK, `2026-11-28` | £87.91 (~$115) | 1 | Floating output stage; stock was 2 on the day |
| 12 V aux isolated DC-DC (10 W) | **Mean Well `SKM10C-12`** (`36–75 V` in) | TME, `2026-11-28` | ~$17.69 | 1 | Fan / control rail |
| backplane connector | **Harting `09061486901`** (DIN 41612 type F, 48-pin, 6 A/contact, male, 90° THT) | TME, `2026-11-28` | €5.10 (~$5.60) | 1 | Mates with `09062486834` on the backplane (`../FRAME.md`) |
| slot ID EEPROM | **`M24C64-RMN6TP`** | LCSC `C79988`, `2026-11-28` | $0.17 | 1 | Non-isolated side, `+5 V_SB`; goes in the LCSC order |
| shared display | **3.5" 480×320 IPS TFT (`ST7796S`)** | AliExpress | ~$7 | 1 | Non-touch; price from the `2026-11-25` check |
| jacks / cooling | 4× banana jacks, 60 mm 12 V PWM fan, TO-220 heatsink | Local / TME | ~$13 | 1 | 19.05 mm jack spacing; `2026-11-25` price minus ~$1 for the removed mains inlet (a plain inlet is €0.99–1.50 at Farnell / TME, `2026-11-28`) |
| front panel | `3U 21 HP` black anodised aluminium panel (JLC aluminium PCB with cut-outs + legend, yellow accent) | JLC | ~$15 | 1 | *rough estimate, not price-checked* |

## Who solders what

Rule: JLC places only bottom-pad / fine-pitch leadless ICs (`QFN`/`DFN`/`WSON`/`HTSSOP-EP`/`SOIC-EP`) and power shunts, plus `basic` passives. Everything else is hand-soldered at home from the same LCSC order.

### JLC (assembly) — ~13 extended types (~$39 fees)
`LM5177DCPR`, `BSC070N10NS5` (×8), `SER2915H-103KL`, `OPA454AIDDAR` (×2), `DAC80502DRXR`, `WSL2512R0100FEA` (×2), `TPS26750SRSMR`, `BQ25756RRVR`, `TMPC1265HP-100MG-D`, `LR2512-22R002F4`, `LR2512-22R005F4`, `LMR36520ADDAR`, `CH343P`, plus `basic` passives (`AMS1117-3.3`, `74HC595D`, `SS14`, `B5819W`, `BAV99`, 0603/0805 R/C).

### Me (iron + flux)
| Part | Package | Difficulty |
|---|---|---|
| `STM32G431CBT6` | LQFP-48 0.5 mm | medium (drag solder + flux + wick) |
| `ADS1220IPWR` / `INA240A1PWR` | TSSOP-16 / TSSOP-8 | medium |
| `ISO7741DWR` / `TPS54331DR` / `REF5025` / `M24C64` | SOIC-16 / SOIC-8 | easy |
| `LP5907MFX-3.3` / `USBLC6` / `SMB15J28AX` / `SS510` | SOT-23 / SMB / SMA | easy |
| `FH12-40S-0.5SH(55)` | 0.5 mm 40P FPC | medium (Front Panel PCB) |
| `TYPE-C-31-M-12` / `M-17` | SMD + THT shell legs | medium |
| `IPP075N15N3G` / `HK4100F` / `B0505S` / caps / `EC11` / B2B | THT | easy (heavy iron for ground lugs) |

Order: JLC reflows Mainboard first → solder `STM32G431`, `ADS1220`, `INA240`, `ISO7741`, SOICs, USB-C, THT caps/relays, and `IPP075N15N3G` last on heatsink. Front Panel PCB can be hand-soldered completely (`FH12` FPC, `74HC595D`, tact switches, `EC11`, `2×15` header).

## Cost estimate (`2026-11-28`, Open Lab Frame module, full landed Romania budget)

> **Open Lab Frame module (`2026-11-28`, `../FRAME.md`):** the per-module mains supply, mains inlet and 3D-printed shell are gone. The module carries its own DC-DC converter, the DIN 41612 type F connector and a `3U` aluminium front panel. The shared `48 V` supply, backplane, eFuses and subracks are costed once, in `../FRAME.md`.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `2 oz` copper) + 5× Front Panel (`168×72 mm`, 2L) | 85 | 415 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`~13` types × `$3`) | 39 | 190 |
| LCSC BOM (`~$82`/board + `5%` passives/attrition spares) × `2` boards | 172 | 839 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 32 | 156 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 8 | 39 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 79 | 386 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **454** | **2,216** |

### 2. External hardware, front panel & consumables (1 module, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Cosel `CHS4004848` (`~$115`) + Mean Well `SKM10C-12` (`~$18`) + Harting DIN 41612 F `09061486901` (`~$6`) + `3.5"` `ST7796S` TFT (`~$7`) + `4×` banana jacks, `60 mm` PWM fan, TO-220 heatsink (`~$13`) (net) | 159 | 776 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 18 | 88 |
| Romania VAT (`21%` on external hardware + shipping) | 37 | 181 |
| `3U 21 HP` aluminium front panel (JLC aluminium PCB, cut-outs + legend), *rough estimate, not price-checked* | 15 | 73 |
| `12 AWG` silicone power wiring, M4 ring lugs, Al2O3/Sil-Pad insulators, solder/flux consumables (landed) | 18 | 88 |
| **Subtotal — External, front panel & consumables (1 module landed)** | **247** | **1,205** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **701** | **641** | **3,421** | 1 working module + 1 spare assembled Mainboard, aluminium front panel, all taxes/customs/shipping included; the frame is costed once in `../FRAME.md` |
| **B. Worst-case / re-spin budget (`+25%`)** | **876** | **801** | **4,276** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* `CHS4004848` is priced at DigiKey UK net, converted at `1 £ = $1.312` (ECB, `2026-11-27`). Section 1 still uses the PCB quote for the old `168×125 mm` board; the `100 × 160 mm` Eurocard is smaller, so it is conservative (re-quote TBD). Mainboard `2 oz` outer copper adds significant JLCPCB surcharge over standard `1 oz`. Order exceeds €150 IOSS threshold → formal Romanian customs clearance applies. Batching shared parts across the instrument/rework families (DC-DC converters and DIN 41612 connectors from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.

## Wireless, Lab Hub & AI Integration (`2026-11-26`)
- **Wireless PC connectivity (`Wi-Fi`):** adds a drop-in **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out and local bulk capacitance) and linked to `STM32G431` via a simple UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes zero-config **mDNS (`bench-psu.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live `V/I/W` streaming, and **`HTTP REST`** so any laptop/PC can read and control the supply wirelessly. Wi-Fi radio can be muted from the front panel during ultra-low-noise analog measurements.
- **Smart Lab Hub (`lab_hub`) integration:** plugs into the unified 10-instrument `lab_hub` over isolated USB-C or Wi-Fi LAN for synchronized multi-instrument benches (e.g., automated `I-V` sweeps coordinated with `electronic_load`, `multimeter`, and `oscilloscope`, with shared timestamps and soft-triggering).
- **AI integration (`MCP` / automated test):** exposes typed **Model Context Protocol (MCP)** tools (`psu_set_output`, `psu_set_limits`, `psu_read_telemetry`, `psu_run_ramp`, `psu_pd_status`) either directly on the host PC (via USB/Wi-Fi bridge) or centrally through `lab_hub`. An AI agent can bring up a DUT safely (current-limited ramp, anomaly detection, automatic shutdown on over-current, markdown lab report generation). **Hardware safety boundary:** AI commands can never bypass the hardware `OVP`/`OCP`/`OTP` latches or exceed front-panel hard ceiling limits; enabling output above `24 V` or `> 50 W` requires local arming (`Remote Arm` button).

## Overkill Variant (Pro / High-Budget Spec)
For advanced hobbyists, university R&D labs, or grant-funded showcase builds that want laboratory-grade performance beyond the `~$701` v1 budget:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Channels & Isolation** | Single `0–60 V / 10 A` (`350 W`) + `140 W` USB-C PD | **Dual independent galvanically isolated** `0–60 V / 10 A` channels (series `120 V` / parallel `20 A` tracking) + `0–6 V / 5 A` ultra-low-noise logic rail + `240 W` USB-C PD 3.1 EPR |
| **Noise & Ripple** | `< 1 mVrms` (`LM5177` + `2× IPP075N15N3G`) | **`< 100 µVrms`** (`< 1 mVpp`), dual-tracking synchronous pre-regulator (`LTC3895`) + active ripple canceller + `4× IXTK90N25L2` linear-rated MOSFETs |
| **Set / Readback Accuracy** | `DAC80502` (16-bit) + `ADS1220` + `REF5025` | **`DAC11001A`** (20-bit) + **`ADS1263`** (32-bit) + **`LTZ1000` / `ADR1399`** ovenized reference + **`0.01%` Vishay Foil** (`VHP100`) shunts (`< 5 ppm/°C`) |
| **Dynamic Response & Sinking** | Passive bleed only | **2-quadrant active sink** (`50 W` down-programmer) for fast falling edges (`< 50 µs` recovery) and battery-simulator mode (`0–5 Ω` programmable series resistance) |
| **Enclosure & UI** | `3U` aluminium front panel in the frame + `3.5"` non-touch TFT | CNC-milled anodized aluminum enclosure, `4.3"` high-contrast IPS + hardware LXI Gigabit Ethernet + PoE/Wi-Fi 6 + rear sense/trigger BNCs |
| **Est. Landed Prototype Cost** | `~$701` | **`~$1,600–$2,100`** *(rough estimate, not price-checked; parts/LCSC TBD)* |

## Design notes
- **`LM5177` `60 V` ceiling check:** `V(VOUT)` recommended max is `60.0 V` (`85 V` abs max, `OVP2` programmable up to `80.5 V`). Verify `V_PRE = 62.0 V` margin at `60.0 V` output during bring-up; clamp linear output max to `58.0–60.0 V` depending on `V_DS` saturation.
- **Kelvin sense everywhere:** route dedicated Kelvin pairs from the two parallel `10 mΩ` shunts directly to `INA240A1` and `ADS1220`; same for `LM5177` and `BQ25756` shunts.
- **Ground partitioning:** split high-current switching PGND (`CHS4004848` → `LM5177` → `BQ25756`) from quiet analog AGND (`DAC80502`, `ADS1220`, `REF5025`, `OPA454`), joined at a single star point at the output negative terminal / shunt cold side.
- **Front-panel high current:** `10 A` output wires/busbars bolt directly to M4 ring lugs on the Mainboard and pass straight to the front banana jacks; never route >`500 mA` through the `2×15` header.
- **EasyEDA footprint verification:** verify thermal pads and pin-1 orientation on `LM5177DCPR`, `TPS26750SRSMR`, `BQ25756RRVR`, `DAC80502DRXR`, and `BSC070N10NS5` against datasheets during schematic.
- **Test pads:** `V_48V_BUS`, `V_PRE`, `V_OUT`, `V_12V_AUX`, `V_5V`, `V_3V3_D`, `V_3V3_A`, `V_REF_2V5`, `DAC_VSET`, `DAC_ISET`, `ATRK`, `I2C1`, `SPI1`, `SWD`.

## Status (`2026-11-19`)

Done:
- [x] Shared bench instrument family standard locked (`185 × 88 mm` bezel, 2-PCB split, `3.5"` `480×320` IPS TFT, `M24C64`, isolated USB-C)
- [x] Requirements & v1 architecture defined (`0–60 V / 0–10 A` `350 W` + `140 W` USB-C PD 3.1 EPR)
- [x] BOM v1 verified live on JLCPCB/LCSC (`2026-11-19`), soldering split and cost estimated
- [x] `42/43` datasheets saved in `datasheets/` (`NXB63V470M` has no LCSC PDF)
- [x] KiCad library generated in `lib/` via `easyeda2kicad`

Next:
- [ ] Buy 3.5" `ST7796S` TFT module, `CHS4004848`, `SKM10C-12`, and banana jacks to lock the `21 HP` front-panel layout
- [ ] Safety Wave 0 checklist sign-off for `230 V AC` entry wiring & creepage
- [ ] Hierarchical schematic sheets (`mains_aux`, `prereg_lm5177`, `linear_post`, `usb_pd_140w`, `mcu_iso`, `front_panel`)
- [ ] Verify EasyEDA QFN/WSON footprints against `datasheets/`

## Schematic
`bench_psu.kicad_sch`

## Software
`code.md`

## Tests

### Safety Wave 0 & Mains Bring-up (before powering Mainboard)
1. **Frame PE & hot-plug check:** verify PE continuity from the anodized front panel / chassis rails to `DIN 41612 F` PE pin (`< 0.1 Ω`), verify slot ID `M24C64` reads on `+5 V_SB`, and confirm live hot-plug inrush stays below the backplane slot eFuse trip limit.
2. Hi-pot / visual creepage inspection (`>= 6.4 mm` between AC live/neutral and any low-voltage copper).
3. Power `CHS4004848` and `SKM10C-12` from a current-limited `48 V` bench supply (through a slot eFuse or a fuse), disconnected from the Mainboard; verify the floating `48.0 V` and `12.0 V` rails.

### Power Stage Bring-up & Calibration
1. Bring up `5 V` (`TPS54331`), `3.3 V` (`AMS1117`/`LP5907`), and `REF5025` (`2.5000 V ± 1 mV`); flash `STM32G431`.
2. Test `LM5177` open-loop tracking from `3.5 V` up to `62 V` into a light dummy resistor before enabling `IPP075N15N3G` linear loop.
3. Verify `CC` mode by shorting output at `0.5 A`, `2 A`, `10 A`; capture transient overshoot on `oscilloscope` (`< 20 mV` spike).
4. **EEPROM calibration (`5.5-digit multimeter`):** calibrate `DAC_VSET` (0.5 V, 5 V, 30 V, 58 V), `ADC_VSENSE`, `DAC_ISET` (0.1 A, 1 A, 5 A, 10 A across `electronic_load`), and `ADC_ISENSE`; commit struct + CRC32 to `M24C64`.
5. **USB-C PD 140 W check:** negotiate `5 V`, `9 V`, `20 V`, `PPS`, and `28 V / 5 A` (`140 W`) with a PD analyzer / laptop; verify `350 W` shared thermal/power foldback.

## Resources
- Datasheets: `datasheets/` (all chosen LCSC parts except `NXB63V470M`)
- TI LM5177 datasheet & tracking app notes: https://www.ti.com/product/LM5177
- TI TPS26750 + BQ25756 USB-C EPR reference: https://www.ti.com/product/TPS26750
- Cosel CHS400 series (`CHS4004848`): datasheet TBD, save to `datasheets/`
- Mean Well SKM10 series (`SKM10C-12`): https://www.meanwell.com/webapp/product/search.aspx?prod=SKM10
- Repo: https://github.com/stefanVanadium/bench-psu

## KiCad libraries
- `lib/bench_psu.kicad_sym` + `lib/bench_psu.pretty` + `lib/bench_psu.3dshapes`, registered in `sym-lib-table` / `fp-lib-table`
- Generated with `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/bench_psu --project-relative`
