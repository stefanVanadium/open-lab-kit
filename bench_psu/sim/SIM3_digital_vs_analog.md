# SIM-3: digital CV / CC loop against the analog loop

Question (advice from the control-engineering professor): replace the OPA2192 integrators by a digital controller (MCU reads V and I with its ADC, drives the pass-stage gate reference through a DAC or filtered PWM). Date 2026-12-11. Everything is reproducible from this folder (commands at the end); nothing here has been built or measured.

## 1. Answer first

* A digital loop **can** match the analog loop on the big-signal tests that matter for regulation (T1 load step, T5 / T6 start-up, T3 handover), but only at a **1 MHz** control rate with the gains scheduled on the load current. At 1 MHz and 12 bit: T1 dip 29.13 V against 29.26 V analog, 1 % settling 5 us against 4 us. At 200 kHz the dip is 28.5 V and the settling 1.0 ms; at 50 kHz 26.9 V and 1.1 ms, with a 7.4 V overshoot when the load is released (analog 0.6 V).
* The analog design with fixed gains cannot be sampled: the **straight Tustin transcription of the analog PIs is unstable at 50 kHz and 200 kHz and has 20 deg / 3.4 dB (CV) and -2 deg (CC) at 1 MHz** (section 4). Re-tuning for the delay is mandatory, and for CV it needs the Cff lead removed (two parts not fitted).
* The digital loop **fails the no-load step test (T7)**: overshoot 175 .. 250 % (0.45 V peak on a 0.2 V step) in ngspice at every sample rate, against 0.4 % analog, because the gain schedule multiplies the gain by up to 92 at no load and the FET gm there is very nonlinear. The firmware VSET ramp (3 V/ms) hides it in normal use; a step does not.
* **Recommendation (section 9): keep the analog loops in v1.** Digital is a v2 research item, or a hybrid in which the MCU only trims the setpoints (as it already does), not the inner loop. Reason in one line: the digital loop needs 1 MHz sampling, an MCU that costs +16.6 USD, a hardware change on the sense network, and still loses on T7 and T4, in exchange for 16 bit resolution that the analog loop with a 16 bit setpoint DAC already gives.

## 2. Hardware proposal (STM32G474, everything from datasheet DS12288 rev 6, `datasheets/STM32G474.pdf`, downloaded 2026-12-11 from st.com, 236 pages, PDF checked)

The project MCU today is STM32G431CBT6 (LQFP-48) with an external DAC80502 (16 bit, SPI, output settling 5 us in its datasheet table) and ADS1220 (24 bit, up to 2 kSPS): neither is usable in a 50 kHz .. 1 MHz loop. The G431 has no HRTIM.

| function | peripheral | datasheet fact |
|---|---|---|
| V_SENSE, I_SENSE, OUT_N (foldback) | ADC1 / ADC2, single ended, e.g. PA2 = ADC1_IN3, PA3 = ADC1_IN4 (pin table), trigger from a timer | 12 bit, 4 Msps (fADC 60 MHz, tCONV 0.25 us min, Table 66); **ENOB 10.6 bit typ, 10.4 min, SINAD 65.6 dB typ (single ended, fast channel)**; INL 2.3 LSB typ; RAIN <= 50 k; hardware oversampling to 16 bit |
| gate-drive command | DAC1_OUT1 = PA4 (buffered), 12 bit | 1 Msps, settling 1.6 us typ / 2.9 us max to +-1 LSB full scale, ENOB 11.4 bit (Tables 74, 75). Then an op-amp stage of gain 1.5 (the spare half of the OPA2192, 0 .. 3.3 V to 0 .. 4.95 V) and 100 R into the existing diode-OR diode |
| alternative gate-drive path | HRTIM1_CHA1 = PA8 + RC filter | 184 ps resolution (Table 59), 170 MHz kernel. 12 bit PWM tops out near 1.3 MHz (170 MHz x 32 / 4096), 16 bit near 83 kHz; the filter that removes the PWM ripple adds 2 .. 3 PWM periods of delay, so it is worse than the DAC at every rate simulated here |
| setpoints | none: they are firmware numbers (16 bit resolution costs nothing) | |
| watchdog | IWDG (independent, own oscillator) | section 7 |

Pins are a proposal; they are not checked against the pin use of the existing MCU sheet.

Changes on the board that the simulation assumes: Cff (C72 / C73) not fitted, bleeder kept, the CV and CC integrator parts (C79, C80, R63, R66 and the 10 k input resistors) not fitted, the OPA2192 half becomes a gain-1.5 buffer, the two protection comparators and the TRIP latch unchanged.

## 3. Model, and why ngspice co-simulation

**Method: ngspice with the firmware as a python co-simulation** (`sim3_cosim.py`), not a python-only plant. Reason: the plant has the diode-OR, the clamps, the foldback, the VDMOS pass FETs with their light-load gm, the behavioural LM5177 and the 200 uF output; the analog baseline is the same netlist (`psu_tb_aw.py`) so both sides see an identical plant. A python plant would be a second model to validate. The mechanism (libngspice `ngSpice_Init_Sync`): the DAC node is an ngspice `external` voltage source whose value the callback returns from the firmware's output schedule; the `SendData` callback delivers the plant signals at every accepted time point, linearly interpolated to the exact sample instants; the maximum step is min(0.5 us, Ts / 4). The analog integrators (Rcv1 .. Rfz lines) are removed from the netlist; the rest is unchanged.

Firmware model (per sample, Ts = 1 / fs):

1. sample V_SENSE, I_SENSE (the existing sense filters stay) and OUT_N (through a 63 V : 3.3 V divider); ADC quantisation: 12 or 16 bit over 0 .. 3.3 V, mid-tread rounding (no noise, no INL, see section 6);
2. foldback in firmware: ISET - max(0, (Vds - 12.6) / 6.75) A, the same law the analog zener network gives;
3. two PIs, Tustin: u = Kp e + I, I += Ki Ts / 2 (e + e_prev); the output is min(u_cv, u_cc) limited to 0 .. 4.95 V; a loop whose output is more than 0.3 V above the selected one (or below 0) is pulled back (anti-windup, same 0.3 V as the analog Dxcl clamp);
4. **one-sample compute delay**: the result of sample k is applied at t_k + Ts;
5. DAC quantisation (12 or 16 bit), zero-order hold, DAC settling as RC tau 0.2 us (1.6 us / ln 4096), op-amp stage pole 6.7 MHz (OPA2192 GBW 10 MHz / gain 1.5), 100 R series resistor.

CV gains are optionally **scheduled on the load current**: gain x gm(10 A) / gm(I_measured + 23 mA), from the same VDMOS gm table as the margins, limited to 1 .. 100 and low-passed at 1 ms. The plant gain of the loop changes by 40 dB from no load to 10 A (gm 0.17 S to 15.5 S per FET), which a single fixed gain pair cannot cover.

## 4. Small-signal margins (sampled-data loop, `sim3_lib.py`)

Loop gain of the sampled system: L*(jw) = C(e^{jwT}) e^{-jwT} (1/T) sum_n H(jw + j n ws) with H = ZOH x DAC pole x op-amp pole x plant (alias sum over +-30 harmonics), plant = the control_lib gate stage, FET, output network and sense filters with the ADC not loading the sense nodes. 36 cases per loop: no load / 0.1 A / 1 A / 10 A at 30 V, gm x0.5 / x1 / x1.5, Cout 160 / 200 / 240 uF. Criteria PM >= 45 deg, GM >= 6 dB on every case. Search: Kp 1e-3 .. 10 (33 log steps), Ki 10 .. 1e7 (49 steps); objective: highest Ki (CV scheduled and CC) / highest lowest-crossover (CV fixed gains). The model is not validated against ngspice `.ac` (the loop is not closed in the analog sense); the ngspice transients of section 5 are the check.

Straight Tustin of the analog PIs (CV Kp 0.36, Ki 4.5e5; CC Kp 0.33, Ki 3.7e5), board as built (Cff in), worst of the 36 cases:

| fs | CV PM / GM | CC PM / GM |
|---|---|---|
| 50 kHz | unstable (-203 deg / -19.9 dB) | unstable (-207 / -30.1) |
| 200 kHz | unstable (-115 / -9.5) | unstable (-118 / -14.5) |
| 1 MHz | 19.7 deg / 3.4 dB | -2.2 deg / -0.4 dB |

Re-tuned (worst of the 36 cases; Cff not fitted for CV):

| fs | CV fixed gains: Kp / Ki, PM / GM | CV scheduled (gains at full load): Kp / Ki, PM / GM | CC (fixed): Kp / Ki, PM / GM |
|---|---|---|---|
| 50 kHz | 4.22 / 562, 49.2 / 7.7 | 1.33 / 4217, 50.4 / 7.8 | 0.133 / 5623, 59.7 / 7.2 |
| 200 kHz | 7.50 / 1778, 49.4 / 7.4 | 2.37 / 23 700, 47.0 / 7.5 | 0.237 / 31 600, 50.6 / 7.4 |
| 1 MHz | 10 (grid limit) / 3162, 49.6 / 12.1 | 4.22 / 1.78e6, 47.3 / 7.4 | 0.562 / 133 000, 57.5 / 6.3 |

With Cff fitted the CV loop has **no** solution at 50 kHz and 200 kHz (the +28 dB lead gain at high frequency forces Kp so low that no PM / GM pair holds); at 1 MHz the only solution is Kp 0.75, Ki 17.8 (crossover 4 .. 390 Hz, useless). So the Cff lead has to go if the loop becomes digital. Fixed-gain CV integral time is 7.5 ms (50 kHz), 4.2 ms (200 kHz), 3.2 ms (1 MHz): that is why section 5 shows slow recovery without the schedule.

## 5. Transient tests T1 .. T7, analog against digital (ngspice, same netlist)

Same tests as SIM-1 with a VSET ramp in front where the original starts in regulation (T1 .. T4 ramp 3 V/ms from 0, event 10 ms later, T4 20 ms later), applied identically to the analog baseline (final design, Cff 1 nF, bleeder 20 mA; T1 29.26 .. 30.0 V reproduces the SIM-1 29.3 .. 30.6 V window start). Columns: analog; digital with scheduled CV gains at 50 kHz / 12 bit, 200 kHz / 12 bit, 1 MHz / 12 bit, 1 MHz / 16 bit (ADC and DAC); **U200k_12** = 200 kHz without the schedule (fixed gains); **S1000k_12** = straight Tustin of the analog gains at 1 MHz with Cff fitted (the margin table says it is nearly unstable; it runs).

| quantity | analog | D50k_12 | D200k_12 | D1000k_12 | D1000k_16 | U200k_12 | S1000k_12 |
|---|---|---|---|---|---|---|---|
| T1 Vout min after 1 -> 10 A step [V] | 29.26 | 26.86 | 28.52 | 29.13 | 29.13 | 27.07 | 29.12 |
| T1 settling to 1 % [us] | 4 | 1067 | 1034 | 5 | 5 | never | 14 |
| T1 Vout peak after the 10 -> 1 A release [V] | 30.62 | 37.43 | 34.24 | 31.00 | 31.00 | 31.04 | 30.81 |
| T1 Vout peak-to-peak before the step, 1 A [mV] | 9.2 | 26.4 | 6.1 | 7.9 | 0.5 | 128.9 | 11.0 |
| T2 Iout peak, ISET 5 A [A] | 5.54 | 5.89 | 5.89 | 5.91 | 5.91 | 5.89 | 5.91 |
| T2 time above 5.5 A [us] | 0.3 | 1.4 | 1.4 | 1.2 | 1.2 | 1.4 | 1.2 |
| T3 Iout peak, ISET 5 A [A] | 9.63 | 5.75 | 7.17 | 7.03 | 7.00 | 6.93 | 12.77 |
| T3 time above 5.5 A [us] | 22.6 | 38.5 | 37.0 | 28.0 | 28.0 | 46.2 | 17.5 |
| T3 settling to 1 % [us] | 57 | 162 | 127 | 48 | 48 | 158 | 55 |
| T4 Iout peak [A] (solver-dependent, see README) | 116 | 93 | 94 | 144 | 144 | 96 | 144 |
| T4 time above 11 A [us] | 3.38 | 0.55 | 0.55 | 0.64 | 0.64 | 0.56 | 0.61 |
| T4 filtered shunt signal max [V] (OCP threshold 2.755) | 2.52 | 2.51 | 2.51 | 2.50 | 2.50 | 2.50 | 2.50 |
| T5 Vout max [V] | 30.00 | 30.00 | 30.15 | 30.48 | 30.50 | 21.68 | 30.00 |
| T5 settling to 1 % [ms] | 1.50 | 2.51 | 1.38 | 1.48 | 1.45 | never (30 V not reached in 8 ms) | 1.51 |
| T6 Vout max [V] | 30.00 | 30.34 | 30.16 | 30.02 | 30.02 | 29.71 | 30.00 |
| T7 overshoot, no load +0.2 V [%] | 0.4 | 174 | 250 | 237 | 239 | 20.0 | 7.9 |
| T7 Vout max [V] (final 30.2) | 30.20 | 30.53 | 30.68 | 30.66 | 30.68 | 30.23 | 30.21 |
| T7 Vout peak-to-peak, no load, steady [mV] | 0.00 | 6.39 | 6.32 | 6.22 | 0.44 | 0.36 | 0.29 |

Plots (black = analog loop, coloured = digital 12 bit): ![T1](SIM3_T1.png) ![T2](SIM3_T2.png) ![T3](SIM3_T3.png) ![T4](SIM3_T4.png) ![T5](SIM3_T5.png) ![T6](SIM3_T6.png) ![T7](SIM3_T7.png)

Reading it:

* **T1 / T5 / T6 (regulation):** digital 1 MHz equals the analog loop; 200 kHz and 50 kHz are 100 .. 250 times slower to settle and dip 0.7 .. 2.4 V deeper, and on load release overshoot to 34 .. 37 V (the pass stage cannot sink; only the 20 mA bleeder and the load discharge Cout). The unscheduled loop (U200k_12) never settles in T1 and does not reach 30 V in T5.
* **T2 / T3 / T4 (current limit):** digital current peaks are lower in T3 (6 .. 7 A against 9.6 A: the CC loop is not slowed by a CV integrator that has to unwind) and about 6 % higher in T2 (5.9 A against 5.54 A) at all rates; T3 takes 2 .. 3 times longer to settle at 50 / 200 kHz. In T4 the filtered shunt signal reaches 2.50 .. 2.51 V, below the 2.755 V OCP threshold, so the hardware latch does not trip in any digital case (analog 2.52 V). The 93 .. 144 A peaks are the discharge of the output capacitance, which moves by 20 % with solver settings (SIM-1 limits): the 1 MHz value is higher than 50 / 200 kHz, which I read as a solver artefact, not a result.
* **T7 (no-load step):** all scheduled configurations overshoot 175 .. 250 % (0.45 V peak above 30.2 V, a spike of a few samples, then a clean settle): the proportional kick of a x92 gain through the FET's very non-linear light-load gm. The fixed-gain version (U200k_12) overshoots 20 %, the straight Tustin 8 %. Not investigated further; candidates are a cap on the schedule factor and a feed-forward of the VSET step, neither simulated.
* **Straight Tustin at 1 MHz (S1000k_12)** behaves like the analog loop in these tests although the small-signal worst case is 19.7 deg / -2.2 deg: the worst case is the gm x1.5 / light Cout corner, which the nominal plant in ngspice does not hit. It has no margin; T3 peaks at 12.8 A.
* T2 / T3 / T4 do not depend on the ADC bit depth. T1 and T7 steady ripple do (section 6).

## 6. Quantisation, noise, sample rate

* **12 bit** (the G474 ADC: LSB 0.81 mV on the sense node = 19 mV at the output and 3.2 mA of load current; DAC LSB 1.2 mV at the gate): the loop sits in a limit cycle of a few LSB. Measured in the simulation: Vout peak-to-peak 6.2 .. 6.4 mV at no load, 6 .. 26 mV at 1 A (analog: 0 and 9 mV); at 10 A the DAC step is gm x 1.2 mV = 36 mA = 0.1 V across 3 ohm (not measured separately). With the real ENOB (10.6 bit, section 2) the noise is about 2.5 times the ideal-quantiser value; the simulation has no noise, so these are optimistic.
* **16 bit** (ADC and DAC): ripple at no load 0.44 mV, at 1 A 0.5 mV (1 MHz). The G474 does not deliver this by itself: 16 bit comes from hardware oversampling of the 12 bit ADC, which divides the rate by 256 (4 Msps / 256 = 15.6 kHz) and is limited by the 10.6 bit ENOB (about 14 bit at best). The 16 bit columns are therefore "an external 16 bit SAR ADC and DAC, fast enough", not something the G474 does at 50 kHz .. 1 MHz.
* **Aliasing** (not simulated: the behavioural LM5177 has no ripple): the pre-regulator runs at 200 kHz (`bench_psu.md`, LM5177 fsw) and its ripple reaches V_SENSE through the 100 R / 1 nF filter (1.6 MHz) almost unattenuated. Sampled at 50 kHz, 200 kHz or 1 MHz without a filter, the ripple aliases into the loop bandwidth; at 200 kHz and 1 MHz an integer ratio makes it a DC offset instead. A boxcar average of the 4 Msps ADC over one control period (the sinc) attenuates only 1 / (pi f/fs) off the nulls, about -16 dB at fsw / fs = 2. Needed in firmware / hardware, and not in the loop model of section 4. The analog loop has the same ripple on a continuous signal and filters it with its 1 nF.
* **Rate:** the retuned loops need fs >= 1 MHz for transient parity (section 5). The G474 ADC (4 Msps), Cortex-M4 at 170 MHz (170 cycles per 1 MHz sample for two PIs, the schedule, anti-windup and the DAC write; not measured, an estimate of feasibility, not a result) and the DAC (1 Msps, settling 1.6 us typ, so the DAC output is just settled at the next sample) are at their limits at the same time.

## 7. Failure modes (the safety argument)

* **Firmware hang:** a DAC that holds its last code keeps the pass FETs at the last gate voltage with no regulation: Vout follows V_PRE up to the OVP threshold, or the current runs to the foldback-less limit. Needed: IWDG (independent watchdog, its own 32 kHz oscillator) with a reset that drives the DAC pin low (pull-down on the buffer input, reset state of the pin) and pulls PRE_KILL; plus a firmware "alive" check by the analog side.
* **What must stay analog, unchanged:** the OVP / OCP / OTP comparators (TLV3202), the CD4013 TRIP latch (gate to 0, output switch off, PRE_KILL), the back-to-back output switch with the front toggle in series. These do not depend on the MCU and are already in the schematic; in the simulation the OCP threshold is never reached by the digital loops (T4), so a digital loop does not cause nuisance trips on a hard short that the analog loop avoids. If the analog loop were replaced and the comparators removed, a single software fault could put 60 V and the pre-regulator's 15 A on the output; the thing to keep from the current design is the hardware path, not the loop.
* **A purely analog CV backstop** (the existing CV integrator set 5 % above VSET through a second DAC) would let the digital loop fail safe on over-voltage without a trip; it costs the parts this proposal removes. Not simulated.
* **Start-up and brown-out:** at reset the DAC is off (buffer output floating, then pulled down by R): FET off, output off; the firmware must hold the output switch off until the loop is initialised. Not verified in hardware.
* **Setpoint steps:** the firmware has to ramp VSET (3 V/ms, T6), which T7 shows is not optional for the scheduled loop.
* **Debug and EMC:** a halted debugger leaves the DAC at its last value, the same as a hang.

## 8. Cost (JLC, 2026-12-11; price at quantity 1, USD)

| item | part | stock | price |
|---|---|---|---|
| today | STM32G431CBT6, LQFP-48, C529355 | 3707 | 4.18 |
| digital loop | STM32G474CET6, LQFP-48, C730125 (flash 512 k) | 1807 | 20.83 |
| (LQFP-64 variant) | STM32G474RET6, C521608 | 1 | 12.51 (not buyable) |

+16.65 USD per board for the MCU; DAC80502 and ADS1220 stay (precision readout and calibration). Removed: C79, C80, R63, R66, the two 10 k integrator input resistors and the two Cff parts (C72, C73), a few cents; the gain-1.5 stage uses a half of U16 that is free. The G474CET6 and G431CBT6 share the LQFP-48 footprint, the pin functions are not the same (the HRTIM and DAC1 pins differ from the current assignment, not checked).

## 9. Recommendation

1. **v1: keep the analog loops.** Final design, Monte Carlo 99.6 % (control_analysis.md section 11), 4 us T1 recovery, 0.4 % T7 overshoot, no MCU dependency in the regulation path.
2. **Digital loop only if there is a reason the analog loop cannot give:** programmable output resistance, battery-simulator mode, 16 bit regulation of an externally defined waveform. The 16 bit numbers already come from the DAC80502 setpoint with an analog loop; the loop itself does not need to be digital for them.
3. If it is pursued anyway: 1 MHz, G474, Cff off, scheduled CV gains, the analog comparator and latch kept, and fix T7 first (cap the schedule, feed-forward on VSET steps). Estimated work: firmware plus a board revision, not a swap.
4. A hybrid, cheap and useful today: the MCU keeps the setpoint DACs, adds a slow outer trim (offset and gain calibration of V and I, from the ADS1220) around the unchanged analog loops.

## 10. Unverified, assumed, not done

* The plant is the SIM-1 / SIM-2 ngspice model (generic VDMOS; the no-load `.ac` margin has no ngspice validation, see control_analysis.md section 11). Every digital number inherits this.
* The sampled-data margins (section 4) were not checked against an ngspice `.ac` of the sampled loop; only against the transients.
* No noise in the ADC, no INL, no PWM / HRTIM path simulated (argued only), no switching ripple, no aliasing, no firmware execution time (compute delay fixed at one sample).
* The gain schedule uses the same gm table that defines the plant; a real FET with another gm curve moves the schedule error (the margin cases include gm x0.5 .. x1.5, the transients do not).
* T4 peaks are solver-dependent; compare only the time above 11 A and the OCP flag.
* One tuning objective (highest Ki / lowest crossover under PM >= 45 deg, GM >= 6 dB); a different tuning, a derivative term, or a two-degree-of-freedom structure could do better. A PID was tried only on the CV loop with Cff fitted, at 50 kHz .. 1 MHz (no feasible pair at 50 / 200 kHz).
* The G474 pin assignment, the op-amp stage, the BOM changes and the STM32G474CET6 price (2026-12-11) are a proposal / a dated quote.

## 11. Files and commands

* `sim3_lib.py` sampled-data margins, retune; `sim3_cosim.py` ngspice co-simulation (firmware model, tests, metrics); `sim3_run.py` driver; `sim3_plots.py` the SIM3_T*.png plots; `sim3_margins.json`, `sim3_results.json` outputs.
* The G474 datasheet: `../datasheets/STM32G474.pdf`.

```
export NGLIB=<kicad>/lib/libngspice.so
python sim3_run.py margins                      # sim3_margins.json, about 1 minute
python sim3_run.py runs <scratch_dir>           # 12 configurations x 7 tests, about 1.5 minutes, writes sim3_results.json and the traces
python sim3_plots.py <scratch_dir>              # SIM3_T1.png .. SIM3_T7.png
```
