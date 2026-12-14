"""Illustrative output load-step sensitivities, not regulator stability models.
Run: NGLIB=/app/lib/libngspice.so.0 python3 power_tree_tb.py
"""
import os
import subprocess
import sys
import tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# Effective C, source response time, and load steps are assumptions, not limits.
CASES = {
    'U2': (3.3, .05, .30, [5e-6, 10e-6], [10e-6, 100e-6]),
    'U3': (3.3, .01, .10, [.55e-6, 1.1e-6], [10e-6, 100e-6]),
    'U62': (3.3, .01, .10, [5.85e-6, 11.7e-6], [10e-6, 100e-6]),
    # PS1 single 12 V output, across its own +Vo and -Vo only.
    'PS1': (12, .03, .12, [5e-6, 10e-6], [100e-6, 1e-3]),
    'PS3': (12, .10, .50, [26.055e-6, 52.11e-6], [100e-6, 1e-3]),
}

def simulate(v, load0, load1, capacitance, tau, directory):
    # An illustrative first-order current servo. It cannot represent
    # actual internal poles, ripple, dropout, saturation, or current limiting.
    out = os.path.join(directory, 'wave.dat')
    net = os.path.join(directory, 'case.cir')
    with open(net, 'w') as f:
        f.write(f'''* assumed first-order output current servo
Vref ref 0 {v}
Bcmd 0 cmd I = (v(ref)-v(out))*1000
Rcmd cmd 0 1
Ccmd cmd 0 {tau}
Bsource 0 out I = v(cmd)
Cout out 0 {capacitance}
Iload out 0 PWL(0 {load0} 2m {load0} 2.001m {load1} 8m {load1} 8.001m {load0})
.options method=gear reltol=1e-5
.control
tran 1u 14m
wrdata {out} v(out)
.endc
.end
''')
    p = subprocess.run([sys.executable, os.path.join(HERE, 'ng.py'), net], capture_output=True, text=True, check=True)
    if 'error' in (p.stdout + p.stderr).lower() or not os.path.exists(out):
        raise RuntimeError(p.stdout + p.stderr)
    data = np.loadtxt(out)
    os.remove(out)
    return data[:, 1].min(), data[:, 1].max()

def main():
    with tempfile.TemporaryDirectory(prefix='power-tree-') as directory:
        for name, (v, i0, i1, caps, taus) in CASES.items():
            for cap in caps:
                for tau in taus:
                    low, high = simulate(v, i0, i1, cap, tau, directory)
                    print(f'{name} C={cap*1e6:.3f}uF tau={tau*1e6:.0f}us step={i0:.2f}->{i1:.2f}A min={low:.4f}V max={high:.4f}V')
    print('MP9486: IQ test 170uA typ / 240uA max at 48V = 8.16 / 11.52mW; not loaded-input power')

if __name__ == '__main__':
    main()
