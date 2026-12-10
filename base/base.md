# Base module (power + hub)

Status: **pre-schematic draft, `2026-12-10`.** Written with an AI assistant from the datasheets in `datasheets/` and JLC/LCSC data read on `2026-12-10`. Nothing here has been built, simulated or measured. Whatever was not checked says "not verified". Stefan has not reviewed it yet.

## Goal
One module that does the two jobs of the old frame: it turns 230 V mains into the 48 V / 1 kW SELV bus of the Open Lab Kit ([MODULE_INTERFACE.md](../MODULE_INTERFACE.md) §4.5, §4.6), and it is the hub of the kit: CAN-FD bus master, power budget manager, E-stop owner, and the link to the PC (Ethernet, USB-C, Wi-Fi). Every kit has exactly one; a second one feeds a second segment of the chain.

Decision (2026-12-10): two variants of the module, same board and firmware. **Base EU:** 230 VAC, IEC C14 inlet. **Base US:** 115 VAC, IEC C20 inlet, with the budget cap of F1 (700 W below 180 VAC) applied by default, as the UHP-1000-48 derates below 180 VAC. The fan runs directly from the 48 V bus: 48 V fan, part TBD (no buck converter, nothing on `+12V-AUX`). Wi-Fi stays ESP32-C6-MINI-1U.

## Requirements

Source column: "DS" = datasheet in `datasheets/` (page of the PDF file), "calc" = calculation shown in Design notes, "IF" = MODULE_INTERFACE.md v0.2, "target" = our choice, not verified.

### Function and power

| # | Requirement | Source |
|---|---|---|
| F1 | Mains input `90–264 VAC`, `47–63 Hz`. Full `1000 W` only at `≥ 180 VAC`; at `90 VAC` the supply derates linearly to `70 %`. The budget cap is therefore `1000 W` at ≥ 180 VAC and `700 W` otherwise (setting on the front panel, default `700 W`) | UHP-1000 DS p2 (input range), p3 (static characteristic, value read from the graph) |
| F2 | Bus voltage `48.0 V` at the supply terminals, tolerance `±1 %` (supply). Ripple and noise at the supply `≤ 300 mVp-p` (measurement conditions of note 2 not read) | UHP-1000 DS p2 |
| F3 | Continuous bus current `21 A` (`1008 W`). Supply constant-current limit at `105–120 %` of rating (`22.1–25.2 A`); our hot-swap limit is a second line behind it: `55 mV / 2 mΩ = 27.5 A` typ (`24.3–30.8 A` over the controller tolerance), circuit breaker `105 mV` → `52 A` typ (`40–65 A`) | UHP DS p2; LM5069 DS p6 (VCL, VCB); calc 1 |
| F4 | Hot-swap output: current limit with fault timer, latch-off after a fault (LM5069-1), cleared only by the front RESET key. Bus closes only inside `42–56 V` (UVLO / OVLO dividers) | LM5069 DS p1 (-1 latches, -2 retries); window = target |
| F5 | Budget manager over CAN-FD: grants power classes, refuses a grant that takes the sum above the cap of F1, logs bus voltage and current at `≥ 10 Hz`. A module boots at `≤ 3 W` before it asks | IF §2, §4.5; 10 Hz = target |
| F6 | CAN-FD: `1 Mbit/s` arbitration, `5 Mbit/s` data, split `120 Ω` termination in the base module, unique 64-bit module ID, node ID assignment and directory for up to `18` nodes (IF §2 counts 18 slots including the base) | IF §4.4 |
| F7 | Ethernet `10/100` on RJ45 (RMII PHY). SCPI over TCP bridged to CAN-FD, one network instrument per module | IF §4.5; LAN8742A DS p1 |
| F8 | USB-C at `full speed 12 Mbit/s` (on-chip FS PHY of the STM32H723; high speed needs an external ULPI PHY, not planned), CDC-ACM SCPI | STM32H723 DS p2 (on-chip FS PHY), §3.43 |
| F9 | Wi-Fi: pre-certified module, u.FL lead to an RP-SMA bulkhead at the rear knockout, external antenna in the box. Wi-Fi carries control and slow data only | IF §3.4, §4.5 |
| F10 | One `48 V` face switch, `PRESENT` input and face PCB per coupling site: `8` sites on a 3-unit module (left, right, 3 top, 3 bottom) | IF §3.2, §4.2 |
| F11 | Logic stays alive when the E-stop is pressed or the bus output is open: it runs from the supply's `+12V-AUX` (not switched by remote ON/OFF), `0.5 A` max | UHP DS p6 (pin 5) |
| F12 | Width **3 units** (`329 × 230 × 89 mm` outer): the `240 × 115 × 41 mm` supply does not fit the 2 units written in IF §2 (see Architecture, Envelope) | UHP DS p2, p6; module_housing/housing.py (wall, gap) |

### Safety (Safety Wave 0, mains)

Decision (2026-12-10): requirements SW1–SW10 approved by the team. Values marked open inside them (fuse value, creepage and clearance, standard clauses and test currents, E-stop speed, OVLO level) stay open and are filled in before the schematic.

Each item has a test with the same number in Tests.

| # | Requirement | Source |
|---|---|---|
| SW1 | **Inlet:** IEC `C14` (EU variant, 230 V; the US variant uses `C20`, decision above) with integrated time-lag fuse and a double-pole switch, on the rear panel. The supply draws `5.3 A` at 230 VAC and `10.1 A` at 115 VAC (typ) with `40 A` cold-start inrush at 230 VAC: a C14 (10 A class, rating not verified in text) is not enough for a 115 V version, which needs C20 or a lower cap. Fuse value: **not chosen**, to be taken from the Mean Well installation notes (not read) | UHP DS p2 |
| SW2 | **Protective earth:** inlet earth → supply `FG` terminal (TB1 pin 3) → every conductive part a hand can reach, continuity `< 0.1 Ω` (value as in multimeter.md; the standard's clause and test current are **not verified**) | UHP DS p6 (TB1) |
| SW3 | **Mains wiring:** only between inlet, switch, fuse and TB1 of the supply (DECA T42-ES11-03); no mains trace on any board of the module; strain relief; creepage/clearance from mains conductors to anything else from the IEC 62368-1 table for `230 V` reinforced insulation: **value not looked up**, must be written down before the mechanical design | UHP DS p6 |
| SW4 | **SELV:** the bus never exceeds `60 VDC` (ES1 limit of IEC 62368-1, not verified in text). The supply allows `48–57.6 V` trim and its own OVP is `59–66 V`, which alone does not guarantee `< 60 V`, so the trimmer is set to `48.0 V` and sealed, and the LM5069 OVLO opens the bus at `56 V` (target) | UHP DS p2 (adjust range, OVP) |
| SW5 | **Insulation:** mains to bus: the supply's reinforced barrier, `3.75 kVAC` I/P–O/P, `2 kVAC` I/P–FG, `1.25 kVAC` O/P–FG. The module adds no second mains-to-SELV path | UHP DS p2 |
| SW6 | **Bonding:** `GND_BUS` is tied to PE at exactly one point, in this module, next to the supply `-V` / `FG` terminals; the `GND-AUX` pin (isolated from `-V` inside the supply) is tied to `GND_BUS` at the same point | IF §4.3; UHP DS p6 (pin 6 note) |
| SW7 | **E-stop, hardware only:** `22 mm` latching mushroom button with two NC contacts. Contact A pulls `ESTOP#` low (a broken wire counts as pressed). Contact B is in series with the supply's `Remote ON-OFF` loop (open = output off). `ESTOP#` low from any source also pulls `UVLO` of the LM5069 low (bus open). No MCU, no firmware in these paths. Reset needs the button released **and** the front RESET key | IF §4.6; UHP DS p5, p6; LM5069 DS p3 (UVLO pin can shut down) |
| SW8 | **E-stop speed:** bus current interrupted within `10 ms` of `ESTOP#` low (target; the LM5069 turn-off delay from UVLO low was **not extracted**, measure it) | target |
| SW9 | **Power-up state:** bus open and latch tripped until RESET; the supply's remote ON-OFF stays off until the MCU is running (the switch FET gate is low at reset) | calc: UHP DS p5 (open = OFF) |
| SW10 | **Thermal:** supply case temperature measured with an NTC near its `tc` point (UHP drawing p6); firmware derates the budget at `75 °C` and opens the bus at `85 °C` (targets), the datasheet limit for the case is `90 °C` at 100 % load | UHP DS p3 (tc axis), p6 |

## Architecture

```
230 V ──[IEC C14 + fuse + 2-pole switch]── L/N/PE ─► UHP-1000-48 (TB1)         mains side ends here
                                                        │ TB2/TB3: +V / -V  (21 A)        │ CN80: +12V-AUX (0.5 A), Remote ON-OFF, DC-OK
════════════════ SELV, PELV (GND_BUS bonded to PE at one point) ══════════════════════════════
 +V ─► TVS ─► [2 mΩ shunt] ─► 2× BSC070N10NS5 ─► +48V_BUS ─► 8 × face switch ─► 8 coupling sites
            LM5069-1 (limit, breaker, UVLO/OVLO window, fault timer, latch)           (PRESENT per site)
            INA240A1 (bus current) ─► ADC;   bus voltage divider ─► ADC
 E-stop button ── contact A ─► ESTOP# (open-drain, wired-OR through the chain) ─► LM5069 UVLO low
              └─ contact B ─► supply Remote ON-OFF loop (open = off)
 +12V-AUX ─► TPS54331 ─► 3V3 ─► STM32H723ZGT6 ─┬─ RMII ─► LAN8742AI ─► HR911105A RJ45
                                                ├─ USB FS ─► USB-C (USBLC6)
                                                ├─ UART/SPI ─► ESP32-C6-MINI-1U ─ u.FL ─► RP-SMA (rear)
                                                ├─ FDCAN1 ─► TCAN1462V ─► CMC ─► CANH/CANL on all sites
                                                ├─ I2C ─► M24C64 (module ID), NTCs (supply case, ambient)
                                                └─ GPIO ─► DC-OK in, remote ON-OFF FET, RESET key, status LEDs, fan
 +12V-AUX ─► TPS54331 ─► 5V (TCAN1462V VCC)
```

### Module interface side
- **Power:** `+48V_BUS` and `GND_BUS` to the face switches, 30 A copper (IF §4.2). The 48 V comes straight from a certified supply, whose barrier already isolates it from mains (SW5); so the base module has **no isolated DC-DC of its own**: the logic is fed from the supply's isolated `+12V-AUX`. This reads "48 V bus via isolated DC-DC" of the task as "isolation is in the supply"; the other modules keep their isolated bricks. Open question 1.
- **Data:** CAN-FD on `S1/S2` of every site, one transceiver, common-mode choke footprint, split termination. `S3 ESTOP#`, `S4 PRESENT` (per site, not bussed), `S5 TRIG` passed through, `S6 SGND`.
- **PC side:** RJ45, USB-C, Wi-Fi are on the rear panel, not on a face.
- The CAN-FD logic levels are 3.3 V: the plain `TCAN1462` (no VIO) has `VIH = 0.7 × VCC = 3.5 V` at 5 V (DS p8, electrical table; variants p3), above a 3.3 V MCU output, so the BOM uses the `V` variant with a `VIO` pin (`VIH = 0.7 × VIO`). IF §4.4 lists `C22445414` (non-V); that line needs a fix.

### Logic supply budget (from `+12V-AUX`, `0.5 A` max, `10.8–13.2 V`, UHP DS p6)

| Load | Current | Source |
|---|---|---|
| STM32H723 at `550 MHz`, all peripherals on, `TJ = 85 °C` | `0.36 A` at 3.3 V | STM32H723 DS Table 20 (Max column) |
| ESP32-C6 Wi-Fi TX peak (`802.11b @ 20.5 dBm`) | `0.382 A` at 3.3 V | ESP32-C6-MINI-1U DS p27, Table 6-4 |
| LAN8742A, `100BASE-TX` with traffic, with magnetics | `0.102 A` at 3.3 V | LAN8742A DS p105, Table 5-5 |
| TCAN1462, dominant, `RL = 50 Ω` | `0.08 A` max at 5 V | TCAN1462 DS p6 (supply current) |
| Sum 3.3 V rail | `0.844 A` ≈ `2.8 W` | |
| 5 V rail | `0.4 W` | |
| From `+12V-AUX` at `85 %` converter efficiency (**assumed**, TPS54331 curve not read) | `3.75 W` ≈ `0.35 A` at `10.8 V` worst case | calc 2 |

Margin to the `0.5 A` rating is about `30 %`. The fan is **not** on this rail (open question 3).

### Envelope (first-order check, not a CAD fit)
- Shell (module_housing/housing.py): outer `n × 110 − 1` × `230` × `89 mm`, wall `2.5 mm`, so inside `(n × 110 − 6)` × `225` × `84 mm`.
- **2 units:** inside `214 × 225 × 84`. The supply is `240 × 115 × 41 mm` (UHP DS p2, drawing p6, case 272A): `240 > 214` and `240 > 225`, so it fits in no orientation. The 1U Mean Well alternative with the same rating, `RSP-1000-48`, is larger (`295 × 127 × 41 mm`, RSP-1000 DS p2).
- **3 units:** inside `324 × 225 × 84`. The supply (240 along the width, 115 along the depth) leaves `84 mm` of width, `110 mm` of depth and `43 mm` of height. The coupling bosses of housing.py (`22.5 mm` deep, at `y = 125–195 mm` from the front) must be avoided, so the supply goes in the front `115 mm` of the depth and the E-stop, hub board, RJ45, USB-C and fan go in the `84 mm` strip beside it and behind it. Still to be done: put the supply into the CAD model.
- **Front panel:** 3 units = `329 × 89 mm`: E-stop (22 mm hole), RESET key, status LEDs (bus, E-stop, link). No display in this version.
- **Rear panel:** IEC inlet, RJ45, USB-C, RP-SMA knockout (same position as on every module, IF §3.4), fan exhaust. Positions in housing.py are for the 2-unit base variant and must be redone for 3 units.
- **Heat:** the supply loses `1000 W / 0.96 − 1000 W = 42 W` at full load (efficiency `96 %`, DS p2). It is rated `100 %` load only with conduction or forced-air cooling (`100 %` up to about `40–50 °C` ambient depending on line, `50 %` at `70 °C`; read from the DS p3 graphs); with convection cooling only `60–70 %`. Inside a closed module the rear fan must move air over the supply.

## Components (BOM v1, `2026-12-10`)

Prices and stock from the JLCPCB API `selectSmtComponentList` on `2026-12-10` (qty 1 price tier). Package / value checked against the search result, not only the first hit. Every part below has its datasheet in `datasheets/` except where noted.

| What | Part | LCSC | Package | Stock | Price (1) | Qty |
|---|---|---|---|---:|---:|---:|
| Hub MCU | **STM32H723ZGT6** | C730146 | LQFP-144 | 1 033 | $12.005 | 1 |
| Ethernet PHY (RMII) | **LAN8742AI-CZ-TR** | C621425 | VQFN-24-EP 4x4 | 12 280 | $1.4637 | 1 |
| RJ45 + magnetics + LEDs | **HR911105A (HanRun)** | C12074 | THT | 114 001 | $1.7139 | 1 |
| 25 MHz crystal (MCU HSE, PHY) | **XXCEELNANF-25MHZ** | C117869 | 3225-4P | 3 642 | $0.1489 | 2 |
| CAN-FD transceiver (VIO) | **TCAN1462VDRBRQ1** | C5215833 | VSON-8 3x3 | 5 957 | $1.9183 | 1 |
| CAN bus ESD | **PESD2CAN,215** | C75176 | SOT-23 | 33 368 | $0.0771 | 1 |
| CAN common-mode choke | **ACT45B-510-2P-TL003** | C76584 | SMD 4.5x3.2 | 31 927 | $0.5037 | 1 |
| Hot-swap controller (latch-off) | **LM5069MMX-1/NOPB** | C2653599 | VSSOP-10 | 3 209 | $8.1636 | 1 |
| Hot-swap MOSFET (2 in parallel, size TBD) | **BSC070N10NS5** | C534364 | TDSON-8 5x6 | 29 540 | $0.5512 | 2 |
| Bus shunt 2 mOhm 3 W 1 % | **HoLR2512-3W-2mR-1%** | C2844506 | 2512 | 2 521 | $0.0995 | 1 |
| Bus current monitor (G = 20) | **INA240A1PWR** | C93965 | TSSOP-8 | 11 659 | $3.1481 | 1 |
| Bus TVS 58 V | **SMDJ58A (BORN)** | C511915 | SMC | 1 948 | $0.2792 | 1 |
| Buck 12 V to 3.3 V / 5 V | **TPS54331DR** | C9865 | SOIC-8 | 448 852 | $0.283 | 2 |
| Wi-Fi module, u.FL | **ESP32-C6-MINI-1U-H4** | C20627095 | SMD 13.2x12.5 | 2 006 | $4.1195 | 1 |
| USB-C receptacle | **TYPE-C-31-M-12** | C165948 | SMD | 202 971 | $0.1868 | 1 |
| USB ESD | **USBLC6-2SC6** | C7519 | SOT-23-6 | 2 422 | $0.1731 | 1 |
| ID EEPROM (64-bit module ID) | **M24C64-RMN6TP** | C79988 | SOIC-8 | 364 867 | $0.1703 | 1 |
| NTC 10k (PSU case, ambient) | **NCP18XH103F03RB** | C13564 | 0603 | 324 251 | $0.036 | 2 |
| E-stop / remote ON-OFF switch FET | **AO3400A** | C20917 | SOT-23 | 819 614 | $0.0784 | 3 |
| E-stop latch | **CD4013BM96** | C13527 | SOIC-14 | 91 458 | $0.2496 | 1 |
| PSU control plug housing (CN80) | **DF11-14DS-2C** | C506659 | 2 mm 2x7 | 845 | $0.219 | 1 |
| PSU control plug terminals | **DF11-2428SCF** | C392020 | crimp | 71 784 | $0.0231 | 8 |

**LCSC subtotal: $36.95** (qty × price at 1 piece, no passives, inductors, LEDs, buttons, face switches). Not itemised yet: capacitors, resistors, the two `TPS54331` inductors and compensation parts, LEDs, the RESET key, SWD header.

Notes on single entries:
- `TCAN1462VDRBRQ1`: `VSON-8` with exposed pad (no iron soldering). SOIC-8 `TCAN1462VDRQ1` (`C7399456`) has `0` stock; the SOIC-8 non-V part `C22445414` has `25` but cannot be driven from 3.3 V (above).
- `LM5069MMX-1/NOPB`: `-1` latches off, `-2` restarts at `0.5 %` duty (DS p1). Latching is what SW4/SW7 want. Second source: `LM5069MMX-2/NOPB` `C2653582` (`1905`, `$3.6616`) or `LM5069MM-2/NOPB` `C111822` (`13272`, `$4.9764`), which would need the latch in firmware or `CD4013`.
- `BSC070N10NS5`: `RDS(on) 7.0 mΩ max` at `VGS = 10 V`, `100 V` (DS p1). **Count and SOA are not decided**: the LM5069 power limit and the bus capacitance of a full kit must be calculated first (see Design notes).
- `HR911105A`: operating range `0 to 70 °C`, isolation `1500 Vrms` (DS p1). With a 42 W supply in the same box, the temperature near the jack has to be checked.
- `HoLR2512-3W-2mR-1%`: LCSC datasheet from the distributor, TCR and Kelvin footprint not checked. Alternative from the family already in the kit: `WSL25122L000FEA` `C844899` (`5976`, `$0.3863`), only `1 W` class (`0.88 W` at 21 A).
- `SMDJ58A` (BORN): the datasheet PDF is a scan (no text), clamp voltage not read. `SMBJ58A` clamps at about `93 V` per bench_psu.md; LM5069 absolute maximum is `100 V` (DS p4), so the clamp of the chosen part has to be read from the image before it is accepted.
- `DF11-14DS-2C` / `DF11-2428SCF`: the supply datasheet names `HRS DF11-14DS` housing and `DF11-**SC` terminals (p6). That `-2C` is the right housing variant and `SCF` the right terminal is **not verified**; check against the Hirose drawing (`DF11-14DS-2C.pdf`) and the wire gauge.
- `ESP32-C6-MINI-1U-H4`: see the comparison below.

### Not on LCSC (External)

| What | Part | Source | Price | Notes |
|---|---|---|---|---|
| 1 kW supply | **Mean Well UHP-1000-48** (`48 V` `21 A`, `240 × 115 × 41 mm`) | DigiKey, Mouser, Jameco | `$256.50` at qty 1, `$226.80` at 25 (web-search snippets of the distributor pages on `2026-12-10`, pages **not opened**; Mouser stock `0`, lead time `18 weeks` per the same snippet) | **price and stock not verified**; the aggregator `TRC Electronics` listed `710` at `$285.95`, a third site `$340.59` |
| Mains inlet | IEC C14, fuse drawer, double-pole switch | Schurter / Qualtek class | price not checked | JLC has no such part (search for an IEC C14 inlet returned only a zero-stock custom listing) |
| E-stop | 22 mm latching mushroom, 2 × NC block | Schneider XB5 / CHNT LAY class | price not checked | contact rating for 5 V logic loop to be confirmed |
| Fan, 48 V (decision 2026-12-10) | 60–80 mm | part TBD, not researched | price not checked | open question 3 |
| Antenna | RP-SMA bulkhead + u.FL pigtail + 2.4 GHz antenna | not researched | price not checked | JLC search returned no RP-SMA part |
| Mains wiring, ring lugs, strain relief | | | price not checked | |
| Housing, front panel | printed or aluminium | | price not checked | IF leaves the material open |
| Face PCBs, coupler plates | | | | counted in module_housing, not here |

### Wi-Fi module comparison (stock and price `2026-12-10`, JLC)

| Module | LCSC | Stock | Price (1) | Radio | External antenna | Notes |
|---|---|---|---:|---|---|---|
| **ESP32-C6-MINI-1U-H4** | `C20627095` | `2006` | `$4.1195` | Wi-Fi 6 (2.4 GHz), BLE 5.3, 802.15.4 | yes, connector (type name not read, DS §10.2) | 13.2 × 12.5 mm, `3.0–3.6 V`, TX peak `382 mA` (DS p27); host over SPI / SDIO slave / UART (DS p3) |
| ESP32-C3-MINI-1U-N4 | `C2911374` | `856` | `$3.0843` | Wi-Fi 4, BLE 5 | yes (name "-1U") | second source, smaller, no 802.15.4 (radio data of this and the next two rows: product names and general knowledge, only the C3 datasheet is saved; **not verified**) |
| ESP32-S3-MINI-1U-N8 | `C2980299` | `1745` | `$4.7343` | Wi-Fi 4, BLE | yes | 15.4 × 15.4 mm, more than needed |
| Quectel FC41D (-A…MD variants) | `C5116493`, `C5116494`, `C5346325` | `68`, `182`, `27` | `$3.77`, `$3.77`, `$3.12` | Wi-Fi 4, BLE | **not verified** | not ESP, but low stock; datasheet not downloaded |
| Ebyte E103-W03 | `C5189420` | `0` | `$14.60` | TI CC3220 (from IF §4.5, not re-checked) | | no stock |
| Microchip ATWINC1500-MR210PB… | `C1526206` | `34` | `$14.30` | Wi-Fi 4 | **not verified** | high price, low stock |
| ESP32-C6-MINI-1U (no suffix), -N4, ESP32-C6-WROOM-1U-N4/N8 | | `0` | | | | no stock today |

**Proposal:** ESP32-C6-MINI-1U-H4, second source ESP32-C3-MINI-1U-N4. Both are Espressif, so if the team wants a non-ESP chip the only candidates with a price today are the Quectel FC41D (stock `≤ 182`, antenna type unknown) and the Microchip WINC1500 (`$14.30`, `34` pcs). **Certification is not verified:** the datasheet only says "RF certification: see certificates" (DS p3) and the certificates were not opened. A certified module does not by itself make the finished base module compliant (EMC and safety of the whole product still apply; to be confirmed with a test lab).

## Cost estimate (partial, `2026-12-10`)

| Item | $ | Source |
|---|---:|---|
| LCSC parts in the BOM table | 36.95 | table above, qty 1 prices |
| UHP-1000-48 | 256.50 | web-search snippet, not verified live |
| **Known so far** | **293.45** | |

Not estimated, because not price-checked: inlet with fuse and switch, E-stop, fan, antenna and pigtail, mains wiring, housing and front panel, PCB and JLC assembly fees, passives, face switches (`8` sites; a placeholder of 2 × `BSC070N10NS5` per site would be 16 × `$0.5512` = `$8.82`, but the face switch part is open, IF §7.6), shipping, VAT and customs. A landed total is **not given**; the multimeter.md method (PCB, assembly, shipping, Romanian VAT) should be applied once these are known.

## Design notes

1. **Calc 1 (current limit):** `VCL = 55 mV typ, 48.5–61.5 mV` (LM5069 DS p6) with `RS = 2 mΩ`: `27.5 A typ`, `24.3–30.8 A`. A `2.2 mΩ` shunt would centre it on `25 A`, but it is not a standard value in the search results. Circuit breaker `80–130 mV` → `40–65 A`. Shunt dissipation `21² × 0.002 = 0.88 W` continuous, `1.5 W` at `27.5 A` (`3 W` part).
2. **Calc 2 (aux budget):** see the table above; `3.3 V × 0.844 A = 2.79 W`, `5 V × 0.08 A = 0.4 W`, sum `3.19 W`, `/ 0.85 = 3.75 W`, `/ 10.8 V = 0.347 A`.
3. **Hot-swap MOSFET:** dissipation `I² R` at `21 A`: `1 FET: 3.1 W` (7 mΩ max, 25 °C), `2 FET: 1.5 W` total. The LM5069 power limit (`PWR` pin) and fault timer must be sized from the bus capacitance of a full kit (unknown today) and the SOA graph of the chosen FET (DS fig. 3); this is a schematic-stage calculation and the part count is open until then.
4. **OVLO / UVLO:** `2.5 V` thresholds on both pins (DS p3 pin table, `UVLOTH 2.45–2.55 V` on p5) with `21 µA` hysteresis current. Dividers for `56 V` (OVLO) and `42 V` (UVLO) are to be computed in the schematic. `UVLO` is also the E-stop shutdown input.
5. **Remote ON-OFF:** `Low 0–0.5 V or short = ON, open = OFF`, max input `5.5 V`, pins 7 and 8 of `CN80` (UHP DS p5, p6). Switch element: `AO3400A` in series with E-stop contact B. Default state with the `CN80` plug shipped from the factory: `PV` and `PV-DIS` shorted, `VCCS` and `PC-DIS` shorted (p4); our plug must keep those links or the supply has no output.
6. **DC-OK:** TTL, `4.5–5.5 V` when on, `sink 10 mA`, `max external voltage 5.6 V` (p5): an input to the MCU through a divider or a level shifter to `3.3 V` (`PIN9` with `PIN10` signal ground).
7. **Mains-voltage cap:** the supply cannot tell the firmware the line voltage. The cap is a front-panel setting (F1). A mains sense input is a possible later addition; it would need an isolated measurement and is not planned.
8. **Ethernet clocks:** `LAN8742A` with `nINTSEL` strap low outputs `REFCLKO 50 MHz` derived from its `25 MHz` crystal (DS p5–6, pin table), which feeds the MCU RMII reference; the MCU has its own `25 MHz` HSE crystal. Industrial `LAN8742AI` (`-40 to 85 °C`, DS p1) chosen over the `0 to 70 °C` part for the 42 W box; the RJ45 is only `0 to 70 °C`.
9. **EasyEDA footprints and symbols** are to be checked against the datasheets before placement (pin 1, thermal pads of `LM5069`, `TCAN1462V` VSON, `LAN8742A` QFN, `STM32H723` LQFP144).
10. **Test pads (planned):** `V_PSU`, `V_BUS`, `I_BUS`, `ESTOP#`, `UVLO`, `GATE`, `PGD`, `12V_AUX`, `3V3`, `5V`, `DC_OK`, `REMOTE`, `CANH`, `CANL`, `SWD`.

### Open questions
1. Does "48 V bus via isolated DC-DC" mean something other than the logic supply from the PSU's isolated aux? If a separate isolated converter on the bus is wanted, which one (the kit uses `THM 20-4812WI`, `CHS4004848`, `SKM10C-12` in other modules)?
2. Width: accept 3 units for the base module, or look for a smaller 1 kW supply (two 500 W units in parallel need current sharing; not researched)? IF §2 and `housing.py` say 2 units and have to follow the decision.
3. Fan: **decided 2026-12-10**: 48 V fan directly from the bus, part TBD. (The `48 V → 12 V` buck option is dropped.)
4. 115 V markets: **decided 2026-12-10**: base US variant, C20 inlet, power cap as in F1.
5. Does the whole module need a routine safety test (earth bond, hi-pot) and who has the equipment?
6. USB-C: PC ground is PE-referenced and `GND_BUS` is bonded to PE, so no isolation is planned. Confirm, since other modules isolate their USB.
7. Bus discharge after E-stop: the module open-circuits the bus; the other modules' capacitors discharge through their loads. A bleeder in the base is not specified.
8. Rule for two base modules on one chain (IF §7.7).
9. Wi-Fi: **decided 2026-12-10**: ESP32-C6-MINI-1U stays. Host protocol (`ESP-AT`, `ESP-Hosted`, own firmware) still open.
10. Fix IF §4.4: `TCAN1462` (non-V, `C22445414`) → `TCAN1462V`.

## Status (`2026-12-10`)

Done:
- [x] Requirements, Safety Wave 0 draft, architecture (this file)
- [x] BOM v1 with stock and prices from the JLC API (`2026-12-10`)
- [x] Datasheets of the key parts in `datasheets/` (checked: each file opens as a PDF)
- [x] KiCad project skeleton (empty schematic and PCB)

Next:
- [x] Safety Wave 0 (SW1–SW10) approved by the team, `2026-12-10`; open values inside it stay open
- [ ] Stefan: answer the remaining open questions
- [ ] Decide width (2 or 3 units) and update IF §2 and the housing model
- [ ] Hot-swap sizing calculation (power limit, fault timer, SOA) and OVLO/UVLO dividers
- [ ] Libraries via `easyeda2kicad` and check against datasheets
- [ ] Hierarchical schematic: `mains_in`, `psu_control`, `hotswap`, `faces`, `hub_mcu`, `ethernet`, `can`, `wifi_usb`
- [ ] Face switch part (IF §7.6), shared with every module

## Schematic
`base.kicad_sch` (empty).

## Software
`code.md`

## Tests

### Safety Wave 0 (before the first mains power-up; mains side through an isolation transformer with a current limit)
1. **SW1:** inlet fuse rating and the switch rating match the supply's input current in the datasheet; time-lag fuse survives `10` cold starts in a row at `230 VAC` without opening.
2. **SW2:** earth continuity inlet → `FG` → every conductive accessible part `< 0.1 Ω` (4-wire).
3. **SW3:** visual check of mains wiring, torque on TB1 (`13.8 kgf·cm` per the datasheet), creepage measured against the value written for SW3.
4. **SW4:** with the trimmer sealed, `V_PSU = 48.0 V ± 1 %`; raise the supply output with the trimmer (on a bench copy) to `56 V`: the bus opens at `56 V ± 1 V` and the bus stays at 0 V.
5. **SW5:** `500 VDC` insulation resistance mains ↔ `GND_BUS` and mains ↔ `PE` before the first power-up (supply data: `100 MΩ` at 500 VDC, p2).
6. **SW6:** only one resistance path between `GND_BUS` and `PE` (measure with the supply disconnected and with it connected).
7. **SW7:** each E-stop contact opened alone: `ESTOP#` goes low (A) / the supply output goes off (B); the bus is open in both cases; a disconnected button wire counts as pressed; release alone does not close the bus, RESET after release does.
8. **SW8:** scope on `ESTOP#` and the bus current into a `10 A` load: bus current `< 1 A` within `10 ms`.
9. **SW9:** power cycle at the mains switch and MCU reset: the bus stays open, the supply stays off until firmware enables it.
10. **SW10:** heat the supply-case NTC with a hot-air gun: derate at `75 °C ± 3`, bus open at `85 °C ± 3`; thermocouple on the supply case at `1000 W` in the closed module: `< 90 °C` steady state.

### Bring-up (before the module is connected to others)
1. Ohmmeter rail to ground for `+12V_AUX`, `3V3`, `5V`, `V_BUS` before any power.
2. Supply alone on the bench: `+12V-AUX` `10.8–13.2 V` at `0.35 A` load; remote ON-OFF and DC-OK behave as in the datasheet.
3. Hot-swap into a resistive load, then into `1 mF` (inrush limit, timer), then a short: latched off, no FET damage; measure the real limit against `24.3–30.8 A`.
4. Measured logic current (all links up, Wi-Fi in TX) against `0.35 A`.
5. CAN-FD: `1 / 5 Mbit/s` with a dummy node and with two; termination; `PRESENT` and face switch with a dummy module.
6. Ethernet link at `100 Mbit/s` and `ping` / SCPI echo; USB-C CDC enumeration; Wi-Fi association with the external antenna.

### During PCB layout
- Bus copper per IPC-2152 for `30 A`; Kelvin routing from the shunt to `LM5069` `SENSE`/`VIN` and to `INA240`.
- `GND_BUS`–PE bond at one point; Ethernet shield and USB shield on the bonded ground.
- RMII traces short and length-matched, `90 Ω` USB pair, `100 Ω` Ethernet pairs, antenna keep-out for the u.FL lead.
- ERC `0`, DRC `0`, netlist diff against the schematic.

## Resources
- Datasheets: `datasheets/` (`UHP-1000-48`, `RSP-1000-48` for the comparison, `STM32H723ZG`, `LAN8742A`, `HR911105A`, `TCAN1462-Q1`, `LM5069`, `INA240A1PWR`, `ESP32-C6-MINI-1U`, `ESP32-C3-MINI-1U`, `BSC070N10NS5`, `TPS54331DR`, `PESD2CAN`, `ACT45B-510-2P-TL003`, `SMDJ58A`, `HoLR2512-3W-2mR`, `DF11-14DS-2C`, and parts shared with other modules)
- Mean Well UHP-1000 series: https://www.meanwell.com/webapp/product/search.aspx?prod=UHP-1000
- TI LM5069: https://www.ti.com/product/LM5069
- Repo: https://github.com/stefanVanadium/base (not created yet)

## KiCad libraries
- `lib/base.kicad_sym` and `lib/base.pretty` are empty and registered in `sym-lib-table` / `fp-lib-table`.
- Planned: `easyeda2kicad --full --lcsc_id Cxxxx --output $PWD/lib/base --project-relative`
