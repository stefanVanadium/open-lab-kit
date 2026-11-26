# Open Lab Frame

The mechanical and electrical contract that every module of the kit follows. Decided 2026-11-26 (option A + DC backplane). It replaces the per-instrument desktop shell decided on 2026-11-19.

Status: **draft v0.1**. Part numbers marked *TBD* are not chosen yet. Every part gets its LCSC/TME code, stock and price checked on the day it goes into a BOM.

## Concept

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
| **+48 V** main | frame AC-DC, ≥ 1 kW class, PFC, certified, fan-cooled (*TBD*) | SELV; the 48 V return is bonded to PE at one point in the frame (PELV). Cut by the E-stop and the master switch |
| **+5 V_SB** standby | small separate supply in the frame (*TBD*) | always on while the frame is plugged in; powers the slot ID EEPROMs and the hub's management side |
| **REWORK** mains out | contactor after the RCD | one IEC C13 (10 A) for the dock; dropped by E-stop, master switch or Rework Kill |

- **Inlet:** IEC **C20** (16 A), not C14 (10 A). Frame at full load (~0.8 kW) plus the rework dock (~1.45 kW) is about **2.25 kW ≈ 9.8 A** at 230 V, over a C14's rating.
- **E-stop and master switch sit on the frame**, not on a module. They work with any module removed, the hub included.
- **Per-slot hot-swap eFuse** on the backplane (*TBD*): inrush limit when a module is plugged in live, an over-current trip per slot, and a voltage / current / power readout over I²C to the hub.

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

One **DIN 41612 type M** connector per slot (mixed signal + power contacts, e.g. 24 signal + 8 power), on the rear edge of the 100 × 160 mm card. The exact variant, current rating and availability are *TBD*.

Power contacts (8):

| # | Signal |
|---|---|
| P1–P3 | +48 V |
| P4–P6 | 48 V return (GND) |
| P7 | +5 V_SB |
| P8 | PE / chassis (first-make, last-break) |

Signal contacts (24, draft):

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

## Open questions (for the `ARCH:` task)

1. Thermal: `electronic_load` (150 W) and `bench_psu` in 21 HP each, with the fan tray's airflow. Does each need its own fan?
2. Exact DIN 41612 M variant and power-contact rating for the 400 W slot (~8.3 A at 48 V).
3. Frame 48 V supply, 400 W isolated brick, eFuse controller: choose them and check price and stock.
4. New cost estimate: the ~10 per-module Mean Well supplies go away; the frame, backplane PCB, big supply and isolated DC-DCs come in.
