"""Monte Carlo of the tolerances: small-signal (control_lib) and ngspice (T1, T3 through ng_worker.py).
Tolerances: R 1 %, C1 10 % (X7R), Cp 5 % (C0G), op-amp GBW +-30 %, FET gm spread, load 3 .. 6000 ohm, Cout 100 .. 220 uF (+-10 %).
Two gm populations: 'spec' = log-uniform 2 .. 60 S (the grid of the task) and 'phys' = log-uniform 0.04 .. 20 S (what the VDMOS model gives from
no load to 15 A).  The same random draws are applied to every parameter set, so the sets are compared on equal terms.
usage: NGLIB=<libngspice.so> python mc.py N_SMALL_SIGNAL N_NGSPICE "name;CCV1=...;..." ["name2;..."]   (first set = reference)"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl
from verify_ng import run_jobs, parse

def val(x):   # '4.7n' -> 4.7e-9
    m = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'k': 1e3, 'm': 1e-3}
    x = str(x); return float(x[:-1]) * m[x[-1]] if x[-1] in m else float(x)
def fmt(v): return f'{v:.5g}'

DEFAULT = dict(CCV1='4.7n', RCV2='47k', CCVP='22p', CCC1='4.7n', RCC2='2.2k', CCCP='22p')

def draw(rng, n, gm_range):
    """relative deviations / random operating points, one row per run"""
    return dict(r1cv=1 + 0.01 * rng.uniform(-1, 1, n), r1cc=1 + 0.01 * rng.uniform(-1, 1, n), r2cv=1 + 0.01 * rng.uniform(-1, 1, n), r2cc=1 + 0.01 * rng.uniform(-1, 1, n),
                c1cv=1 + 0.10 * rng.uniform(-1, 1, n), c1cc=1 + 0.10 * rng.uniform(-1, 1, n), cpcv=1 + 0.05 * rng.uniform(-1, 1, n), cpcc=1 + 0.05 * rng.uniform(-1, 1, n),
                rscv=1 + 0.01 * rng.uniform(-1, 1, n), rscc=1 + 0.01 * rng.uniform(-1, 1, n), rpu=1 + 0.01 * rng.uniform(-1, 1, n),
                gbw=1 + 0.30 * rng.uniform(-1, 1, n), cout=np.exp(rng.uniform(np.log(100e-6), np.log(220e-6), n)) * (1 + 0.10 * rng.uniform(-1, 1, n)),
                gm=np.exp(rng.uniform(np.log(gm_range[0]), np.log(gm_range[1]), n)), RL=np.exp(rng.uniform(np.log(3), np.log(6000), n)))

def small_signal(vals, dr):
    f = np.logspace(-1, 7, 3000); s = 2j * np.pi * f; n = len(dr['gm']); out = {}
    for kind, sfx in (('cv', 'cv'), ('cc', 'cc')):
        p = {k: val(vals[k]) for k in (('CCV1', 'RCV2', 'CCVP') if kind == 'cv' else ('CCC1', 'RCC2', 'CCCP'))}
        pm = np.zeros(n); gmd = np.zeros(n)
        for i in range(n):
            L = cl.L_freq(s, kind, p[list(p)[0]] * dr['c1' + sfx][i], p[list(p)[1]] * dr['r2' + sfx][i], p[list(p)[2]] * dr['cp' + sfx][i], dr['gm'][i], dr['RL'][i], dr['cout'][i],
                          R1=cl.R1 * dr['r1' + sfx][i], gbw=cl.GBW * dr['gbw'][i], RS=cl.RS_DEF[kind] * dr['rs' + sfx][i], rpu=cl.RPU * dr['rpu'][i])
            _, pm[i], gmd[i], _ = cl.margins(f, L)
        out[kind] = (pm, gmd)
    return out

def ng_jobs(vals, dr, n):
    jobs = []
    for i in range(n):
        env = dict(vals); env.update(CCV1=fmt(val(vals['CCV1']) * dr['c1cv'][i]), RCV2=fmt(val(vals['RCV2']) * dr['r2cv'][i]), CCVP=fmt(val(vals['CCVP']) * dr['cpcv'][i]),
                   CCC1=fmt(val(vals['CCC1']) * dr['c1cc'][i]), RCC2=fmt(val(vals['RCC2']) * dr['r2cc'][i]), CCCP=fmt(val(vals['CCCP']) * dr['cpcc'][i]),
                   RSCV=fmt(1e3 * dr['rscv'][i]), RS=fmt(330 * dr['rscc'][i]), RPU=fmt(2.2e3 * dr['rpu'][i]), COUT=fmt(dr['cout'][i]))
        # the gm spread is the VDMOS Kp / Vto spread; the op-amp GBW scales the integration capacitor of the macro model
        subs = [['Rcv1 vsense cvn 10k', f"Rcv1 vsense cvn {fmt(1e4 * dr['r1cv'][i])}"], ['Rcc1 isense ccn 10k', f"Rcc1 isense ccn {fmt(1e4 * dr['r1cc'][i])}"],
                ['C1 int 0 15.9u', f"C1 int 0 {fmt(15.9e-6 / dr['gbw'][i])}"], ['Vto=3.2 Kp=25', f"Vto={fmt(3.2 + 0.3 * dr['vto'][i])} Kp={fmt(25 * dr['kp'][i])}"]]
        jobs.append(dict(env=env, subs=subs, tests=['T1', 'T3']))
    return jobs

if __name__ == '__main__':
    N, NG = int(sys.argv[1]), int(sys.argv[2]); sets = [parse(a) for a in sys.argv[3:]]
    sets = [(n, dict(DEFAULT, **e)) for n, e in sets]
    res = {}
    for pop, rng_ in (('spec', (2, 60)), ('phys', (0.04, 20))):
        dr = draw(np.random.default_rng(1), N, rng_)
        for name, vals in sets:
            ss = small_signal(vals, dr)
            for kind in ('cv', 'cc'):
                pm, gmd = ss[kind]; ok = np.isfinite(pm) & np.isfinite(gmd)
                res[(pop, name, kind)] = dict(n=N, pm45=100 * np.mean((pm >= 45) & (gmd >= 10)), pm45_only=100 * np.mean(pm >= 45), gm10_only=100 * np.mean(gmd >= 10),
                                              pm_p5=float(np.nanpercentile(pm, 5)), pm_min=float(np.nanmin(pm)), gm_p5=float(np.nanpercentile(gmd, 5)), gm_min=float(np.nanmin(gmd)))
    print('## small-signal Monte Carlo,', N, 'runs per population')
    print('| population | set | loop | PM>=45 and GM>=10 [%] | PM>=45 [%] | GM>=10 [%] | PM 5th pct / min [deg] | GM 5th pct / min [dB] |'); print('|---|---|---|---|---|---|---|---|')
    for (pop, name, kind), r in res.items():
        print(f"| {pop} | {name} | {kind.upper()} | {r['pm45']:.1f} | {r['pm45_only']:.1f} | {r['gm10_only']:.1f} | {r['pm_p5']:.0f} / {r['pm_min']:.0f} | {r['gm_p5']:.1f} / {r['gm_min']:.1f} |")
    # ngspice: T1 (1 A -> 10 A step at 30 V) and T3 (handover); same draws for every set
    rng = np.random.default_rng(2); dr = draw(rng, NG, (2, 60)); dr['vto'] = rng.uniform(-1, 1, NG); dr['kp'] = 1 + 0.4 * rng.uniform(-1, 1, NG)
    allj = [j for _, vals in sets for j in ng_jobs(vals, dr, NG)]
    out = run_jobs(allj, workers=7)
    print('\n## ngspice Monte Carlo,', NG, 'runs per set (R 1 %, C1 10 %, Cp 5 %, GBW +-30 %, Kp +-40 %, Vto +-0.3 V, Cout 100 .. 220 uF)')
    print('| set | T1 Vout inside 27 .. 33 V, all runs [%] | same, converged runs only [%] | T1 Vout min / max, converged runs [V] | T1 settle 1% worst [ms] | T3 Iout peak max [A] | T3 settle 1% worst [ms] | runs with nonsense results from a failed operating point (T1 / T3) |'); print('|---|---|---|---|---|---|---|---|')
    for k, (name, _) in enumerate(sets):
        rr = out[k * NG:(k + 1) * NG]; good = [r for r in rr if r]
        t1 = [r['T1'] for r in good]; t3 = [r['T3'] for r in good]
        # garbage = the operating point failed and the transient went to a nonsense state (Vout outside 10 .. 40 V, or Iout above 40 A in T3)
        bad1 = [x.get('op_failed', False) and (x['vout_max_after'] > 40 or x['vout_min_after'] < 10) for x in t1]
        bad3 = [x.get('op_failed', False) and x['iout_peak'] > 40 for x in t3]
        inside = [(x['vout_min_after'] >= 27) and (x['vout_max_after'] <= 33) and not b for x, b in zip(t1, bad1)]
        c1 = [x for x, b in zip(t1, bad1) if not b]; c3 = [x for x, b in zip(t3, bad3) if not b]
        ins_c = [(x['vout_min_after'] >= 27) and (x['vout_max_after'] <= 33) for x in c1]
        print(f"| {name} | {100 * np.mean(inside):.0f} | {100 * np.mean(ins_c):.0f} | {min(x['vout_min_after'] for x in c1):.2f} / {max(x['vout_max_after'] for x in c1):.2f} | {np.nanmax([x['settle_1pct_ms'] for x in c1]):.2f} | {max(x['iout_peak'] for x in c3):.2f} | {np.nanmax([x['settle_1pct_ms'] for x in c3]):.2f} | {sum(bad1)} / {sum(bad3)} (+{NG - len(good)} crashed) |")
