> **Superseded on `2026-12-10`** by [MODULE_INTERFACE.md](MODULE_INTERFACE.md): there is no frame any more. Modules couple directly to each other, and a base module supplies power, Ethernet and Wi-Fi. This file is kept for its history and its power and isolation reasoning.

# Open Lab Frame

The mechanical and electrical contract that every module of the kit follows. Decided 2026-11-26 (option A + DC backplane). It replaces the per-instrument desktop shell decided on 2026-11-19.

Status: **draft v0.2 (`2026-11-28`)**. Backplane connector changed from DIN 41612 type M to **type F** (`2026-11-28`) to avoid ~$950 in machined high-current contacts while keeping >2× current margin. Frame parts below were price-checked on `2026-11-28`; custom mechanics and backplane PCB remain marked *rough estimate, not price-checked*.

## Concept

<p align="center">
  <img src="media/open_lab_frame_v0.2.png" alt="CAD concept render of the Open Lab Frame: two 3U rows with eight modules" width="640">
</p>
<p align="center"><sub>CAD concept render v0.2 (2026-11-28, <code>media/frame_concept.py</code>). Front panels are placeholders. The module on its own: <a href="media/open_lab_frame_module_v0.2.png">media/open_lab_frame_module_v0.2.png</a>.</sub></p>

One desktop mainframe holds the measurement instruments as plug-in modules, the same way PXI or the Tektronix TM500 do. The frame supplies **DC power, the host link and timing**. A module slides in, mates with the backplane and runs. No module has a mains inlet, a mains cable or a 230 V part.

The three soldering / rework tools stay out of the frame, in a **rework dock** next to the hand you solder with. Heat, flux fumes and 230 V heaters stay away from the measurement modules. The dock gets its mains power from one switched outlet on the frame.

```
 wall socket (16 A)
      │
 ┌────┴──────────────────── FRAME ───────────────────────────────┐
 │ IEC C20 inlet ─ fuse ─ RCD 30 mA ─ master switch ─ E-STOP      │
 │        │                                   │                   │
 │        │                       contactor (REWORK KILL)         │
 │        │                                   └── IEC C13 out ──────► rework dock
 │  48 V / ≥1 kW AC-DC (PFC, certified)                           │   (iron, hot air, hot plate)
 │        │                                                       │
 │  BACKPLANE: per-slot hot-swap eFuse ─ 48 V ─┬─ slot 1 … slot 8 │
 │             USB 2.0, I²C, triggers, 10 MHz ─┘   (DIN 41612)    │
 └────────────────────────────────────────────────────────────────┘
```

## Mechanics

- **Standard:** 19" 3U Eurocard (IEC 60297-3-101). Off-the-shelf subracks, guide rails and front panels (nVent Schroff, Vector, Hammond class).
- **Layout decision (2026-11-28):** a single-row 168 HP "bookshelf" layout (~93 × 18 cm, [render](media/open_lab_frame_shelf_v0.2.png)) was considered and rejected; the frame stays two 84 HP rows (~46 × 37 × 34 cm).
- **Frame:** desktop case with **two 3U subracks** stacked (6U), **84 HP** per row, a fan tray, and a rear bay for the 48 V supply. Fold-out front feet tilt it about 10° towards the user.
- **Card:** **Eurocard 100 × 160 mm** mainboard, plus a front-panel PCB behind the aluminium panel (the two-board split stays as it was, only the sizes change).
- **Front panel:** 3U, **128.4 mm** tall, width in HP (1 HP = 5.08 mm). A **21 HP** panel (106.3 mm) is the narrowest that fits the shared 3.5" 480×320 TFT in landscape, plus encoders and jacks.
- **Panel layout grid:** TFT top left, encoders on the right, 4 mm jacks / BNCs always on the bottom row at the same height, so cables between modules stay short. Black anodised panel, accent colour on the encoder rings and a thin top strip: yellow = power, cyan = signal, green = measurement, orange = rework, white = hub.
- **Airflow:** bottom to top through each row, fan tray under the lower row, exhaust at the top rear.

### Slot map (168 HP, exactly full)

| Row | Module | Width |
|---|---|---|
| top | `oscilloscope` | 28 HP |
| top | `multimeter` | 21 HP |
| top | `signal_generator` | 21 HP |
| top | `lab_hub` | 14 HP |
| bottom | `bench_psu` | 21 HP |
| bottom | `electronic_load` | 21 HP |
| bottom | `battery_tester` | 21 HP |
| bottom | `component_tester` | 21 HP |

A third 3U row (another 84 HP) is the expansion path. Any 21 HP module can also go into a one-slot **sleeve**: a small case with a 48 V brick, for using it alone, away from the frame.

## Power

| Rail | Source | Notes |
|---|---|---|
| **+48 V** main | Mean Well `UHP-1000-48` (1 kW, PFC, certified; alt `RSP-1000-48`) | SELV; the 48 V return is bonded to PE at one point in the frame (PELV). Cut by the E-stop and the master switch |
| **+5 V_SB** standby | Mean Well `IRM-15-5` (15 W, 5 V / 3 A) | always on while the frame is plugged in; powers the slot ID EEPROMs and the hub's management side |
| **REWORK** mains out | Schneider iCT `A9C20632` contactor after the RCD | one IEC C13 (10 A) for the dock; dropped by E-stop, master switch or Rework Kill |

- **Inlet:** IEC **C20** (16 A), not C14 (10 A). Frame at full load (~0.8 kW) plus the rework dock (~1.45 kW) is about **2.25 kW ≈ 9.8 A** at 230 V, over a C14's rating.
- **E-stop and master switch sit on the frame**, not on a module. They work with any module removed, the hub included.
- **Per-slot hot-swap eFuse** on the backplane (`LM5066I` + `IPB017N10N5` + 2 mΩ shunt): inrush limit when a module is plugged in live, an over-current trip per slot, and a voltage / current / power readout over I²C to the hub.

### Power budget (draft, from each module's current design)

| Module | 48 V draw (max) | Was |
|---|---:|---|
| `bench_psu` | 400 W (350 W main + USB-C PD, shared limit) | EPP-400-48 + IRM-10-12 |
| `battery_tester` | 150 W | LRS-150-24 |
| `oscilloscope` | 30 W | IRM-30-12 |
| `component_tester` | 30 W | 2× IRM-15-24 |
| `signal_generator` | 30 W | 2× IRM-15-15 |
| `electronic_load` | 25 W (the 150 W it sinks comes from the DUT, not the frame) | IRM-20-12 |
| `multimeter` | 20 W | IRM-20-12 |
| `lab_hub` | 25 W | LRS-50-5 |
| fans, backplane | 20 W | — |
| **Total** | **~730 W** | |

A 1 kW supply leaves ~25 % margin. The frame firmware also keeps a total power budget and refuses to enable a slot that would exceed it.

### Isolation per module

The 48 V bus is shared and earthed, so a module whose terminals must float needs its own **isolated DC-DC** behind the backplane connector:

| Module | Terminals | Isolated DC-DC |
|---|---|---|
| `bench_psu` | floating | yes, ~400 W brick, 48 V → 48 V (*TBD*; the main cost item of this choice) |
| `electronic_load` | floating | yes, ~25 W |
| `battery_tester` | floating | yes, ~150 W |
| `multimeter` | floating, CAT II barrier | yes, ~20 W, reinforced insulation |
| `component_tester` | floating | yes, ~30 W |
| `oscilloscope` | earth-referenced BNC shells | no, same as commercial scopes |
| `signal_generator` | earth-referenced BNC shells | no |
| `lab_hub` | — | no |

In floating modules, the USB link, the triggers and the 10 MHz reference cross the barrier through digital isolators (the existing ISO7741 / ADuM3160 parts move to the backplane side of the module). The slot ID EEPROM stays on the non-isolated side.

## Backplane connector

One **DIN 41612 type F** (Harting DIN-Power, 48-pin, 5.08 mm pitch, **6 A/pin at 20 °C**, ~4 A/pin derated at 60–70 °C) connector per slot on the rear edge of the 100 × 160 mm card. Decided `2026-11-28` instead of type M (type M requires separate machined 20–40 A contacts at $7.50–$11 each, adding ~$950/kit).
- **Card (male, 90° THT):** Harting `09061486901` (~€5.10 / $5.60 net, TME `2026-11-28`)
- **Backplane (female, straight THT):** Harting `09062486834` ($10.40 net, DigiKey `2026-11-28`; alt `09062486832` $15.80)

Power contacts (10 of 48 pins):

| Pins | Signal | Rating |
|---|---|---|
| 4 pins | +48 V | 24 A @ 20 °C (~16 A derated; >2× margin on 8.3 A max) |
| 4 pins | 48 V return (GND) | 24 A @ 20 °C (~16 A derated) |
| 1 pin | +5 V_SB | 6 A |
| 1 pin | PE / chassis (pre-mating / first-make, last-break) | 6 A |

Signal contacts (24 used, 14 spare/reserved of 38 remaining pins):

| # | Signal | Type |
|---|---|---|
| 1, 2 | USB_DP, USB_DN | USB 2.0 from the hub's downstream port for this slot |
| 3, 6, 17, 20, 24 | GND | signal ground |
| 4, 5 | I2C_SDA, I2C_SCL | 3.3 V, hub is master; slot EEPROM + eFuse monitor |
| 7–10 | GA0–GA3 | geographic address, strapped on the backplane per slot |
| 11 | PRESENT# | module pulls low |
| 12 | PWR_EN | from the hub through the slot eFuse; the module stays off until the hub enables it |
| 13 | ESTOP# | open-drain, wired-OR; low = emergency stop (asserted by the frame or by any module) |
| 14 | ALERT# | open-drain interrupt to the hub |
| 15, 16 | TRIG_A, TRIG_B | 3.3 V open-drain trigger bus, wired-OR |
| 18, 19 | REF10M_P, REF10M_N | 10 MHz reference from the hub, LVDS |
| 21 | PPS | 1 Hz timestamp pulse from the hub |
| 22, 23 | reserved | |

**Physical contact map (v0.3, `2026-12-10`, first used by `bench_psu`):** the card connector has rows `d` (card-edge side), `b`, `z`, positions `2–32` (Harting catalogue p. 03.27).

| Contacts | Use |
|---|---|
| `d2, d4, d6, d8` | +48 V |
| `z2, z4, z6, z8` | 48 V return (GND) |
| `b2` | PE |
| `b4` | +5 V_SB |
| `d10 … d32` | signals 1–12 in the order of the table above |
| `z10 … z32` | signals 13–24 |
| `b6 … b32` | spare (14) |

PE needs first-make / last-break: Harting `09 06 148 6925` is the same male connector with leading contacts on `b2` and `b32`, so it fits this map without changes. Not price-checked yet.

Every module has an **M24C64 slot EEPROM** on the non-isolated side, at a fixed address, holding its type, serial, hardware revision and power class. The existing calibration EEPROM stays where it is.

## Hub module (`lab_hub`, 14 HP)

The hub moves from a separate box with ten USB-C ports to a frame slot:

- a USB 2.0 hub feeding the seven instrument slots over the backplane, plus one front USB-C upstream port for direct laptop mode;
- the I²C master for the slot EEPROMs and the eFuse telemetry; it enables slots through PWR_EN;
- the trigger bus, the 10 MHz reference (TCXO; OCXO in the overkill variant) and PPS;
- Ethernet + Wi-Fi, with the instruments exposed as SCPI-over-TCP, REST, WebSocket and an MCP server for the AI assistant;
- a small status display and the Rework Kill button. The E-stop itself is on the frame.

## Safety

- 230 V exists in exactly three places: the frame's power entry, the frame's certified 48 V supply and the rework dock. No module has a 230 V part.
- The E-stop, master switch, RCD and Rework Kill are hardware. No firmware or AI command can bypass them; software can only request a stop.
- The 48 V bus is SELV. The per-slot eFuse limits fault energy into a module.
- Each heater keeps its own hardware over-temperature cutoff (shared heater controller, `PROJECTS.md`). The dock's mains feed is an extra layer on top, not a replacement.

## Cost estimate (`2026-11-28`, Open Lab Frame, landed Romania)

Shared frame infrastructure (excludes the 7 bench modules and `lab_hub`, which are priced separately). FX: BNR `1 USD = 4.88 RON`, `1 EUR = 5.34 RON` (ECB `2026-11-27` `1 EUR = $1.0957` for distributor conversions), Romania VAT `21%`.

| Line item | Part / Basis | Source (`2026-11-28`) | Qty | Net ~$ |
|---|---|---|---:|---:|
| 48 V ≥ 1 kW AC-DC (PFC, certified) | Mean Well **`UHP-1000-48`** (alt `RSP-1000-48` ~€245 TME / $370 Mouser) | TME (€239.48, in stock) | 1 | 262 |
| +5 V_SB standby AC-DC (15 W) | Mean Well **`IRM-15-5`** | TME (€7.93) | 1 | 9 |
| Mains entry & safety (230 V) | Schurter C20 `4793/4798` (€3), FUS 16 A holder+fuse `0031.9158` (€10), Schneider Easy9 Pro `EZ9R49225` 25 A 30 mA Type A RCD (€28), Light Country 16 A DPST switch `R515KKFT0FA` (€1), ABB E-stop `CE4T-10R-02` (€13), Schneider iCT 25 A 2NO contactor `A9C20632` (€35.50), Schurter C13 out `6600` (€2.50) | TME (€93 total) | 1 set | 102 |
| 3U 84 HP subrack kits | nVent Schroff EuropacPRO **`24563-191`** / **`24563-131`** | Farnell (~€88/ea) | 2 | 193 |
| Fan tray (120 mm 48 V DC fans) | Sunon **`EEC0384B1-000U-A99`** | TME ($9.19/ea) | 3 | 28 |
| Backplane DIN 41612 Type F (female) | Harting **`09062486834`** (48-pin, straight THT) | DigiKey ($10.40/ea) | 8 | 83 |
| Per-slot hot-swap eFuse BOM | TI `LM5066I` (`C1848356`, $10.27) + `IPB017N10N5` (`C536479`, $5.09) + 2 mΩ shunt (`C108929`, $0.13) | LCSC API ($15.49/slot) | 8 | 124 |
| **Subtotal — verified frame parts (net)** | | | | **801** |
| Backplane PCBs (2× 4L 2 oz), 160 mm guide rails (8 slots), outer 6U desktop shell / rear bay / tilt feet | *rough estimate, not price-checked* | JLC / Farnell / sheet metal | 1 set | 280 |
| Shipping & customs brokerage (EU + Express) | *rough estimate, not price-checked* | TME / Farnell / DigiKey / JLC | — | 85 |
| Romania VAT (`21%` on `$1,081 + $85`) | | | | 245 |
| **Est. Landed Prototype Cost (Scenario A — v1)** | **~$1,411 / €1,289 / 6,886 RON** | | | **1,411** |
| **Scenario B — worst case (`+25%`)** | **~$1,764 / €1,612 / 8,608 RON** | | | **1,764** |

## Open questions (for the `ARCH:` task)

1. Thermal: `electronic_load` (150 W) and `bench_psu` in 21 HP each, with the fan tray's airflow. Does each need its own fan?
2. Custom 6U desktop outer shell + backplane PCB quote (currently `$280` net `rough estimate, not price-checked`).
3. `lab_hub` BOM and cost estimate (not included in the frame total above).
