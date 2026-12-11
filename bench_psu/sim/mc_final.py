"""Monte Carlo of the FINAL design (psu_tb_aw.py defaults: Cff 1 nF + 10 k lead, 20 mA bleeder, CV 220 pF / 3.6 k, CC 270 pF / 3.3 k).
Part 1, small signal (control_lib): PM / GM of the CV and CC loops at no load and full load (also 0.1 A and 1 A for information), N runs.
Part 2, ngspice (ng_worker.py): T1 (CV load step 1 -> 10 A at 30 V, started from a VSET ramp = test X4, see ng_worker.py) and T7 (no-load VSET +0.2 V at 30 V)
on the first NG draws of the same population.
Tolerances (every one has its source in control_analysis.md section 11); uniform inside the limits, i.e. harsher than a Gaussian with the same limits.
usage: NGLIB=<libngspice.so> python mc_final.py selftest
       NGLIB=<libngspice.so> python mc_final.py run N NG OUT.json [PLOT.png]"""
import os, sys, json, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl
from verify_ng import run_jobs
from mc import fmt

NOM = dict(CCV1=220e-12, RCV2=3.6e3, CCC1=270e-12, RCC2=3.3e3, R1=10e3, RSCV=1e3, RSCC=330.0, RPU=2.2e3, CFF=1e-9, RTD=240e3, RBD=10e3,
           COUT=200e-6, ESR=0.1, IBLEED=0.02, GBW=10e6, VTO=3.2, KP=25.0)
# name: (nominal, half-width as a fraction of nominal, source)
def draw(n, seed=1):
    r = np.random.default_rng(seed); u = lambda w: 1 + w * r.uniform(-1, 1, n)
    return dict(r1cv=u(0.01), r1cc=u(0.01), r2cv=u(0.01), r2cc=u(0.01), rscv=u(0.01), rscc=u(0.01), rpu=u(0.01),   # 1 %: C22980 / C22978 / C23138 / C17520 and the 10 k input resistors, JLC attributes 2026-12-10
                c1cv=u(0.05), c1cc=u(0.05), cff=u(0.05),                                                        # C0G 5 %: C106210 220 pF, C107046 270 pF, C513661 1 nF 1206 NP0
                rtd=u(0.001), rbd=u(0.001),                                                                    # 0.1 %: 240k C2989468, 10k C95204 (BOM)
                cout=u(0.20), esr=u(0.50), ib=u(0.30),                                                         # NXA100V100M +-20 % (datasheet); ESR +-50 % and bleeder +-30 % as specified
                gbw=u(0.30), vos_cv=r.uniform(-50e-6, 50e-6, n), vos_cc=r.uniform(-50e-6, 50e-6, n),           # OPA2192: GBW typ 10 MHz only (+-30 % is my assumption); VOS max +-50 uV at 0..85 C (datasheet 6.7)
                gmf=r.uniform(0.5, 1.5, n), vto=r.uniform(-1, 1, n), ciss=r.uniform(0.8, 1.33, n))             # IPP075N15N3: gfs min/typ = 65/130 S, VGS(th) 2..4 V (typ 3; model 3.2), Ciss: no min/max, Qg max/typ = 93/70 (page 3)
POINTS = (('no load', 0.0), ('0.1 A', 0.1), ('1 A', 1.0), ('full load 10 A', 10.0))

def margins_point(d, i, iload):
    """PM / GM of both loops for draw i at load current iload [A] at 30 V"""
    f = np.logspace(-1, 7, 3000); s = 2j * np.pi * f; out = {}
    saved = {k: getattr(cl, k) for k in ('ESR', 'CGS', 'CGD', 'RT_DIV', 'RB_DIV', 'RPAR_DIV', 'K_FB')}
    try:
        cl.ESR = NOM['ESR'] * d['esr'][i]; cl.CGS = saved['CGS'] * d['ciss'][i]; cl.CGD = saved['CGD'] * d['ciss'][i]
        rt, rb = NOM['RTD'] * d['rtd'][i], NOM['RBD'] * d['rbd'][i]
        cl.RT_DIV, cl.RB_DIV, cl.RPAR_DIV = rt, rb, rt * rb / (rt + rb); cl.K_FB = rb / (rt + rb) * 25 / 24   # same divider + buffer as the testbench
        itot = iload + NOM['IBLEED'] * d['ib'][i] + 30 / 10e3                                              # FET current: load + bleeder + the 10 k resistor
        gm = cl.gm_phys(itot) * d['gmf'][i]; RL = 30 / iload if iload > 0 else 1e9; cout = NOM['COUT'] * d['cout'][i]
        gbw = NOM['GBW'] * d['gbw'][i]
        Lcv = cl.L_freq(s, 'cv', NOM['CCV1'] * d['c1cv'][i], NOM['RCV2'] * d['r2cv'][i], 1e-15, gm, RL, cout, R1=NOM['R1'] * d['r1cv'][i], gbw=gbw,
                        RS=NOM['RSCV'] * d['rscv'][i], rpu=NOM['RPU'] * d['rpu'][i], cff=NOM['CFF'] * d['cff'][i])
        Lcc = cl.L_freq(s, 'cc', NOM['CCC1'] * d['c1cc'][i], NOM['RCC2'] * d['r2cc'][i], 1e-15, gm, RL, cout, R1=NOM['R1'] * d['r1cc'][i], gbw=gbw,
                        RS=NOM['RSCC'] * d['rscc'][i], rpu=NOM['RPU'] * d['rpu'][i])
        for kind, L in (('cv', Lcv), ('cc', Lcc)):
            fc, pm, gmd, fpc = cl.margins(f, L); out[kind] = (pm, gmd, fc)
    finally:
        for k, v in saved.items(): setattr(cl, k, v)
    return out

def nominal():
    d = {k: np.array([1.0]) for k in draw(1)}
    for k in ('vos_cv', 'vos_cc', 'vto'): d[k] = np.array([0.0])
    return d

def ng_job(d, i, tests=('X4', 'T7')):
    """substitutions for draw i: (env values, string substitutions, strings that must be in the generated netlist, strings that must not be)"""
    g = lambda k: d[k][i]
    env = dict(CCV1=fmt(NOM['CCV1'] * g('c1cv')), RCV2=fmt(NOM['RCV2'] * g('r2cv')), CCC1=fmt(NOM['CCC1'] * g('c1cc')), RCC2=fmt(NOM['RCC2'] * g('r2cc')),
               RSCV=fmt(NOM['RSCV'] * g('rscv')), RS=fmt(NOM['RSCC'] * g('rscc')), RPU=fmt(NOM['RPU'] * g('rpu')), COUT=fmt(NOM['COUT'] * g('cout')),
               CFF=fmt(NOM['CFF'] * g('cff')), IBLEED=fmt(NOM['IBLEED'] * g('ib')))
    subs = [['Rcv1 vsense cvn 10k', f"Rcv1 vsense cvn {fmt(NOM['R1'] * g('r1cv'))}"], ['Rcc1 isense ccn 10k', f"Rcc1 isense ccn {fmt(NOM['R1'] * g('r1cc'))}"],
            ['Rtd vsx vdiv 240k', f"Rtd vsx vdiv {fmt(NOM['RTD'] * g('rtd'))}"], ['Rbd vdiv 0 10k', f"Rbd vdiv 0 {fmt(NOM['RBD'] * g('rbd'))}"],
            ['Resr co outn 0.1', f"Resr co outn {fmt(NOM['ESR'] * g('esr'))}"],
            ['C1 int 0 15.9u', f"C1 int 0 {fmt(15.9e-6 / g('gbw'))}"],
            ['.subckt OPAMP inp inn out', '.subckt OPAMP inp inn out PARAMS: vos=0'], ['G1 0 int inp inn 1000', 'G1 0 int inp inn 1000\nBos 0 int I = {1000*vos}'],
            ['Xcv vset cvn cvoa OPAMP', f"Xcv vset cvn cvoa OPAMP vos={fmt(g('vos_cv'))}"], ['Xcc iset ccn ccoa OPAMP', f"Xcc iset ccn ccoa OPAMP vos={fmt(g('vos_cc'))}"],
            ['Vto=3.2 Kp=25', f"Vto={fmt(NOM['VTO'] + g('vto'))} Kp={fmt(NOM['KP'] * g('gmf') ** 2)}"],            # gm ~ sqrt(Kp): the gm factor is squared into Kp
            ['Cgdmax=1.5n Cgdmin=15p a=0.4 Cgs=5n', f"Cgdmax={fmt(1.5e-9 * g('ciss'))} Cgdmin=15p a=0.4 Cgs={fmt(5e-9 * g('ciss'))}"]]
    expect = [f"Rcv1 vsense cvn {fmt(NOM['R1'] * g('r1cv'))}", f"Rcc1 isense ccn {fmt(NOM['R1'] * g('r1cc'))}", f"Cff vsx vdiv {env['CFF']}", f"Rtd vsx vdiv {fmt(NOM['RTD'] * g('rtd'))}",
              f"Cout1 vpre co {env['COUT']}", f"Resr co outn {fmt(NOM['ESR'] * g('esr'))}", f"Bbleed vpre outn I = {env['IBLEED']}",
              f"C1 int 0 {fmt(15.9e-6 / g('gbw'))}", f"Ccv1 cvn cvrc {env['CCV1']}", f"Rcv2 cvrc cvout {env['RCV2']}", f"Ccc1 ccn ccrc {env['CCC1']}", f"Rcc2 ccrc ccout {env['RCC2']}",
              f"Rcvs cvoa cvout {env['RSCV']}", f"Rccs ccoa ccout {env['RS']}", f"Rpu v12 passg {env['RPU']}",
              f"Xcv vset cvn cvoa OPAMP vos={fmt(g('vos_cv'))}", f"Xcc iset ccn ccoa OPAMP vos={fmt(g('vos_cc'))}",
              f"Vto={fmt(NOM['VTO'] + g('vto'))} Kp={fmt(NOM['KP'] * g('gmf') ** 2)}", f"Cgs={fmt(5e-9 * g('ciss'))}"]
    return dict(env=env, subs=subs, tests=list(tests), expect=expect)

def selftest():
    """1. a perturbed draw: every substituted value appears in the generated netlist; 2. negative control: an expectation that was not applied makes the worker fail"""
    d = draw(3, seed=7); job = ng_job(d, 0, tests=['T1']); tmp = tempfile.mkdtemp(prefix='mcf_selftest_')
    def go(j, name):
        j = dict(j, outdir=f'{tmp}/{name}'); p = f'{tmp}/{name}.json'; json.dump(j, open(p, 'w'))
        return subprocess.run([sys.executable, f'{HERE}/ng_worker.py', p], capture_output=True, text=True, env=os.environ)
    r = go(job, 'ok'); cir = open(f'{tmp}/ok/T1_cv_load_step.cir').read()
    print('worker exit code with real substitutions:', r.returncode)
    base = subprocess.run([sys.executable, '-c', f'import sys; sys.argv=["x"]; sys.path.insert(0, "{HERE}"); import psu_tb_aw as t; print(t.COMMON)'], capture_output=True, text=True, env=os.environ).stdout
    print('lines that differ from the unmodified default netlist (psu_tb_aw.COMMON):')
    bl = set(base.split('\n'))
    for ln in cir.split('\n'):
        if ln not in bl and ln.strip() and not ln.startswith(('* ', '.options', '.nodeset', 'Vset', 'Viset', 'Vrl', 'tran', 'wrdata', '.control', '.endc', '.end', '.nodeset')): print('   ', ln)
    bad = dict(job); bad['expect'] = job['expect'] + ['Rcv2 cvrc cvout 12345']
    r2 = go(bad, 'bad'); print('negative control (expectation not in the netlist): exit code', r2.returncode, '|', (r2.stderr.strip().split('\n') or [''])[-1])
    assert r.returncode == 0 and r2.returncode != 0 and 'substitution not in the generated netlist' in r2.stderr, 'self-test failed'
    n_changed = sum(1 for ln in cir.split('\n') if ln not in bl and ('Rcv' in ln or 'Cff' in ln or 'Resr' in ln))
    assert n_changed >= 3, 'no changed value in the netlist'
    print('SELFTEST OK')

def run(N, NG, outjson, plot=None):
    d = draw(N); res = dict(N=N, NG=NG, points=[p for p, _ in POINTS], runs=[])
    nom = nominal(); res['nominal'] = {p: {k: [float(x) for x in v] for k, v in margins_point(nom, 0, il).items()} for p, il in POINTS}
    arr = {(p, k, m): np.full(N, np.nan) for p, _ in POINTS for k in ('cv', 'cc') for m in ('pm', 'gm', 'fc')}
    for i in range(N):
        for p, il in POINTS:
            for k, (pm, gmd, fc) in margins_point(d, i, il).items():
                arr[(p, k, 'pm')][i] = pm; arr[(p, k, 'gm')][i] = gmd; arr[(p, k, 'fc')][i] = fc
    res['small_signal'] = {}
    for p, _ in POINTS:
        for k in ('cv', 'cc'):
            pm, gmd, fc = (arr[(p, k, m)] for m in ('pm', 'gm', 'fc'))
            ok = (pm >= 45) & (gmd >= 6)           # nan compares False: a run without a unity-gain crossing counts as a fail
            iw, ig = np.nanargmin(pm), np.nanargmin(gmd)
            res['small_signal'][f'{p}|{k}'] = dict(pass_pct=100 * float(np.mean(ok)), pass_pm_pct=100 * float(np.mean(pm >= 45)), pass_gm_pct=100 * float(np.mean(gmd >= 6)), n_nan=int(np.isnan(pm).sum()),
                pm_min=float(np.nanmin(pm)), pm_p5=float(np.nanpercentile(pm, 5)), pm_med=float(np.nanmedian(pm)), gm_min=float(np.nanmin(gmd)), gm_p5=float(np.nanpercentile(gmd, 5)), gm_med=float(np.nanmedian(gmd)),
                fc_min=float(np.nanmin(fc)), fc_max=float(np.nanmax(fc)), worst_pm_run=int(iw), worst_gm_run=int(ig))
    both = np.ones(N, bool); both4 = np.ones(N, bool)
    for p, _ in POINTS:
        for k in ('cv', 'cc'):
            ok = (arr[(p, k, 'pm')] >= 45) & (arr[(p, k, 'gm')] >= 6); both4 &= ok
            if p in ('no load', 'full load 10 A'): both &= ok
    res['all_required_pass_pct'] = 100 * float(both.mean()); res['all_four_points_pass_pct'] = 100 * float(both4.mean())
    res['worst'] = {}
    for key in ('pm', 'gm'):
        best = min(((np.nanmin(arr[(p, k, key)]), p, k, int(np.nanargmin(arr[(p, k, key)]))) for p, _ in POINTS for k in ('cv', 'cc')))
        v, p, k, i = best
        res['worst'][key] = dict(value=float(v), point=p, loop=k, run=i, draw={n: float(d[n][i]) for n in d})
    res['arr'] = {f'{p}|{k}|{m}': [float(x) for x in v] for (p, k, m), v in arr.items()}
    # ngspice on the first NG draws
    jobs = [ng_job(d, i) for i in range(NG)]
    out = run_jobs(jobs, workers=5)
    redo = [i for i, o in enumerate(out) if o is None]          # a worker that died (not a simulation result) is repeated once, alone
    if redo:
        print('repeating', len(redo), 'jobs that returned nothing', flush=True)
        for i, o in zip(redo, run_jobs([jobs[i] for i in redo], workers=2)): out[i] = o
    res['ng'] = []
    for i, o in enumerate(out): res['ng'].append(dict(run=i, result=o, env=jobs[i]['env']))
    json.dump(res, open(outjson, 'w'))
    if plot: histo(res, plot)
    return res

def histo(res, path):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    A = res['arr']; pts = ('no load', 'full load 10 A')
    fig, axs = plt.subplots(2, 4, figsize=(15, 6.5))
    for col, (k, p) in enumerate([(k, p) for k in ('cv', 'cc') for p in pts]):
        for row, (m, thr, unit, lab) in enumerate((('pm', 45, 'deg', 'phase margin'), ('gm', 6, 'dB', 'gain margin'))):
            x = np.array(A[f'{p}|{k}|{m}']); x = x[np.isfinite(x)]; x = np.clip(x, None, 80 if m == 'gm' else 120)
            ax = axs[row, col]; ax.hist(x, bins=30, color='#4c78a8', edgecolor='white')
            ax.axvline(thr, color='#d62728', ls='--', lw=1.5); ax.set_xlabel(f'{lab} ({unit})'); ax.set_ylabel('runs')
            s = res['small_signal'][f'{p}|{k}']
            ax.set_title(f"{k.upper()}, {p}: min {s['pm_min' if m == 'pm' else 'gm_min']:.1f} {unit}, pass {s['pass_pm_pct' if m == 'pm' else 'pass_gm_pct']:.1f} %", fontsize=10)
            ax.grid(alpha=.3)
    fig.suptitle(f"Monte Carlo of the final design, {res['N']} runs: threshold PM 45 deg, GM 6 dB (dashed red); all four loop/load cases pass together in {res['all_required_pass_pct']:.1f} % of runs")
    fig.tight_layout(); fig.savefig(path, dpi=110)

if __name__ == '__main__':
    if sys.argv[1] == 'selftest': selftest()
    else: run(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else None)
