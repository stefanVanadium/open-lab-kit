"""SIM-1: TPS54331 12 V -> 5 V buck (U1 main / U10 floating ADC core).

Behavioural average current-mode model of the TPS54331 (ngspice via libngspice):
- error amp: gm = 92 uA/V, Roa = 8 MOhm, +/-7 uA source/sink clamp (transient)
- COMP -> switch current: 12 A/V above 0.5 V, 5.8 A clamp (transient)
- power stage: controlled current source into C_out (inner current loop ignored,
  no switching ripple, no Eco-mode, no input-voltage or slope-compensation effect)
- UVLO/OVP/thermal/frequency foldback not modelled; soft start is a 0 -> 0.8 V
  VREF ramp in 4 ms (C_SS = 10 nF, I_SS = 2 uA)
- all values mirror power.kicad_sch (U1) and measure.kicad_sch (U10)

Tests:
  loop Bode table (Cout corners x loads), load step, start-up, and the U10
  compensation wiring error (R8/C37 parallel as drawn in the first schematic).
Usage: python3 buck_tb.py   (writes results_buck.json + B*.png here; raw files in $OUT)
"""
import json, os, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', '/tmp/opencode/mm_sim')
os.makedirs(OUT, exist_ok=True)
NG = os.path.join(HERE, 'ng.py')
NGLIB = os.environ.get('NGLIB', '/usr/lib64/libngspice.so.0')

GM = 92e-6
ROA = 8e6
GCOMP = 12.0
VOFF = 0.5
ILIM = 5.8
VREF = 0.8
R1 = 10e3
R2 = 1.91e3
COUT_MAIN = 59.7e-6     # C4+C5 44u + C6 10u + C15 4u7 + C9 1u
COUT_FLOAT = 44.6e-6    # C23+C24 44u + 6x100n
COUT_MIN = 25e-6        # conservative MLCC derating (~55 % of 44.6 uF at 5 V)
ESR = 5e-3
OLD = dict(rz='10k', cz='10n', cp=None)
NEW = dict(rz='20k', cz='4.7n', cp='47p')
# U10 as drawn in the first schematic: 10k || 10n from COMP_F to GNDA (no series R)
BROKEN_U10 = dict(parallel=True, r='10k', c='10n')


def comp_lines(comp):
    if comp.get('parallel'):
        return f"Rz comp 0 {comp['r']}\nCz comp 0 {comp['c']}\nCp comp 0 1p"
    s = f"Rz comp mid {comp['rz']}\nCz mid 0 {comp['cz']}\n"
    s += f"Cp comp 0 {comp['cp'] if comp['cp'] else '1f'}\n"
    return s


def ac_netlist(comp, cout, load, esr=ESR):
    rload = 5.0 / load
    return f'''* buck AC loop
Vref vref 0 {VREF}
R1 vout fb {R1}
R2 fb 0 {R2}
Vinj fb vsense DC 0 AC 1
Berr 0 comp I = {GM}*(v(vref)-v(vsense))
Roa comp 0 {ROA}
{comp_lines(comp)}
Bout 0 vout_raw I = {GCOMP}*(v(comp)-{VOFF})
Rout vout_raw vout 0.01
Resr vout esrnode {esr}
Cout esrnode 0 {cout}
Rload vout 0 {rload}
.options reltol=1e-5 abstol=1n vntol=1u method=gear itl4=100
.control
op
ac dec 50 10 2Meg
wrdata {OUT}/ac.dat -v(fb)/v(vsense)
.endc
.end
'''


def run(cir, name):
    p = os.path.join(OUT, name + '.cir')
    open(p, 'w').write(cir)
    r = subprocess.run([sys.executable, NG, p], capture_output=True, text=True,
                       env=dict(os.environ, NGLIB=NGLIB))
    return r.stdout + r.stderr


def run_ac(comp, cout, load):
    log = run(ac_netlist(comp, cout, load), 'ac')
    d = np.loadtxt(f'{OUT}/ac.dat')
    f = d[:, 0]
    T = d[:, 1] + 1j * d[:, 2]
    mag = 20 * np.log10(np.abs(T))
    ph = np.unwrap(np.angle(T)) * 180 / np.pi
    idx = np.where(np.diff(np.sign(mag)))[0]
    if len(idx) == 0:
        return dict(fco=None, pm=None, dc_gain_db=float(mag[0]), f=f, mag=mag, ph=ph)
    i = idx[0]
    fco = f[i] - mag[i] * (f[i + 1] - f[i]) / (mag[i + 1] - mag[i])
    pm = 180 + ph[i]
    return dict(fco=float(fco), pm=float(pm), dc_gain_db=float(mag[0]),
                f=f, mag=mag, ph=ph)


def tran_netlist(comp, cout, test):
    if test == 'load_step':
        load = 'Iload vout 0 PWL(0 0.32 4m 0.32 4.001m 1.0 7m 1.0 7.001m 0.32)'
        vref = f'{VREF}'
        tend = 12
    elif test == 'startup':
        load = 'Iload vout 0 DC 0.32'
        vref = 'PWL(0 0 4m 0.8 20m 0.8)'
        tend = 14
    else:
        raise ValueError(test)
    return f'''* buck tran {test}
Vref vref 0 {vref}
R1 vout fb {R1}
R2 fb 0 {R2}
Berr 0 comp I = min(7u, max(-7u, {GM}*(v(vref)-v(fb))))
Roa comp 0 {ROA}
{comp_lines(comp)}
Bout 0 vout_raw I = max(0, min({ILIM}, {GCOMP}*(v(comp)-{VOFF})))
Rout vout_raw vout 0.01
Resr vout esrnode {ESR}
Cout esrnode 0 {cout}
{load}
.options reltol=1e-4 abstol=1n vntol=1u method=gear itl4=100
.control
tran 0.05u {tend}m uic
wrdata {OUT}/tran.dat v(vout) v(comp) v(vref)
.endc
.end
'''


def run_tran(comp, cout, test):
    log = run(tran_netlist(comp, cout, test), test + '_' + str(int(cout * 1e6)))
    d = np.loadtxt(f'{OUT}/tran.dat')
    t = d[:, 0] * 1e3
    return dict(t=t, vout=d[:, 1], comp=d[:, 3], vref=d[:, 5])


def main():
    res = {}
    # --- loop margins over output-cap corners (effective capacitance) and loads
    margin = {}
    bode = {}
    for label, comp in (('old_10k_10n', OLD), ('new_20k_4n7_47p', NEW)):
        margin[label] = {}
        for cname, cout in (('25u', COUT_MIN), ('44u6', COUT_FLOAT), ('59u7', COUT_MAIN)):
            row = []
            for load in (0.05, 0.32, 1.0):
                r = run_ac(comp, cout, load)
                row.append(dict(load=load, fco_hz=r['fco'], pm_deg=r['pm']))
                if cname == '44u6' and abs(load - 0.32) < 1e-9:
                    bode[label] = r
            margin[label][cname] = row
        # check all corners
        allpm = [x['pm_deg'] for c in margin[label].values() for x in c]
        allf = [x['fco_hz'] for c in margin[label].values() for x in c]
        res[label] = dict(fco_min_hz=min(allf), fco_max_hz=max(allf),
                          pm_min_deg=min(allpm), pm_max_deg=max(allpm),
                          dc_gain_db=float(bode[label]['dc_gain_db']))
    res['margins'] = margin

    # --- load step at 0.32 A -> 1.0 A -> 0.32 A
    step = {}
    for label, comp, cout in (('old_44u6', OLD, COUT_FLOAT),
                              ('new_44u6', NEW, COUT_FLOAT),
                              ('new_25u', NEW, COUT_MIN),
                              ('new_59u7', NEW, COUT_MAIN)):
        R = run_tran(comp, cout, 'load_step')
        t, v = R['t'], R['vout']
        pre = float(np.mean(v[(t >= 3.8) & (t <= 4.0)]))
        post = float(np.mean(v[(t >= 11.5)]))
        lo = float(v[(t >= 4.0) & (t < 7.0)].min())
        hi = float(v[t >= 7.0].max())
        step[label] = dict(pre_v=pre, droop_v=pre - lo, overshoot_v=hi - post,
                           min_v=lo, max_v=hi, final_v=post)
    res['load_step'] = step

    # --- start-up through the 4 ms soft-start ramp
    start = {}
    for label, comp, cout in (('new_44u6', NEW, COUT_FLOAT), ('new_25u', NEW, COUT_MIN)):
        R = run_tran(comp, cout, 'startup')
        t, v = R['t'], R['vout']
        final = float(np.mean(v[t >= 12.5]))
        t10 = float(t[np.argmax(v >= 0.1 * final)])
        t90 = float(t[np.argmax(v >= 0.9 * final)])
        start[label] = dict(t10_ms=t10, t90_ms=t90, trise_ms=t90 - t10,
                            overshoot_v=float(v.max() - final),
                            undershoot_v=float(min(0.0, (v[t >= 4.0].min() - final))),
                            final_v=final)
    res['startup'] = start

    # --- U10 as drawn (R8 || C37 from COMP_F to GNDA): DC regulation point
    cir = f'''* U10 as drawn: parallel R/C compensation
Vref vref 0 {VREF}
R1 vout fb {R1}
R2 fb 0 {R2}
Berr 0 comp I = {GM}*(v(vref)-v(fb))
Roa comp 0 {ROA}
{comp_lines(BROKEN_U10)}
Bout 0 vout_raw I = max(0, min({ILIM}, {GCOMP}*(v(comp)-{VOFF})))
Rout vout_raw vout 0.01
Resr vout esrnode {ESR}
Cout esrnode 0 {COUT_FLOAT}
Rload vout 0 {5.0 / 0.32}
.control
op
print v(vout)
.endc
.end
'''
    log = run(cir, 'u10_as_drawn')
    import re
    m = re.findall(r'v\(vout\) = ([-\d.eE+]+)', log)
    cir_ok = cir.replace(comp_lines(BROKEN_U10), comp_lines(NEW))
    log2 = run(cir_ok, 'u10_fixed')
    m2 = re.findall(r'v\(vout\) = ([-\d.eE+]+)', log2)
    res['u10_as_drawn'] = dict(vout_v=float(m[-1]) if m else None,
                               vout_fixed_v=float(m2[-1]) if m2 else None)

    json.dump(res, open(os.path.join(HERE, 'results_buck.json'), 'w'), indent=1)

    # --- plots
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for label, comp, ls in (('old_10k_10n', OLD, '--'), ('new_20k_4n7_47p', NEW, '-')):
        r = bode[label]
        f = r['f']
        w = (f >= 100) & (f <= 1e5)
        a1.semilogx(f[w], r['mag'][w], ls, lw=2,
                    label=f"{label} (fc={r['fco']/1e3:.1f} kHz, PM={r['pm']:.0f} deg)")
        a2.semilogx(f[w], r['ph'][w], ls, lw=2, label=label)
    a1.axhline(0, color='k', lw=.7)
    a1.set_ylabel('loop gain (dB)')
    a1.set_title('TPS54331 12 V -> 5 V loop, C_out = 44.6 uF, load 0.32 A')
    a1.grid(which='both', alpha=.3)
    a1.legend(fontsize=8)
    a2.axhline(-180, color='k', lw=.7)
    a2.set_ylabel('phase (deg)')
    a2.set_xlabel('frequency (Hz)')
    a2.grid(which='both', alpha=.3)
    a2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'B1_loop_bode.png'), dpi=110)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for label, comp, cout in (('old_44u6', OLD, COUT_FLOAT),
                              ('new_44u6', NEW, COUT_FLOAT),
                              ('new_25u', NEW, COUT_MIN)):
        R = run_tran(comp, cout, 'load_step')
        ax.plot(R['t'], R['vout'], lw=1.6,
                label=f"{label}: droop {step[label]['droop_v']*1e3:.0f} mV, "
                      f"overshoot {step[label]['overshoot_v']*1e3:.0f} mV")
    ax.set_title('TPS54331 load step 0.32 A -> 1.0 A (4 ms) -> 0.32 A (7 ms)')
    ax.set_xlabel('time (ms)')
    ax.set_ylabel('V_out (V)')
    ax.grid(alpha=.4)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'B2_load_step.png'), dpi=110)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for label, comp, cout in (('new_44u6', NEW, COUT_FLOAT), ('new_25u', NEW, COUT_MIN)):
        R = run_tran(comp, cout, 'startup')
        ax.plot(R['t'], R['vout'], lw=1.6, label=label)
    ax.set_title('TPS54331 start-up, V_REF ramp 0 -> 0.8 V in 4 ms (C_SS 10 nF, 0.32 A load)')
    ax.set_xlabel('time (ms)')
    ax.set_ylabel('V_out (V)')
    ax.grid(alpha=.4)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'B3_startup.png'), dpi=110)
    plt.close(fig)

    for k, v in res.items():
        print(k, json.dumps(v, indent=1) if isinstance(v, dict) else v)


if __name__ == '__main__':
    main()
