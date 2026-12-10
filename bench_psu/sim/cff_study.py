"""Feed-forward capacitor Cff across the 240k top resistors of the sense divider (phase lead for the CV loop).
Model: Vout -> divider = (1/24) (1 + s 240k Cff) / (1 + s (240k||10k) Cff), the diff amp buffers it (control_lib cff=).  Testbench: the divider is
a buffered network (ngspice has an ideal Vout/24 source, no divider): Bvo = Vout, 240k || Cff to a node with 10k to ground, an ideal
buffer Bvs = v(vdiv)*25/24 (DC ratio kept at 1/24 as in the testbench).
usage: python cff_study.py margins                 grid margins of set R against Cff, I_bleed 0 / 20 mA, HF gain
       python cff_study.py opt <Cff_pF> [workers]  joint search of C1, R2, Cp for one Cff  -> cff_opt_<pF>.json
       NGLIB=<libngspice.so> python cff_study.py ng   ngspice X3, T1, T3 for set R and the re-optimised sets"""
import os, sys, json, time
import numpy as np
np.seterr(all='ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl
import optimise as op

CFFS = (0.0, 47e-12, 100e-12, 220e-12, 470e-12, 1e-9)
SETR = dict(C1=1.5e-9, R2=91e3, Cp=10e-12)
ILOAD = (0.0, 0.01, 0.03, 0.1, 0.3, 1, 2, 5, 10, 15)
f = np.logspace(-1, 7, 5000); s = 2j * np.pi * f

def phys_cases(ib):
    out = []
    for il in ILOAD:
        gm = cl.gm_phys(il + ib + 0.003 * (il == 0)); RL = 6000.0 if il == 0 else 30.0 / il
        out += [(gm, RL, co, il) for co in (100e-6, 200e-6, 220e-6)]
    return out

def grid_margins(p, cff, ib):
    spec = [cl.margins(f, cl.L_freq(s, 'cv', gm=g, RL=r, Cout=c, cff=cff, **p)) for g, r, c in cl.grid_cases()]
    ph = [(cl.margins(f, cl.L_freq(s, 'cv', gm=g, RL=r, Cout=c, cff=cff, **p)), il) for g, r, c, il in phys_cases(ib)]
    sp_pm = min(x[1] for x in spec); sp_gm = min(x[2] for x in spec)
    pp = min(ph, key=lambda x: x[0][1]); pg = min(x[0][2] for x in ph)
    return sp_pm, sp_gm, pp[0][1], pp[1], pg, max(x[0] for x in spec)

def itae_spec(p, cff):
    worst = 0.0; settle = 0.0
    for g, r, c in cl.grid_cases():
        n, d = cl.L_poly('cv', gm=g, RL=r, Cout=c, cff=cff, **p); it, y = cl.step_itae(n, d)
        if y is None: return np.inf, np.inf
        worst = max(worst, it * 1e6); settle = max(settle, op.settle_s(y) * 1e3)
    return worst, settle

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'margins':
        print('| Cff | zero / pole [kHz] | gain Vout -> amp at 100 kHz / 1 MHz vs no Cff | spec grid PM / GM (gm 2-60 S) | physical, I_bleed 0: worst PM (at I_load) / GM | physical, 20 mA: worst PM / GM | ITAE spec worst [ms^2] |'); print('|---|---|---|---|---|---|---|')
        for cff in CFFS:
            a = grid_margins(SETR, cff, 0.0); b = grid_margins(SETR, cff, 0.02)
            if cff:
                z = 1 / (2 * np.pi * cl.RT_DIV * cff) / 1e3; pl = 1 / (2 * np.pi * cl.RPAR_DIV * cff) / 1e3
                h = lambda fr: abs((1 + 2j * np.pi * fr * cl.RT_DIV * cff) / (1 + 2j * np.pi * fr * cl.RPAR_DIV * cff))
                zp = f'{z:.1f} / {pl:.0f}'; hg = f'{20 * np.log10(h(1e5)):+.1f} / {20 * np.log10(h(1e6)):+.1f} dB'
            else: zp = '-'; hg = '0 / 0 dB'
            it, st = itae_spec(SETR, cff)
            print(f'| {cff * 1e12:.0f} pF | {zp} | {hg} | {a[0]:.0f} deg / {a[1]:.1f} dB | {a[2]:.0f} deg (at {a[3]} A) / {a[4]:.1f} dB | {b[2]:.0f} deg (at {b[3]} A) / {b[4]:.1f} dB | {it:.3g} (settle {st:.1f} ms) |')
    elif cmd == 'opt':
        cff = float(sys.argv[2]) * 1e-12
        cases = [(g, r, c) for g in (2, 20, 60) for r in (3, 30, 6000) for c in (100e-6, 220e-6)]
        for ib in (0.0, 0.02):
            for il, RL in ((0.0, 6000.0), (0.1, 300.0), (1.0, 30.0)): cases.append((cl.gm_phys(il + ib + 0.003 * (il == 0)), RL, 220e-6))
        arr = np.array(cases); ng = len(cases); gm, RL, CO = (arr[:, k].reshape(1, ng, 1) for k in range(3))
        rows = []; t0 = time.time()
        for C1 in op.C1S:
            r2s = [r for r in op.R2S['cv'] if r * C1 <= 3e-4]   # integrator corner R2 C1 <= 0.3 ms: keeps the step tail short (set R: 0.14 ms, now: 0.22 ms)
            if not r2s: continue
            R2 = np.array(r2s).reshape(-1, 1, 1)
            for Cp in op.CPS:
                pm, gmd, fc = cl.margins_fast(op.FS, cl.L_freq(op.SS.reshape(1, 1, -1), 'cv', C1, R2, Cp, gm, RL, CO, cff=cff))
                for i, r2 in enumerate(r2s):
                    rows.append((C1, r2, Cp, np.nanmin(pm[i, :18]) if not np.isnan(pm[i, :18]).all() else -1, gmd[i, :18].min(),
                                 np.nanmin(pm[i, 18:21]) if not np.isnan(pm[i, 18:21]).all() else -1, np.nanmin(pm[i, 21:24]) if not np.isnan(pm[i, 21:24]).all() else -1))
        S = np.array(rows); ok = (S[:, 3] >= 49) & (S[:, 4] >= 10); res = {}
        for ib, col in ((0.0, 5), (0.02, 6)):
            cand = S[ok][np.argsort(-S[ok][:, col])[:120]]; best = []
            for r in cand:
                p = dict(C1=r[0], R2=r[1], Cp=r[2]); a = grid_margins(p, cff, ib)
                if a[0] < 50 or a[1] < 10: continue
                it, st = itae_spec(p, cff)
                if st > 5.0 or it > 0.15: continue
                best.append(dict(C1_nF=r[0] * 1e9, R2_k=r[1] / 1e3, Cp_pF=r[2] * 1e12, spec_PM=a[0], spec_GM=a[1], phys_PM=a[2], phys_PM_at_A=a[3], phys_GM=a[4], itae=it, settle_ms=st))
            best.sort(key=lambda x: -x['phys_PM']); res[f'{ib}'] = best[:3]
        json.dump(res, open(os.path.join(HERE, f'cff_opt_{sys.argv[2]}.json'), 'w'), indent=1)
        print(sys.argv[2], 'pF done in', round(time.time() - t0), 's', {k: (v[0] if v else None) for k, v in res.items()})
    elif cmd == 'ng':
        from verify_ng import run_jobs
        def eng(x): return f'{x:.4g}'
        def net(c):
            if not c: return []
            return [['Bvs vsr 0 V = v(vpre,outn)/24', 'Bvo vsx 0 V = v(vpre,outn)\nRtd vsx vdiv 240k\nCff vsx vdiv ' + eng(c) + '\nRbd vdiv 0 10k\nBvs vsr 0 V = v(vdiv)*25/24']]
        def bl(ib): return [['Rbl vpre outn 10k', f'Rbl vpre outn 10k\nBbleed vpre outn I = {ib}']] if ib else []
        EX = '\n.nodeset v(vdiv)=1.2 v(vsx)=30\n' if True else ''   # helps the operating point of the 20 mA runs with the divider network converge
        CC = dict(CCC1='270p', RCC2='3.3k', CCCP='1f'); jobs = []; keys = []
        for ib in (0.0, 0.02):
            for c in CFFS:
                jobs.append(dict(env=dict(CC, CCV1='1.5n', RCV2='91k', CCVP='10p'), subs=net(c) + bl(ib), tests=['T1', 'T3', 'X3'], extra=EX if ib else '')); keys.append(('R', c, ib, '1.5n/91k/10p'))
                fn = os.path.join(HERE, f'cff_opt_{c * 1e12:.0f}.json')
                if os.path.exists(fn):
                    w = json.load(open(fn))[str(ib)]
                    if w:
                        w = w[0]; v = (f"{w['C1_nF']:.3g}n", f"{w['R2_k']:.3g}k", f"{max(w['Cp_pF'], 0.001):.3g}p")
                        jobs.append(dict(env=dict(CC, CCV1=v[0], RCV2=v[1], CCVP=v[2]), subs=net(c) + bl(ib), tests=['T1', 'T3', 'X3'], extra=EX if ib else '')); keys.append(('opt', c, ib, '/'.join(v)))
        out = run_jobs(jobs, workers=7)
        print('| CV set | Cff | I_bleed | CV values | X3 overshoot [%] | T1 Vout min / max [V] | T3 Iout peak [A] |'); print('|---|---|---|---|---|---|---|')
        for (nm, c, ib, vv), r in zip(keys, out):
            if r is None: print(f'| {nm} | {c * 1e12:.0f} pF | {ib * 1e3:.0f} mA | {vv} | failed |'); continue
            bad = r['T1']['vout_max_after'] > 40 or r['T1']['vout_min_after'] < 10 or r['X3']['vout_max_after'] > 40
            print(f"| {nm} | {c * 1e12:.0f} pF | {ib * 1e3:.0f} mA | {vv} | {'unstable / nonsense' if bad else format(r['X3']['overshoot_pct'], '.0f')} | {r['T1']['vout_min_after']:.2f} / {r['T1']['vout_max_after']:.2f} | {r['T3']['iout_peak']:.2f} |")
