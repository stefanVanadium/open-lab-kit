# Bench PSU simulations

Start with the [2026-12-21 SIM-5 validation study](review_2026-12-21/README.md), [results](review_2026-12-21/results.csv), [decks](review_2026-12-21/cases.zip) and [open checks](../bench_psu.md#review-backlog-2026-12-21). The SIM-1 values below document an earlier circuit.

## SIM-1: transient simulation of the linear stage

ngspice testbench of the CV/CC linear stage (OPA2192 integrators, diode-OR, IPP075N15N3 pass FETs, shunt sense) with a behavioural model of the LM5177 tracking pre-regulator. Updated 2026-12-10 for the optimised design (the analysis behind the values is in [control_analysis.md](control_analysis.md)).

Design simulated by default (`psu_tb_aw.py`):

* CV integrator 220 pF / 3.6 k, no parallel capacitor; CC integrator 270 pF / 3.3 k, no parallel capacitor; input resistors 10 k.
* Cff = 1 nF across the 240 k sense-divider resistors (modelled as the differential network 240 k || Cff over 10 k with an ideal buffer, DC ratio 1/24).
* Bleeder: ideal 20 mA current sink V_PRE to OUT_N (schematic: 2 x BSP135 + 82 R, about 10 mA each).
* 200 uF output capacitance, 1 k (CV) and 330 R (CC) anti-windup series resistors, 2.2 k gate pull-up.

The hand-tuned design it replaces (CV 4.7 nF / 47 k / 22 pF, CC 4.7 nF / 2.2 k / 22 pF, no Cff, no bleeder) is reproduced with environment variables (below). The first design (before the anti-windup fix) only exists as saved traces for T1, T2, T3 and T5.

## Results

| Test | First design | Hand-tuned | Optimised |
|---|---|---|---|
| T1 CV load step 1 to 10 A at 30 V: Vout min .. max | 19.8 .. 41.8 V | 27.4 .. 32.6 V | 29.3 .. 30.6 V |
| T1 settling to 1 % | - | 0.63 ms | 3 us |
| T2 CC load step, ISET 5 A: Iout peak | 5.45 A | 5.56 A | 5.54 A |
| T3 CV to CC handover, ISET 5 A: Iout peak | 9.8 A | 9.86 A | 9.63 A |
| T3 time above 5.5 A | - | 183 us | 23 us |
| T4 short at 60 V: Iout peak | - | 94 A | 116 A |
| T4 time above 11 A | - | 37 us | 3.4 us |
| T5 start-up, VSET step 0 to 30 V: Vout max | - | 37.4 V | 30.0 V |
| T6 start-up, VSET ramp 3 V/ms: Vout max | - | 30.3 V | 30.0 V |
| T7 no load, VSET +0.2 V at 30 V: overshoot | - | 75 % (rings, settles in 5.7 ms) | 0.4 % |
| Monte Carlo, final design (1000 small-signal runs, 120 ngspice runs) | - | - | 99.6 % of runs PM >= 45 deg and GM >= 6 dB at no load, 0.1 A, 1 A, 10 A; worst PM 43.2 deg (CV, no load), worst GM 7.0 dB (CV, 10 A); T1 28.9 .. 31.1 V, T7 overshoot <= 1.7 % in all 120 runs ([control_analysis.md](control_analysis.md) section 11) |

The Monte Carlo row is the final design only; the earlier Monte Carlo (control_analysis.md section 6) was on the PI-only candidates.

T1 settling is measured to 1 % of 30 V from the load step; T5 and T6 are measured from the VSET step / end of the ramp. "-" = no data for that design.

Plots: ![T1](T1_cv_load_step.png) ![T2](T2_cc_load_step.png) ![T3](T3_cv_cc_handover.png) ![T4](T4_short_at_60V.png) ![T6](T6_startup_ramp_3V_per_ms.png) ![T7](T7_noload_step_0p2V.png)

Each plot has four lines: best (ideal target, black dashed), worst (first design, before anti-windup, red), before optimisation (anti-windup, hand-tuned, orange), current (optimised, blue).

## Run

KiCad 10 ships libngspice; no XSPICE code models are used, so no ngspice binary is needed.

    export NGLIB=<kicad>/lib/libngspice.so
    OUT=/tmp/sim python3 psu_tb_aw.py          # optimised design, T1..T7, writes T*.npz to $OUT (default: this folder), prints metrics
    # hand-tuned design for the comparison plots
    OUT=/tmp/hand CCV1=4.7n RCV2=47k CCVP=22p CCC1=4.7n RCC2=2.2k CCCP=22p CFF=0 IBLEED=0 python3 psu_tb_aw.py
    OUT=/tmp/sim python3 plot.py --before <first-design-npz-dir> --before2 /tmp/hand T1_cv_load_step T2_cc_load_step T3_cv_cc_handover T4_short_at_60V T6_startup_ramp_3V_per_ms T7_noload_step_0p2V

SIM-3 (digital CV / CC controller against the analog loops, ngspice co-simulation with a firmware model): [SIM3_digital_vs_analog.md](SIM3_digital_vs_analog.md), plots `SIM3_T1.png` .. `SIM3_T7.png`, scripts `sim3_*.py`.

Parameters (environment variables): CCV1 RCV2 CCVP, CCC1 RCC2 CCCP (integrator C, zero R, parallel C; "1f" = not fitted), CFF (0 = ideal Vout/24 sense source), IBLEED (A, 0 = none), COUT, RSCV, RS, RPU, CATRK. Delete the generated .cir/.dat/.npz and results_*.json files before committing (use OUT to keep them out of the folder). `verify_ng.py` runs several parameter sets side by side, `mc.py` the Monte Carlo of the PI-only candidates, `mc_final.py` the Monte Carlo of the final design (`mc_final.json`, `mc_final_hist.png`), `control_lib.py` and the other scripts are the small-signal side (see control_analysis.md).

## Limits

* The LM5177 is a behavioural model (no switching ripple), FETs use a generic VDMOS model, the bleeder is an ideal current source (a real BSP135 pair has compliance limits at low Vout), and the sense divider is a network with an ideal buffer. The real diff amp (240 k input, 10 k feedback) with Cff across the input resistors has a zero but no pole 25x higher except through the op-amp bandwidth; its HF gain is higher than in this model. Check it on the Bode test.
* T7 starts from a VSET ramp: the operating point at 30 V and no load does not converge in ngspice. Other operating points that fail are retried automatically with higher iteration limits.
* The T4 peak (94 A hand-tuned, 116 A optimised) is the discharge of the output capacitance into the short; it moved by 20 % with solver options, so read only the time above 11 A (the loop). With the optimised loop the filtered shunt signal reaches 2.52 V in T4, below the 2.755 V overcurrent threshold the hand-tuned design crossed (4.97 V), so in this simulation the CC loop catches the short before the OCP comparator would.
* The CV phase margin at light load is the weak spot of the plant (double integrator at no load); the lead (Cff) and the bleeder are what fix it, and the margin there rests on the VDMOS model's light-load gm (checked against a weak-inversion estimate in control_analysis.md). The earlier note about more than 220 uF of output capacitance was not re-checked with the new values. Measured results at bring-up replace these numbers.

## SIM-4: routed board (2026-12-18)

`psu_tb_aw.py` and `control_lib.py` keep the SIM-2 values and ideal sense amplifiers. The two SIM-4 scripts add the real OPA2192 (output impedance, input capacitance), the copper resistance from the DC solver and estimated trace inductance and stray capacitance, and compare the SIM-2 values with the ones now in the schematic:

* `sim4_parasitics.py`: numpy small-signal model, margins and poles for both sets (`python3 sim4_parasitics.py`).
* `sim4_ng.py`: ngspice `.ac` and transients for both sets. Environment: `NGLIB` (libngspice.so), `OUT`, `ONLY`, `JOBS`.

The SIM-4 values (R121/R124 33 k, CV 220 pF / 2.2 k, CC 560 pF / 2.2 k) were replaced by the SIM-5 ones.

## SIM-5: after the CR-2 fixes (2026-12-19)

The new overcurrent filter lowered the CC gain margin at 10 A to 6.7 dB with the SIM-4 values, so CV and CC were optimised again on the updated model.

* `sim5_optimise.py`: search over the CV / CC values. `sim5_monte_carlo.py`: 5000 runs per case with part tolerances and 0-125 C junction temperature. `sim5_ngspice.txt`: output of `sim4_ng.py` with the new values.
* Values now in the schematic: R121/R124 47 k, C147/C148 15 pF, CV 220 pF / 2.2 k, CC 1 nF / 1.5 k, R126/R130 330 R.
* Original SIM-5 load set only, ESR 0.05-0.3 ohm: CV PM >= 51 deg, GM >= 10.9 dB; CC PM >= 84 deg, GM >= 10.0 dB. Monte Carlo: no unstable run, at least 99.9 % with PM >= 45 deg and GM >= 6 dB.
* Not covered: the ngspice `.ac` runs at 10 A did not converge; trace inductance, stray capacitance and capacitor ESR are estimates. Measure both loops at bring-up. The [extended remote-load tests](review_2026-12-21/README.md) found unstable cases outside this set.
