# SIM-1: transient simulation of the linear stage

ngspice testbench of the CV/CC linear stage (OPA2192 integrators, diode-OR, IPP075N15N3 pass FETs, shunt sense) with a behavioural model of the LM5177 tracking pre-regulator. Run on 2026-12-10 with the values now in the schematic.

Run (KiCad 10 ships libngspice; no XSPICE code models are used):

    NGLIB=<kicad>/lib/libngspice.so python3 psu_tb_aw.py   # writes T*.npz, prints results
    python3 plot.py T1_cv_load_step T4_short_at_60V          # needs matplotlib

| Test | Result |
|---|---|
| T1 CV load step 1 to 10 A at 30 V | Vout 27.4 to 32.6 V, settles in ~1 ms |
| T2 CC load step, ISET 5 A | peak 5.56 A, 5.00 A steady |
| T3 CV to CC handover, ISET 5 A | peak 9.9 A for ~0.2 ms, then 5.00 A |
| T4 output short at 60 V | peak 94 A, above 11 A for 37 us, OCP threshold crossed at 9.6 us, 9 mJ per FET |
| T6 start-up, VSET ramp 3 V/ms | no overshoot |

Limits: the LM5177 is a behavioural model (no switching ripple), FETs use a generic VDMOS model, and a VSET step from 0 V overshoots ~4 V, so firmware ramps VSET. Output capacitance above 220 uF lowers CV phase margin below 45 deg. Measured results at bring-up replace these numbers.

![T1](T1_cv_load_step.png)
![T2](T2_cc_load_step.png)
![T3](T3_cv_cc_handover.png)
![T4](T4_short_at_60V.png)
![T6](T6_startup_ramp_3V_per_ms.png)
