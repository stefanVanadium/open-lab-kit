# Control analysis of the CV/CC linear stage

Small-signal model (`control_lib.py`), validated against ngspice `.ac`, used for margins, optimisation and Monte Carlo; ngspice transient (`psu_tb_aw.py`) used for the large-signal checks. Everything here is reproducible from the scripts in this folder (commands at the end). Written 2026-12-10, schematic values as of SIM-1: CV 4.7 nF / 47 k / 22 pF, CC 4.7 nF / 2.2 k / 22 pF, input R 10 k, anti-windup series R 1 k (CV) and 330 R (CC).

## 1. Summary

* The schematic values are stable everywhere on the requested grid (gm 2 .. 60 S, 3 .. 6000 ohm, 100 .. 220 uF): CV PM 48 .. 105 deg, GM 22 .. 38 dB; CC PM 89 .. 102 deg, GM 22 .. 37 dB. The only grid failure is CV PM 48.4 deg (< 50) at gm 2 S, 220 uF.
* **The grid hides the real weak spot.** The VDMOS model gives gm = 0.02 S (no load) to 19 S (15 A) per FET, so 2 .. 60 S is the wrong range. Below 2 S the CV phase margin falls: 65 deg at 1 A, 32 deg at 0.1 A, 10 deg at no load (current values). ngspice confirms it: a 0.2 V VSET step at no load overshoots 74 % (model: 77 %). No choice of C1, R2, Cp fixes it (section 4), only the plant can (minimum load).
* Recommended replacement (set R): **CV 1.5 nF / 91 k / 10 pF, CC 270 pF / 3.3 k / not fitted.** Worst-case ITAE on the grid 3.9x lower (CV) and 51x lower (CC); PM >= 55 deg and GM >= 15 dB on the whole grid; ngspice T1 dip 28.6 V instead of 27.4 V, T3 handover peak 7.7 A instead of 9.9 A and 34 us above 5.5 A instead of 183 us. Cost: the CV 1 % settling after a load step is slightly slower (0.78 ms against 0.63 ms) and the loops are 10x faster (CC crossover 24 .. 119 kHz), which the model has only been validated for up to 67 kHz.
* The linear model started 25 dB off ngspice. Three corrections (section 2) brought it within 1 .. 3 dB, 0.3 deg and 2 % in crossover.

## 2. Model and validation

`control_lib.py`: PI (Zf/R1, Zf = (R2 + 1/sC1) || 1/sCp) with a single-pole op-amp (10 MHz GBW, noise gain 1 + Zf/R1), gate stage, FET gm with source degeneration, plant, sense filters. Two forms of the same model (broadcast numpy for the grid, polynomial for step responses and poles); they agree to 1e-12.

What differs from `loop_model.py` (all three found by comparing with ngspice `.ac`, which first showed 24 dB error for CV and 9 dB for CC):

1. **The op-amp feedback is taken after the 1k / 330R series resistor**, so the gate sees r_d + (RS + Ro)/(1 + A beta) (about 20 .. 60 ohm up to 100 kHz), not RS + Ro. Without this the model puts a gate pole at 17 kHz that does not exist.
2. The 10 k input resistor loads the sense filters (virtual ground), and on the CC node the 1k / 10 nF overcurrent filter hangs on the same node, giving a pole near 12 kHz that the CC loop sees.
3. Per-FET degeneration is 50 mOhm ballast + 2 x (14 + 5 mOhm) shared = 88 mOhm, not 50 mOhm; Z_load includes the 10 k bleeder and the 1 uF.

Validation (`ac_check.py`: closed-loop biased `.ac` with a voltage injected in the loop, gm taken from a DC sweep of the same VDMOS model at the bias current). Schematic values:

| loop | operating point | ngspice fc / PM / GM | model fc / PM / GM | max gain error 100 Hz .. 200 kHz |
|---|---|---|---|---|
| CV | 1 A, 200 uF | 1093 Hz / 65.1 / 32.5 dB | 1091 / 65.0 / 33.0 | 1.8 dB |
| CV | 1 A, 100 uF | 1932 / 76.7 / 32.2 | 1930 / 76.7 / 32.6 | 1.8 dB |
| CV | 1 A, 220 uF | 1017 / 63.4 / 32.5 | 1016 / 63.3 / 33.0 | 1.8 dB |
| CC | 0.5 A | 2948 / 88.7 / 34.0 | 2927 / 88.7 / 35.2 | 0.7 dB |
| CC | 1 A | 4253 / 89.1 / 30.7 | 4218 / 89.1 / 31.8 | 0.7 dB |
| CC | 4 A | 6998 / 91.9 / 26.4 | 6931 / 91.9 / 27.0 | 0.7 dB |

Candidate R (CV 1.5n / 91k / 10p, CC 270p / 3.3k / none): CV 1 A: ngspice 2069 Hz / 74.6 / 28.1 dB, model 2066 / 74.4 / 28.5; CC 4 A: ngspice 67.2 kHz / 71.1 / 20.7, model 66.5 kHz / 69.0 / 20.3 (max gain error 1.1 dB at 0.5 A, 1.6 dB at 1 A, 3.7 dB at 4 A). With Miller feedback of Cgd switched on the fit is worse (3.0 dB, GM 1.2 dB optimistic), so the default model has it off.

Limit: ngspice `.op` of the full netlist does not converge at 10 A, 5 A or light load (VDMOS), so the `.ac` check covers 1 A (CV) and 0.5 .. 4 A (CC). High-current and light-load behaviour is checked with transients instead (sections 3 and 5).

## 3. Margins on the full grid (schematic values)

60 cases per loop, `margins_grid.py`, full table in `grid_margins.csv`. PM at the lowest unity-gain crossing, GM at the last -180 deg crossing.

CV (4.7 nF / 47 k / 22 pF): fc 643 .. 6228 Hz, PM 48.4 .. 104.5 deg, GM 22.5 .. 38.3 dB.

| worst case | gm | load | Cout | fc | PM | GM |
|---|---|---|---|---|---|---|
| lowest PM | 2 S | 6000 ohm | 220 uF | 684 Hz | 48.4 deg | 37.9 dB |
| lowest GM | 60 S | 6000 ohm | 100 uF | 6228 Hz | 100.5 deg | 22.5 dB (phase crossover 271 kHz) |
| lowest fc | 2 S | 3 ohm | 220 uF | 643 Hz | 66.3 deg | 38.3 dB |

CC (4.7 nF / 2.2 k / 22 pF): fc 2.5 .. 12.3 kHz, PM 88.7 .. 101.6 deg, GM 21.7 .. 36.7 dB. Worst PM 88.7 deg (gm 2 S), worst GM 21.7 dB (gm 60 S, phase crossover 511 kHz); load and Cout do not matter for CC (the shunt sees the FET current).

Worst over Cout, PM deg / GM dB (CV):

| gm \ RL | 3 | 6 | 30 | 300 | 6000 |
|---|---|---|---|---|---|
| 2 S | 66 / 37.8 | 58 / 37.7 | 50 / 37.5 | 49 / 37.5 | 48 / 37.5 |
| 5 S | 77 / 31.6 | 71 / 31.5 | 67 / 31.3 | 66 / 31.3 | 66 / 31.3 |
| 20 S | 92 / 25.3 | 90 / 25.1 | 88 / 24.9 | 87 / 24.9 | 87 / 24.9 |
| 60 S | 100 / 22.8 | 98 / 22.7 | 97 / 22.5 | 96 / 22.5 | 96 / 22.5 |

With Cgd Miller feedback on, minimum GM is 24.7 dB (CV) and 24.1 dB (CC), so the default is the conservative one.

Plots: `nyquist_worst.png` (lowest-PM and lowest-GM cases of both loops: both curves pass far from -1; CV worst PM is the curve that crosses the unit circle at 48 deg), `cv_pole_map.png` (closed-loop poles for gm 1 .. 80 S at 6000 ohm, 220 uF; the slow complex pair moves from -0.8e3 +- j2.7e3 rad/s at gm 1 S to -7e3 +- j3e3 at 80 S, rightmost real part -842 rad/s, never in the right half plane).

### Light load: what the grid misses

gm per FET against total output current (VDMOS model, Vds 3 V): 2 mA 0.016 S, 20 mA 0.15 S, 0.2 A 1.2 S, 2 A 6.4 S, 5 A 10.8 S, 10 A 15.5 S, 15 A 19 S. Physical operating points at 30 V (bleeder 3 mA included), 200 uF:

| load | I total | gm | CV fc / PM / GM, now | CV, set R | CC fc / PM, now | CC, set R |
|---|---|---|---|---|---|---|
| 3 ohm | 10 A | 15.5 S | 2089 Hz / 91 / 26 dB | 4385 / 104 / 22 | 8548 / 95 | 83035 / 67 |
| 6 ohm | 5 A | 10.8 S | 1818 / 84 / 28 | 3686 / 97 / 23 | 7343 / 93 | 70675 / 69 |
| 30 ohm | 1 A | 4.0 S | 1079 / 65 / 33 | 2043 / 74 / 29 | 4172 / 89 | 39201 / 71 |
| 300 ohm | 0.1 A | 0.66 S | 394 / 32 / 47 | 706 / 36 / 42 | 933 / 89 | 11212 / 67 |
| 6000 ohm | 8 mA | 0.06 S | 117 / 10 / 67 | 207 / 11 / 62 | 93 / 90 | 1582 / 84 |

CV PM against gm at no load (now / A / R): 0.02 S 6 / 6 / 7 deg, 0.2 S 18 / 19 / 20, 1 S 38 / 40 / 43, 2 S 50 / 54 / 58. At light load the loop is a double integrator (plant pole 1/(RL Cout) far below the PI zero), so PM is about atan(wc / wz) and the crossover sits below the zero.

ngspice check of this (`X3` style, 0.2 V VSET step at 30 V, small enough to stay near the bias point; run by hand, not a committed script): schematic values overshoot 74 % at no load (model 77 %, first peak 7.2 ms against 4.1 ms) and 43 % at 300 ohm (model 46 %). Set R at no load: ngspice 52 %, model 74 % (the model is pessimistic there, the step is still not small enough to be linear).

## 4. Optimisation

`optimise.py`. Free: C1 (E12, 100 pF .. 100 nF), R2 (E24; CV 100 ohm .. 91 k, CC 10 ohm .. 91 k), Cp (none or E12 10 pF .. 1 nF); R1 stays 10 k. Stage 1 screens every combination vectorised (CV 69 264, CC 92 352) on 18 corner cases of the grid (gm 2/20/60, 3/30/6000 ohm, 100/220 uF) plus 4 light-load cases. Stage 2 computes the closed-loop unit step response and ITAE = integral of t |1 - y| dt (ms^2, 10 ms window) on the survivors, requires the step inside +-1 % within 5 ms on every corner, then re-evaluates the best 60 on all 60 grid cases and keeps those that really meet the constraints. Objective: worst-case ITAE over the 60 cases. Constraints: PM >= 50 deg, GM >= 10 dB (variant A, as asked), or PM >= 55 deg, GM >= 15 dB (variant R, "robust", room for tolerances).

Two limits I added, because the optimum otherwise runs to the edge of the search space:

* **R2 <= 91 k (E24 below 100 k).** The CV optimum sits on this limit. With R2 up to 1 M the CV optimum is 1 nF / 910 k / 22 pF (ITAE 0.017 ms^2 instead of 0.067, but R2/R1 = 91 means 39 dB of proportional gain: noise and offset multiplied, op-amp driven into its clamps by every large step, none of which the linear model sees).
* Shortcut: CC and CV variant R rank the screening survivors by slow-corner crossover and run the step stage only on the fastest 3000 (CV variant A evaluated all 6413 survivors; the R winner is the same family, C1 1.2 .. 1.5 nF, R2 91 k).

ITAE in ms^2, worst of the 60 grid cases; fc range over the grid; PM / GM worst of the grid.

CV loop:

| set | C1 / R2 / Cp | PM min | GM min | fc range | ITAE worst | note |
|---|---|---|---|---|---|---|
| now | 4.7 nF / 47 k / 22 pF | 48.4 | 22.5 | 643 .. 6228 Hz | 0.280 | fails PM >= 50 |
| A1 | 1.2 nF / 91 k / 10 pF | 52.5 | 17.7 | 1308 .. 15989 Hz | 0.0674 | |
| A2 | 1.2 nF / 91 k / 12 pF | 52.4 | 18.3 | 1307 .. 15861 Hz | 0.0677 | |
| A3 | 1.2 nF / 91 k / 15 pF | 52.2 | 19.1 | 1305 .. 15660 Hz | 0.0682 | |
| R1 | 1.5 nF / 91 k / 10 pF | 56.1 | 17.7 | 1210 .. 16010 Hz | 0.0727 | recommended |
| R2 | 1.5 nF / 91 k / 12 pF | 55.9 | 18.3 | 1209 .. 15891 Hz | 0.0729 | |
| R3 | 1.5 nF / 91 k / 15 pF | 55.8 | 19.1 | 1207 .. 15702 Hz | 0.0733 | |

CC loop:

| set | C1 / R2 / Cp | PM min | GM min | fc range | ITAE worst | note |
|---|---|---|---|---|---|---|
| now | 4.7 nF / 2.2 k / 22 pF | 88.7 | 21.7 | 2.5 .. 12.3 kHz | 3.75e-3 | |
| A1 | 220 pF / 6.2 k / none | 57.8 | 10.4 | 29.3 .. 183 kHz | 5.44e-5 | GM 0.4 dB above the limit |
| A2 | 220 pF / 5.6 k / none | 58.3 | 11.1 | 29.2 .. 170 kHz | 5.48e-5 | |
| A3 | 220 pF / 5.1 k / none | 58.1 | 11.7 | 29.1 .. 160 kHz | 5.52e-5 | |
| R1 | 270 pF / 3.3 k / none | 60.6 | 15.1 | 24.3 .. 118.7 kHz | 7.38e-5 | recommended |
| R2 | 270 pF / 3.0 k / none | 58.7 | 15.4 | 24.3 .. 115.7 kHz | 7.42e-5 | |
| R3 | 270 pF / 2.7 k / none | 56.8 | 15.7 | 24.3 .. 113.1 kHz | 7.46e-5 | |

Light-load phase margin is a separate, structural constraint (CV only), tried as an extra constraint on the same search (PM at gm 0.04 .. 1.2 S >= x, step inside 1 % within 10 ms): x = 20 deg gives 10 nF / 91 k / 10 pF at ITAE 0.203 (3x worse than A, near the current 0.28); x = 30 deg gives 27 nF / 91 k / 10 pF at ITAE 1.52 (5x worse than now, a slow tail); x = 45 deg has no solution with R2 <= 91 k. Among the best-ITAE candidates (A and R) the light-load PM stays at 8 .. 9 deg; combinations with a good light-load PM exist (up to 56 deg) but only with an integrator corner so low that the step takes tens of ms to settle. So the light-load ringing cannot be traded away by C1/R2/Cp without making every other load worse.

All candidates are listed in `optimise_cv_A.json`, `optimise_cv_R.json`, `optimise_cc_A.json`, `optimise_cc_R.json` (top 5 plus the current values, all columns).

## 5. ngspice transient verification

`verify_ng.py`, same testbench and metrics as SIM-1 plus: time above a current threshold, settling to 1 % of the final value (T1 Vout 30 V, T2/T3 Iout 5 A, T4 Iout 10 A, T5/T6 Vout 30 V, measured from the event), and two light-load tests X1 / X2 (VSET ramped up to 30 V, then +3 V at 25 ms, no load / 300 ohm). The schematic column reproduces the SIM-1 numbers (27.4 .. 32.6 V, 5.56 A, 9.86 A, 94.1 A, 6 ms ramp without overshoot). Sets: A = CV 1.2n / 91k / 10p + CC 220p / 6.2k / none; R = CV 1.5n / 91k / 10p + CC 270p / 3.3k / none. "none" is a 1 fF capacitor in the netlist.

| test | quantity | now | A | R |
|---|---|---|---|---|
| T1 CV load step 1 -> 10 A, 30 V | Vout min [V] | 27.4 | 28.7 | 28.6 |
| | Vout max [V] | 32.6 | 31.3 | 31.4 |
| | settle 1 % [ms] | 0.628 | 0.739 | 0.777 |
| T2 CC load step, ISET 5 A | Iout peak [A] | 5.56 | 5.52 | 5.54 |
| | time above 5.5 A [us] | 0.3 | 0.25 | 0.3 |
| T3 CV -> CC handover, ISET 5 A | Iout peak [A] | 9.86 | 7.64 | 7.69 |
| | time above 5.5 A [us] | 183 | 30.4 | 34 |
| | settle 1 % [ms] | 0.322 | 0.089 | 0.094 |
| T4 short at 60 V | Iout peak [A] | 94.1 | 94.8 | 94.6 |
| | time above 11 A [us] | 37 | 2.8 | 3.5 |
| T5 start-up, VSET step 0 -> 30 V | Vout max [V] | 37.4 | 33.6 | 33.9 |
| | settle 1 % [ms] | 4.1 | 2.57 | 2.7 |
| T6 start-up, ramp 3 V/ms | Vout max [V] | 30.3 | 30.1 | 30.2 |
| | settle 1 % [ms] | 0.287 | 0 | 0 |
| X1 no load, VSET +3 V at 30 V | Vout max [V] (target 33) | 33.5 | 33.6 | 33.3 |
| | settle 1 % [ms] | 25.1 | 6.0 | 0.90 |
| X2 300 ohm, VSET +3 V | Vout max [V] (target 33) | 33.7 | 33.5 | 33.5 |
| | settle 1 % [ms] | 3.34 | 2.1 | 1.98 |

`verify_T1_T3.png`: T1 and T3 traces of the three sets.

Reading it: the load-step dip halves (2.6 V to 1.4 V), the handover peak and its duration fall by 22 % and 5x, the short is cut off 10x sooner. The 94 A short-circuit spike itself is the discharge of Cout and does not depend on the loop (it moved between 76 A and 94 A for the same values when the solver options changed, so do not read anything into it). T1 settling to 1 % is slower for A and R because the recovery after the dip is a slow tail (R2 C1 = 0.14 ms plus the plant), which ITAE rates lower than the deep dip but a 1 % criterion rates worse. T5's 37.4 V uses the window from the VSET step (the SIM-1 README quotes about 4 V, probably from a later window start).

Some initial operating points do not converge with the default solver settings (T4 for set R, the X tests at 30 V); `ng_worker.py` repeats such a run with higher iteration limits and a nodeset and starts the X tests from 0 V. Sets that converge are untouched.

## 6. Monte Carlo

`mc.py`. Tolerances: R 1 % (R1, R2, RS, Rpu), C1 10 %, Cp 5 % (C0G), GBW +-30 %, load log-uniform 3 .. 6000 ohm, Cout log-uniform 100 .. 220 uF +-10 %. gm populations: "spec" log-uniform 2 .. 60 S (the task's grid), "phys" log-uniform 0.04 .. 20 S (what the VDMOS gives from no load to 15 A). Same draws for every set. 300 small-signal runs per population and set, 40 ngspice runs per set for T1 and T3 (also Kp +-40 %, Vto +-0.3 V as gm spread).

Small-signal, share of runs with PM >= 45 deg and GM >= 10 dB:

| population | loop | now | A | R |
|---|---|---|---|---|
| spec | CV | 100 % (PM min 50, GM min 22.2) | 100 % (54, 17.7) | 100 % (57, 17.7) |
| spec | CC | 100 % (88, 20.2) | **95.7 %** (53, **8.8 dB**) | 100 % (56, 13.3) |
| phys | CV | **52.0 %** (PM min 8) | 50.0 % (9) | 54.3 % (9) |
| phys | CC | 100 % (88, 23.0) | 100 % (64, 11.5) | 100 % (62, 16.2) |

In the "phys" population all CV failures are PM < 45 (GM >= 10 dB in 100 %): the light-load problem, the same for every set. Set A's CC loses GM below 10 dB with tolerances (4.3 % of runs), which is why set R is the recommendation.

ngspice, 40 runs per set:

| set | T1 Vout inside 27 .. 33 V, all runs | converged runs only | Vout min / max, converged runs | T1 settle 1 % worst | T3 Iout peak max | T3 settle worst | runs with nonsense from a failed operating point |
|---|---|---|---|---|---|---|---|
| now | 52 % | 62 % | 24.93 / 33.40 V | 1.36 ms | 10.10 A | 0.34 ms | 6 (T1) |
| A | 88 % | 100 % | 28.35 / 31.59 V | 0.85 ms | 8.35 A | 0.10 ms | 5 (T1) |
| R | 85 % | 100 % | 28.28 / 31.66 V | 0.89 ms | 8.42 A | 0.10 ms | 6 (T1) |

The failed runs are ngspice not finding the initial operating point for that parameter draw (Vout 0 or 120 V in the trace), not a loop result; they are counted as failures in the first column. Among the converged runs, 13 of 34 runs of the current values fall outside 27 .. 33 V (down to 24.9 V); the new sets stay inside in every converged run. The "converged" shares are over 34, 35 and 34 runs; 5 or 6 draws per set lost the operating point, so "all runs" is a lower bound. (Correction, 2026-12-10: the first version of this table was produced while ng_worker.py silently ignored the Kp, Vto, GBW and input-R substitutions; this is the rerun with them applied. Only the ngspice table changed.)

> **Note (2026-12-10):** this Monte Carlo ran on the PI-only candidates (now / A / R), before Cff and the bleeder existed. The Monte Carlo of the final design is section 11.

## 7. Recommendation

Set R: **CV C1 1.5 nF, R2 91 k, Cp 10 pF; CC C1 270 pF, R2 3.3 k, Cp not fitted.** E12 / E24 values, 1.5 nF and 270 pF can be C0G in 0603.

* Meets the requested spec on the whole grid with room: PM >= 55 deg, GM >= 15 dB (CV GM 17.7, CC 15.1), where the current values fail PM >= 50 (CV 48.4).
* Faster where it counts in the large-signal tests (T1, T3, T4, T5), and 100 % of the spec-population Monte Carlo passes (A fails 4 % on CC GM).
* The price: the CV loop uses a proportional gain of 9.1 (4.7 now) and the CC loop crosses over at 24 .. 119 kHz. Check the CC loop on the first board with a Bode measurement (injection at the sense node); if it is noisy or rings, drop to the current CC values (they are fine, just slow) and keep the new CV values.
* If you want the least change: keep the CC loop as it is and change only CV to 1.5 nF / 91 k / 10 pF. The CV values alone give the T1 improvement; the CC values give T3 and T4.
* The remaining real problem is **CV phase margin at light load (10 deg at no load, 32 deg at 0.1 A)**, for every candidate. Options that do change it (not simulated beyond the PM numbers above): a minimum load (a preload of about 50 .. 100 mA raises gm to 0.4 .. 0.7 S, PM roughly 25 .. 35 deg, at a cost of 3 .. 6 W at 60 V, so probably not), a smaller bleeder (1 k gives 30 mA at 30 V, PM around 20 deg), or live with it: firmware already ramps VSET at 3 V/ms, and a ramp does not excite the ringing (T6: at most 0.3 V above 30 V), only a step does.

## 8. Doubts about the model

1. gm comes from a DC sweep of the generic VDMOS model (Vds 3 V), not the IPP075N15N3 datasheet. The light-load gm (0.02 S at 2 mA) depends on the model's `ksubthres` and may be quite different on the real FET; measure the loop at no load and 0.1 A on the first board.
2. The `.ac` validation exists only at 1 A (CV) and 0.5 .. 4 A (CC), because the operating point of the netlist does not converge elsewhere. The 10 A end of the range (gm 15 S) and the light-load end are covered by the transient steps only.
3. Cgd is lumped into the gate capacitance (Miller feedback off); with Miller the model is 1.2 dB optimistic on GM against ngspice.
4. The LM5177 behavioural model (5 kHz tracking, Vds modulation of the FET) is not in the loop; lambda = 0.002 makes that small, the real converter's ripple and tracking error are not modelled.
5. The anti-windup diodes, CV/CC diode-OR, foldback and clamps are large-signal and only exist in ngspice. The CC loop assumes the saturated CV op-amp loads the CC node through 1 k (8 mA through Dxcl).
6. Op-amp is a single-pole 10 MHz macro with 20 ohm output resistance; real OPA2192 output impedance, slew and noise are not modelled, which matters most for the fast CC loop and for the R2/R1 = 9 CV gain. No PCB parasitics (gate loop, shunt inductance, Cout ESL).
7. ITAE is a small-signal metric and the optimum leans on the search limits (R2 <= 91 k, 1 fF for "no Cp"); it favours a deep-dip-free response over a clean 1 % settling.
8. ngspice Monte Carlo: 40 runs, Kp / Vto spread chosen by me, not from the datasheet; 5 .. 6 runs per set lost to operating-point failures.

## 9. Files and commands

New in this folder (nothing committed, `psu_tb_aw.py`, `ng.py`, `plot.py`, `README.md` untouched; `loop_model.py` is the earlier untracked file, left as is):

* `control_lib.py` model, margins, step response; `ac_check.py` ngspice `.ac` validation; `margins_grid.py` grid, Nyquist, pole map; `optimise.py` search; `ng_worker.py` + `verify_ng.py` ngspice runs and table; `mc.py` Monte Carlo.
* `grid_margins.csv`, `optimise_{cv,cc}_{A,R}.json`, `nyquist_worst.png`, `cv_pole_map.png`, `verify_T1_T3.png`, this report.

```
python margins_grid.py                                   # numpy, matplotlib
SCREEN_CACHE=<dir> TAG=A python optimise.py cv|cc         # TAG=R PM_MIN=55 GM_MIN=15 for the robust variant; about 3 min each
NGLIB=<libngspice.so> python verify_ng.py "now" "R;CCV1=1.5n;RCV2=91k;CCVP=10p;CCC1=270p;RCC2=3.3k;CCCP=1f" --plot verify.png
NGLIB=<libngspice.so> python mc.py 300 40 "now" "R;CCV1=1.5n;..."
NGLIB=<libngspice.so> python ac_check.py
```

## 9. Minimum-load bleeder (constant current sink V_PRE -> OUT_N)

`bleeder.py`. The sink is in parallel with the load, so the small-signal load impedance is unchanged and only gm rises (FET current = I_load + I_bleed + the 3 mA of the 10 k resistor). Physical grid: I_load 0, 10, 30, 100, 300 mA, 1, 2, 5, 10, 15 A (RL = 30 V / I_load, 6000 ohm for 0), Cout 100 / 200 / 220 uF, gm from the VDMOS table at the total current. ngspice: ideal current source added next to Rbl; X3 = +0.2 V VSET step at no load (ramped up to 30 V first); T1 and T3 as before.

| set | I_bleed | gm at no load | CV worst PM / GM (at I_load = 0) | CV PM at 0.1 A load | CC worst PM / GM | X3 overshoot (ngspice) | T1 Vout min / max | T3 Iout peak |
|---|---|---|---|---|---|---|---|---|
| now | 0 | 0.02 S | 6 deg / 26 dB | 30 deg | 89 deg / 24 dB | 76 % | 27.39 / 32.56 V | 9.86 A |
| now | 10 mA | 0.10 S | 12 / 26 | 31 | 89 / 24 | 69 % | 27.15 / 32.56 | 9.86 |
| now | 20 mA | 0.17 S | 16 / 26 | 32 | 89 / 24 | 51 % | 27.40 / 32.56 | 9.86 |
| now | 50 mA | 0.37 S | 23 / 26 | 35 | 89 / 24 | 48 % | 27.41 / 32.56 | 9.88 |
| now | 100 mA | 0.66 S | 30 / 26 | 39 | 89 / 24 | 44 % | 27.42 / 32.80 | 9.90 |
| R | 0 | 0.02 S | 7 deg / 21 dB | 34 deg | 66 deg / 18 dB | 54 % | 28.60 / 31.37 V | 7.69 A |
| R | 10 mA | 0.10 S | 14 / 21 | 36 | 66 / 18 | 46 % | 28.61 / 31.53 | 7.70 |
| R | 20 mA | 0.17 S | 18 / 21 | 37 | 66 / 18 | 43 % | 28.61 / 31.67 | 7.70 |
| R | 50 mA | 0.37 S | 26 / 21 | 40 | 66 / 18 | 39 % | 28.61 / 31.81 | 7.71 |
| R | 100 mA | 0.66 S | 35 / 21 | 45 | 66 / 18 | 35 % | 28.62 / 31.79 | 7.72 |

(CC worst-case rows are the worst over the whole physical grid; the CC loop does not depend on the bleeder. T1 min/max and T3 change little: the bleeder only matters at light load. The overshoot column is the ngspice step response at no load, which is also slightly nonlinear, so it is a trend, not a match to the PM column. The CV PM column "at 0.1 A load" is the worst over the three Cout.)

**Smallest I_bleed with CV PM >= 45 deg everywhere on the physical grid: none of 10 / 20 / 50 / 100 mA reaches it** (best 35 deg at 100 mA with set R). Solving the same grid for 45 deg gives **about 0.20 A with set R and about 0.31 A with the current values** (CC and GM are never the limit). That is 6 W at 30 V and 12 W at 60 V in the sink (more than 12 W for the current values), plus the same current drawn from the pre-regulator. A bleeder only buys phase margin slowly because gm grows with the square root of the current. Practical reading: 20 .. 50 mA roughly halves the no-load overshoot in ngspice (76 % to 51 .. 48 % with the current values, 54 % to 43 .. 39 % with set R), costs 1 .. 3 W at 60 V, and does not make the loop well damped; the loop is still best treated by ramping VSET in firmware.

Subthreshold cross-check, gm = I_fet / (n kT/q), n = 1.5, 25.85 mV (27 C), I_fet = I_total / 2:

| I total | VDMOS model gm per FET | estimate | model / estimate |
|---|---|---|---|
| 2 mA | 0.016 S | 0.026 S | 0.62 |
| 6 mA | 0.047 S | 0.077 S | 0.61 |
| 20 mA | 0.149 S | 0.258 S | 0.58 |
| 60 mA | 0.411 S | 0.774 S | 0.53 |
| 200 mA | 1.175 S | 2.579 S | 0.46 |
| 600 mA | 2.804 S | 7.737 S | 0.36 |

I / (n kT/q) is the weak-inversion ceiling: a real MOSFET gives at most that, and less once the channel leaves weak inversion (the ratio at 0.2 .. 0.6 A is not a statement about the model, the formula no longer applies there). At 2 .. 20 mA the model is 40 .. 42 % below the ceiling, so it is **pessimistic** against a weak-inversion device with n = 1.5, by a factor of about 1.6 .. 1.7 in gm. A real part at the ceiling would give 1.6x the gm at no load, which moves the CV PM at no load from 6 deg to roughly 8 .. 9 deg (PM follows gm roughly as gm^0.5 .. gm^0.6 in this range): the conclusion (no-load PM below 15 deg without a sink) does not change. The datasheet transfer curve of the IPP075N15N3 is the thing to check, not this estimate.

## 10. Feed-forward capacitor Cff across the sense divider

`cff_study.py`, `control_lib.py` (new argument `cff`), `ac_check.py` (env `CFF`). Cff across both 240 k top resistors, 10 k bottom, diff amp after it: for the differential signal this is one network, H = (1/24) (1 + s 240k Cff) / (1 + s (240k || 10k) Cff), zero at 1/(2 pi 240k Cff), pole 25x higher. **Testbench:** `psu_tb_aw.py` has no divider and no diff amp, only an ideal source `Bvs = V(vpre,outn)/24`. For this study the worker replaces it with Bvo (= Vout) -> 240k || Cff -> node with 10k to ground -> ideal buffer (`Bvs = v(vdiv)*25/24`, DC ratio kept at 1/24; a real 240k/10k divider is 1/25 and the diff amp has its own bandwidth and CMRR, none of it modelled; mismatched Cff on the two sides would turn into common-mode error). `psu_tb_aw.py` itself is unchanged. ngspice AC check at 1 A with set R (Cff 220 pF): ngspice fc 260 kHz / PM 17.1 deg / GM 4.6 dB, model 231 kHz / 20.1 / 5.6 (gain error 2.1 dB); 1 nF: ngspice 264 kHz / 4.1 / 1.3, model 236 kHz / 5.4 / 1.8.

### Set R (CV 1.5n / 91k / 10p, CC 270p / 3.3k) against Cff

| Cff | zero / pole | gain Vout -> amp at 100 kHz / 1 MHz | spec grid PM / GM (gm 2-60 S) | physical grid, I_bleed 0: worst PM / GM | physical, 20 mA: worst PM / GM |
|---|---|---|---|---|---|
| 0 | - | 0 / 0 dB | 56 deg / 17.7 dB | 7 deg (no load) / 20.9 dB | 18 deg (no load) / 20.9 dB |
| 47 pF | 14.1 / 353 kHz | +16.8 / +27.5 dB | 25 deg / 5.0 dB | 7 deg / 8.1 dB | 19 deg / 8.1 dB |
| 100 pF | 6.6 / 166 kHz | +22.2 / +27.8 dB | -3 deg / -0.7 dB (unstable at high gm) | 8 deg / 2.5 dB | 10 deg (at 15 A) / 2.5 dB |
| 220 pF | 3.0 / 75 kHz | +26.0 / +27.9 dB | -16 / -4.9 | -6 deg (at 15 A) / -1.8 | same |
| 470 pF | 1.4 / 35 kHz | +27.5 / +28.0 dB | -22 / -7.5 | -13 (at 15 A) / -4.3 | same |
| 1 nF | 0.66 / 17 kHz | +27.8 / +28.0 dB | -24 / -8.9 | -16 (at 15 A) / -5.7 | same |

So **Cff on top of the existing controller does not help and is harmful**: the no-load crossover is 100 .. 200 Hz, the zero of a 47 .. 220 pF lead is at 3 .. 14 kHz, far above it (no phase gained where it is needed), while the HF gain from Vout to the amplifier rises by up to 28 dB, which pushes the high-gm crossover from 6 kHz to 230 .. 260 kHz and the margins away. Only Cff around 1 nF puts the zero (0.66 kHz) near the light-load crossover, and then the controller's HF gain (R2/R1 = 9.1) has to come down, hence the joint search.

### Joint search (C1, R2 <= 91 k, Cp, per Cff)

Constraints: spec grid PM >= 50 deg and GM >= 10 dB, integrator corner R2 C1 <= 0.3 ms, ITAE (spec worst) <= 0.15 ms^2, settling within 5 ms; objective: highest worst PM on the physical grid (gm from I_load + I_bleed, I_load 0 .. 15 A, Cout 100/200/220 uF). The winners are the same for 0 and 20 mA (only the PM changes). `cff_opt_<pF>.json` has the top 3.

| Cff | best CV C1 / R2 / Cp | spec PM / GM | physical worst PM, 0 mA / 20 mA | physical GM | ITAE spec worst [ms^2] | ngspice: no-load 0.2 V step overshoot 0 mA / 20 mA | T1 Vout min / max (0 mA) | T3 Iout peak |
|---|---|---|---|---|---|---|---|---|
| 0 | 2.7 nF / 91 k / 10 pF | 66.6 / 17.7 | 8.8 / 22.9 deg | 20.9 | 0.087 | 30 % / 40 % | 28.43 / 31.80 | 7.46 A |
| 47 pF | 2.7 nF / 91 k / 82 pF | 67.6 / 10.5 | 8.8 / 23.0 | 13.5 | 0.090 | 31 % / 40 % | 28.43 / 31.82 | 7.36 A |
| 100 pF | 2.7 nF / 91 k / 180 pF | 68.3 / 10.7 | 8.8 / 22.9 | 13.8 | 0.095 | 31 % / 40 % | 28.42 / 31.85 | 7.29 A |
| 220 pF | 150 pF / 3.3 k / none | 60.7 / 10.0 | 10.0 / 26.5 | 13.2 | 0.0047 | 21 % / 18 % | 29.26 / 30.62 | 9.15 A |
| 470 pF | 180 pF / 3.0 k / none | 59.9 / 10.1 | 16.3 / 42.7 | 13.2 | 0.0035 | 10 % / 7 % | 29.25 / 30.63 | 9.28 A |
| 1 nF | 220 pF / 3.6 k / none | 65.7 / 10.3 | 28.3 / **66.9** | 13.4 | 0.0039 | 3 % / 0 % | 29.26 / 30.62 | 9.61 A |

(The Cff = 0 row is the same search without the lead: it only moves C1 from 1.5 to 2.7 nF, the physical PM stays below 25 deg. Set R with Cff, unchanged controller, in ngspice: no-load step overshoot 50 / 46 / 38 / 36 / 23 % at 47 .. 1000 pF with 0 mA and 41 / 39 / 35 / 27 / 16 % with 20 mA; T3 peak rises from 7.7 A to 9.6 / 11.2 / 12.4 / 13.2 A at 100 pF .. 1 nF, i.e. ringing, in line with the lost margin.)

What this says:

* **Cff = 1 nF with a re-tuned CV controller (220 pF / 3.6 k / none, the same form as the CC loop) and a 20 mA bleeder gives a worst PM of 66.9 deg on the physical grid, the first combination in this report that reaches 45 deg everywhere.** Without the bleeder 28 deg, so the two are complementary. 470 pF + 20 mA gets 42.7 deg (just short). In ngspice the no-load 0.2 V step overshoot goes to 0 .. 3 % (against 54 % for set R), and T1 improves to 29.3 .. 30.6 V (against 28.6 .. 31.4 V).
* Costs and risks. The winners sit on the GM >= 10 dB limit of the spec grid (10.0 .. 10.5 dB for 47 .. 1000 pF, physical GM 13 dB), so they have no tolerance room (the optimiser pushes to the constraint; a GM >= 15 dB version was not searched, time). The T3 handover peak is 9.2 .. 9.6 A instead of 7.7 A (the CV loop with the lead is the slower of the two at handover). The CV loop is now a PI with a fast integrator (1/(R1 C1) = 4.5e5 rad/s) and a lead, i.e. it depends on the lead network being accurate: Cff tolerance 10 % moves the zero by 10 %, and the 240 k resistors with 1 nF are a 0.66 kHz zero that has to be matched on both sides.
* **Noise gain.** Cff raises the gain from Vout to the amplifier from 1/25 to about 1 above the pole (+28 dB, 17 kHz for 1 nF): any ripple or noise on Vout (LM5177 switching ripple, FET noise, load transients) reaches the diff amp and the op-amp input 25x bigger (100 mV of ripple becomes about 100 mV, not 4 mV at the sense node) before the 100 R / 1 nF filter (1.6 MHz) and the loop gain; the diff amp and op-amp inputs need that headroom and bandwidth. The re-tuned controller has R2/R1 = 0.36 instead of 9.1, so the net HF gain from Vout to the CV amplifier output is the same as set R (-8.6 dB against -8.4 dB); the extra noise sits at the sense node, not at the gate drive.
* Not modelled: diff-amp bandwidth and CMRR, divider resistor tolerance, the real LM5177 ripple. The `.ac` model fit with Cff (1 A only) is 2 .. 3 dB in gain and 3 .. 4 deg in PM; the optimiser results for Cff >= 220 pF rest on the model and were confirmed by transients only (T1, T3, X3), not by an `.ac` run at the winner values.
* A 20 mA run with the divider network needed a `.nodeset` for the operating point (a first pass without it returned nonsense for 12 of the 24 runs; the table is the rerun).

## 11. Monte Carlo on the final design (2026-12-10)

**Correction.** Section 6 ran on the PI-only candidates (now / A / R, no Cff, no bleeder), with X7R 10 % for the 220 / 270 pF capacitors and a gm range picked by me. It does **not** describe the final design. This section does: `mc_final.py`, results in `mc_final.json`, histograms in `mc_final_hist.png`.

Design simulated = `psu_tb_aw.py` defaults: CV 220 pF / 3.6 k, CC 270 pF / 3.3 k, input R 10 k, Cff 1 nF across 240 k (lead network of the testbench), 20 mA bleeder, 200 uF output, anti-windup 1 k / 330 R.

### Substitutions reach the netlist (checked, not assumed)

`ng_worker.py` got an `expect` list: after each run it reads the netlist that was just simulated and fails if any expected string is missing. `python mc_final.py selftest` (run 2026-12-10): a perturbed draw changes 20 lines against the default `psu_tb_aw.COMMON` (e.g. `Cff vsx vdiv 1.0417e-09`, `Rcv2 cvrc cvout 3564.4`, `Resr co outn 0.065446`, `Bbleed vpre outn I = 0.020117`, `C1 int 0 1.3886e-05`, `.model IPP VDMOS(Vto=2.9589 Kp=16.935 ... Cgs=5.6034e-09 ...)`, `Xcv ... OPAMP vos=7.7722e-07`); a negative control (an expectation that was not applied) makes the worker exit 1 with `AssertionError: substitution not in the generated netlist`. Output: `SELFTEST OK`. Every one of the 120 ngspice runs below carries its own 19 expectations.

### Tolerances (all uniform inside the limits, harsher than Gaussian with the same limits)

| parameter | spread | source |
|---|---|---|
| R1 (10 k), R2, RS (1 k / 330 R), Rpu (2.2 k) | +-1 % | JLC attributes 2026-12-10: C22980 3.6 k, C22978 3.3 k, C23138 330 R, C17414 10 k all +-1 % (R44 2.2 k assumed 1 %) |
| 240 k and 10 k of the sense divider | +-0.1 % | BOM (R51 R54, R53 R56) |
| CV / CC integration capacitors 220 / 270 pF, Cff 1 nF | +-5 % (C0G) | JLC 2026-12-10: C106210 and C107046 NP0 +-5 %, C513661 1 nF 1206 NP0 +-5 %. (Section 6 used X7R 10 %: wrong for these parts) |
| Cout 200 uF | +-20 % | NXA100V100M datasheet, capacitance tolerance +-20 % at 120 Hz |
| Cout ESR 0.1 R | +-50 % | task specification |
| bleeder 20 mA | +-30 % | task specification |
| OPA2192 GBW 10 MHz | +-30 % | **assumption**: datasheet gives 10 MHz typical only, no min / max |
| OPA2192 Vos | +-50 uV, independent per amplifier | datasheet 6.7: +-25 uV max at 25 C, +-50 uV max 0 .. 85 C (VCM = (V+) - 3 V). Effect on Vout: 24 x 50 uV = 1.2 mV, no visible effect on the dynamics |
| IPP075N15N3 gm (x Kp^0.5) | x0.5 .. x1.5 | datasheet p. 2: gfs min / typ = 65 / 130 S (at 100 A); the upper side is **assumed** symmetric. The VDMOS table already gives about half the datasheet typical gm at 5 A per FET (15.5 S at 10 A total against 130 S x sqrt(5/100) = 29 S), so the draw is conservative on the low side |
| IPP075N15N3 Vto | model 3.2 V, shift +-1 V | datasheet p. 2: VGS(th) 2 / 3 / 4 V |
| IPP075N15N3 Ciss (Cgs and Cgdmax) | x0.8 .. x1.33 | datasheet p. 3 has typ only (5470 pF); upper end from Qg max / typ = 93 / 70, lower end assumed |

Not varied: LM5177 behavioural tracking model, 1 uF film capacitor, ballast and shunt resistors, temperature, the Cff series 10 k (R52 / R55). The testbench's Cff network is the lumped form (zero 663 Hz, pole 16.6 kHz); the schematic network (240 k || (10 k + Cff), diff amp 10 k feedback) has zero 637 Hz and pole 15.9 kHz, which is the same network with Cff x 25/24, inside the +-5 % Cff draw.

### Small signal (control_lib, 1000 runs, same draws for every operating point)

Operating points at 30 V: no load (I_load 0), 0.1 A, 1 A and full load 10 A; FET current = I_load + bleeder + 3 mA (10 k), gm from the VDMOS table x draw. Criteria **GM >= 6 dB and PM >= 45 deg**. Nominal values (all draws at 1): CV no load PM 68.2 / GM 45.6 dB, CV 10 A PM 87.5 / GM 14.1 dB, CC no load 75.7 / 50.2, CC 10 A 66.8 / 18.3.

| loop, load | pass [%] | PM min / 5th pct / median [deg] | GM min / 5th pct / median [dB] | crossover range |
|---|---|---|---|---|
| CV no load | **99.7** | **43.2** / 52.2 / 67.3 | 34.6 / 39.8 / 46.9 | 0.59 .. 2.6 kHz |
| CV 0.1 A | 100 | 77.5 / 82.6 / 97.2 | 23.5 / 27.3 / 33.9 | 2.2 .. 18 kHz |
| CV 1 A | 100 | 81.9 / 88.4 / 96.1 | 12.3 / 15.6 / 21.4 | 12.6 .. 99 kHz |
| CV 10 A | **99.9** | **43.7** / 65.5 / 86.0 | **7.0** / 9.7 / 14.7 | 35 .. 250 kHz |
| CC no load | 100 | 70.4 / 71.7 / 75.9 | 43.4 / 46.0 / 50.4 | 1.6 .. 6.4 kHz |
| CC 0.1 A | 100 | 66.0 / 66.3 / 67.2 | 32.2 / 33.7 / 37.5 | 7.3 .. 17 kHz |
| CC 1 A | 100 | 66.5 / 67.9 / 69.9 | 20.7 / 21.9 / 25.2 | 24 .. 53 kHz |
| CC 10 A | 100 | 57.6 / 60.9 / 66.1 | 14.8 / 15.8 / 18.4 | 57 .. 99 kHz |

**All eight cases pass together in 99.6 % of the runs (996 of 1000)**, both for the two required points (no load, full load) and for all four. The 4 failures are all CV phase margin below 45 deg: 3 at no load, 1 at full load; none fails GM. Worst PM: **43.2 deg**, CV no load, run 844: Cout +19 %, bleeder -25 % (15 mA), gm x0.50, Ciss x1.32, Cff -4.8 %, GBW -15 % (the light-load corner of the plant: low gm, big Cout, little lead). Worst GM: **7.0 dB**, CV at 10 A, run 735: gm x1.44, ESR +44 %, Cff -4.5 %, GBW -16 % (the high-gm corner where the Cff lead puts the crossover at 250 kHz). Full parameter vectors are in `mc_final.json` (`worst`).

![histograms](mc_final_hist.png)

### ngspice transients, 120 runs (first 120 draws of the same population)

T1 (CV load step 1 -> 10 A at 30 V) is run as test X4 (same step, at 14 ms, after a 3 V/ms VSET ramp): the first MC attempt on plain T1 lost 51 of 88 runs to "operating point failed" (initial `.op` at 30 V with the Cff network), with garbage traces (Vout 1 .. 121 V) in some. A ramp start converged in 120 of 120 runs (no retry flag, no NaN). Nominal plain T1: 29.26 .. 30.62 V; nominal X4: same shape. T7 unchanged (no-load VSET +0.2 V at 30 V). Pass criteria (mine, no spec existed): T1 Vout stays inside 27 .. 33 V; T7 overshoot <= 10 %.

| test | result over 120 runs | pass |
|---|---|---|
| T1 (X4) Vout min / max | 28.93 .. 31.09 V (median 29.23 .. 30.65 V); worst run 21 (28.93 / 30.78 V) | 100 % |
| T1 (X4) settling to 1 % | worst 0.024 ms | |
| T1 (X4) Iout peak | worst 10.15 A | |
| T7 overshoot | median 0.47 %, worst 1.74 % (run 40), best 0.03 % | 100 % |

The ngspice and small-signal sets use the same draws, but the two CV failures of the small-signal set (runs 844 and 735) are outside the first 120, so the ngspice subset cannot show them. A 0.2 V step at no load is also too small to expose a 43 deg margin as ringing (a 45 deg loop overshoots about 20 .. 25 %: 0.04 V). Treat the ngspice table as "no gross misbehaviour in the tolerance box", not as a margin measurement.

### Model validation at the final values (`ac_final_check.py`)

`ac_check.py` cannot inject into the Cff network (its anchor string is gone from the final netlist), so a separate script injects in the buffer source. Only three operating points converge (ngspice `.op` fails at 1 A / 3 A CV and at CC 2 A, and at no load, as in section 2): CV at 5 A (RL 6 ohm): ngspice crossover 87.1 kHz / PM 96.5 / GM 14.2 dB, model 86.8 kHz / 90.5 / 15.4 (gain error 0.8 dB); CC 1 A: 40.0 kHz / 71.2 / 24.9 against 39.6 / 70.7 / 25.2 (1.6 dB); CC 4 A: 67.2 kHz / 71.1 / 20.7 against 66.3 / 69.1 / 20.4 (3.7 dB). **The no-load CV margin, where the only PM failures are, has no `.ac` validation**; only the transient X3 / T7 checks (overshoot 0 .. 3 % nominal) cover it.

### What this does and does not say

* 99.6 % pass at the stated criteria; the marginal corner is CV phase margin at light load, 43 .. 45 deg in the worst 0.4 %, still GM 34 dB there. The minimum at full load is CV GM 7.0 dB, 1 dB above the criterion, set by the Cff lead.
* Spreads marked "assumption" (GBW, upper gm side, Ciss) were not available in the datasheets; a different choice moves the percentage. Uniform draws are harsher than real lots; temperature and ageing of the electrolytics are not in.
* Rerun if any value in the loop changes (`NGLIB=<libngspice.so> python mc_final.py run 1000 120 mc_final.json mc_final_hist.png`, about 4 minutes).
