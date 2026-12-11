"""Run ngspice tests T1..T6 of psu_tb_aw.py with given parameters and print metrics as JSON.
usage: python3 ng_worker.py job.json
job = {"env": {"CCV1": "4.7n", ...}, "subs": [[old, new], ...], "tests": ["T1", ...], "outdir": "...", "save": true}
Needs NGLIB (path to libngspice.so). Work files go to outdir, never into the repo folder."""
import json, os, sys, shutil, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
job = json.load(open(sys.argv[1]))
os.environ.update(job.get('env', {}))
os.makedirs(job['outdir'], exist_ok=True)
shutil.copy(f'{HERE}/ng.py', job['outdir'])
spec = importlib.util.spec_from_file_location('psu_tb_aw', f'{HERE}/psu_tb_aw.py')
tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
tb.HERE = job['outdir']; tb.OUT = job['outdir']
# the initial operating point of some parameter sets (T4 at 60 V, light loads) does not converge with the default iteration limits and ngspice then
# carries on with garbage; such a run is repeated with higher limits (and a nodeset near the expected point). Sets that converge are left untouched.
RETRY = '\n.options itl1=1000 itl2=1000 gmin=1e-11\n.nodeset v(vpre)={vp} v(outn)=3.1 v(passg)=3.4 v(cvout)=2.9 v(ccout)=5\n'
for old, new in job.get('subs', []):
    assert old in tb.COMMON, old
    tb.COMMON = tb.COMMON.replace(old, new)
base_common = tb.COMMON + job.get('extra', '')   # after the substitutions, so they apply to every test

# extra light-load tests (not in psu_tb_aw.py): +3 V VSET step at 30 V with a 6 kOhm / 300 Ohm load
# (the operating point at 30 V does not converge at these light loads, so VSET ramps up from 0 first, 3 V/ms, then steps at 25 ms)
tb.TESTS['X1_noload_step'] = dict(vset=[(0, 0), (2, 0), (12, 30), (25, 30), (25.001, 33)], iset=[(0, 10)], rl=[(0, 6000)], tend=60)
tb.TESTS['X2_300ohm_step'] = dict(vset=[(0, 0), (2, 0), (12, 30), (25, 30), (25.001, 33)], iset=[(0, 10)], rl=[(0, 300)], tend=60)
# no-load small step: +0.2 V at 30 V (used for the minimum-load bleeder study)
tb.TESTS['X3_noload_small_step'] = dict(vset=[(0, 0), (2, 0), (12, 30), (30, 30), (30.001, 30.2)], iset=[(0, 10)], rl=[(0, 6000)], tend=100)
# T1 with a VSET ramp first (3 V/ms), then the same 1 -> 10 A step at 14 ms: the operating point at 30 V with the Cff network does not converge for many parameter draws (T1 itself starts there), a ramp start always does
tb.TESTS['X4_cv_load_step_ramped'] = dict(vset=[(0, 0), (2, 0), (12, 30)], iset=[(0, 10)], rl=[(0, 30), (14, 30), (14.001, 3), (17, 3), (17.001, 30)], tend=20)
# (signal, event time ms, window end ms, final value) for the settling-to-1% metric
SETTLE = {'T1': ('vout', 4.001, 7.0, 30.0), 'T2': ('iout', 4.001, 7.0, 5.0), 'T3': ('iout', 4.001, 7.0, 5.0),
          'T4': ('iout', 4.001, 12.0, 10.0), 'T5': ('vout', 2.001, 8.0, 30.0), 'T6': ('vout', 12.0, 16.0, 30.0),
          'X1': ('vout', 25.001, 60.0, 33.0), 'X2': ('vout', 25.001, 60.0, 33.0), 'X3': ('vout', 30.001, 100.0, 30.2), 'X4': ('vout', 14.001, 17.0, 30.0), 'T7': ('vout', 30.001, 100.0, 30.2)}

def settle_ms(t_ms, x, t0, t1, fin):
    w = (t_ms >= t0) & (t_ms <= t1)
    bad = np.where(np.abs(x[w] - fin) > 0.01 * abs(fin))[0]
    if len(bad) == 0: return 0.0
    if bad[-1] >= w.sum() - 1: return float('nan')   # never settled inside the window
    return float(t_ms[w][bad[-1] + 1] - t0)

out = {}
for key in job['tests']:
    name = [n for n in tb.TESTS if n.startswith(key + '_')][0]
    tb.COMMON = base_common; retried = False
    R = tb.run(name, tb.TESTS[name])
    for s in job.get('expect', []):   # fail loudly if a substitution did not reach the netlist that was just simulated
        assert s in open(f"{job['outdir']}/{name}.cir").read(), f'substitution not in the generated netlist: {s}'
    if 'source stepping failed' in R['log']:
        v0 = min(tb.TESTS[name]['vset'][0][1], 60.0) * 1.0135 + 2.63
        tb.COMMON = base_common + RETRY.format(vp=v0); retried = True
        R = tb.run(name, tb.TESTS[name])
    if job.get('save'): np.savez(f"{job['outdir']}/{name}.npz", **{k: R[k] for k in R if k != 'log'})
    tt = R['t'] * 1e3; T = tb.TESTS[name]
    win = lambda a, b: (tt >= a) & (tt < b)
    sig, t0, t1, fin = SETTLE[key]
    m = dict(vout_min_after=float(R['vout'][win(4, 7)].min()) if key in ('T1', 'T2', 'T3') else float(R['vout'][win(t0, T['tend'])].min()),
             vout_max_after=float(R['vout'][win(t0 if key in ('T5', 'T6', 'X1', 'X2', 'X3', 'X4', 'T7') else 4, T['tend'])].max()),
             iout_peak=float(R['iout'][tt > 1].max()),
             settle_1pct_ms=settle_ms(tt, R[sig], t0, t1, fin), settle_signal=sig)
    thr = {'T2': 5.5, 'T3': 5.5, 'T4': 11.0}.get(key)
    if thr: m['above_thr_us'] = float(np.sum(np.diff(R['t'])[(tt[1:] > 4) & (R['iout'][1:] > thr)]) * 1e6)   # time with Iout above 5.5 A (11 A for T4) after 4 ms
    if key in ('X3', 'T7'):
        pre = float(np.mean(R['vout'][win(29.5, 30)])); end = float(np.mean(R['vout'][win(95, 100)]))
        m['overshoot_pct'] = 100 * (m['vout_max_after'] - end) / (end - pre)
    if retried: m['op_retry'] = True
    if 'source stepping failed' in R['log']: m['op_failed'] = True
    if not np.isfinite(R['vout']).all(): m['nan'] = True
    out[key] = m
print(json.dumps(out))
