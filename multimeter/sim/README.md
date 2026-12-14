# Multimeter simulations

ngspice testbenches via KiCad's `libngspice` (no `ngspice` binary needed), same
setup as `bench_psu/sim/`. Sources of values: `power.kicad_sch`,
`protection.kicad_sch`, `measure.kicad_sch`, and the datasheets in
`multimeter/datasheets/` + TI PSpice model `OPAx188.LIB`.

## Models and limits

* **TPS54331 (`buck_tb.py`)**: behavioural average current-mode model from
  the datasheet (SLVS839B): error amp `gm = 92 uA/V`, `Roa = 8 MOhm`,
  `+/-7 uA` clamp, COMP-to-switch-current `12 A/V` above `0.5 V`, `5.8 A`
  clamp; controlled current source into `C_out`; soft start as a `0 -> 0.8 V`
  VREF ramp in 4 ms (`C_SS = 10 nF`, `I_SS = 2 uA`). **Not modelled:**
  switching ripple, slope compensation, inner current loop, Eco-mode,
  UVLO/OVP/thermal shutdown, frequency foldback, input voltage dependence.
  TI's TINA average/transient models are encrypted (`SLVMC21.ZIP`), so no
  vendor netlist was used. Re-check loop and transient on the first board.
* **OPA2188 (`afe_tb.py`)**: TI PSpice macro-model `models/OPAx188.LIB`
  (SBOMAO2C, 2022, TI copyright header kept), run with
  `ngbehavior=ps` in `ng.py`. It includes offset, bias current, noise sources,
  supply current, GBW/slew macro-model. The second unit is a separate
  subcircuit instance.
* **ADG1408**: behavioural `Ron = 5 Ohm` (4-6 Ohm typ at +/-12 V); leakage is
  injected as a current source for the sensitivity test. Charge injection,
  switch capacitance and switching time are not modelled.
* **AD8436 input network**: [SIM-3 coupling and bandwidth review](AC_RMS.md)
  checks the external AC/DC transfer and bypass options. The converter's
  transfer and accuracy still require an authorized model or hardware data.
* **Power tree**: [SIM-4 load-step sensitivity and standby budget](POWER_TREE.md)
  checks illustrative response corners and flags the PS1 supply discrepancy.
  These tests do not represent regulator control loops.
* AD7175-2, ADR4525, B0505S, and interface hot-swap are outside these tests.

Run (from this folder; raw `.cir/.dat` go to `$OUT`, plots + `results_*.json`
stay here):

```
python3 buck_tb.py     # writes results_buck.json, B1_loop_bode.png, B2_load_step.png, B3_startup.png
python3 afe_tb.py      # writes results_afe.json, A1_bandwidth.png, A2_slew_100k.png, A3_step.png
```

`NGLIB` can override `/usr/lib64/libngspice.so.0`.

## SIM-1: 12 V -> 5 V TPS54331 (`U1` main, `U10` floating ADC core)

| Test | Old `10k / 10n` | New `20k / 4.7n / 47p` |
|---|---|---|
| Loop `Fco`, `C_out` 25 uF (derated min) | 11.4 kHz, PM 83-89 deg | 22.1-22.2 kHz, PM 79-83 deg |
| Loop `Fco`, `C_out` 44.6 uF (floating nominal) | 6.5-6.6 kHz, PM 77-83 deg | 12.5-12.6 kHz, PM 79-82 deg |
| Loop `Fco`, `C_out` 59.7 uF (main nominal) | 4.9 kHz, PM 72-78 deg | 9.4-9.5 kHz, PM 78-81 deg |
| Loop DC gain (44.6 uF, 0.32 A) | 72.7 dB | 78.6 dB |
| Load step 0.32 -> 1.0 A -> 0.32 A, 44.6 uF: droop / overshoot | 282 mV / 281 mV | 159 mV / 158 mV |
| Load step, 25 uF: droop / overshoot | - | 171 mV / 170 mV |
| Load step, 59.7 uF: droop / overshoot | - | 152 mV / 152 mV |
| Start-up 4 ms ramp, 44.6 uF: 10-90 % / overshoot | - | 3.18 ms / 13 mV |

The old compensation is stable but slow: the 0.32 -> 1 A load step droops
5.6 % of 5 V. The datasheet-style Type II (`20k`, `4.7n`, `47p`, values from
the SLVS839B procedure for ~44 uF and Fco <= 25 kHz at the derated corner)
cuts the droop to ~3.2 %. It also fixes the `U10` error found by simulation:
as drawn, `R8 10k` and `C37 10n` were **parallel from `COMP_F` to `GNDA`**
instead of the series R-C used for `U1`. That shunts the error-amp output
with 10 k and collapses the DC loop gain: the floating buck regulated
**1.54 V** instead of 4.98 V. After rewiring `R8` + `C37` in series (plus
`C187` 47 pF, `C186` 47 pF on `U1`) both bucks regulate at 4.984 V
(`0.8 V * (1 + 10k / 1.91k)` minus the finite error-amp DC gain).

Schematic changes made from this simulation (`2026-12-14`): `R4`/`R8` =
20 k (were 10 k), `C17`/`C37` = 4.7 n (were 10 n), added `C186`/`C187`
47 pF from `COMP`/`COMP_F` to ground; `R8` + `C37` in series on `U10`.

Limits: ideal current-mode model with no input voltage dependence, no ripple,
no current limit; measure Bode and load step on the board. Also note `L1`/`L2`
are 22 uH vs the 6.8 uH typical in SLVS839B Table 1 (22 uH is inside the
datasheet 6.8-47 uH range; the model only sees `C_out` in the loop).

## SIM-2: analog front-end (`protection.kicad_sch` + OPA2188)

DC transfer (`drive` = 2.5 V full scale target except current ranges):

| Range | Drive | Target | Sim `OUT_BUF` | Error vs target | Note |
|---|---:|---:|---:|---:|---|
| 300 V | 298.36 V | 2.5 V | 2.5125 V | +0.50 % | gain-1 tap: `1 + 5R/1k` (U5 mux Ron) |
| 20 V | 19.98 V | 2.5 V | 2.5120 V | +0.48 % | same + OPA bias |
| 2 V | 1.98 V | 2.5 V | 2.4987 V | -0.05 % | OPA2188 `Ib` 160 pA through 1.25 M |
| 200 mV | 0.198 V | 2.5 V | 2.4823 V | -0.71 % | same bias current, 10x more input-referred |
| 10 A | 10.0 A | 2.5 V | 2.5006 V | +0.03 % | `RF4` 24 k + mux Ron |
| 400 mA | 0.4 A | 2.5 V | 2.5165 V | +0.66 % | `RF5` 61.9 k + mux Ron |
| 4 mA | 4 mA | 2.5 V | 2.5165 V | +0.66 % | after `U6.S4` fix |

Bugs found and fixed in the schematic (`2026-12-14`):

* **`COM` was not tied to `GNDA` at all** in the netlist. Simulating 2 V with
  a 100 M leakage path from COM to GNDA gave `0.025 V` instead of 2.5 V
  (`-99 %`). Added `R381` 0R (`COM` to `GNDA`) as the star tie.
* **4 mA range was not connected to the mux**: `K3` switches the input to
  `MA_4M` (`R4MA` 10 Ohm to COM), but `U6.S2` only sampled `SENSE_MA` (the
  400 mA shunt). Old wiring gave `0.0003 V`; fixed by connecting `U6.S4`
  (pin 7) to `MA_4M` through the mux (`FUNC_A = 011`, table in `code.md`).

Remaining issues (not fixed; need a decision):

* **OPA2188 input bias current** (160 pA typ, 850 pA max at 25 C, 4 nA max
  over temperature) through the 1.25 MOhm Thevenin impedance of the 20 V tap
  causes 200 uV at the tap: **0.8 % of full scale on the 200 mV range**
  (`200 uV * 101` at the ADC). It is a static offset, so a per-range zero
  calibration removes the 25 C term, but bias drift over temperature stays.
* **ADG1408 leakage**: on-leakage is +/-0.1 nA typ. Injected at `func_out`
  it adds **+/-0.51 % of FS per 0.1 nA** on the 200 mV range
  (`+/-5.05 %` per 1 nA). The 1.25 M tap impedance makes the mux leakage and
  OPA bias the dominant DC error sources; a low-leakage buffer at the divider
  / tap (or a different front-end topology) is needed for the 0.012 % target.
* **AC bandwidth / slew**: with the OPA2188 model the gain-stage -3 dB
  bandwidth is `g1 1.57 MHz`, `g10 204 kHz`, `g101 18.4 kHz`, `g25 81 kHz`,
  `g629 32 kHz`. A 100 kHz full-scale (2.5 Vrms) sine only reaches **35.8 %**
  on gain 1 (slew limit 0.8 V/us) and **19.7 %** on gain 101 (bandwidth +
  slew); full-power bandwidth at 2.5 Vrms is ~36 kHz. The 100 kHz AC
  requirement needs a faster op-amp (e.g. OPA2192: 10 MHz, 20 V/us, 5 pA Ib,
  but 1.3 uVpp 0.1-10 Hz noise vs 0.25 uVpp for OPA2188) or a separate AC
  buffer.
* **Step settling** (2.5 V output step, model): `g1` 7.2 us to 0.1 % /
  9.0 us to 0.01 %; `g10` 7.9 / 10.4 us; `g101` 54.2 / 72.5 us (fine for
  1 kSPS; 0.01 % in 73 us).
* The gain-1 mux Ron error (+0.5 %), current gain taps (+0.66 %) and OPA
  offset are static and calibratable; the divider input impedance is 10.08 M
  on 300 V and 11.43 M on the other ranges (the >10 GOhm requirement on
  <=20 V is still not met by this topology).

Not simulated yet: AD8436 AC path (waiting for the user model), OPA2188
noise integration, AD7175-2 input/RC, AMS1117/LP5907 stability, B1212S and
`SKM10C-12` transients, interface hot-swap.
