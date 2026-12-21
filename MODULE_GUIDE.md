# How to build a module

This is the checklist for designing one Open Lab Kit module, from idea to a board that can be ordered. [`bench_psu/`](bench_psu/) is the reference: when in doubt, look at how it was done there, and copy its structure.

Every module must follow [MODULE_INTERFACE.md](MODULE_INTERFACE.md) (coupling faces, 48 V bus, CAN-FD, E-stop, grid size). The interface is shared by every module, so a module never changes it on its own: propose a change in an issue first.

**The rule behind everything below:** a number, a part or a claim goes into the repo only with its source (datasheet page, simulation, measurement, distributor page and date). If it is not checked, it is written as not checked. A design that is honestly unfinished is fine. A design that looks finished but was not checked is the thing to avoid.

## 0. Before you start

- Read `bench_psu/bench_psu.md` end to end, and look at `bench_psu/README.md`, `bench_psu/sim/` and the schematic PDF.
- Read [MODULE_INTERFACE.md](MODULE_INTERFACE.md). Your module gets its power, data and E-stop from it.
- Open an issue "`<module>`: start" with what the module does and who works on it, so two people do not design the same thing.
- Work on a branch, `<module>/<what>`. `main` needs a review (CODEOWNERS).

### Branches and pull requests

- **One branch per step, not one per module**: `multimeter/requirements`, then `multimeter/schematic-input`, `multimeter/schematic-adc`, and so on. Each ends in its own pull request. A branch that lives for months drifts away from `main` (the interface, the roadmap and the shared bus block keep changing), and a huge pull request does not get a real review.
- Start every branch from an up-to-date `main` (`git switch main && git pull && git switch -c <module>/<step>`), and merge `main` into it if it lives more than a few days.
- **Shared files** (`MODULE_INTERFACE.md`, `ROADMAP.md`, `MODULE_GUIDE.md`, the shared bus block) change only in their own pull request, never inside a module pull request.
- **KiCad files cannot be merged.** Only one person edits a given schematic or PCB at a time; say in the issue who holds it.
- A pull request is small enough to review in about 10 minutes, and carries its check outputs (§9).

## 1. Requirements (`<name>.md`)

Copy the section layout of `bench_psu.md`: Goal, Requirements, Architecture, Components (BOM), Design notes, Status, Tests, Resources.

- **Requirements are measurable**: "0–60 V, 0–10 A, ripple < 1 mVrms at 20 MHz", not "good ripple".
- **Safety goes into Requirements and Tests**, not only into notes: mains, heaters, Li-ion with more than one cell, more than 5 A, high voltage on probe inputs (multimeter CAT rating). Each safety requirement gets a test.
- **Power budget**: maximum draw from the 48 V bus, and the power class you will ask the base module for.
- **Envelope first**: module width (1, 2 or 3 units), what goes on the front panel, what goes at the back. Check it against the grid in MODULE_INTERFACE.md *before* the BOM. On earlier projects the enclosure was decided after the schematic, and connectors, the display connector and buttons had to be moved.

## 2. Parts and BOM

- **No part from memory.** For each part: the exact manufacturer part number, the LCSC code, stock and price **on the day you write it**, with the date.
- **Pinout and land pattern come from the datasheet**, not from the EasyEDA or KiCad library footprint. Save every datasheet you use into `<module>/datasheets/`.
- Prefer parts with stock at JLCPCB/LCSC; note a second source for anything critical or single-sourced. At the requirements/BOM stage stock is orientative: low stock is noted, not a reason to change a part, and stock is rechecked before ordering.
- A height column in the BOM for anything taller than 5 mm (it decides the enclosure).
- Libraries: `easyeda2kicad --full --lcsc_id Cxxxx --output lib/<name> --project-relative`, then **check the symbol pins and the footprint against the datasheet**. EasyEDA symbols sometimes have pins drawn inside-out, and their 3D models are often offset.
- Use the standard KiCad symbols for passives and common op-amps/comparators when the pinout matches (bench_psu uses `Device:R`, `Device:C_Polarized`, `Amplifier_Operational:LM2904` for OPA2192).

## 3. Schematic

- Hierarchical sheets by function (bench_psu: `backplane`, `power_in`, `prereg`, `linear`, `measure`, `mcu`).
- **It must read like a human drew it**: parts grouped by function with a title per group, decoupling capacitors next to the IC they serve, no text on top of other text, no labels on symbol bodies.
- Every non-obvious value has a short note with where it comes from ("RT 150k → fsw 200 kHz, datasheet eq. 18").
- Every part has a footprint and an `LCSC Part` field (or `External` with the supplier).
- Checks, with the output pasted into the pull request:
  ```
  kicad-cli sch erc --exit-code-violations -o erc.rpt <name>.kicad_sch      # 0 errors
  kicad-cli sch export netlist --format kicadxml -o net.xml <name>.kicad_sch
  ```
  After every change, diff the netlist against the previous one and make sure only the nets you meant to change changed.

## 4. Simulation and calculation (before any PCB)

Anything with a control loop, a power stage or a protection must be simulated or calculated before layout. bench_psu shows what this catches: the first design overshot from 30 V to 42 V on a load step and was nearly unstable at no load, and both were found in simulation, not on a burned board.

- **Loops** (regulators, PID, PLL, current limits): model, phase and gain margin over the whole operating range (take the range of each varying parameter from a model or datasheet, not from a guess; always include no load and full load), then transient tests in ngspice (load step, mode change, short, start-up). See `bench_psu/sim/` and `control_analysis.md`.
- **Power parts**: SOA of every transistor on a short (datasheet SOA curve + transient thermal impedance), thermal estimate per part.
- **Tolerances**: Monte Carlo or worst case on the parts that matter.
- Put the testbench, scripts and plots in `<module>/sim/`, with the schematic values as defaults, so anyone can rerun it. Plots show the ideal target, the previous design and the current one.
- Re-run the same tests after every change to a loop value, and keep the before/after table.

## 5. Enclosure fit (before placement)

- Export the board outline and tall parts, and check them in the module housing model ([module_housing/](module_housing/README.md)): board fits with ≥ 3 mm clearance, face PCBs and their wiring, fan, display, jacks, antenna knockout.
- Check the 3D model position of every edge or tall part against the datasheet drawing (≤ 0.1 mm); EasyEDA models are often offset.
- Connector and mounting-hole positions on the PCB come **from** the enclosure model, not the other way round.

### Visual identity across instruments

Use the [bench PSU v0.4 exterior](bench_psu/enclosure/v04/hero.png) as the visual reference for Open Lab Kit. Keep the matte blue-grey shell, dark faceplate, Lato typography and Open Lab mark consistent across the range. Adapt the [front panel layout](bench_psu/enclosure/v04/front.png) to each instrument while keeping labels, controls and status indicators recognisable across modules.

Use accent colours to connect each control to its reading, as in the [PSU dial detail](bench_psu/enclosure/v04/detail.png). Keep mint for voltage and amber for current wherever those quantities appear. Include text or symbols so the controls remain identifiable without colour. Verify each module’s mechanical fit separately.

## 6. PCB

- Load the JLCPCB design rules before routing.
- Trace and via widths for current per IPC-2152; Kelvin sense routed separately from current paths; one point where analog and power ground meet; thermal copper and vias under hot parts; test points on every rail and loop injection point.
- Isolation and creepage where the module has floating outputs or measurement inputs.
- `kicad-cli pcb drc --exit-code-violations`: 0 errors (unconnected items only while routing is unfinished).

## 7. Tests (written before the board exists)

In `<name>.md` → Tests, three groups, as in bench_psu:
1. **During layout**: the checks of §6.
2. **Bring-up**: ohmmeter rail-to-ground before power, first power from a current-limited supply, then function by function.
3. **Measurement against the simulation**: the same tests as in `sim/`, measured, with the simulated numbers next to them.

## 8. Documentation

- `<module>/README.md` is the public face: status badge, what works, a **real image** (schematic crop, simulation plot, board render or photo), specs of the parts actually used. Mark planned things as planned. Update it in the same commit that finishes a stage (schematic, simulation, PCB, bring-up).
- `<name>.md` → Status: what is done, what is next, with dates.
- Everything in the repo is in English.

## 9. Review and merge

- Open a pull request. In the description: what changed, the check outputs (ERC, DRC, netlist diff, simulation table), what is not checked yet.
- One commit per finished step, message like `SCH: measure sheet ADC front end`.
- Ordering boards and pushing to `main` happen only after review.

## Using AI assistants

AI assistants are welcome, and most of bench_psu was done with one. They are also very good at producing text that looks right and is not. Rules for any AI-assisted work in this repo:

1. **Give it the sources.** Point it to the datasheet PDF, the distributor page, this guide, MODULE_INTERFACE.md and bench_psu as the example. Do not let it pick parts, pinouts, values or prices from its own memory.
2. **Every number needs a source in the text**: datasheet (page or equation), calculation, simulation file, or distributor page with the date. Anything else is written as "not verified".
3. **It runs the checks and you read the output.** ERC, DRC, netlist diff and simulations are run, and the real output goes into the PR. "It should work" is not a result.
4. **Small steps.** One sheet, one block, one change at a time, checked before the next. A 2000-line change nobody has read does not get merged.
5. **No filler.** No marketing words ("robust", "seamless", "cutting-edge"), no long summaries of what was just done, no features that nobody asked for. Plain, specific sentences.
6. **Unknowns stay visible.** "TBD", "to be checked" and open questions are fine and expected. Inventing an answer to fill a gap is not.
7. **You are responsible for it.** If you cannot explain a part or a value in your own words, it is not ready for review.

## Lessons from the bench_psu schematic (checklist)

Real mistakes found while drawing bench_psu, each caught only because someone checked. Run this list on every module; an AI assistant must do it too, and show the evidence.

**Footprints and symbols (EasyEDA imports are wrong often)**
- Compare every imported footprint with the datasheet's *recommended land pattern*, pad by pad. Found so far: LQFP-100 pads 1.6 mm long instead of 1.2 mm (0.4 mm too far under the body), Cosel and Mean Well modules drawn from the pin-side view (polarity swapped), Harting connector rows reversed and fixing holes 1.27 mm off, electrolytics with pins drawn inside-out.
- Pin views: datasheets show *top* or *bottom* (pin-side) views. Say which one you used.
- Run DRC with the footprints placed anywhere before routing: "no pad for pin" or pad-count mismatches show up there.

**MCU pin maps**
- Check every alternate function against the vendor's machine-readable pin data (ST: `STMicroelectronics/STM32_open_pin_data`, `mcu/<part>.xml`) with a script, not by reading the PDF table and not from memory. Check for duplicates and for pins left floating (mark them no-connect).
- Before picking a peripheral, check the MCU actually has it. bench_psu first had an STM32G431, which has **no LTDC**, so it could never drive the RGB display; this was found late.
- Count pins before committing to a package: the G431 in LQFP-48 ran out of GPIOs (display reset ended up tied to NRST).

**Read the whole datasheet table, not the headline**
- Ratings hide in one row: a "25 A" pogo pin (Same Sky CPG-91) is rated **12 V DC**, so it cannot sit on a 48 V bus. Check voltage, current *and* the condition each is quoted at (ΔT, % inductance drop, wire size).
- Mating rules: Anderson Powerpole PCB contacts mate *only with wire contacts*. "Genderless" did not mean board-to-board.

**Parts, stock, suppliers**
- Stock and price are checked the day you write them (JLC API or LCSC page) and dated. A part can sit at 0 on LCSC even when it is common (Mean Well SKM10C-12 on 2026-12-11).
- For any single-source or low-stock part, find a second source **with the same land pattern** (compare the recommended-layout drawings) so the PCB does not change. Example: L4 SER2915H (50 pcs, $10) → MTP2918E-100M-H (same layout, more margin, $2.81).
- LCSC datasheet links often return an HTML challenge to scripts. Download them in a browser and put them in `datasheets/`; never use the catalogue text as the spec.
- Large manufacturers (CFE: MOQ 10 000) do not sample students. Prefer parts sold by distributors in small quantities.
- JLC assembly charges per *extended* part type. Count them: bench_psu went from 13 to 91 extended types, and the budget from $701 to $1,189.

**Decisions and docs**
- Before proposing an architecture change, read MODULE_INTERFACE.md and the decision notes. An assistant once recommended XT60 couplers that v0.1 had already rejected after a CAD check.
- After every generator/schematic change: ERC, netlist diff against the previous commit (only the intended nets may change), DRC. Paste the real output.
- PCB and housing are designed together (FreeCAD/build123d next to KiCad), checked after every placement change; heights come from datasheets (`max`, not `typ`).

A good prompt to start with: *"Read MODULE_GUIDE.md, MODULE_INTERFACE.md and bench_psu/bench_psu.md. We are designing `<module>`. Do step N only. Use only the datasheets in `<module>/datasheets/` and distributor data checked today; cite the source for every value; list what you could not verify."*
