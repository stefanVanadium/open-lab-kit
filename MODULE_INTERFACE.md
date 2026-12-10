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
| 7 | `multimeter` | 20 W | 1 | |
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

**Contact system (v0.2):**
- Every coupling face of a module is **flat**: a small face PCB with **hard-gold pads** (electrolytic hard gold 0.8–1.3 µm over nickel, not ENIG), two large power pads (`+48V_BUS`, `GND_BUS`) and the 8 signal pads at 2.54 mm pitch. Nothing sticks out of the module and nothing is recessed deep, so top/bottom faces are as simple as the sides.
- The **coupler plate carries every spring contact**, on both sides: 6–8 high-current pogo pins per power pole (30 A class pins run at ≤ 5 A each, for current sharing margin; candidate CFE `BP38111`, *datasheet, force, stroke, voltage rating and price still to be obtained*), plus 8 signal pogo pins (2 A class, for example LCSC `C5280862` type).
- v0.1 tried Amass XT60PW: the CAD check showed a 28 mm deep recess, right-angle parts that cannot be soldered back to back on the coupler, and a riser board per top/bottom face. Rejected.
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

1. High-current spring contact. CFE `BP38111` drawing ([datasheet](module_housing/datasheets/CFE_BP38111.pdf), rev A0 2016-11-05): 30 A / 12 V DC max per pin, contact resistance ≤ 30 mΩ, 200 g ± 20 % at 2.1 mm working stroke (2.5 mm max), 20 000 cycles, plunger Ø4 with R5 tip, barrel Ø5 × 9.5 mm, flange Ø6.5 × 2 mm, 17 mm long, 0.75 µm Au plunger. The drawing asks for a 3 s delay before more than 1 A flows (our face switch does this). Open: the 48 V rating (ask CFE), price and stock, and the contact loss: at the 30 mΩ maximum, 6 pins per pole at 5 A each dissipate 0.75 W per pin, so about 18 W per fully loaded coupler (4 contact rows). Fewer, more heavily loaded pins are worse (P = I²R per pin). Measure real resistance on samples. Coupler v0.3: staggered (zigzag) power pins, A-side and B-side pins offset like a D-sub/OBD row, so the barrels overlap and the plate shrinks from 25 mm to about 15 mm (approved by the team on 2026-12-10).
2. Latch: cam / quarter-turn latch plus two guide pins; magnets only for alignment. Choose after the spring force is known.
3. Grid dimensions (110 × 90 × 230 mm): the CAD check showed the 160 × 100 mm bench_psu board does not fit lying flat in a 2-unit shell with 3 mm clearance when every face site sits at half depth. Move the face sites (or the board) in v0.2 of the CAD model.
4. CAN-FD in a tower or block (mesh instead of a line): data rate and termination, in the two-module test.
6. Face switch part choice and cost × 4–6 sites per module.
7. Exact rule for two base modules on one chain.
8. Whether `TRIG` and a 10 MHz reference survive a mesh topology, or move to front-panel cables.
