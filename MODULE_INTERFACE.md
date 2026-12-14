# Open Lab Kit module interface (draft v0.2)

Status: **draft v0.2, `2026-12-10`.** v0.1 was approved in principle by the team; v0.2 replaces the XT60 faces with flat contact faces after the CAD check in [module_housing/](module_housing/README.md), and fixes the data bus and the base module. Nothing in here has been built or measured. It replaces the Open Lab Frame concept ([FRAME.md](FRAME.md)): there is no frame any more. Every instrument is a standalone module that couples to its neighbours, side by side, on top of each other, or both, like building blocks.

Decided by the team on `2026-12-10`:
- no frame; modules couple directly to each other;
- horizontal modules (wider than tall), fans at the back;
- female connectors on every coupling face, joined by male-male couplers; caps for unused faces;
- one power module feeds the chain; the chain budget is 1 kW per power module.

The interface is the one thing that cannot change later without breaking modules people already own. Everything here is versioned: a module declares which interface version it implements.

## 1. Goals

1. Every module works alone (its own USB-C for the PC, its own power input through a power module or a single-module adapter).
2. Any set of modules couples into a row, a tower or a block, in any order, without a frame.
3. New modules never require a change to existing modules or to the power module.
4. Coupling and uncoupling is safe while powered (hot-plug), and no exposed contact carries voltage.
5. Headroom: the interface is sized for every module on the roadmap plus five more that do not exist yet.

## 2. Module list and power budget

Draw is the maximum from the 48 V bus, from each module's current design (*rough, not measured*). The rework station (soldering iron, hot air and hot plate in one module, ROADMAP §9) is not a bus module: it has mains heaters, its own mains inlet and stays off the bus.

| # | Module | 48 V draw max | Width (units, draft) | Notes |
|---|---|---|---|---|
| 1 | `base` (power + hub module) | feeds the bus | 3 (UHP-1000-48 is 240 × 115 × 41 mm, see base/base.md) | 230 V in, 48 V / 1 kW out, E-stop, budget manager, Ethernet, Wi-Fi (§4.5) |
| 2 | `bench_psu` | 400 W | 2 | 350 W output + conversion losses |
| 3 | `battery_tester` | 150 W | 2 | |
| 4 | `electronic_load` | 25 W | 2 | the 150 W it sinks comes from the device under test, not the bus |
| 5 | `oscilloscope` | 30 W | 2 | may merge with `signal_generator` (ROADMAP phase 2) |
| 6 | `signal_generator` | 30 W | 1 | |
| 7 | `multimeter` | 10 W | 2 | 2-unit per 4.0" display; `SKM10C-12` 10 W, load sum 3.6 W (`multimeter/OPEN_ISSUES.md`) |
| 8 | `component_tester` | 30 W | 1 | |
| 9 | `lab_hub` | 25 W | 1 | merged into `base` in v0.2; slot kept in the budget for a later display/AI module |
| 10 | `smu` | 40 W | 2 | pro module; 34.2 W calculated in smu/smu.md (N4), power class 40 W |
| 11 | `lcr_meter` | 20 W | 1 | pro module |
| 12 | `logic_analyzer` | 20 W | 1 | pro module |
| 13 | `vna` | 20 W | 1 | pro module |
| 14–18 | reserve, 5 modules not designed yet | 5 × 50 W | | |
| | fans and idle overhead | 17 × 5 W | | |
| | **Total, everything at maximum at once** | **~1.15 kW** | | |

So a full kit at worst case does not fit one 1 kW power module, and it does not need to: nobody runs the PSU at 350 W, the battery tester at 150 W and every other module at full load at the same moment. The interface handles it in two ways:

- **Budget manager.** Each module boots in a low-power state (≤ 3 W) and asks the power module for its power class over the bus before it enables its main load. The power module grants it only if the total stays under its rating. A module that is refused shows it on its panel.
- **Second power module.** Links are rated for 30 A (1.44 kW at 48 V), more than one power module delivers. A second power module can feed a second segment of the chain (§4.5), for 2 kW in total.

## 3. Mechanics

### 3.1 Grid

- **Unit cell: W 110 × H 90 × D 230 mm** (*proposal, to be checked in CAD against the bench_psu board and heatsink*).
- Every module has the same height (90 mm) and depth (230 mm). Width is 1, 2 or 3 units (110, 220, 330 mm, minus a 0.5 mm gap per side).
- Horizontal: the front panel is W × H. Displays (decision 2026-12-10): 2-unit and wider modules use a 4.0" square 480 × 480 IPS; 1-unit modules use a 3.5" 480 × 320 IPS with the controls beside it, or are headless (fit checked in module_housing/render/screens/).
- Front: display, controls, jacks. Back: fan exhaust, USB-C, the power module's mains inlet. Sides, top and bottom: coupling faces only.

### 3.2 Coupling faces

- **Left, right:** one connector site per face, centred.
- **Top, bottom:** one connector site per width unit, centred on the unit and at a fixed distance from the front (160 mm, 70 mm from the back, the same on all four faces, so a 160 × 100 mm board fits lying flat; from the CAD check in module_housing/). A 2-unit module has two sites on top and two on the bottom, so one 2-unit module can carry two 1-unit modules, as with building blocks.
- Every site has the same **female** connector, recessed 1 mm behind the face, and **two alignment holes**.
- Unused sites take a **cap** (plastic, covers the connector, keeps dust out).

### 3.3 Coupler

- A rigid **coupler plate** with a male-male connector and two alignment pins. It is the only part that sees mating wear, so it is cheap and replaceable.
- The plate also carries the mechanical load: the pins take the shear, and a latch (spring catch or quarter-turn, *to be chosen*) holds the two modules together. The connector never carries the weight of a tower.
- Maximum tower: 4 modules high (*to be checked*).

### 3.4 Antenna hole

- Every module has the same **RP-SMA knockout** at the back, at the same position. It stays closed on modules without a radio.
- Only the base module has Wi-Fi; it ships with one external RP-SMA antenna in the box. A metal housing would block a PCB antenna, so the external antenna keeps both housing materials possible.

### 3.5 Airflow and heat

- Air enters at the bottom of the front panel (or a grille at the front), and leaves through the fan at the back. Sides, top and bottom can be covered by other modules, so no module may rely on them for air.
- Each module stays within its own thermal budget with its neighbours touching on all four faces.

## 4. Electrical

### 4.1 Connector pinout (per site)

| Contact | Signal | Notes |
|---|---|---|
| P1, P2 | `+48V_BUS` | power contacts, each ≥ 20 A, two in parallel → 30 A per link with margin |
| P3, P4 | `GND_BUS` | power return, **mates first** (longer contacts in the coupler) |
| S1 | `CANH` | CAN-FD |
| S2 | `CANL` | CAN-FD |
| S3 | `ESTOP#` | open-drain, wired-OR through the whole chain; low = stop |
| S4 | `PRESENT` | per face, **not bussed**: tells this face a coupler with a module on the other side is fitted |
| S5 | `TRIG` | open-drain, wired-OR, shared trigger between instruments |
| S6 | `SGND` | signal ground, same net as `GND_BUS`, separate contact for clean CAN / trigger return |
| S7, S8 | reserved | for v0.2 (for example a 10 MHz reference); unconnected in v0.1 |

**Contact system (v0.3, decided 2026-12-11):**
- **Power: Anderson Powerpole PP15/45** (genderless `1327` housings, UL1977 600 V, hot-plug rating 45 A at 72 V DC for 250 cycles, silver contacts 10 000 cycles; DS-PP1545). Each face PCB carries a 2 × 2 Powerpole block (P1, P2 `+48V_BUS`; P3, P4 `GND_BUS`) on **25 A PCB contacts** (`1317G1` right angle or `1317G3` straight; holes Ø1.8 mm, 7.9 mm pole pitch, Anderson drawing 113881S1 rev 15). Two poles in parallel → 50 A per polarity, the link needs 30 A.
- Anderson specifies PCB contacts for mating **with wire contacts only**, so two face PCBs never mate directly. The **coupler** carries the matching Powerpole block on **wire contacts**, the two sides joined by short 10–12 AWG links. It is still the only wear part, cheap and replaceable.
- **Signals:** the face PCB has 8 **hard-gold pads** at 2.54 mm pitch (electrolytic hard gold 0.8–1.3 µm over nickel, not ENIG); the coupler carries 8 spring pins per side (Mill-Max `0985` class: 2 A continuous, 20 mΩ max, catalog; part number to fix with the face PCB).
- `GND_BUS` first-make: Anderson has a pre-mate ground PCB contact (`1836G1`, 45 A); otherwise stagger the coupler contacts. *To decide with the face PCB.*
- The Powerpole block sits in a recess in the face; the recess depth, the `1462G1` panel clamp cutout and the coupler thickness are set in FreeCAD together with the face PCB (drawings for `1327` and `1462G1` still to be obtained).
- Rejected: Amass XT60PW as the coupling contact (v0.1: 28 mm deep recess, right-angle parts cannot sit back to back on the coupler, riser board per top/bottom face); 30 A pogo pins for power (CFE `BP38111`: MOQ 10 000, no samples; Same Sky `CPG-91-SMT-B`: rated 12 V DC). Inside the module, XT60PW + JST PH stay as the **cable** from each face PCB to the Mainboard (bench_psu `bus` sheet).
- Hot-plug: no contact switches current while mating, because the face switch (§4.2) closes only after `PRESENT` sees the coupler fully seated. The `PRESENT` pin is the shortest, so it mates last and breaks first.
- Signal lines stay ≤ 5 V.

### 4.2 Power path inside a module

- `+48V_BUS` is one copper bus inside the module, joining all its faces. **Current flows through a module to reach the next one**, so every module's internal bus carries the full link rating (30 A): wide copper or a busbar, in every module, including small ones.
- Each face connects to the internal bus through a **bidirectional face switch** (back-to-back N-MOSFETs with a slow turn-on). It closes only when that face's `PRESENT` sees a coupler with a module behind it. An open face is never live, so a dropped screwdriver on an uncapped face cannot short 48 V.
- The module's own electronics take power from the internal bus through a **hot-swap controller** (inrush limit, over-current trip; for example TI `LM5069`, 9–80 V) and reverse-polarity protection. The isolated converter of the module comes after that, as today in `bench_psu`.
- A module never feeds power back into the bus.

### 4.3 Grounding and isolation

- The 48 V bus is SELV. Its return is bonded to protective earth at exactly one point: in the power module (PELV).
- Instrument front ends stay **isolated** from the bus as they are today (bench_psu output floats through its isolated brick; multimeter and component tester inputs are isolated). No analog signal crosses the coupling faces, so no ground loop is formed between instruments.

### 4.4 Data bus

Decision v0.2: **CAN-FD on the coupling faces, Ethernet at the base module.**

- **Control bus: CAN-FD** (`CANH`, `CANL`), 1 Mbit/s arbitration, up to 5 Mbit/s data phase. Why not Ethernet through every face: Ethernet through pogo pins and flat pads is hard to keep clean, 10BASE-T1S guarantees only ~8 nodes per segment, and 100BASE-T1 needs a switch and one PHY per face (4 faces → a 5-port switch in every module); a tower or block also turns a line into a mesh. CAN-FD tolerates short meshes at these rates, every module MCU already has it (the STM32G431 has FDCAN built in), and a transceiver costs ~$1.92 (`TCAN1462VDRBRQ1`, LCSC `C5215833`, 5 957 in stock on `2026-12-10`; the V variant is needed for 3.3 V logic, datasheet p8).
- **Identity:** every module has a unique 64-bit ID (ID EEPROM + MCU UID). The base module assigns short node IDs when a module joins, and keeps a directory.
- **Bulk data** (oscilloscope or logic analyzer captures, VNA sweeps) does not go through the faces. Those modules have their own **Ethernet** (for example WIZnet `W5500` hardwired TCP/IP over SPI, LCSC `C32843`, 20 600 in stock, $2.71) or USB-C to the PC or to a switch.
- **Reserved:** pins S7/S8 stay free for a future single-pair Ethernet (10BASE-T1S, `LAN8650/8651`, ~$9–11) if a later version needs Ethernet on the faces.
- **Termination:** split 120 Ω in the base module; every module has a switchable termination that it turns on when it is an end of the chain (decided by `PRESENT` on its faces). *To be confirmed in the two-module test, also in a tower.*
- **Noise:** CAN transceivers sit on the bus side next to the face PCBs, common-mode choke footprint on every face, and the instrument side of each module stays isolated as before.

### 4.5 Base module (power + hub)

One module does both jobs that the frame used to do, so every kit starts with exactly one extra module.

- **Power:** 230 V inlet (IEC C14 or C20), certified 48 V / 1 kW supply (Mean Well `UHP-1000-48` class), master switch, **E-stop button** (pulls `ESTOP#` and opens its own output), standby supply for its own MCU.
- **Hub:** MCU **STM32H723ZGT6** (Cortex-M7 550 MHz, Ethernet MAC, 3 × FDCAN; LCSC `C730146`, 1 033 in stock, $12.00 on `2026-12-10`). The STM32H743 has no LCSC stock today. A Linux version (STM32MP257, LCSC `C39930266`, $33.83, 13 in stock) stays an option for a later base module with a richer web UI or the AI assistant.
- **PC link:** **Ethernet RJ45** 100 Mbit/s. The PC sees every module as a network instrument (SCPI over TCP, LXI-style), bridged from CAN-FD by the base module. USB-C as a second, driverless link.
- **Wi-Fi:** a **pre-certified** module (CE/RED), so the kit does not need its own radio certification, with a **u.FL → RP-SMA** lead to the rear antenna hole (§3.5). Ebyte's Wi-Fi modules mostly carry ESP8266/ESP8285, TI CC3200/CC3220 or Dialog DA16200 chips, so the brand alone does not avoid ESP. Candidates: ESP32-C6-MINI-1U as a Wi-Fi co-processor (no LCSC stock today), Ebyte E103-W03 (TI CC3220) or E103-W04 (no LCSC stock today). Decision (2026-12-10): ESP32-C6-MINI-1U. Bulk data stays on Ethernet, not Wi-Fi.
- Its bus output goes through the same face switches as any module, plus a current limit at 25 A.
- **Budget manager:** grants power classes over CAN, refuses a grant that would overload it, logs the bus current.
- Two power modules: the faces between two segments stay **open for power** (each power module only closes the faces towards its own segment, *rule to be specified*); CAN and E-stop still connect across.

### 4.6 E-stop

- `ESTOP#` is a single wired-OR line through every coupler. Any module or the power module can pull it.
- On `ESTOP#` low, every module turns off its output stage (PSU output switch, load off, generator outputs off) in hardware, without firmware.
- The power module opens its bus output. Clearing requires a deliberate action on the power module.

## 5. Single-module use

A module sold alone gets a **single-module power adapter**: a small external 48 V supply with a coupler plate that plugs into one face, and the E-stop/budget logic of a power module reduced to one module. The same module later joins a larger kit unchanged.

## 6. Plan

1. Approve this draft (team).
2. Research and choose the coupling connector, latch and coupler (`RES:`, with LCSC / distributor stock).
3. Build two test modules: a power module and a dummy module (face switches, hot-swap, CAN, E-stop) on cheap boards, and test hot-plug, CAN in row and tower, current through a module at 30 A, heat.
4. Move `bench_psu` to this interface (new `backplane` sheet: four face connectors instead of DIN 41612, face switches, CAN instead of backplane USB).
5. Freeze interface v1 after the two-module test and the first `bench_psu` bring-up. Only then the other modules start their schematics.

## 7. Open questions

1. ~~High-current spring contact~~ **Closed 2026-12-11:** CFE declined `BP38111` (MOQ 10 000, no samples) and its drawing rates it 30 A / 12 V DC per pin. Power moved to Anderson Powerpole (§4.1, contact system v0.3); spring pins stay for signals only.
2. Latch: cam / quarter-turn latch plus two guide pins; magnets only for alignment. Choose after the spring force is known.
3. Grid dimensions (110 × 90 × 230 mm): the CAD check showed the 160 × 100 mm bench_psu board does not fit lying flat in a 2-unit shell with 3 mm clearance when every face site sits at half depth. Move the face sites (or the board) in v0.2 of the CAD model.
4. CAN-FD in a tower or block (mesh instead of a line): data rate and termination, in the two-module test.
6. Face switch part choice and cost × 4–6 sites per module.
7. Exact rule for two base modules on one chain.
8. Whether `TRIG` and a 10 MHz reference survive a mesh topology, or move to front-panel cables.
