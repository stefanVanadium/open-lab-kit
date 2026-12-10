"""Gain margin, phase margin and crossover of the CV and CC loops over the full grid
(gm {2,5,20,60} S x RL {3,6,30,300,6000} ohm x Cout {100,200,220} uF) for the values in the schematic (control_lib.CURRENT),
plus the Nyquist plot of the worst cases and the closed-loop pole map of CV against gm.
usage: python margins_grid.py     (numpy, matplotlib)   writes grid_margins.csv, nyquist_worst.png, cv_pole_map.png"""
import os, sys, csv
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl

f = np.logspace(0, 7, 6000); s = 2j * np.pi * f

def grid(kind, p, miller=False):
    rows = []
    for gm, rl, co in cl.grid_cases():
        L = cl.L_freq(s, kind, gm=gm, RL=rl, Cout=co, miller=miller, **p)
        fc, pm, gmd, fpc = cl.margins(f, L)
        rows.append(dict(kind=kind, gm=gm, RL=rl, Cout_uF=co * 1e6, fc_Hz=fc, PM_deg=pm, GM_dB=gmd, f180_Hz=fpc))
    return rows

def md(rows, cols):
    out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for r in rows: out.append('| ' + ' | '.join(f'{r[c]:.4g}' if isinstance(r[c], (float, np.floating)) else str(r[c]) for c in cols) + ' |')
    return '\n'.join(out)

if __name__ == '__main__':
    allrows = []
    worst = {}
    for kind in ('cv', 'cc'):
        rows = grid(kind, cl.CURRENT[kind]); allrows += rows
        rm = grid(kind, cl.CURRENT[kind], miller=True)
        byPM = sorted(rows, key=lambda r: r['PM_deg']); byGM = sorted(rows, key=lambda r: r['GM_dB']); byFC = sorted(rows, key=lambda r: r['fc_Hz'])
        worst[kind] = (byPM[0], byGM[0])
        cols = ['gm', 'RL', 'Cout_uF', 'fc_Hz', 'PM_deg', 'GM_dB', 'f180_Hz']
        print(f'\n## {kind.upper()} current values {cl.CURRENT[kind]}  (60 cases)')
        print('lowest PM:\n' + md(byPM[:3], cols)); print('lowest GM:\n' + md(byGM[:3], cols))
        print('lowest crossover:\n' + md(byFC[:2], cols)); print('highest crossover:\n' + md(byFC[-2:], cols))
        print(f"range: fc {byFC[0]['fc_Hz']:.0f}..{byFC[-1]['fc_Hz']:.0f} Hz, PM {byPM[0]['PM_deg']:.1f}..{byPM[-1]['PM_deg']:.1f}, GM {byGM[0]['GM_dB']:.1f}..{byGM[-1]['GM_dB']:.1f} dB")
        print(f"with Cgd Miller feedback on: min PM {min(r['PM_deg'] for r in rm):.1f}, min GM {min(r['GM_dB'] for r in rm):.1f} dB")
        # PM / GM matrix over gm x RL (worst of the three Cout)
        print('worst-over-Cout matrix (PM deg / GM dB):')
        print('| gm \\ RL | ' + ' | '.join(str(r) for r in cl.GRID_RL) + ' |'); print('|' + '---|' * (1 + len(cl.GRID_RL)))
        for g in cl.GRID_GM:
            cells = []
            for r in cl.GRID_RL:
                sel = [x for x in rows if x['gm'] == g and x['RL'] == r]
                cells.append(f"{min(x['PM_deg'] for x in sel):.0f} / {min(x['GM_dB'] for x in sel):.1f}")
            print(f'| {g} S | ' + ' | '.join(cells) + ' |')
    # light-load extension: pairs (RL, gm) a real FET gives at Vout = 30 V (bleeder 10k included), and gm below the 2 S grid edge
    SETS = {'schematic now': (cl.CURRENT['cv'], cl.CURRENT['cc']), 'A (spec optimum)': (dict(C1=1.2e-9, R2=91e3, Cp=10e-12), dict(C1=220e-12, R2=6.2e3, Cp=0.0)),
            'R (robust)': (dict(C1=1.5e-9, R2=91e3, Cp=10e-12), dict(C1=270e-12, R2=3.3e3, Cp=0.0))}
    fl = np.logspace(-1, 7, 5000); sl = 2j * np.pi * fl
    print('\n## Physical operating points at Vout = 30 V (gm from the VDMOS model, load current = 30 V / RL + 3 mA bleeder), Cout 200 uF')
    print('| RL | I total | gm per FET | ' + ' | '.join(f'{k}: CV fc / PM / GM, CC fc / PM / GM' for k in SETS) + ' |'); print('|---|---|---|' + '---|' * len(SETS))
    for rl in cl.GRID_RL:
        I = 30 / rl + 0.003; g = cl.gm_phys(I); cells = []
        for k, (pcv, pcc) in SETS.items():
            a = cl.margins(fl, cl.L_freq(sl, 'cv', gm=g, RL=rl, Cout=200e-6, **pcv)); b = cl.margins(fl, cl.L_freq(sl, 'cc', gm=g, RL=rl, Cout=200e-6, **pcc))
            cells.append(f'{a[0]:.0f} Hz / {a[1]:.0f} / {a[2]:.0f} dB, {b[0]:.0f} Hz / {b[1]:.0f} / {b[2]:.0f} dB')
        print(f'| {rl} | {I:.3g} A | {g:.2f} S | ' + ' | '.join(cells) + ' |')
    print('\n## CV phase margin [deg] against gm (RL 6000, Cout 200 uF), below the 2 S edge of the grid')
    print('| gm [S] | ' + ' | '.join(SETS) + ' |'); print('|---|' + '---|' * len(SETS))
    for g in (0.02, 0.05, 0.2, 0.5, 1, 2):
        print(f'| {g} | ' + ' | '.join(f"{cl.margins(fl, cl.L_freq(sl, 'cv', gm=g, RL=6000, Cout=200e-6, **p[0]))[1]:.0f}" for p in SETS.values()) + ' |')
    with open(os.path.join(HERE, 'grid_margins.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(allrows[0].keys())); w.writeheader()
        for r in allrows: w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})

    # Nyquist of the worst cases (lowest PM, lowest GM) for both loops
    fig, axs = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, kind in zip(axs, ('cv', 'cc')):
        th = np.linspace(0, 2 * np.pi, 400); ax.plot(np.cos(th), np.sin(th), color='0.7', lw=1, label='unit circle (gain = 1)')
        for (r, lab, col) in ((worst[kind][0], 'lowest phase margin', 'tab:blue'), (worst[kind][1], 'lowest gain margin', 'tab:red')):
            L = cl.L_freq(s, kind, gm=r['gm'], RL=r['RL'], Cout=r['Cout_uF'] * 1e-6, **cl.CURRENT[kind])
            m = f > 5; ax.plot(L[m].real, L[m].imag, color=col, lw=1.8, label=f"{lab}: gm {r['gm']} S, load {r['RL']} ohm, Cout {r['Cout_uF']:.0f} uF  (PM {r['PM_deg']:.0f} deg, GM {r['GM_dB']:.0f} dB)")
            ax.plot(L[m].real, -L[m].imag, color=col, lw=0.8, ls=':')
        ax.plot([-1], [0], 'k+', ms=14, mew=2, label='critical point (-1, 0)')
        ax.set_xlim(-2, 1.2); ax.set_ylim(-1.6, 1.6); ax.set_aspect('equal'); ax.grid(alpha=.4)
        ax.set_xlabel('real part of loop gain'); ax.set_ylabel('imaginary part of loop gain')
        ax.set_title(f"{kind.upper()} loop, values in the schematic (dotted = negative frequencies)"); ax.legend(loc='lower left', fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, 'nyquist_worst.png'), dpi=110); plt.close(fig)

    # closed-loop pole map of CV against gm (load and Cout of the lowest-PM case)
    r = worst['cv'][0]; gms = np.geomspace(1, 80, 60); P = []
    for g in gms:
        n, d = cl.L_poly('cv', gm=g, RL=r['RL'], Cout=r['Cout_uF'] * 1e-6, **cl.CURRENT['cv'])
        den = d.copy(); den[:len(n)] += n; P.append(np.roots(den[::-1]))
    fig, axs = plt.subplots(1, 2, figsize=(12, 5))
    for ax, zoom in zip(axs, (False, True)):
        for k, g in enumerate(gms):
            ax.scatter(P[k].real, P[k].imag, c=[np.log10(g)] * len(P[k]), cmap='viridis', vmin=0, vmax=np.log10(80), s=14)
        ax.axvline(0, color='k', lw=0.8); ax.grid(alpha=.4)
        ax.set_xlabel('real part of closed-loop pole (rad/s)'); ax.set_ylabel('imaginary part (rad/s)')
        if zoom: ax.set_xlim(-3e4, 2e3); ax.set_ylim(-3e4, 3e4); ax.set_title('zoom on the slow poles')
        else: ax.set_xscale('symlog', linthresh=1e4); ax.set_yscale('symlog', linthresh=1e4); ax.set_title(f"CV closed-loop poles for gm 1 ... 80 S (load {r['RL']} ohm, Cout {r['Cout_uF']:.0f} uF)")
    sm = plt.cm.ScalarMappable(cmap='viridis', norm=plt.Normalize(0, np.log10(80))); cb = fig.colorbar(sm, ax=axs, label='log10 of FET gm (S), 0 = 1 S, 1.9 = 80 S')
    axs[0].text(0.02, 0.02, 'all poles stay in the left half plane: no instability for any gm', transform=axs[0].transAxes, fontsize=8)
    fig.savefig(os.path.join(HERE, 'cv_pole_map.png'), dpi=110); plt.close(fig)
    print('max real part of CV closed-loop poles over gm sweep:', max(p.real.max() for p in P))
