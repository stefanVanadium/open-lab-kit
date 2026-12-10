"""Minimum-load bleeder study: a constant current sink I_bleed from V_PRE to OUT_N (in parallel with the load), so the FET current never
falls below I_bleed.  (1) small-signal margins on the physical gm grid (gm from control_lib.gm_phys at I_load + I_bleed, I_load 0 .. 15 A,
Cout 100/200/220 uF); (2) ngspice: +0.2 V VSET step at no load, T1, T3; (3) subthreshold gm cross-check.
usage: NGLIB=<libngspice.so> python bleeder.py        (numpy; runs ngspice through verify_ng.run_jobs)"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl
from verify_ng import run_jobs

SETS = {'now': (cl.CURRENT['cv'], cl.CURRENT['cc'], {}),
        'R': (dict(C1=1.5e-9, R2=91e3, Cp=10e-12), dict(C1=270e-12, R2=3.3e3, Cp=0.0),
              dict(CCV1='1.5n', RCV2='91k', CCVP='10p', CCC1='270p', RCC2='3.3k', CCCP='1f'))}
IBL = (0.0, 0.01, 0.02, 0.05, 0.1)
ILOAD = (0.0, 0.01, 0.03, 0.1, 0.3, 1, 2, 5, 10, 15)
f = np.logspace(-1, 7, 5000); s = 2j * np.pi * f

def physical(pcv, pcc, ib):
    r = {'cv': [], 'cc': []}
    for il in ILOAD:
        gm = cl.gm_phys(il + ib + 0.003 * (il == 0))       # the 10 k resistor bleeder (3 mA at 30 V) is always there
        RL = 6000.0 if il == 0 else 30.0 / il
        for co in (100e-6, 200e-6, 220e-6):
            for kind, p in (('cv', pcv), ('cc', pcc)):
                m = cl.margins(f, cl.L_freq(s, kind, gm=gm, RL=RL, Cout=co, **p)); r[kind].append((m[1], m[2], il, co))
    return {k: (min(x[0] for x in v), min(x[1] for x in v), min(v)[2]) for k, v in r.items()}

if __name__ == '__main__':
    print('| set | I_bleed | gm at no load [S] | CV worst PM / GM | CV PM at I_load 0.1 A | CC worst PM / GM |'); print('|---|---|---|---|---|---|')
    for name, (pcv, pcc, _) in SETS.items():
        for ib in IBL:
            r = physical(pcv, pcc, ib); g0 = cl.gm_phys(ib + 0.003)
            pm01 = min(cl.margins(f, cl.L_freq(s, 'cv', gm=cl.gm_phys(0.1 + ib), RL=300.0, Cout=co, **pcv))[1] for co in (100e-6, 200e-6, 220e-6))
            print(f"| {name} | {ib * 1e3:.0f} mA | {g0:.2f} | {r['cv'][0]:.0f} deg / {r['cv'][1]:.0f} dB (at {r['cv'][2]} A) | {pm01:.0f} deg | {r['cc'][0]:.0f} deg / {r['cc'][1]:.0f} dB |")
    # ngspice
    jobs = []; keys = []
    for name, (_, _, env) in SETS.items():
        for ib in IBL:
            subs = [['Rbl vpre outn 10k', f'Rbl vpre outn 10k\nBbleed vpre outn I = {ib}']] if ib else []
            jobs.append(dict(env=env, subs=subs, tests=['T1', 'T3', 'X3'])); keys.append((name, ib))
    out = run_jobs(jobs, workers=7)
    print('\n| set | I_bleed | X3 overshoot of the 0.2 V step at no load [%] | X3 settle 1 % [ms] | T1 Vout min / max [V] | T3 Iout peak [A] |'); print('|---|---|---|---|---|---|')
    for (name, ib), r in zip(keys, out):
        if r is None: print(f'| {name} | {ib * 1e3:.0f} mA | failed |'); continue
        print(f"| {name} | {ib * 1e3:.0f} mA | {r['X3']['overshoot_pct']:.0f}{' (op failed)' if r['X3'].get('op_failed') else ''} | {r['X3']['settle_1pct_ms']:.1f} | {r['T1']['vout_min_after']:.2f} / {r['T1']['vout_max_after']:.2f} | {r['T3']['iout_peak']:.2f} |")
    # subthreshold cross-check: gm = I_fet / (n kT/q), n = 1.5 at 27 C
    nvt = 1.5 * 0.02585
    print('\n| I total | gm per FET, VDMOS model [S] | I_fet / (1.5 kT/q) [S] | model / estimate |'); print('|---|---|---|---|')
    for I, g in cl.GM_TABLE[:6]:
        e = I / 2 / nvt; print(f'| {I * 1e3:.0f} mA | {g:.3f} | {e:.3f} | {g / e:.2f} |')
