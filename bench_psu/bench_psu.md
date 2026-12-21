# Bench Power Supply

Author: Stefan Jipa


## Goal
A serious, low-ripple programmable lab bench power supply (`0–60 V / 0–10 A`, `300 W` continuous) as an Open Lab Frame module, with EEPROM calibration from day one. The `140 W` USB-C PD output and Wi-Fi are deferred to a later revision (decided `2026-12-10`).

## Requirements
- **Output range:** `0.00–60.00 V`, `0.000–10.000 A`, power-limited to **`300 W` continuous** (`60 V @ 5 A` or `30 V @ 10 A`), up to `350 W` for a short time only; the limit is in firmware. Decided `2026-12-19` (was `350 W` continuous since `2026-11-19`): the isolated brick (`403 W`) would run at 96–99 % load
- **Low-ripple architecture:** `LM5177` buck-boost pre-regulator tracking `V_OUT + 2.0 V` in hardware, followed by a **low-side** linear MOSFET post-regulator (`<1 mVrms` target ripple, analog CC/CV loop), decided `2026-12-10` (ARCH-1)
- **4-wire remote sense:** `+S / -S` (internally tied via `100 Ω` to `+ / -` when unconnected)
- **Module-bus powered (`+48 V` SELV from the neighbour modules through 6 coupling sites, `../MODULE_INTERFACE.md` v0.2):** isolated `48 V → 48 V` brick (Cosel `CHS4004848`) so the output floats, plus an isolated `12 V` aux (Mean Well `SKM10C-12`). No `230 V` parts in the module.
- **Open Lab Frame `3U` module:** `21 HP` front panel + `100 × 160 mm` Eurocard Mainboard. Front Panel PCB (`4.0"` `480×480` TFT `DM-TFT40-389`, `ST7701S`, RGB565 + backlight driver, `2× EC11`, keys, output toggle) is a later sprint; the `2×25` header contract is fixed in `code.md`.
- **Calibration, module ID & PC control:** `M24C64` calibration EEPROM and `M24C64` module-ID EEPROM (address `0x51`) on the floating side (I2C2); PC control over CAN-FD (`ISO1042` isolated transceiver, FDCAN1 on `PA11`/`PA12`). The old `CH343P` USB-UART and the slot-ID EEPROM are gone.
- **Deferred to v2 (`2026-12-10`):** USB-C PD 3.1 `140 W` output (`TPS26750` + `BQ25756`), `ESP32-C6` Wi-Fi.
- **Safety requirements (Safety Wave 0, approved `2026-12-10`):**
  - S1 Input: `15 A / 65 VDC` fuse, `SMCJ54A` TVS, `LM5069-1` hot-swap (`11 A` limit, `56 V` OVLO), `LM5050-1` ideal-diode reverse protection; brick ON only when `ESTOP#` AND hot-swap `PGD` are high (hardware, no MCU in the path; `PWR_EN` dropped with the frame)
  - S2 Isolation: brick `2.25 kVAC` barrier; `ISO7741`, the brick and `SKM10C` are the only parts crossing it; ≥ `2.5 mm` creepage `GND_BP/PE` ↔ floating side
  - S3 Hardware OVP: `V_OUT > 62 V` (nominal, threshold from `VREF_2V5`) → latch → pass gate 0, output switch off, pre-regulator disabled
  - S4 Hardware OCP: analog CC loop; `> 11 A` trips the same latch
  - S5 OTP: heatsink NTC `> 85 °C` trips the latch; firmware foldback from `70 °C`
  - S6 Output: back-to-back MOSFET output switch (replaces `HK4100F`, which is rated `30 VDC` only), `SS510` reverse clamps, bleeder, front toggle `OUT_SW` in hardware series with `OUT_EN`
  - S7 SELV: `≤ 63 V` anywhere on the floating side
  - The latch starts tripped at power-up and is cleared only by `TRIP_RST` from the MCU

## Architecture

```
6 coupling sites (L, R, T1, T2, B1, B2): XT60PW power pair + 8-pin PH cable each   sheet: bus
   ├── per site: face switch (VOM1271T + 3 × back-to-back BSC035 pairs), PRESENT delay ≥ 3 s (RC + TLV3202)
   ├── +48V_BUS ─ 15 A fuse ─ SMCJ54A ─ LM5069-1 hot-swap (2 × BSC070) ─ LM5050 + BSC070 (reverse) ─► +48V_BP
   ├── face diodes ─► MP9486 5 V_SB ─► LP5907 3V3_SB (bus-side logic, no MCU)
   ├── CANH/CANL ─ PESD2CAN ─ ACT45B choke ─ ISO1042 ─► FDCAN to MCU; switchable 2 × 56.2 Ω split termination (TERM_EN)
   └── ESTOP# ─ ISO7741F ─► MCU; ESTOP# AND PGD ─► brick RC (L = ON) and SKM10C RC; ESTOP# ─► LM5069 UVLO low
+48V_BP ─► CHS4004848 (isolated 403 W) ─► +48V_ISO / PGND                  sheet: power_in
        └► SKM10C-12 ─► +12V_AUX ─► TPS54331 5 V ─► TLV1117LV33 3V3_D, LP5907 3V3_A, TPS60403 -5 V
+48V_ISO ─► LM5177 4-switch buck-boost (200 kHz, 4× BSC070, 10 µH) ─► V_PRE   sheet: prereg
        SS/ATRK ◄─ OPA2192 difference amp: V_PRE = (V_PRE - OUT_N) + 2.0 V  (hardware tracking)
V_PRE = +OUT ─ load ─ -OUT = OUT_N ─► 2× IPP075N15N3G (low side, 0.05 Ω ballast each)   sheet: linear
        ─► back-to-back BSC070 output switch ─► 2× 10 mΩ shunt ─► PGND (star with AGND)
        OPA2192: V_SENSE = (S+ - S-)/24, I_SENSE = 50 × V_shunt; OPA2192 CV/CC integrators → diode-OR → gate
        TLV3202 OVP / OCP / OTP ─► CD4013 latch ─► TRIP (gate off, switch off, PRE_KILL)
REF5025 ─► DAC80502 (VSET, ISET 0–2.5 V) + ADS1220 (V, I, DAC read-back)    sheet: measure
STM32H7B0VBT6 (HSE 25 MHz) ─ SPI1 DAC/ADC, I2C1 cal + ID EEPROM, FDCAN1 ↔ ISO1042,   sheet: mcu
                      LTDC RGB565 + SPI2 + 2×25 header to the front panel, fan PWM, TRIP_RST, OUT_EN
```

- **Why low side (ARCH-1, `2026-12-10`):** `OPA454` and every other `100 V` op-amp on LCSC (`OPA452`, `ADA4700`, `LTC6090`) had zero stock on `2026-12-10`; `OPA462` was 74 pcs at `$22`. With the pass FETs and shunt on the negative leg, the whole control loop sits near `AGND` and runs on `OPA2192` (`36 V`) from `+12 V / -5 V`. `INA240` is no longer needed.
- **Why hardware tracking:** the pass FET drain is `OUT_N`. Holding `V_PRE - V_OUT = 2 V` is the same as holding `OUT_N ≈ 2 V`, so the pass FETs dissipate at most `~2 V × 10 A = 20 W` even in CC or a dead short, without the MCU. This closes the linear SOA risk (R2).
- **Why an electronic output switch:** `HK4100F` is `10 A @ 30 VDC`; breaking `60 VDC` under load arcs. The low-side back-to-back `BSC070N10NS5` pair is driven from `AGND`-referenced `12 V` by `UCC27517` through a hardware AND of `OUT_EN`, `OUT_SW` and `TRIP#`.

## Enclosure & Mechanical
- **Frame form factor (`2026-11-26`, `../FRAME.md`):** `3U` (`128.4 mm` tall) × **`21 HP` (`106.3 mm` wide)** Eurocard plug-in module in the bottom row of the 19" desktop mainframe (optional 1-slot standalone sleeve with external `48 V` brick). Bottom-to-top frame fan-tray airflow (supplemental local fan TBD in `ARCH:`).
- **Front Panel (`3U × 21 HP`, black anodized Al + 2-layer UI PCB):** `4.0"` `480×480` IPS TFT (`DM-TFT40-389`, `ST7701S`, RGB) top-left, dual `EC11` encoders (`V` and `I`, yellow accent rings) + `6` tactile keys (`ON/OFF`, `LOCK`, `PRESET 1–3`, `MENU`) (USB-C PD port deferred to v2); bottom row aligned with all frame modules: `4× 4 mm` 5-way binding posts (`+OUT`, `-OUT`, `+SENSE`, `-SENSE` on `19.05 mm` pitch; part and panel fit pending) wired directly to Mainboard copper lugs.
- **Mainboard PCB (`100 × 160 mm` Eurocard, 6-layer, 2 oz outer / 1 oz inner copper, since `2026-12-18`):** the module-bus interface block (6 XT60PW + 6 PH sites, face switches, hot-swap, standby, `ISO1042` / `ISO7741F` barrier) replaces the DIN 41612 rear edge; center holds the `~400 W` isolated `48 V → 48 V` brick (Cosel `CHS4004848`), `LM5177`, and `2× IPP075N15N3G` on an extruded heatsink oriented for bottom-to-top airflow.


## Components (BOM v2, `2026-12-10`)

BOM snapshot from the six-site schematic. JLC stock and unit prices checked `2026-12-19` for all 136 unique LCSC codes (first price tier, before the 5% cost allowance). External parts: Cosel `CHS4004848` (DigiKey, not stocked on `2026-12-10`, 6 weeks), Mean Well `SKM10C-12` (Jameco / Findchips, aggregator data), Harting `09 06 148 6901` (Arrow / Bürklin, aggregator data). Stock is a snapshot, not a purchase guarantee.

Two codes were changed on `2026-12-19` because the old ones were nearly sold out: `REF5025AIDR` (C11341, 5 left) → `REF5025IDR` (C544535, same SOIC-8, tighter grade) and `DAC80502DRXR` (C1880990, 3 left) → `DAC80502DRXT` (C2861168, same part on a small reel). Watch `SRN6045TA-330M` (C2044311) and `ISO7741FDWR` (C485810): both have about 100 in stock. `N/A (external)` means no JLC lookup, not zero stock.

| Value | Footprint | LCSC | Qty | Refs | JLC stock | PCBA USD/unit |
|---|---|---|---:|---|---:|---:|
| CHS4004848 403W | Cosel_CHS400_QuarterBrick | External | 1 | PS1 | N/A (external) | N/A (external) |
| SKM10C-12 10W | MeanWell_SKM10_DIP24 | External | 1 | PS2 | N/A (external) | N/A (external) |
| FUET-8530-05 | BUZ-SMD_4P-L8.5-W8.5_FUET-8530-05 | C2690509 | 1 | BZ1 | 1911 | 0.2510 |
| 10uF | C_0805_2012Metric | C15850 | 8 | C1, C3, C5, C7, C9, C11, C21, C114 | 6955039 | 0.0220 |
| 100nF | C_0603_1608Metric | C14663 | 50 | C2, C4, C6, C8, C10, C12, C13, C16, C26, C27, C30, C31, C32, C40, C42, C45, C85, C86, C87, C93, C94, C95, C101, C102, C105, C106, C108, C109, C110, C112, C116, C117, C118, C119, C120, C121, C126, C127, C128, C129, C130, C131, C132, C134, C138, C140, C141, C144, C145, C152 | 30033359 | 0.0045 |
| 2.2uF 100V | C_1210_3225Metric | C153036 | 16 | C14, C22, C35, C38, C39, C59, C60, C61, C62, C63, C64, C71, C74, C75, C76, C77 | 224757 | 0.0814 |
| 100nF 100V | C_0805_2012Metric | C28233 | 4 | C15, C23, C25, C36 | 3006658 | 0.0122 |
| 22uF 10V | C_0805_2012Metric | C29277 | 5 | C17, C51, C52, C66, C67 | 314552 | 0.0256 |
| 1uF | C_0603_1608Metric | C15849 | 12 | C18, C20, C28, C53, C54, C55, C56, C111, C113, C115, C137, C139 | 12996391 | 0.0087 |
| 4.7uF | C_0805_2012Metric | C1779 | 2 | C19, C133 | 1592731 | 0.0194 |
| 3.3nF | C_0603_1608Metric | C107088 | 1 | C24 | 223177 | 0.0039 |
| 4.7nF | C_0603_1608Metric | C106218 | 2 | C29, C49 | 2033373 | 0.0041 |
| 100uF 100V | CP_Elec_10x14.3 | C487440 | 9 | C33, C34, C37, C58, C82, C83, C84, C89, C90 | 2024 | 0.3464 |
| 22uF 25V | C_1206_3216Metric | C12891 | 1 | C41 | 2370384 | 0.0800 |
| 10uF 25V | C_1206_3216Metric | C9807 | 1 | C43 | 1471536 | 0.0349 |
| 10nF | C_0603_1608Metric | C57112 | 9 | C44, C46, C88, C122, C123, C124, C125, C154, C155 | 4062301 | 0.0040 |
| 47uF 10V | C_1206_3216Metric | C96123 | 2 | C47, C48 | 511426 | 0.0894 |
| 39pF | C_0603_1608Metric | C1666 | 1 | C50 | 82078 | 0.0046 |
| 4.7uF | C_0603_1608Metric | C69335 | 1 | C57 | 459088 | 0.0298 |
| 820pF | C_0402_1005Metric | C161159 | 1 | C65 | 36971 | 0.0085 |
| 100nF 25V | C_0603_1608Metric | C92490 | 2 | C68, C69 | 987960 | 0.0051 |
| 1uF 25V | C_0603_1608Metric | C5673 | 3 | C70, C92, C146 | 6122737 | 0.0129 |
| 22nF | C_0603_1608Metric | C106222 | 1 | C72 | 406275 | 0.0053 |
| 120pF | C_0603_1608Metric | C1643 | 2 | C73, C151 | 39948 | 0.0138 |
| 4.7uF 100V | C_1210_3225Metric | C381466 | 4 | C78, C79, C80, C81 | 31401 | 0.1715 |
| 1uF 100V | C_1210_3225Metric | C382212 | 1 | C91 | 89254 | 0.0847 |
| 1nF 100V | C_1206_3216Metric | C513661 | 2 | C96, C97 | 6032 | 0.0508 |
| 1nF | C_0603_1608Metric | C1588 | 4 | C98, C99, C100, C107 | 5203619 | 0.0055 |
| 220pF | C_0603_1608Metric | C106210 | 1 | C103 | 341675 | 0.0066 |
| 1nF C0G | C_0603_1608Metric | C106246 | 1 | C104 | 974384 | 0.0054 |
| 2.2uF | C_0603_1608Metric | C23630 | 2 | C135, C136 | 2644117 | 0.0081 |
| 12pF | C_0603_1608Metric | C38523 | 2 | C142, C143 | 604783 | 0.0126 |
| 15pF | C_0402_1005Metric | C1548 | 2 | C147, C148 | 1000284 | 0.0017 |
| 47pF 100V | C_0402_1005Metric | C190307 | 2 | C149, C150 | 6413 | 0.0295 |
| 220nF 100V | C_1206_3216Metric | C113892 | 1 | C153 | 81433 | 0.0464 |
| BAT54WS | D_SOD-323 | C3040452 | 10 | D1, D3, D5, D7, D9, D11, D14, D17, D18, D34 | 38996 | 0.0127 |
| SS110 | D_SMA | C2482 | 8 | D2, D4, D6, D8, D10, D12, D13, D15 | 466359 | 0.0193 |
| SMCJ54A | D_SMC | C438116 | 1 | D16 | 5390 | 0.1006 |
| BZT52C10 | D_SOD-123 | C2103 | 1 | D19 | 37927 | 0.0202 |
| PESD2CAN | SOT-23-3_L2.9-W1.3-P1.90-LS2.4-BR | C75176 | 1 | D20 | 67187 | 0.0767 |
| SS34 | D_SMA | C8678 | 1 | D21 | 2825696 | 0.0342 |
| SS510 | SMA_L4.3-W2.6-LS5.2-RD | C65010 | 2 | D22, D23 | 273965 | 0.0492 |
| BAT54S | SOT-23 | C83935 | 2 | D24, D26 | 43626 | 0.0178 |
| BAT54 | D_SOD-323 | C3040452 | 1 | D25 | 38996 | 0.0127 |
| BZT52C12 | D_SOD-123 | C43491 | 1 | D27 | 166842 | 0.0204 |
| 1N4148WS | D_SOD-323 | C2128 | 5 | D28, D29, D30, D31, D32 | 4794817 | 0.0097 |
| SS14 | D_SMA | C2480 | 1 | D33 | 2750524 | 0.0189 |
| 15A 65VDC | Fuse_Littelfuse-NANO2-451_453 | C44480 | 1 | F1 | 11823 | 0.2238 |
| 1A slow 125V | Fuse_Littelfuse-NANO2-451_453 | C44669 | 1 | F2 | 2210 | 0.2647 |
| XT60PW-M | CONN-TH_XT60PW-M | C98732 | 6 | J1, J3, J5, J7, J9, J11 | 123689 | 0.5827 |
| PH 8-pin | CONN-TH_B8B-PH-K-S-LF-SN | C157974 | 6 | J2, J4, J6, J8, J10, J12 | 41180 | 0.0923 |
| +S/-S | JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical | C158012 | 1 | J13 | 289157 | 0.0370 |
| SWD (Cortex 10p 1.27) | PinHeader_2x05_P1.27mm_Vertical_SMD | C41376037 | 1 | J14 | 25463 | 0.0972 |
| Front panel 2x25 | HDR-TH_50P-P2.54-V-M-R2-C25-S2.54 | C22465948 | 1 | J15 | 306 | 0.3438 |
| FAN 12V | JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical | C158012 | 1 | J16 | 289157 | 0.0370 |
| Expansion (DNP) | PinHeader_2x05_P2.54mm_Vertical | C492422 | 1 | J17 | 139194 | 0.0578 |
| 33uH 1.8A | L_Bourns_SRN6045TA | C2044311 | 1 | L1 | 79 | 0.6120 |
| ACT45B-510-2P | IND-SMD_4P-L4.5-W3.2-TL | C76584 | 1 | L2 | 66445 | 0.4736 |
| 22uH 2A | L_Bourns_SRN6045TA | C2044314 | 1 | L3 | 2382 | 0.3823 |
| 10uH MTP2918E-100M-H | SMD-3_SER2915H-222KL | C20069087 | 1 | L4 | 298 | 2.7977 |
| BSC035N10NS5 | PG-TDSON-8_L5.0-W6.0-P1.27-LS6.2-BL-EP | C2832245 | 36 | Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, Q9, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30, Q31, Q32, Q33, Q34, Q35, Q36 | 1531 | 1.7431 |
| BSC070N10NS5 | PG-TDSON-8_L5.0-W6.0-P1.27-LS6.2-BL-EP | C534364 | 5 | Q37, Q38, Q39, Q55, Q56 | 25955 | 0.5485 |
| AO3400A | SOT-23 | C20917 | 9 | Q40, Q41, Q42, Q43, Q44, Q45, Q54, Q57, Q58 | 1317465 | 0.0780 |
| BSC070N10NS5 100V | PG-TDSON-8_L5.0-W6.0-P1.27-LS6.2-BL-EP | C534364 | 4 | Q46, Q47, Q48, Q49 | 25955 | 0.5485 |
| BSP135 | SOT-223-3_TabPin2 | C3278599 | 2 | Q50, Q51 | 4041 | 0.7633 |
| IPP075N15N3G 150V | TO-220-3_Horizontal_TabUp | C501517 | 2 | Q52, Q53 | 12931 | 1.4371 |
| 10k | R_0603_1608Metric | C25804 | 21 | R1, R10, R19, R28, R37, R46, R68, R70, R88, R114, R131, R134, R155, R156, R159, R163, R164, R165, R166, R167, R169 | 41661477 | 0.0017 |
| 1M | R_0603_1608Metric | C22935 | 6 | R2, R11, R20, R29, R38, R47 | 5203587 | 0.0015 |
| 100R | R_0603_1608Metric | C22775 | 10 | R3, R12, R21, R30, R39, R48, R82, R83, R127, R170 | 12629553 | 0.0016 |
| 10R | R_0603_1608Metric | C22859 | 39 | R4, R5, R6, R7, R8, R9, R13, R14, R15, R16, R17, R18, R22, R23, R24, R25, R26, R27, R31, R32, R33, R34, R35, R36, R40, R41, R42, R43, R44, R45, R49, R50, R51, R52, R53, R54, R65, R66, R115 | 4793108 | 0.0014 |
| 100k | R_0603_1608Metric | C25803 | 15 | R55, R56, R67, R69, R71, R73, R94, R116, R117, R146, R147, R160, R168, R171, R175 | 17782518 | 0.0020 |
| 243k 1% | R_0603_1608Metric | C23351 | 1 | R57 | 207428 | 0.0047 |
| 10k 1% | R_0603_1608Metric | C25804 | 6 | R58, R93, R144, R145, R157, R158 | 41661477 | 0.0017 |
| 0.22R | R_0603_1608Metric | C20686 | 1 | R59 | 5962 | 0.0045 |
| 5mR 1% | R_2512_6332Metric | C108931 | 1 | R60 | 15948 | 0.1195 |
| 30.1k 1% | R_0603_1608Metric | C23000 | 1 | R61 | 62567 | 0.0016 |
| 143k 1% | R_0603_1608Metric | C22877 | 1 | R62 | 54741 | 0.0017 |
| 2.94k 1% | R_0603_1608Metric | C22909 | 1 | R63 | 6767 | 0.0016 |
| 6.81k 1% | R_0603_1608Metric | C23211 | 1 | R64 | 26325 | 0.0016 |
| 1M | R_0805_2012Metric | C17514 | 1 | R72 | 1613906 | 0.0028 |
| 56.2R 1% | R_0603_1608Metric | C23202 | 2 | R74, R75 | 1248 | 0.0009 |
| 100k (not fitted) | R_0603_1608Metric | C25803 | 1 | R76 | 17782518 | 0.0020 |
| 10.2k 1% | R_0603_1608Metric | C2933125 | 1 | R77 | 559627 | 0.0017 |
| 1.96k 1% | R_0603_1608Metric | C2998107 | 1 | R78 | 110755 | 0.0014 |
| 49.9k | R_0603_1608Metric | C23184 | 1 | R79 | 834981 | 0.0022 |
| 5mR 1% 2512 | R_2512_6332Metric | C108931 | 2 | R80, R81 | 15948 | 0.1195 |
| 150k 1% | R_0603_1608Metric | C22807 | 1 | R84 | 1051320 | 0.0015 |
| 154k 1% | R_0603_1608Metric | C22881 | 1 | R85 | 101534 | 0.0033 |
| 1.15k 1% | R_0603_1608Metric | C2998059 | 1 | R86 | 51735 | 0.0016 |
| 82k | R_0603_1608Metric | C23254 | 1 | R87 | 640659 | 0.0022 |
| 121k 0.1% | R_0805_2012Metric | C865163 | 1 | R89 | 4789 | 0.0445 |
| 1.96k 0.1% | R_0603_1608Metric | C861742 | 1 | R90 | 2049 | 0.0533 |
| 32.4k 1% | R_0603_1608Metric | C13187 | 1 | R91 | 34403 | 0.0018 |
| 301k 1% | R_0805_2012Metric | C48533784 | 1 | R92 | 11408 | 0.0026 |
| 619k 0.1% | R_1206_3216Metric | C870826 | 2 | R95, R97 | 2312 | 0.0481 |
| 10k 0.1% | R_0603_1608Metric | C95204 | 5 | R96, R98, R122, R125, R139 | 1786745 | 0.0235 |
| 100k 1% | R_0603_1608Metric | C25803 | 1 | R99 | 17782518 | 0.0020 |
| 976R 1% | R_0603_1608Metric | C5126196 | 1 | R100 | 112384 | 0.0015 |
| 1k | R_0603_1608Metric | C21190 | 9 | R101, R133, R149, R150, R151, R152, R153, R154, R176 | 31585851 | 0.0015 |
| 100R | R_0805_2012Metric | C17408 | 2 | R102, R103 | 4662663 | 0.0032 |
| 82R | R_0603_1608Metric | C23255 | 2 | R104, R105 | 232415 | 0.0016 |
| 10k 1W | R_2512_6332Metric | C333497 | 1 | R106 | 34281 | 0.0419 |
| 47R | R_0603_1608Metric | C23182 | 2 | R107, R110 | 718704 | 0.0015 |
| 0R1 1% 2512 | R_2512_6332Metric | C160587 | 4 | R108, R109, R111, R112 | 169722 | 0.0573 |
| 2.2k | R_0805_2012Metric | C17520 | 1 | R113 | 2261185 | 0.0034 |
| 10mR 1% | R_2512_6332Metric | C844901 | 2 | R118, R119 | 15835 | 0.3573 |
| 240k 0.1% | R_1206_3216Metric | C2989468 | 2 | R120, R123 | 3111 | 0.0393 |
| 47k | R_0805_2012Metric | C17713 | 2 | R121, R124 | 1080243 | 0.0036 |
| 330R | R_0603_1608Metric | C23138 | 3 | R126, R130, R136 | 2465580 | 0.0014 |
| 49.9k 0.1% | R_0603_1608Metric | C705780 | 1 | R128 | 215935 | 0.0245 |
| 1.02k 0.1% | R_0603_1608Metric | C50670244 | 1 | R129 | 2650 | 0.0115 |
| 2.2k | R_0603_1608Metric | C4190 | 1 | R132 | 5139848 | 0.0015 |
| 1.5k | R_0603_1608Metric | C22843 | 1 | R135 | 2615745 | 0.0015 |
| 270k | R_0603_1608Metric | C22965 | 1 | R137 | 276687 | 0.0015 |
| 1.62k 0.1% | R_0603_1608Metric | C705742 | 1 | R138 | 6733 | 0.0350 |
| 825R 1% | R_0603_1608Metric | C50214 | 1 | R140 | 24797 | 0.0017 |
| 9.1k 1% | R_0603_1608Metric | C23260 | 1 | R141 | 399630 | 0.0023 |
| 20k 0.1% | R_0603_1608Metric | C328424 | 2 | R142, R172 | 130688 | 0.0420 |
| 68k 1% | R_0603_1608Metric | C23231 | 1 | R143 | 662248 | 0.0016 |
| 0R | R_0603_1608Metric | C21189 | 1 | R148 | 20131958 | 0.0020 |
| 4.7k | R_0603_1608Metric | C23162 | 2 | R161, R162 | 17137851 | 0.0016 |
| 100k 0.1% | R_0603_1608Metric | C122538 | 2 | R173, R174 | 773194 | 0.0196 |
| NTC 10k heatsink | R0603 | C13564 | 1 | RT1 | 407659 | 0.0363 |
| NTC 10k | R0603 | C13564 | 2 | RT2, RT3 | 407659 | 0.0363 |
| TLV3202 | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C129325 | 6 | U1, U3, U5, U7, U9, U11 | 959 | 0.9765 |
| VOM1271T | SOP-4_L4.9-W4.6-P2.54-LS7.0-BL | C146286 | 6 | U2, U4, U6, U8, U10, U12 | 5180 | 1.6324 |
| MP9486GN-Z | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL-EP3.3-1 | C6675210 | 1 | U13 | 376 | 2.1726 |
| LP5907-3.3 | SOT-23-5_L2.9-W1.6-P0.95-LS2.8-BR | C5370990 | 2 | U14, U23 | 164264 | 0.0992 |
| LM5069MMX-1 | VSSOP-10_L3.0-W3.0-P0.50-LS4.9-BL | C2653599 | 1 | U15 | 3020 | 8.1244 |
| LM5050-1 | TSOT-23-6_L2.9-W1.6-P0.95-LS2.8-BR | C129323 | 1 | U16 | 2338 | 1.1051 |
| ISO1042 | SOIC-16_L10.3-W7.5-P1.27-LS10.3-BL | C1848126 | 1 | U17 | 2218 | 3.6195 |
| TMUX1219 | SOT-23-6_L2.9-W1.6-P0.95-LS2.9-BL | C2869838 | 2 | U18, U19 | 1031 | 0.2067 |
| ISO7741F (5 kVrms, default low) | SOIC-16_L10.3-W7.5-P1.27-LS10.3-BL | C485810 | 1 | U20 | 137 | 1.7838 |
| TPS54331 | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C9865 | 1 | U21 | 430918 | 0.2816 |
| TLV1117LV33 | SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR | C15578 | 1 | U22 | 10825 | 0.3972 |
| TPS60403 (-5 V) | SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BR | C11338 | 1 | U24 | 9280 | 1.1474 |
| LM5177 | HTSSOP-38_L9.7-W4.4-P0.50-LS6.4-BL-EP | C7425536 | 1 | U25 | 2457 | 6.3439 |
| OPA2192 | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C110074 | 1 | U26 | 7596 | 1.0823 |
| UCC27517 | SOT-23-5_L2.9-W1.6-P0.95-LS2.8-BR | C99395 | 1 | U27 | 34866 | 0.2971 |
| AND3 (OUT_EN, OUT_SW, TRIP#) | SOT-23-6_L2.9-W1.6-P0.95-LS2.8-BL | C22046 | 1 | U28 | 33177 | 0.1322 |
| OPA2192 sense | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C110074 | 1 | U29 | 7596 | 1.0823 |
| OPA2192 CV/CC | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C110074 | 1 | U30 | 7596 | 1.0823 |
| TLV3202 OVP/OCP | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C129325 | 1 | U31 | 959 | 0.9765 |
| TLV3202 OTP | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C129325 | 1 | U32 | 959 | 0.9765 |
| CD4013 trip latch | SOIC-14_L8.7-W3.9-P1.27-LS6.0-BL | C13527 | 1 | U33 | 90638 | 0.2484 |
| REF5025 | SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL | C544535 | 1 | U34 | 481 | 6.4269 |
| DAC80502 | WSON-10_L2.5-W2.5-W0.50-BL | C2861168 | 1 | U35 | 293 | 13.5960 |
| ADS1220 | TSSOP-16_L5.0-W4.4-P0.65-LS6.4-BL | C48263 | 1 | U36 | 13166 | 2.2753 |
| STM32H7B0VBT6 | LQFP-100_L14.0-W14.0-P0.50-LS16.0-BL | C730227 | 1 | U37 | 694 | 8.1602 |
| M24C64 calibration | SOIC-8_L5.0-W4.0-P1.27-LS6.0-BL | C79988 | 1 | U38 | 138325 | 0.1767 |
| M24C64 module ID (0x51) | SOIC-8_L5.0-W4.0-P1.27-LS6.0-BL | C79988 | 1 | U39 | 138325 | 0.1767 |
| 25MHz 10pF | CRYSTAL-SMD_4P-L3.2-W2.5-BL | C117869 | 1 | Y1 | 6568 | 0.1482 |

## Who solders what
To be redone for BOM v2 after placement (`PCB:` sprint). Rule unchanged: JLC places leadless / fine-pitch ICs (`LM5177` HTSSOP-EP, `DAC80502` WSON, `CH343P` TQFN, `BSC070N10NS5` TDSON) and the shunts; the rest is hand-soldered.

## Cost estimate (`2026-12-14` BOM refresh; legacy landed Romania budget assumptions)

> BOM component prices and feeder estimate refreshed for the six-site BOM snapshot; PCB quote, shipping, tax and FX remain legacy budget assumptions. Re-quote after placement.


> **Open Lab Frame module (`2026-11-28`, `../FRAME.md`):** the per-module mains supply, mains inlet and 3D-printed shell are gone. The module carries its own DC-DC converter, the DIN 41612 type F connector and a `3U` aluminium front panel. The shared `48 V` supply, backplane, eFuses and subracks are costed once, in `../FRAME.md`.

> **Tax, customs & FX assumptions (Romania, Nov 2026):** BNR rates `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (`€150 ≈ $164`). Romania VAT is **`21%`** on CIF (goods + shipping + duty). Non-EU parcels **≤ €150** use **IOSS** (21% VAT at checkout + `€3` EU transitional customs duty + `€2` EU1 processing fee per HS category; Romania's 25 RON parcel tax was repealed). Non-EU parcels **> €150** undergo formal customs clearance (`~2.5%` blended TARIC duty + `~140 RON / $29` DHL/FedEx RO brokerage + `21%` VAT).

### 1. Prototype PCB / PCBA / LCSC batch (5 bare PCBs + 2 JLC-assembled Mainboards, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| 5× Mainboard (`168×125 mm`, 4L, `2 oz` copper; **legacy figure, the board is now `100×160 mm`, 6L: get a new quote**) + 5× Front Panel (`168×72 mm`, 2L) | 85 | 415 |
| Economic PCBA setup + stencil (2 Mainboards; Front Panel hand-soldered) | 10 | 49 |
| Extended feeder loading (`89` non-base codes × `$3`, legacy estimate) | 267 | 1,303 |
| JLC components (`$214.64` for 2 boards + `5%` attrition allowance) | 225 | 1,098 |
| Shipping JLC/LCSC → Romania (DHL / FedEx Express) | 32 | 156 |
| Romanian customs duty (~`2.5%` blended TARIC on CIF; >€150 formal clearance) | 15 | 73 |
| DHL / FedEx RO formal customs brokerage & disbursement (~`140 RON`) | 29 | 142 |
| Romania VAT (`21%` on CIF + duty + brokerage) | 139 | 678 |
| **Subtotal — PCB / PCBA / LCSC (landed, 2 assembled boards)** | **802** | **3,914** |

### 2. External hardware, front panel & consumables (1 module, landed in RO)

| Line item | ~$ | ~RON |
|---|---:|---:|
| Cosel `CHS4004848` (`~$115`) + Mean Well `SKM10C-12` (`~$18`) + `4.0"` `DM-TFT40-389` TFT (`$34.90`, `2026-12-11`) + `4×` banana jacks, `60 mm` PWM fan, heatsink `SKV606021-AL` (`~$13` budget, about `$9.8` at DigiKey on `2026-12-18`) (net) | 181 | 883 |
| Shipping + EU `€5` low-value fees on external EU/AliExpress orders | 18 | 88 |
| Romania VAT (`21%` on external hardware + shipping) | 42 | 205 |
| `3U 21 HP` aluminium front panel (JLC aluminium PCB, cut-outs + legend), *rough estimate, not price-checked* | 15 | 73 |
| `12 AWG` silicone power wiring, M4 ring lugs, Al2O3/Sil-Pad insulators, solder/flux consumables (landed) | 18 | 88 |
| **Subtotal — External, front panel & consumables (1 module landed)** | **274** | **1,337** |

### 3. Total prototype budget scenarios

| Scenario | ~$ | ~€ | ~RON | What it covers |
|---|---:|---:|---:|---|
| **A. Realistic v1 prototype (baseline)** | **1,076** | **983** | **5,251** | 1 working module + 1 spare assembled Mainboard, aluminium front panel, all taxes/customs/shipping included; the frame is costed once in `../FRAME.md` |
| **B. Worst-case / re-spin budget (`+25%`)** | **1,345** | **1,229** | **6,564** | Scenario A + `25%` contingency for 1× v1.1 PCB re-spin, bring-up spares, stock swaps & FX swings |

*Notes:* **The totals above are older than the BOM table.** With the `2026-12-18` table the JLC components for 2 boards are `$280.58` before attrition (not `$214.64`), mostly because the 36 face-switch FETs are `BSC035N10NS5`, and there are `92` non-base codes. The totals get recalculated with the real 6-layer quote. Refreshed `2026-12-14` against the six-site BOM snapshot: 124 unique codes, 35 JLC `base` and 89 `expand`. The legacy estimate charges `$3` per unique non-base code, including preferred parts if classified non-base; actual assembly charges and hand-solder exclusions require a JLC quote. The 5% allowance is applied to cost, not rounded individual spare quantities; line items and totals are rounded independently. `SKM10C-12` shows `0` stock on LCSC (all variants, `2026-12-11`): buy from a Mean Well distributor. `CHS4004848` is priced at DigiKey UK net, converted at `1 £ = $1.312` (ECB, `2026-11-27`). Section 1 still uses the PCB quote for the old `168×125 mm` board; the `100 × 160 mm` Eurocard is smaller, so it is conservative (re-quote TBD). Mainboard `2 oz` outer copper adds significant JLCPCB surcharge over standard `1 oz`. Order exceeds €150 IOSS threshold → formal Romanian customs clearance applies. Batching shared parts across the instrument/rework families (DC-DC converters and DIN 41612 connectors from TME, `3.5"` `ST7796S` TFTs, shared `STM32`/`EC11`/passives) cuts total landed cost by **~12–18%**.


## Wireless, Lab Hub & AI Integration (`2026-11-26`)

> **v1 (`2026-12-10`):** Wi-Fi (`ESP32-C6`) and the USB-C PD output are deferred to v2. v1 talks to the base module over CAN-FD (`bus` sheet).

- **Wireless PC connectivity (`Wi-Fi`):** adds a drop-in **`ESP32-C6-MINI-1`** (`LCSC: TBD`, rough estimate `+$3–$5` BOM, not price-checked) on the **MCU side**, powered from the instrument's internal `3.3 V` digital rail (with RF keep-out and local bulk capacitance) and linked to the `STM32H7B0` via a simple UART — Wi-Fi is inherently galvanically isolated over the air and **works with no USB cable connected**. Exposes zero-config **mDNS (`bench-psu.local`)**, **`SCPI-over-TCP` (`:5025`)**, **`WebSocket`** live `V/I/W` streaming, and **`HTTP REST`** so any laptop/PC can read and control the supply wirelessly. Wi-Fi radio can be muted from the front panel during ultra-low-noise analog measurements.
- **Smart Lab Hub (`lab_hub`) integration:** plugs into the unified 10-instrument `lab_hub` over isolated USB-C or Wi-Fi LAN for synchronized multi-instrument benches (e.g., automated `I-V` sweeps coordinated with `electronic_load`, `multimeter`, and `oscilloscope`, with shared timestamps and soft-triggering).
- **AI integration (`MCP` / automated test):** exposes typed **Model Context Protocol (MCP)** tools (`psu_set_output`, `psu_set_limits`, `psu_read_telemetry`, `psu_run_ramp`, `psu_pd_status`) either directly on the host PC (via USB/Wi-Fi bridge) or centrally through `lab_hub`. An AI agent can bring up a DUT safely (current-limited ramp, anomaly detection, automatic shutdown on over-current, markdown lab report generation). **Hardware safety boundary:** AI commands can never bypass the hardware `OVP`/`OCP`/`OTP` latches or exceed front-panel hard ceiling limits; enabling output above `24 V` or `> 50 W` requires local arming (`Remote Arm` button).


## Roadmap: accessible v1 and performance

The accessible v1 is the current single-channel design: `0–60 V / 10 A`, `300 W` continuous, 16-bit control and an ADS1220 24-bit ADC, with a passive bleeder and CAN-FD connection to the base. PCB, panel, firmware, calibration and measured specifications remain to be completed; ADC resolution alone does not establish accuracy or a usable µA range. USB-C PD, Wi-Fi and direct isolated USB are deferred, not v1 Mainboard features.

Performance ideas below are proposals, not validated specifications or committed v1 features. They include a calibrated µA current range, list/sequence mode with BNC trigger, active down-programmer and battery simulator, Ethernet/LXI, per-unit calibration report, V/I capture with pretrigger, Wi-Fi with MCP tools, isolated USB-C, touch UI and a rear OUT/SENSE set. Each needs its own hardware, firmware and verification as applicable.

The earlier high-budget concept is retained as a starting point for trade-offs, with targets and cost unverified:

| Aspect | v1 (Buildable / Budget) | Overkill Variant (Pro Spec) |
|---|---|---|
| **Channels & Isolation** | Single `0–60 V / 10 A` (`300 W` continuous); PD deferred | **Dual independent galvanically isolated** `0–60 V / 10 A` channels (series `120 V` / parallel `20 A` tracking) + `0–6 V / 5 A` ultra-low-noise logic rail + `240 W` USB-C PD 3.1 EPR |
| **Noise & Ripple** | `< 1 mVrms` (`LM5177` + `2× IPP075N15N3G`) | **`< 100 µVrms`** (`< 1 mVpp`), dual-tracking synchronous pre-regulator (`LTC3895`) + active ripple canceller + `4× IXTK90N25L2` linear-rated MOSFETs |
| **Set / Readback Accuracy** | `DAC80502` (16-bit) + `ADS1220` + `REF5025` | **`DAC11001A`** (20-bit) + **`ADS1263`** (32-bit) + **`LTZ1000` / `ADR1399`** ovenized reference + **`0.01%` Vishay Foil** (`VHP100`) shunts (`< 5 ppm/°C`) |
| **Dynamic Response & Sinking** | Passive bleed only | **2-quadrant active sink** (`50 W` down-programmer) for fast falling edges (`< 50 µs` recovery) and battery-simulator mode (`0–5 Ω` programmable series resistance) |
| **Enclosure & UI** | `4.0"` non-touch TFT and physical controls planned | CNC-milled anodized aluminum enclosure, `4.3"` high-contrast IPS + hardware LXI Gigabit Ethernet + PoE/Wi-Fi 6 + rear sense/trigger BNCs |
| **Est. Landed Prototype Cost** | `~$701` | **`~$1,600–$2,100`** *(rough estimate, not price-checked; parts/LCSC TBD)* |


## Output cable kits (proposed)

Use 4 mm **5-way binding posts** for OUT and SENSE; the exact posts and panel fit remain to be selected and verified. Keep the high-current output pair and Kelvin sense pair electrically and mechanically distinct.

- **Accessible:** red/black 14 AWG silicone banana-to-alligator pair, stackable banana-to-banana pair, separate banana-to-0.64 mm **male** breadboard pin pair and 22 AWG sense pair. OEM assemblies and the reported ~$8–12/set estimate require samples and quotes. Label the breadboard pair `MAX 1 A` only after verifying the complete assembly; use a lower limit when any cable, contact or breadboard requires it.
- **Performance:** Hirschmann MMS 2040 banana-to-alligator kit (16 A leads, removable 20 A clips), Stäubli banana-to-banana pair, a separate verified male 0.64 mm breadboard-pin pair, a sense pair and M4 spade adapters. The Hirschmann MAL4-0.64 is a **female** socket for existing male headers, not a male breadboard pin. Reported ~$45–65/set is indicative and needs a quote for the final contents.

Clip and contact ratings apply to the complete connection, including grip and temperature rise; the lowest rated component sets the limit. Breadboard ratings may be much lower than cable ratings (for example, the [BB830 datasheet](https://www.busboard.com/documents/datasheets/BPS-DAT-%28BB830%29-Datasheet.pdf) specifies 36 V and 2 A). Verify shrouded plug/post mating, pin fit, current rating, strain relief and loaded temperature rise on samples; do not assume an OEM rating. Candidate [MMS 2040](https://www.tme.eu/gb/details/mms2040/test-leads-sets-with-accessories/hirschmann-t-m/972342001/) and [male-pin lead](https://www.elexp.com/products/05als22banana-to-test-pin-36) need fit and, for the latter, current-rating confirmation.


## Design notes
- **Upgrade without respin (interface contract):** retain the `2×25` front-panel header, M4 output lugs and bus faces. The DNP `J17` on the floating side is the planned interface for Wi-Fi or an isolated USB expansion; each module must preserve the isolation boundary and be validated. A second OUT set can wire to the same M4 lugs: it is the same channel, limited to **10 A total**, with the single remote-sense pair connected at the load of interest. Touch, USB-C PD and a second independent channel belong on a replacement panel or separate modules; their electrical, power and mechanical interfaces still need design and verification.
- **Module bus interface (`2026-12-11`, sheet `bus`, `../MODULE_INTERFACE.md` v0.2 sections 3.2, 4.1–4.4, 4.6).** Block written to be copied into other modules (comment at the top of the sheet lists inputs and outputs). All values below are computed in `bus.py` and repeated in the sheet notes with their sources.
  - **Face switch (6×):** `VOM1271T` photovoltaic driver (Voc 8.4 V typ, Isc 15 µA typ / 6 µA min at 10 mA, integrated fast turn-off; Vishay DS 83469 rev 1.9) drives 3 back-to-back `BSC035N10NS5` pairs (C2832245, 7941 in stock, $1.75 on 2026-12-11; 3.5 mΩ max at VGS 10 V, 4.7 mΩ max at 6 V, Infineon DS rev 2.1; the 6 V value is used because the gate sees ~8.4 V): 3.13 mΩ max per switch, 2.8 W cold / about 4.5 W hot at 30 A (factor 1.6 at 100 °C assumed), 0.75 W per FET, 38 K rise at RthJA 50 K/W. Same SuperSO8 footprint and pinout as the `BSC070N10NS5` it replaces (6.7 W hot at 30 A). Turn-on 35 ms typ / 87 ms worst (522 nC / Isc). Turn-off time is not in the DS: measure.
  - **PRESENT delay:** 1 MΩ × 10 µF, comparator threshold 1.65 V: 6.0 s nominal, 5.1 s worst case (assumed tolerances), requirement ≥ 3 s (CFE BP38111 drawing). Opening on PRESENT release is immediate (second comparator). Power-up with the coupler already fitted closes at once.
  - **Standby:** 7 × `SS110` OR the six faces and the bus into `+48V_SB`, so a dead module wakes from the first live neighbour. `MP9486GN-Z` 48 → 5.06 V (R1 243 k, R2 10 k, eq. 3 of the DS), L 33 µH, ESR emulation 0.22 Ω + 22 µF. **Not verified:** DS figure 4 values are not text; check ripple and stability on the bench. Load about 150 mA at 5 V (estimate, not measured).
  - **Hot-swap:** `LM5069MMX-1/NOPB` (C2653599, latch-off; the retry variant `-2` C111822 is the fallback). RS 5 mΩ → 11 A limit, 21 A breaker; RPWR 30.1 k → PLIM about 60 W; CT 3.3 nF → tFLT 0.16 ms, insertion delay 2.4 ms; UVLO 42.0 V rising / 39.2 V falling, OVLO 56.1 V (release 53.0 V), resistors 143 k / 2.94 k / 6.81 k. **Soft start (CR-2, `2026-12-19`):** `R176` 1 kΩ + `C153` 220 nF from GATE to `GND_BP` limit dV/dt to about 75 V/s, so the 202 µF input capacitance charges with about 18 mA (30 mA max) in about 0.6 s and the brick waits for `PGD`. The first design relied on the 60 W power limit for up to 10.4 ms and was outside the SOA: one `BSC070N10NS5` at 48 V, Tc 25 °C holds about 5 A for 100 µs, 0.5 A for 1 ms, 0.17 A for 10 ms and 0.07 A DC (diagram 3), while the power limit allows 1.2 A. The older note that read 1.5 A at 56 V for 10 ms was wrong by a factor of ten. The short timer also means that a bus current above 11 A for more than about 0.16 ms latches the module off.
  - **Kept:** F1 15 A, D1 `SMCJ54A` (C438116, 1.5 kW; VRWM 54 V above the OVLO release 53.0 V, VC 87.1 V at 17.3 A). The LM5069 absolute maximum is 100 V (DS 7.1), but GATE runs 12 V above VIN when enabled, so VIN must stay below 88 V; the old `SMBJ58A` clamped at 93 V, `LM5050-1` + BSC070 reverse path (the LM5069 does not block reverse current and section 4.2 says a module never feeds the bus).
  - **Dropped:** DIN 41612 connector, `CH343P` + `USBLC6`, slot-ID logic and EEPROM, PE bond (section 4.3: bonded only in the base module), `PWR_EN` (ISO7741 has only one reverse channel, used by `TERM_EN`; a module low-power state needs a separate aux enable, v2 with `ISO7742`).
  - **CAN-FD:** `ISO1042DWR` (VCC2 4.5–5.5 V), `PESD2CAN`, `ACT45B-510-2P` (winding pairs 1-4 / 2-3 and land pattern checked against the TDK datasheet, `2026-12-18`), split termination 2 × 56.2 Ω + 2 × Ron 3 Ω (`TMUX1219`) = 118 Ω, 4.7 nF. FDCAN1 on `PA11` RX / `PA12` TX (STM32H7B0, pin map in `code.md`). Module ID EEPROM on I2C1 at `0x51`.
  - **ESTOP#:** 10 k + clamp to 3.3 V, 100 k fail-safe pull-down (the base pull-up must be about 1 kΩ or lower). Pulls `UVLO` of the LM5069 low and opens the brick enable; face switches are not forced open (they carry the bus for neighbours, the base opens the bus, section 4.6). Fail-safe: the gate of the UVLO pull-down FET is pulled up from the bus (`+48V_F`, 1 MΩ, `BZT52C10` clamp), not from `+3V3_SB`, so a dead standby rail keeps the hot-swap off; at cold start the hot-swap waits for `+3V3_SB`.
- **Display, 4.0" 480x480 on 2-unit modules (`2026-12-11`, decided):** STM32G431 has no LTDC (`0` hits in its datasheet), so it cannot drive an RGB panel. 480x480 ST7701S modules are RGB (16/18/24 bit) plus 3-wire SPI used only for init; no SPI-only 480x480 pixel interface was found, so no connector or backlight driver was added to the `mcu` sheet. `E40RC-FS1000-N` (C17436145) is **MIPI DSI** (2-lane), not RGB (its spec sheet), so it does not fit an LTDC MCU. `DM-TFT40-389` is ST7701S with 16/18/24-bit RGB, 77.0 × 80.0 × 3.5 mm, active area 71.86 × 70.18 mm, 40 g (its datasheet), ~$34.90 on the product page (2026-12-11). Options without touching the MCU now: a bridge IC (`FT813`-class has no RGB output for 480x480 ST7701S: not verified; `SSD1963` C15216 is an RGB-out controller, LQFP-128, $10.54, 1080 in stock, not verified for 480x480) or a display with its own controller board. `SSD1963` needs an 8080 parallel bus (16 data + 4 control pins) and a 10 MHz crystal; the G431 (LQFP-48) has no FMC and no free GPIO. Options with an MCU change (decision for Stefan, prices 2026-12-11): STM32H7B0VBT6 (C730227, $8.20, 1259 in stock, 1.4 MB RAM: a 480×480 RGB565 frame is 461 KB, two fit) or STM32H723VGT6 (C730142, $13.22, 2333 in stock, 564 KB RAM, largest block 320 KB: one RGB565 frame does not fit in one block). **Decided by Stefan `2026-12-11`: STM32H7B0VBT6 + DM-TFT40-389.** `mcu` sheet redone: LQFP-100 on LDO (`VCAP1/2` 2.2 µF), 25 MHz HSE, LTDC RGB565 + SPI2 3-wire init, `LCD_RST#` on its own pin, front panel header `2×15` → `2×25` (`PZ254V-12-50P`, C22465948, 566 in stock, $0.35, `2026-12-11`). Backlight `18.6 V / 40 mA` needs a boost LED driver on the front panel PCB. C730227: 1259 in stock, $8.20 (1+), `2026-12-11`.
- **CR-2 fixes (`2026-12-19`).** An independent review of the routed board found faults that DRC and ERC cannot see. Fixed in schematic and layout:
  - **`LM5177` current sense:** the shunts `R80` / `R81` were in the input line (always positive current). The controller needs the inductor current, so they now sit in series with `L4` (`SW1` → shunt → `SW1_L`), with the filter 2 × 100 Ω, `C65` 820 pF and 2 × 47 pF (`C149`, `C150`).
  - **`DAC80502`:** pin 5 (`SPI2C`) was high, which selects I2C; now on `AGND` for SPI.
  - **Trip logic:** `U28`, `U31`, `U32`, `U33` run from `+3V3_A`, so the 3.3 V MCU outputs are valid levels.
  - **OVP / OCP:** thresholds come from `VREF_2V5` instead of the ±2 % 3.3 V rail: about 62.0 V and 11.0 A. Each threshold has a 10 nF bypass (`C154`, `C155`). The dividers load the sense outputs by about 0.3 %, removed by the calibration.
  - **3.3 V regulator:** `AMS1117` needs a tantalum output capacitor; replaced by `TLV1117LV33`, stable with ceramic capacitors, same pinout.
  - `R76` (12 V on the 6 V enable pin of `TPS54331`) is not fitted; `TERM_EN` has a pull-down (`R175`).
  - **Firmware rules:** pulse `TRIP_RST` only (SET and RESET high together release the latch), switch off the internal reference of the `DAC80502` before using the outputs, limit the output power to 300 W.
  - **Known deviation:** `V_PRE` runs from about 2.6 V to 63 V, the recommended `LM5177` range is 3.3–60 V (85 V abs max). Accepted for v1. If regulation is poor near 0 V, raise `R100` from 976 Ω to about 1.3 kΩ, which costs about 7 W more at 10 A.
- **Pre-regulator FET loss at `VGS` 5 V (estimate, 2026-12-19).** `BSC070N10NS5` is specified from 6 V; the `LM5177` drives 5 V, where the curves give about 11 mΩ (read off a graph), about 18 mΩ hot. Worst case is 30 V / 10 A (buck): the output-side high-side FET conducts all the time, about 1.8 W, and the whole bridge about 3.5 W plus switching. At `50 K/W` that is close to 90 K of rise on one FET, so measure it with the thermal camera at 30 V / 10 A before any long run and lower the continuous current in firmware if it passes 110 °C.
- **Not covered by a test point:** `OUT_N` (probe the `Q52` drain leg), `-5V` (probe the output capacitor of `U24`), `ATRK`; there is no series resistor for loop injection, so lift one end of the sense divider for the Bode test.
- **LM5177 ceiling check (updated 2026-12-21).** See PSU-06 in the [review backlog](#review-backlog-2026-12-21). The earlier 58–60 V proposal exceeded recommended VOUT in simulation.
- **Kelvin sense everywhere:** route dedicated Kelvin pairs from the two parallel `10 mΩ` output shunts to the `OPA2192` current amplifier (`SH_K`), and from the `2 × 5 mΩ` `LM5177` sense resistors to `CSA` / `CSB`.
- **Ground partitioning:** split high-current switching PGND (`CHS4004848` → `LM5177` → pass stage) from quiet analog AGND (`DAC80502`, `ADS1220`, `REF5025`, `OPA2192`), joined at a single star point at the output negative terminal / shunt cold side.
- **Mainboard layout on 6 layers (`2026-12-18`).** Four layers left 700+ connections open between the 10 A pours, so the board went to six: `F` / `In1` AGND + GND_BP / `In2` signal + power / `In3` V_PRE + OUT_N + signal / `In4` PGND + GND_D + GND_BP / `B`.
  - **Copper losses** (DC solver on the routed copper, `20 °C`, 10 A output, 11 A input, 15 A bus): V_PRE `18.5 mV`, OUT_N `26.8 mV`, PGND `19.4 mV`, SH_P `16.5 mV`, PASS_B `18.5 mV`, +48V_BUS `19.9 mV` at `15 A`, each XT60 site to its face switch `≤ 3.6 mV` at `15 A`. The most loaded spot is the `OUT_N` leg of `Q52`, where all `10 A` cross the pad: watch it with the thermal camera at bring-up.
  - **Clearances:** `0.5 mm` for bare 60 V copper (pads, pours), `0.2–0.3 mm` for tracks and vias under solder mask, `2.5 mm` between the bus domain and the floating domain (measured minimum `2.56 mm`, inner layers).
  - **`Q52` / `Q53` legs** (drain `OUT_N`, source `PASS_S`) connect solid to the pours, without thermal spokes: preheat the board before soldering them.
  - **Under the heatsink** (`60 × 60 mm`, `5 mm` above the front side) only low parts are allowed: `C58`, `C82`, `C83`, `C84`, `C90` (`14.3 mm` tall) sit on the back for this reason.
  - **XT60 direction:** the mating faces of `J1`, `J3`, `J5`, `J7`, `J9`, `J11` sit at the board edge (`x = 160 mm`), power pins at `x = 143.65 mm`. Pin 1 (chamfered side of the plug) is `GND_BP`, pin 2 is `+48V`. Check the polarity with a multimeter before the first power-up.
  - **Vias in pads** need the filled and capped via option at the fab. Most vias have a `0.125–0.15 mm` annular ring: ask the fab to confirm it for `2 oz` outer copper. The dielectric thicknesses in the board file are assumptions, to be replaced with the fab's 6-layer 2 oz / 1 oz stackup.
  - **`LM5177` supply and current sense:** `C146` (`1 µF`) sits `2.6 mm` from the gate-supply pin 31 and returns to `PGND`; the `22 µF` capacitors stay as bulk. `PRE_CSA` / `PRE_CSB` run as a pair from the shunts (`30 mm` / `28 mm`), with the filter capacitor `C65` at the pins. Check the switching current waveform and `VCC` ripple at bring-up.
  - **Shunt Kelvin tap:** `R127` takes the high side of `R118` / `R119` through its own via to the back pour, isolated from the front pour by a rule area. The tap is `~0.1 mΩ` off the shunt pads (DC solver), about `2 %` of the `5 mΩ` shunt, so the current reading needs a calibration; the first routing was `0.31 mΩ` off (`6 %`).
  - **Teardrops and silkscreen:** teardrops on pads and vias. 89 references have no free space on the silkscreen and are only on the `Fab` layers (for example `C147`, `R121`, `J4`, `J6`, `J14`, `U23`).
- **Expansion header and buzzer (`2026-12-14`, `mcu` sheet).** `J17` (2×5, 2.54 mm, **DNP**, `C492422`) exposes `+3V3_D`, `+5V`, `GND_D`, `USART3` (`EXP_TX` = PC10, `EXP_RX` = PC11), `I2C1`, `EXP_EN` (PC12) and `EXP_DET` (PD2, 10 kΩ pull-up on the mainboard, the plug-in board pulls it low). All pins checked against ST open pin data for `STM32H7B0VBTx` (`2026-12-14`). Buzzer `BZ1` `FUET-8530-05` (C2690509, passive magnetic, 8.5 × 8.5 × 3 mm, 2.7 kHz, 3-7 V, 80 mA; 2091 in stock, $0.252 at 1+, `2026-12-14`), low side through an `AO3400A` (`C20917`) from `+5V`, `BAT54WS` flyback, 100 Ω gate resistor + 100 kΩ pull-down, PWM on PA1 (`TIM2_CH2`, its own timer so the tone does not share a period with the fan or backlight PWM). Checked against the Fusheng drawing (`2026-12-18`): pad 1 is `+`, pad 2 is `-`, pads 3/4 are mechanical. The datasheet gives no recommended land pattern; the 1.8 mm corner pads cover the corner terminals.
- **Open sourcing items (`2026-12-11`, research, not decided):**
  - *Inductor second source* for `SER2915H-103KL` (Coilcraft DS 644: 10 µH, DCR 2.05 mΩ max, Isat 21.5 A at 20 % drop, Irms 20 A at ΔT 20 °C, height 15.36 mm; LCSC C19276042, 50 pcs, $10.00). **Pick: COILMX `MTP2918E-100M-H`** (C20069087, 303 pcs, $2.81, `2026-12-11`): DCR 2.86 mΩ max, Isat 30 A (~20 % drop), Irms 28 A (ΔT 40 °C), 27.9 × 19.8 × 17.78 mm max; its recommended land pattern is the same as Coilcraft's SER2900 one (6.35 / 5.08 / 5.28 / 11.56 / 5.59 / 5.33 / 2.41 mm, both datasheets), so it fits the same footprint. It is 2.4 mm taller (SER2918H size): check the enclosure fit. Electrically it matches `SER2918H-103KL`, not 2915H: DCR +0.8 mΩ (~+0.03 W at 5.8 A). Also checked: Fangcheng `FC-SE2915-100M` (C7466127, 247 pcs, $1.81): DCR 1.86 mΩ max, Isat 23.4 A at 30 % drop, Irms 32 A at ΔT 40 °C, same electrical as SER2915H, but its land pattern is different (pads 6.0 wide, 10.43 apart): it needs its own footprint. Datasheets in `datasheets/`.
  - *Heatsink:* **chosen: Wakefield-Vette `SKV606021-AL`** (60 × 60 × 21 mm skived aluminium, `0.90 K/W` at 200 LFM / 1 m/s, `7.9 K/W` in still air, datasheet `datasheets/SKV606021-AL.pdf`). Target `≤ 1.0 K/W` for 28 W. DigiKey 345-2035-ND: 703 in stock, HKD 76.63 (about $9.8) from a search index on `2026-12-18`, not confirmed on the live page; manufacturer lead time 16 weeks.
  - *Heatsink mounting (MECH-1, `2026-12-18`):* the push pins in the box do not fit (maximum stack 4.0 mm PCB + part, ours is about 6.2 mm). Use 4 × M3 screws through `HS1`–`HS4` (53 mm square), **5.0 mm nylon spacers** (OD 6 mm or less) and **nylon washers or standoffs on the back**: signal tracks and the `U37` pins are next to `HS1`. The TO-220 height is 4.30–4.57 mm, so a 4.5 mm spacer could leave no contact: put a **1.0 mm soft insulating gap pad** (5 W/mK or better) on each tab of `Q52` / `Q53`, compressed to 0.43–0.70 mm. The tabs are `OUT_N`, so the pad must insulate. The heatsink holes read about 3.0 mm on the drawing (no dimension given): they may need drilling to 3.2 mm.
  - *Housing fit (MECH-1, `enclosure/fit/fit.py`, 0 FAIL):* the board sits turned by 180° (XT60 to the left wall, heatsink in front of the fan), 38 mm above the module floor level. **An air duct from the heatsink to the fan is required**: without it the box average is at most 0.45 m/s, half of the rated 1 m/s. The four heatsink holes also carry the board; the XT60 side needs two support posts without screws under the bus pour (x = 120–126 mm). Duct, posts and the plug allowances are not designed or tested yet.
  - *Housing v0.3 (MECH-3, 2026-12-19, `enclosure/psu_housing.py`, STEP files in `enclosure/out/`):* 2-unit base with a screwed lid, 2 mm aluminium front plate, heatsink standoffs, two support posts under the XT60 side and the air duct. Changes from v0.2: the board sits 5.5 mm further to the left (40 mm left for the XT60 plugs, the minimum), so the duct now covers 99 % of the heatsink width (was 87 %); the duct is an S-curve with a collar over the last 10 mm of the heatsink, held by the 4 fan screws; the output toggle moved up 12 mm, because its assumed 20 mm body overlapped the board edge in v0.2. The duct keeps 1 mm to the shell and coupling bosses instead of 3 mm (plastic to plastic). The flare to the fan is only 4.3 mm long, because the coupling bosses end just before the fan. `psu_housing_check.py` still reports 3 FAIL lines, from two heatsink standoffs 0.65 mm from `C84` and 1.30 mm from `C83` (plastic, keep them non-metallic and test the fit before gluing). Open: the cable exits of the `R`, `T1` and `B1` coupling sites, next to the duct, are not designed. The toggle body, the Ø14 knobs, inserts and foam seal are assumptions. Air flow is not simulated; nothing is printed or tested yet.
  - *Fan:* Noctua `NF-A6x25 PWM` (60×60×25, 12 V, 29.2 m³/h, 2.18 mmH₂O, 19.3 dB(A), its info sheet); not on LCSC.
  - *Binding posts / knob / keys:* candidates Hirschmann PKI 10 A and Pomona `73095-0` (ratings from distributor listings, not DS); knob DAIER `KN-2515` (Ø25, 6 mm bore, D-flat not confirmed); 12×12 tactiles on LCSC (C14206, C14248) are at `0` stock. Not chosen.
  - *Masses:* EC11 3.5 g (distributor, not DS); SKM10C, NXA, Noctua: not in their datasheets → weigh samples.
  - `CHS4004848`: DigiKey (`-B`) not in stock, 6 weeks; Mouser 88 weeks (search snippet). `SKM10C-12`: `0` on LCSC.
- **Front-panel high current:** `10 A` output wires/busbars bolt directly to M4 ring lugs on the Mainboard and pass straight to the front 5-way binding posts; never route >`500 mA` through the `2×25` header.
- **EasyEDA footprint verification:** verify thermal pads and pin-1 orientation on `LM5177DCPR`, `DAC80502DRXR`, `CH343P` and `BSC070N10NS5` against the datasheets before placement.
- **Test pads:** `V_48V_BUS`, `V_PRE`, `V_OUT`, `V_12V_AUX`, `V_5V`, `V_3V3_D`, `V_3V3_A`, `V_REF_2V5`, `DAC_VSET`, `DAC_ISET`, `ATRK`, `I2C1`, `SPI1`, `SWD`.
- **LM5177 values (`2026-12-10`, SNVSBU4D §9.2):** `fsw = 200 kHz` (`RT = 150 kΩ`), `Rcs = 2 × 5 mΩ` (peak limit `15.4 A` min / `23.4 A` max; `MTP2918E-100M-H` Isat `30 A`, from `2026-12-11`; was `SER2915H-103KL` `21.5 A` at 20 % drop), `RSLOPE = 154 kΩ`, `RCFG = 1.15 kΩ` (R2D setting #2 of the electrical table, window `1.1155–1.1845 kΩ`; it is row 3 of Table 8-1, which prints the value rounded as `1.3 kΩ`, outside that window: no spread spectrum, hiccup on, PSM 10 %, average current limit off), `MODE = VCC` (forced PWM), `BIAS = 12 V aux`, FB `121 k / 1.96 k` (`62.7 V` ceiling), UVLO `301 k / 10 k` (on at `~40 V`), compensation `32.4 kΩ + 22 nF // 120 pF` from §9.2.2.12 (eq. 3 / 46–48, `ACS = 10`, `gmEA = 600 µS`) for this power stage: `Rcs = 2.5 mΩ`, `Co ≈ 300 µF`, `Dmax = 0.23` (48 → 62.7 V), `Rout = 6.2 Ω`, boost pole `171 Hz`, RHP zero `58 kHz`, target `fbw = 5 kHz` (`< fRHP/3`, `< fsw/20`); zero `225 Hz`, HF pole `41 kHz`. The TI example values (`1.91 kΩ / 47 nF`) were for a `16 V`, `130 µF` stage.
- **Tracking amp:** `ATRK = (V_PRE - OUT_N) × 10k/619k + 31.9 mV`; SS current `10 µA × 1 kΩ` adds `~0.6 V` on `V_PRE`, acceptable.
- **TPS54331 5 V:** `22 µH`, `2 × 47 µF`, FB `10.2 k / 1.96 k` (`4.96 V`), compensation from Table 1, row `12 V → 5 V` with ceramic output caps: `49.9 kΩ`, `4.7 nF`, `39 pF` (the first values were the `3.3 V` row). Our `2 × 47 µF` is more than the table's `2 × 33 µF`, so the crossover only moves lower.
- **Ground:** `PGND` / `AGND` / `GND_D` meet only at net ties `NT1` / `NT2`; place `NT1` at the cold end of the output shunt.
- **Generated schematic:** the sheets are generated from a script: one net label per pin, parts grouped by function under a title (decoupling next to its IC). Every net is also listed in `connections.md`.
- **CV / CC loop stability (`2026-12-10`):** small-signal model with the pass stage as a transconductance (`gm` 2–60 S per FET, `0.05 Ω` ballast, 2 FETs), `101 µF` output capacitance (ESR ignored, worst case), sense gain `1/24` (CV) and `0.25 V/A` (CC), `OPA2192` GBW `10 MHz`, gate pole (`~29 Ω`, `11 nF`). The first values (`2.2 nF + 4.7 kΩ`) gave a CV phase margin of only `4–17°` and a CC crossover above `400 kHz`. Now: CV `10 kΩ` / `68 nF + 10 kΩ` (`Kp = 1`, zero `234 Hz`): crossover `0.2–2 kHz`, phase margin `≥ 52°`; CC `10 kΩ` / `39 nF + 100 Ω` (the CC plant is flat, so almost pure integrator): crossover `0.4–3 kHz`, phase margin `~90°`, for loads `6 Ω–6 kΩ`. Not modelled: integrator wind-up at CV↔CC handover, `V_PRE` tracking interaction. Confirm with a load-step test.
- **Pass FET SOA and current foldback:** `IPP075N15N3G` SOA (datasheet fig. 3, `Tc = 25 °C`) at `60 V`: about `15 A` for `1 ms`, `4 A` for `10 ms`, `~1.5 A` DC; derate ×0.6 at `Tc = 85 °C`. Worst case is a short at `60 V`: `V_PRE` (`~330 µF`) needs `~2 ms` to fall at `10 A`, so each FET would see `60 V × 5 A` for `2 ms`, at the edge of the derated SOA. A `12 V` zener + `270 kΩ` from `OUT_N` into the CC summing node folds the limit back by `(Vds − 12.6) / 6.75 A`: `3 A` total (`1.5 A` per FET) at `Vds = 60 V`, inside the `10 ms` line even derated. At the normal `Vds ≈ 2 V` the zener does not conduct. Recovery depends on the preregulator model and commanded current. Verify under PSU-13.
- **`V_PRE` ripple current:** `~3.1 A rms` at `10 A` (buck-boost in boost at low input margin). Carried by `4 × 2.2 µF + 4 × 4.7 µF` X7R `100 V` 1210 next to the output FETs (`< 0.5 A` each); the three `100 µF` electrolytics only hold the bulk.
- **Input protection:** `SMCJ54A` clamps at `87.1 V` (17.3 A). The ideal-diode controller is `LM5050-1` (IN / OUT / GATE / VS `100 V` abs max) instead of `LM74700` (`65 V` abs max). The brick input is rated `36–76 V`; the clamp protects against reverse and short transients only, sustained over-voltage is the frame supply's job.
- **`SKM10C` fuse:** Mean Well asks for a `1 A` delay-type fuse on 48 V models: `0452001.MRL` (time-lag NANO2).
- **Brick footprints:** the Cosel and Mean Well drawings show the pin side (bottom view) next to the top view. The first footprints were drawn from the bottom views, which swaps `+VIN` / `-VIN` and `+VOUT` / `-VOUT` (the hole pattern is symmetric, so DRC does not notice). Both are now drawn from the top view, and the Cosel footprint has the 2 × M3 baseplate clearance holes (`47.24 × 26.16 mm`, diagonal).

- **Transient simulation (SIM-1, `2026-12-10`).** ngspice testbench of the linear stage with a behavioural LM5177 tracking model ([sim/](sim/README.md), with plots). The first run showed integrator windup: a 1 A to 10 A step at 30 V dipped to 19.8 V and overshot to 41.8 V, and CV to CC handover let 9.8 A through with ISET at 5 A. Fix now in the schematic: each OPA2192 output drives the diode-OR through a series resistor (1k CV, 330R CC) with the feedback taken after it and a BAT54S clamp to AGND/+5V; CV is clamped at most 0.3 V above CC (BAT54); faster PI (CV 4.7nF + 47k, CC 4.7nF + 2.2k, 22pF); gate pull-up 2.2k; 100 uF added across V_PRE to OUT_N. Results with 200 uF output capacitance: CV step 27.4-32.6 V, CC step peak 5.56 A, CV to CC handover peak 9.9 A for ~0.2 ms, short at 60 V: 94 A peak, above 11 A for 37 us (OCP threshold crossed at 9.6 us, 9 mJ per FET up to that point). Checked against the IPP075N15N3 SOA (datasheet fig. 3, Tc 25 C) per FET: 0-10 us peak 46 A at 53 V (10 us limit is several hundred A), 10-100 us 18 A at 58 V, 0.1-1 ms 2.1 A at 50 V, 1-8 ms 3.1 A at 38 V; estimated Tj rise from Zth(t) under 40 K. At least 3x margin at Tc 25 C; it stays inside after derating to Tc 80 C, the 1-10 ms region with the least margin), firmware ramp of VSET (3 V/ms) gives no overshoot. A VSET step from 0 still overshoots ~4 V, so the firmware must ramp. Loop PM drops to 44 deg at 330 uF external load: spec max external capacitance 220 uF and verify with the Bode test.
- **Loop design, by the book (SIM-2, `2026-12-10`, [sim/control_analysis.md](sim/control_analysis.md)).** Small-signal model validated against ngspice .ac (crossover within 2%, PM within 0.3 deg), PM/GM over a grid of FET gm, load and output capacitance, Nyquist and pole map, ITAE optimisation of the PI values under PM >= 50 deg / GM >= 10 dB, Monte Carlo (300 small-signal runs, 40 ngspice runs). Finding: the FET transconductance falls to ~0.02 S at no load, where the CV plant becomes an integrator and a PI alone leaves 6-9 deg of phase margin (76% overshoot on a 0.2 V step), whatever its values. Fix, now in the schematic: 1 nF Cff phase lead (in series with 10k, so the diff amp HF gain stays ~1: zero 640 Hz, pole 16 kHz) across both 240k sense resistors, CV PI 220pF/3.6k, CC PI 270pF/3.3k, and a ~20 mA bleeder (2x BSP135 depletion FET + 82R) so the pass FETs never run below ~20 mA. Result: CV PM ~67 deg at no load, no-load step overshoot 0%, T1 29.3-30.6 V (was 27.4-32.6 V). The first Monte Carlo (40 ngspice runs) was on the PI-only candidates; the Monte Carlo of the final Cff design (1000 small-signal + 120 ngspice runs, BOM tolerances) gives 99.6% of runs with PM >= 45 deg and GM >= 6 dB at no load, 0.1 A, 1 A and 10 A (worst PM 43.2 deg at no load, worst GM 7.0 dB at 10 A), see sim/control_analysis.md section 11. Costs: GM sits at ~10-13 dB, the CV-to-CC handover peak is 9.2-9.6 A for ~0.2 ms, Cff raises the gain of output ripple into the sense amp (~28 dB above 17 kHz), the bleeder burns 1.2 W at 60 V and offsets the current reading (firmware calibrates it out). The FET model is generic, so the loop is measured at no load and 0.1 A at bring-up.
- **Loop values from the routed board (SIM-4, `2026-12-18`, `sim/sim4_parasitics.py` and `sim/sim4_ng.py`).** These values replace the SIM-2 ones above. With the sense amplifiers modelled as real op-amps (output impedance, input capacitance) and the copper of the board, the SIM-2 values were marginal: CV gain margin `1.6 dB` at 10 A with `0.1 Ω` capacitor ESR, unstable in the small-signal model at `0.3 Ω`, and only `10°` of local phase margin in the voltage sense amplifier. Now: Cff series resistors `R121` / `R124` `33 kΩ`, `15 pF` across the feedback of the voltage sense amplifier and its mirror (`C147`, `C148`), CV `220 pF / 2.2 kΩ`, CC `560 pF / 2.2 kΩ`, output isolation `R126` / `R130` `330 Ω`. Model results for ESR `0.05–0.3 Ω`: CV PM `≥ 55°`, GM `≥ 8 dB`; CC PM `≥ 75°`, GM `≥ 12 dB`. The load-step, handover and short-circuit transients stay close to the old ones. Trace inductance, stray capacitance and the ESR of `C89` / `C90` are estimates, and the ngspice `.ac` runs at 10 A did not converge, so measure both loops at bring-up.
- **Loop values after CR-2 (SIM-5, `2026-12-19`).** The new OCP filter took away a capacitor that had also helped the current loop: with the SIM-4 values the CC gain margin fell to 6.7 dB at 10 A. Now `R121` / `R124` 47 kΩ, `R135` 1.5 kΩ, `C104` 1 nF C0G. Model, ESR 0.05–0.3 Ω, no load to 10 A: CV PM ≥ 51°, GM ≥ 10.9 dB; CC PM ≥ 84°, GM ≥ 10.0 dB. Monte Carlo with part tolerances and 0–125 °C junction temperature (5000 runs per case): no unstable case, at least 99.9 % with PM ≥ 45° and GM ≥ 6 dB (worst PM 43°, worst GM 7.9 dB). ngspice agrees where it converges (CV 5 A: 66.8° and 11.6 dB; CC 4 A: 80° and 10.4 dB at 0.3 Ω); `.ac` at 10 A did not converge. A short at 60 V stays below the OCP threshold after the filter (2.10 V against 2.29 V). Op-amp offset only shifts the DC value.
- **Diff-amp vs FB ratio.** OUT_N sense gain is 10k/619k (1/61.9) and the LM5177 FB divider is 1/62.73, so the tracking headroom drifts from ~2.0 V at low Vout to ~2.8 V at 60 V. Benign (more FET dissipation at the top end, ~8 W at 10 A); left as is.

## Status (`2026-12-19`)

Done:
- [x] Requirements & v1 architecture defined (`2026-11-19`), Open Lab Frame module (`2026-11-26`)
- [x] Safety Wave 0 requirements S1–S7 written and approved (`2026-12-10`)
- [x] ARCH-1 low-side linear stage with hardware tracking (`2026-12-10`)
- [x] Mainboard schematic: 6 hierarchical sheets (`bus`, `power_in`, `prereg`, `linear`, `measure`, `mcu`), ERC 0 errors (735 warnings, all pin-type warnings of imported symbols), every part has a footprint and an LCSC code or an External source
- [x] Netlist imported into `bench_psu.kicad_pcb` (footprints unplaced, `160 × 100 mm` outline), `connections.md` generated
- [x] SPICE simulation SIM-1 / SIM-2 and by-the-book loop design of the linear stage ([sim/](sim/README.md)) (`2026-12-10`)

Next:
- [x] Layout pass (`2026-12-10`): functional groups with titles, no overlapping text, A3/A2 sheets; review fixes F1–F3, F5, loop compensation, brick footprints
- [ ] Stefan: review the schematic in KiCad
- [x] Harting `F48` footprint redrawn from drawing `0906148X901` rev D (`datasheets/09061486901_drawing.pdf`): row `z` nearest the board edge (`5.3 mm`), fixing holes `2 × Ø2.8` `2.54 mm` below `z`, `88.9 mm` apart, offset `1.27 mm` towards position 2
- [ ] Order samples / confirm stock: `CHS4004848`, `SER2915H-103KL`
- [x] Module bus interface (`2026-12-11`): `backplane` sheet replaced by `bus` (MODULE_INTERFACE v0.2), see Design notes. Not verified: MP9486 loop values, face-switch turn-off time, hot-swap on the bench
- [ ] Stefan: review the `bus` sheet; decide MCU pin trade-off (LCD_RST# tied to NRST, no free GPIO) and the display (see Design notes, Display)
- [x] Mainboard PCB placed and routed on 6 layers (`2026-12-18`): DRC 0 errors, 0 unconnected, netlist identical to the schematic
- [x] Layout review fixes (`2026-12-18`): XT60 connectors turned to face the board edge, `LM5177` decoupling and current-sense pair, CAN pair rerouted, tracks straightened, vias moved off pad edges
- [x] Teardrops, silkscreen cleanup, loop simulation with the copper of the routed board and new loop values (`2026-12-18`)
- [x] CR-2 review fixes, hot-swap soft start and SIM-5 loop values in schematic and layout (`2026-12-19`): DRC 0 errors, 0 unconnected, netlist identical to the schematic
- [ ] Stefan: review the routed Mainboard in KiCad
- [ ] Front Panel PCB
- [ ] Re-estimate the cost tables for BOM v2

### Review backlog (2026-12-21)

The [validation report](sim/review_2026-12-21/README.md) records the circuit assumptions, sources and limitations. The case names below map to [98 transient results](sim/review_2026-12-21/results.csv) and [runnable decks plus 48 AC cases](sim/review_2026-12-21/cases.zip). See the [waveforms](sim/review_2026-12-21/waveforms.png). Baseline 0971ced uses the r6 BOM and SIM-5 values. All figures below are simulated or calculated. The latch, physical failure, device heating and converter switching are outside the transient model.

For each item, record the board revision, operating point, load, cable, temperature, evidence and residual limits. Keep hardware checks open until measured. Archive new runs separately so the original failures remain reproducible.

#### Before ordering the Mainboard

- [ ] **PSU-01 · Independent protection at the load.** R131 and R172 use the same V_SENSE for CV and OVP. At 30 V into 30 Ω, `sense1` (1 Ω fault at 14 ms) and `swapped` reached 62.35 and 62.20 V while V_OVP stayed below 1.043 V against a 2.152 V threshold. Add an independent differential measurement across the local terminals, a bounded remote correction and a latched fault on excessive deviation from the command. Define allowable cable drop and peak excursion versus setpoint, including low-voltage loads. A fixed 62 V cutoff alone cannot protect them. Prove a single feedback fault cannot drive OUT to the rail.
- [ ] **PSU-02 · SENSE fault energy and wiring.** At 60 V each 100 Ω, 125 mW link R102/R103 can initially see 9 W with SENSE shorted and about 36 W with crossed leads. Limit current on both paths. Check pulse ratings, bias errors, backfeed with power off and behaviour after a link opens. Replay `sense1/10/100`, `swapped`, `poslost`, `neglost` and `bothlost`. Static open-wire results of 29.90–29.91 V or 29.72 V at a 30 V setting do not cover intermittent contact. Include hot disconnect, loss of a power lead and reconnection. Verify safe fallback or latched shutdown with a protected dummy load.
- [ ] **PSU-03 · Fault timing and reset priority.** C109 (100 nF to +3V3_A) loads TRIP_SET. A 2 V change takes 200 nC, about 10 µs at an assumed 20 mA. R146 gives a 10 ms decay constant. OVP exceeded threshold for about 5.2–6.8 µs on load release and OCP for about 23 µs in `c100l2r1`. Model U31/U32, D30–D32, C109, U33, Q54, switch and PRE_KILL together. Separate power-on reset from the fast fault input and make fault assertion dominate reset. Establish allowed latency from device stress. Record comparator inputs/outputs through TRIP_SET, TRIP, gate and disconnect. Test slow ramps, short pulses, brownouts, stuck reset, simultaneous SET/RESET and restart into a fault. Require safe startup and no unintended re-enable.
- [ ] **PSU-04 · ADC input protection.** PC0/PC1 share V_SENSE/I_SENSE. Generic negative clamps in `probesense1`, `probeswapped` and `probeshort5` drew 6.41, 6.49 and 5.86 mA on PC0 against a 5 mA negative injection limit. The `isol*` experiment reduced this to 1.39–1.44 mA with 2.2 kΩ in the clamp path. Evaluate branch isolation or buffers outside CV/CC. Verify actual pad types, both polarities, total injection, unpowered rails, reference errors and ADC settling on both channels before selecting values.
- [ ] **PSU-05 · Shared reference.** U35 VREFIO powers up as a source on U34's VREF_2V5 rail, also used by the protection dividers. Make reference shutdown the first DAC transaction. Evaluate hardware isolation during startup, reset, interrupted SPI and stalled firmware. Scope the shared rail and thresholds across supply sequences and confirm the output stays inhibited until stable. Track firmware work in [code.md](code.md#validation-backlog).
- [ ] **PSU-06 · Reconcile S3, S7 and tracking.** The 61.96 V nominal OVP estimate plus 2 V assumed unlimited tracking. R89/R90 and the LM5177 feedback tolerance instead give a static ceiling of 61.99–63.49 V before leakage or overshoot. This can exceed the 63 V project limit. At 0.30 Ω internal ESR, `uv56/57/58/59` peaked at 59.66/60.68/61.70/62.71 V on V_PRE. Neither 58 V nor 56 V is a qualified limit. Check startup, zero output, dropout, remote correction, divider loading and tolerances against the [3.3–60 V recommended range](https://www.ti.com/lit/ds/symlink/lm5177.pdf). Establish an independent rail ceiling. Decide between a reduced guaranteed range, manufacturer validation or a higher-rated stage for 60 V.
- [ ] **PSU-07 · Stability with remote leads.** Reproduce the 30 Ω → 3.2 Ω → 30 Ω case at 30 V with 20 mΩ and 2 µH per conductor, 0.1 Ω sense leads and 50 mΩ capacitor ESR. In the 17–18 ms interval `c100l2r1slow10` gave 4.089 Vpp (10 µF, 10 µs edge) and `c100l2r1` gave 0.668 Vpp (100 µF, 1 µs). The 50 ns run `fine` agrees. Two right-half-plane poles appeared at 100 µF. Compare `h100l2slow10` and `h100l2` with C96/C97 at the local lugs and R120/R123 still remote. Late oscillation fell below 1 mV in those models but the 100 µF release peak rose from 30.97 to 31.62 V and I_SENSE_F reached 2.493 V against 2.292 V. Optimise damping and crossover with realistic source, lead and load models. Require stability, acceptable peak deviation and correct trip behaviour together. Do not extend OCP delay to hide the event.
- [ ] **PSU-08 · Current range and headroom.** With 30 V commanded, 2.8 Ω and a 2.5 V DAC limit, `max0.0001` averaged 9.888 A through the shunt and 9.867 A at the load. `max0` gave 10.087 A through the shunt. Measure actual Kelvin pickup, tolerance, drift and bleeder current. Budget DAC and ADC range for calibration at both temperature extremes. Verify 10 A at the terminals or revise the rating. Recheck OCP after any gain change.
- [ ] **PSU-09 · Small-current control.** At a nominal 50 mA into 10 Ω, `base0.05` gave 285 mA at the load with 375 Ω fixed amplifier output resistance. `zo300` gave 29 mA plus bleed. Compare `nod250.05` and `r4k0.05` only as diagnostics. Use a vendor OPA2192 model, realistic Q50/Q51 and measured D25 current to test U30 saturation, startup and CV/CC recovery. Verify delivered current separately from the shunt. Specify the lowest controllable current before deciding on a second range. The ideal 20 mA sink is unreliable near zero.
- [ ] **PSU-10 · Release checks.** KiCad 10.0.8 on a copy with zone refill gave zero ERC/DRC errors, zero unconnected items and zero parity errors. Inspect the +5 V via at (55.9, 58.4) mm and resolve 20 unavailable-library warnings. Classify the 416 parity warnings (199 footprint comparisons, 199 field comparisons, 18 U37 unconnected-pin suffix differences). Confirm library mappings, actual nets and the six-layer stackup. Save fresh full reports against the exact release files and document any accepted warnings.
- [ ] Review test access for OUT_N, −5 V and ATRK and add a loop injection point if space permits. Confirm probe access with the heatsink fitted and check mounting pressure and electrical isolation.
- [ ] Define a duration, cooldown and temperature limits for the 350 W burst mode. Keep it disabled until the input, brick and cooling margins are measured.
- [ ] Resolve the fan interface. `J16` switches power over two wires, while the selected NF-A6x25 PWM has dedicated PWM and tach signals. Prefer continuous 12 V with dedicated PWM and tach feedback. Verify startup, low-speed operation and response to a stalled fan.
- [ ] Dry-fit the enclosure with real parts and harnesses. Check the standoffs near `C84` (0.65 mm) and `C83` (1.30 mm), against the 3 mm CAD target. Relieve the standoffs locally if needed. Model plugged cables and bend clearance at the `R`, `T1` and `B1` couplers before printing the full enclosure.

#### Prototype validation and release limits

- [ ] **PSU-11 · Load steps and handover.** Extend [sim4_ng.py](sim/sim4_ng.py) beyond the first edge at 14 ms. Report application and release at 18 ms separately, including absolute peak, error from command, final value and settling band. At 30 V and 0.10 Ω ESR, `cv10` reached 28.274/31.893 V and took about 14.6/15.6 µs to return within 1% of the final operating point. `release30` peaked at 32.587 V and took about 102 µs. `release60` peaked at 61.462 V. At 0.30 Ω internal ESR, the 30 V test spans 27.78–32.13 V. Resolve the gap to the 20 mV target with a specified load slew, lead impedance and bandwidth. Replay `cc`, `handover`, startup under load, 60 → 5 V down-programming and both load edges. Capture switching ripple separately on hardware.
- [ ] **PSU-12 · Stability envelope.** The earlier 30 V / ~10 A CV estimate of 62.7–73.9° covers a narrower load set. Review every unity crossing, phase wrapping, poles and minimum distance to −1 in CV and CC. At 0.5 µH per lead, 100 µF and 9.42 A the model gave about 27° separation at unity. Include light load, 10 A, temperature, measured leads, ESR/ESL, converter switching and the complete latch. Compare against Bode measurements and the 45° phase-margin target. Publish tested cable and capacitance limits. For 10 mF, `big2` first reaches 29.7 V near 33 ms and crosses OCP at startup. Verify charging with protection active and delay the load step until settled.
- [ ] **PSU-13 · Short and recovery.** In `long5` a 4 ms fault at 60 V / 5 A command peaked near 34 A through the shunt and took about 11.1 ms after release to return to 59.4 V. Compare `shortwire` and `ret2`. Establish the isolated 48 V rail's energy return path and what happens if the converter cannot sink current. Capture terminal discharge independently of shunt current, filter response and latch action. Check each Q52/Q53 VDS and ID trajectory, sharing, hot SOA, repeated faults and recovery. The legacy `short` 60 V / 10 A command is simulation-only. Qualify shutdown with limited energy before higher-stress tests.
- [ ] **PSU-14 · Residual output.** About 201 µF stores 0.362 J at 60 V. Distinguish switch opening from discharge. Test OUTPUT OFF, loss of bus power and external stored charge. Define a measured indication threshold, then verify the display and remote status throughout decay.
- [ ] Characterise Q50/Q51 and R106 versus voltage and temperature. For 201 µF, 10 kΩ and an assumed constant 15–30 mA sink, 60 → 5 V takes 0.33–0.61 s and the initial total dissipation is 1.26–2.16 W. Check actual discharge, shunt offset, minimum controllable external current and local vs remote calibration (100 Ω in series with 240 kΩ gives about 25 mV difference at 60 V). Show residual voltage during discharge. Decide on active discharge and a low-current range from measurements.
- [ ] **PSU-15 · Thermal qualification.** At 30 V / 10 A, assuming 32.3 V preregulation, 95% stage efficiency and 94% brick efficiency gives about 62 W heat before auxiliaries. An ideal 20 K bulk rise needs about 9.3 m³/h through the combined heat paths. The 4 m³/h fin estimate is local. Even 40 W into that stream would raise its mean temperature by about 30 K. Compare duct and bypass flow, grille pressure drop, seals and possible recirculation using CFD if useful, then measure flow with the lid on. Log ambient, air in/out, Cosel derating, pass sink, bridge devices, inductor, shunts and Q52 pad to equilibrium at 30 V / 10 A and, once qualified, 60 V / 5 A. Test stalled fan and NTC faults. Set continuous limits and foldback from measured margins.

#### Front panel and renders

- [ ] Review the [v0.4 exterior study](enclosure/v04/hero.png), [front view](enclosure/v04/front.png) and [control detail](enclosure/v04/detail.png) against v0.3. Test the 21 mm dials with gloved fingers, plugged leads, key travel and screen reflections. Select actual 2 mm SENSE sockets and a maintained illuminated switch that retains the hardware interlock. Verify the panel PCB, harness, LED drive, standby behaviour and mechanical clearances before adopting the [STEP](enclosure/v04/housing_v0.4.step).
- [ ] Reconcile legacy 3U, F48, unplaced PCB and isolation references with the routed two-unit design. Confirm model designation and power marking before adding cabled and paired-module renders.
- [ ] Make OUT and SENSE easier to distinguish with spacing, clear labels or distinct SENSE connectors. Differentiate the `ON/OFF` key from the hardware `OUTPUT` toggle.
- [ ] Try a darker faceplate for label contrast and a small front-bezel chamfer within the 2U envelope. For the hero render, use the lower camera, soft light and matte blue-grey shell from the review preview.

## Schematic
`bench_psu.kicad_sch` (6 hierarchical sheets). PDF export: [`bench_psu_schematic.pdf`](bench_psu_schematic.pdf). Net list per sheet: [`connections.md`](connections.md).


## Software
`code.md`


## Tests

### Safety Wave 0 (before powering the Mainboard)

The [review backlog](#review-backlog-2026-12-21) takes precedence over earlier nominal estimates. Qualify the protection chain with the power stage inhibited first. Keep every powered test inside the validated voltage, current, power and thermal envelope.
1. **S1:** with a current-limited `48 V` lab supply on the bus pins (one site, `+48V_<site>` and `GND_BP`, coupler `PRESENT` shorted to ground): the face switch closes after the `≥ 3 s` delay (measure it), brick and `SKM10C` stay off until `PGD` is high; pulling `ESTOP#` low or leaving it open turns both off and opens the hot-swap (latch re-arms on the `ESTOP#` pulse). Reverse `48 V` at `< 0.5 A`: no current flows (`LM5050-1`).
2. **S2:** `500 VDC` insulation test `GND_BP` ↔ `AGND`: `> 100 MΩ`; visual creepage check `≥ 2.5 mm`.
3. **S3:** inject a voltage on `V_SENSE` (or raise `DAC_VSET` with the loop open): latch trips at `62.0 V ± 0.5 V` equivalent; output switch opens, `V_PRE` collapses.
4. **S4:** qualify current limiting, OCP latency and short recovery separately under PSU-03 and PSU-13. Verify fault dominance and SOA before increasing fault energy.
5. **S5:** heat the heatsink NTC with a hot-air gun: trip at `85 °C ± 3 °C`.
6. **S6:** `OUT_SW` off or `OUT_EN` low opens the switch within `10 µs` at `60 V / 5 A`; no arc, no FET damage.
7. **S7:** verify the independent V_PRE ceiling, including tolerances and transient margin under PSU-06. The nominal 62.7 V FB setting cannot guarantee the 63 V requirement.
8. Power-up: the latch starts tripped; output stays at `0 V` until `TRIP_RST`.

### Power stage bring-up & calibration
1. Rails: `+12V_AUX`, `+5V` (`4.96 V`), `+3V3_D`, `+3V3_A`, `-5V`, `VREF_2V5` (`2.5000 V ± 1 mV`).
2. `LM5177` with output disabled. Validate tracking and dropout on a dummy load within the approved rail range from PSU-06.
3. Tracking: measure headroom over the qualified load range and check the nominal 2.0 V ± 0.3 V target. Exclude combinations over the power limit.
4. Loop: CV/CC step response on the `oscilloscope` (`< 20 mV` overshoot target); the model gives CV phase margin `≥ 51°` and CC `≥ 84°` (SIM-5, see Design notes); a load step of `1 → 10 A` must settle without ringing.
5. EEPROM calibration with a `5.5-digit` multimeter: `DAC_VSET` (0.5, 5, 30, 58 V), `ADC V`, `DAC_ISET` (0.1, 1, 5, 10 A on `electronic_load`), `ADC I`; struct + CRC32 to `M24C64`.

### During PCB layout (checked before Gerbers)
- Trace and via current per IPC-2152 (10 A output path, 15 A input), dT <= 10 C.
- Creepage/clearance: mains side lives in the brick; SELV 60 V nets >= 0.5 mm on bare copper (was 0.6 mm until `2026-12-18`), PE/chassis to SELV >= 2.5 mm.
- Kelvin sense: SENSE_P/N and the shunt sense pairs routed separately from the current path.
- AGND/PGND join at one point next to the shunt; DAC/ADC reference return on AGND.
- Pass FETs and LM5177: copper area, thermal vias and junction estimates at the PSU-15 operating points.
- USB 90 Ohm differential pair (only controlled-impedance net on the board).
- Test points: every rail, CV/CC loop injection point (series 10 Ohm in the sense divider), V_PRE, OUT_N, REF.
- DRC 0, netlist diff against the schematic, JLC stackup in the DRC rules. (Done `2026-12-18`, except the exact JLC 6-layer stackup.)

### Bring-up additions (from SIM-1 and pro checklists)
- Ohmmeter rail-to-GND before power; first power from a current-limited 48 V bench supply (0.5 A).
- Bode plot of CV and CC loops with an injection transformer at 3 Ohm, 30 Ohm, 0.1 A and open load: PM >= 45 deg (SIM-2 predicts the open-load case is the weakest).
- Bleeder current at no load (expect 15-30 mA), firmware offset calibrated.
- Load steps 1-10 A in CV and CC, CV/CC handover, output short at 60 V: compare with SIM-1 numbers.
- OCP/OVP/OTP threshold and latency measured with the scope; latch reset works.
- Ripple and noise at 20 MHz bandwidth with a spring ground lead.
- Thermal camera at the qualified PSU-15 operating points and at 5 V / 10 A once cleared.
- Power-cycle and MCU reset: output stays off until firmware enables it.
- Hot-swap start: scope `+48V_HS` and the input current. Expect a ramp of about 0.6 s and less than 50 mA, then the brick starts. Repeat with a loose, bouncing connector.
- `LM5177`: inductor current and the voltage on `CSA` / `CSB` at 10 A, no skipped pulses; regulation at `V_OUT` 0–1 V (`V_PRE` below the recommended 3.3 V).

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
