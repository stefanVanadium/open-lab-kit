"""SIM3_T*.png: analog loop against the digital loop (scheduled CV gains, 12-bit, 50 kHz / 200 kHz / 1 MHz), one plot per test, from the traces written by sim3_run.py runs.
usage: python sim3_plots.py <scratch_dir>   (the folder given to sim3_run.py runs)"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sim3_cosim import TESTS3
SC = sys.argv[1]
LINES = [('analog', 'analog loop (final design)', '#000000', 2.0), ('D50k_12', 'digital 50 kHz, 12 bit', '#c7c7c7', 1.4), ('D200k_12', 'digital 200 kHz, 12 bit', '#e6850e', 1.6), ('D1000k_12', 'digital 1 MHz, 12 bit', '#1f77b4', 1.6)]
# test: (signal, ylabel, window relative to the event [ms], title)
SPEC = {'T1': ('vout', 'Vout (V)', (-0.5, 3.5), 'T1: CV load step 1 -> 10 A at 30 V, then back at +3 ms'),
        'T2': ('iout', 'Iout (A)', (-0.05, 0.6), 'T2: CC load step, ISET 5 A (3 -> 1.5 ohm)'),
        'T3': ('iout', 'Iout (A)', (-0.1, 1.0), 'T3: CV to CC handover, ISET 5 A (30 -> 3 ohm)'),
        'T4': ('iout', 'Iout (A)', (-0.02, 0.15), 'T4: short at 60 V (peak = discharge of the output capacitance, solver-dependent)'),
        'T5': ('vout', 'Vout (V)', (-0.5, 6.0), 'T5: VSET step 0 -> 30 V'),
        'T6': ('vout', 'Vout (V)', (-10.0, 4.0), 'T6: VSET ramp 3 V/ms (ramp ends at 0 ms)'),
        'T7': ('vout', 'Vout (V)', (-1.0, 30.0), 'T7: no load, VSET +0.2 V at 30 V')}
for t, (sig, yl, (a, b), title) in SPEC.items():
    ev = TESTS3[t]['ev']; fig, ax = plt.subplots(figsize=(9, 4.6))
    for name, lab, col, lw in LINES:
        z = np.load(f'{SC}/{name}/{name}_{t}.npz'); tm = z['t'] * 1e3 - ev; m = (tm >= a) & (tm <= b)
        ax.plot(tm[m], z[sig][m], color=col, lw=lw, label=lab)
    ax.set_xlabel('time after the event (ms)'); ax.set_ylabel(yl); ax.set_title(title, fontsize=10); ax.grid(alpha=.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f'{HERE}/SIM3_{t}.png', dpi=110); plt.close(fig)
print('ok')
