"""Choose C1, R2, Cp of the CV and CC integrators (R1 = 10k fixed) from E12 / E24 values.
Stage 1 screens every combination on the margins (vectorised); stage 2 computes the closed-loop step response (ITAE) of the survivors.
Constraints (spec grid, 60 cases): PM >= 50 deg and GM >= 10 dB.  Objective: worst-case ITAE over the spec grid; light-load PM >= EXT_PM is an extra constraint (CV only).
usage: [EXT_PM=45 T_SETTLE_MS=10 TAG=B] python optimise.py [cv|cc]    (numpy, scipy)    prints the top candidates, writes optimise_<kind>_<TAG>.json"""
import os, sys, json, time
import numpy as np
np.seterr(all='ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl

E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]
def series(base, decades): return sorted(b * 10 ** d for d in decades for b in base)
C1S = [c * 1e-9 for c in series(E12, (-1, 0, 1))] + [100e-9]               # 100 pF .. 100 nF
CPS = [0.0] + [c * 1e-12 for c in series(E12, (1, 2))] + [1e-9]            # none, 10 pF .. 1 nF
# R2 <= 100k (R2/R1 <= 10): a larger proportional gain only buys speed in the linear model, but it multiplies noise and offset and
# drives the op-amp into its clamps on every large step, which the linear model cannot see.
R2S = {'cv': [r for r in series(E24, (2, 3, 4)) if r <= 1e5], 'cc': [r for r in series(E24, (1, 2, 3, 4)) if r <= 1e5]}
FS = np.logspace(0, 6.5, 450); SS = 2j * np.pi * FS

SCREEN = [(g, r, c) for g in (2, 20, 60) for r in (3, 30, 6000) for c in (100e-6, 220e-6)] + [(g, r, 220e-6) for g, r, _ in cl.EXT_CASES[::2]]
def screen(kind):
    cases = np.array(SCREEN); ng = len(SCREEN)
    gm, RL, CO = (cases[:, k].reshape(1, ng, 1) for k in range(3))
    R2 = np.array(R2S[kind]).reshape(-1, 1, 1); out = []
    t0 = time.time()
    for C1 in C1S:
        for Cp in CPS:
            L = cl.L_freq(SS.reshape(1, 1, -1), kind, C1, R2, Cp, gm, RL, CO)
            pm, gmd, fc = cl.margins_fast(FS, L)
            nspec = len(SCREEN) - 4
            for i, r2 in enumerate(R2S[kind]):
                out.append((C1, r2, Cp, np.nanmin(pm[i, :nspec]) if not np.isnan(pm[i, :nspec]).all() else -1, gmd[i, :nspec].min(),
                            np.nanmin(pm[i, nspec:]) if not np.isnan(pm[i, nspec:]).all() else -1, fc[i, :nspec].min(), fc[i, :nspec].max()))
    print(kind, 'screened', len(out), 'in', round(time.time() - t0), 's', file=sys.stderr)
    return np.array(out)

EXT_PM = float(os.environ.get('EXT_PM', 0))   # light-load phase margin required on top of the spec grid (0 = spec grid only; the report uses 45 as variant B)
T_SETTLE_MAX = float(os.environ.get('T_SETTLE_MS', 5)) * 1e-3   # the closed-loop step must be inside +-1 % within this time on the spec grid (guards against slow integrator tails)
TAG = os.environ.get('TAG', 'A')
PM_MIN = float(os.environ.get('PM_MIN', 50)); GM_MIN = float(os.environ.get('GM_MIN', 10))   # spec: 50 deg, 10 dB; variant R (robust, leaves room for tolerances): 55 deg, 15 dB

def settle_s(y, t=cl.TGRID, band=0.01):
    bad = np.where(np.abs(y - 1) > band)[0]
    return 0.0 if len(bad) == 0 else (np.inf if bad[-1] == len(t) - 1 else float(t[bad[-1] + 1]))

def evaluate(kind, C1, R2, Cp, cases, margins=True):
    """margins (fine grid) and step response for one candidate over a list of (gm, RL, Cout).
    columns: fc [Hz], PM [deg], GM [dB], ITAE [ms^2], overshoot [%], settle 1% [ms]"""
    f = np.logspace(0, 7, 3000); s = 2j * np.pi * f
    res = []
    for g, r, c in cases:
        fc = pm = gmd = np.nan
        if margins: fc, pm, gmd, _ = cl.margins(f, cl.L_freq(s, kind, C1, R2, Cp, g, r, c))
        n, d = cl.L_poly(kind, C1, R2, Cp, g, r, c); itae, y = cl.step_itae(n, d)
        if y is None: res.append((fc, pm, gmd, np.inf, np.nan, np.inf)); continue
        res.append((fc, pm, gmd, itae * 1e6, 100 * (y.max() - 1), settle_s(y) * 1e3))
    return np.array(res)

def summary(kind, C1, R2, Cp, spec, ext):
    A = evaluate(kind, C1, R2, Cp, spec + ext)
    sp_, ex_ = A[:len(spec)], A[len(spec):]
    return dict(kind=kind, C1_nF=C1 * 1e9, R2_ohm=R2, Cp_pF=Cp * 1e12, spec_PM_min=float(np.nanmin(sp_[:, 1])), spec_GM_min=float(np.nanmin(sp_[:, 2])),
                spec_fc_min=float(np.nanmin(sp_[:, 0])), spec_fc_max=float(np.nanmax(sp_[:, 0])), ext_PM_min=float(np.nanmin(ex_[:, 1])),
                itae_worst_ms2=float(A[:, 3].max()), itae_spec_worst=float(sp_[:, 3].max()), itae_ext_worst=float(ex_[:, 3].max()),
                itae_mean=float(A[:, 3].mean()), overshoot_max_pct=float(np.nanmax(A[:, 4])), settle_worst_ms=float(A[:, 5].max()))

if __name__ == '__main__':
    kinds = sys.argv[1:] or ['cv', 'cc']
    for kind in kinds:
        cache = os.environ.get('SCREEN_CACHE')       # optional: reuse the screening result between runs
        if cache and os.path.exists(f'{cache}/screen_{kind}.npy'): S = np.load(f'{cache}/screen_{kind}.npy')
        else:
            S = screen(kind)
            if cache: np.save(f'{cache}/screen_{kind}.npy', S)
        ok = (S[:, 3] >= PM_MIN) & (S[:, 4] >= GM_MIN)
        print(f'{kind}: {len(S)} combinations, {ok.sum()} meet PM>={PM_MIN} and GM>={GM_MIN} on the screening cases')
        print(f'  (light-load PM floor {EXT_PM}) best light-load PM among them: {S[ok, 5].max():.1f} deg; median {np.median(S[ok, 5]):.1f}')
        if kind == 'cv': ok &= S[:, 5] >= EXT_PM
        cand = S[ok]
        if len(cand) > 3000:   # shortcut: rank by the crossover in the slowest corner, keep the fastest 3000 (ITAE falls with bandwidth while PM >= 50); revisit if the optimum sits at the cut
            cand = cand[np.argsort(-cand[:, 6])[:3000]]
        print(f'  {len(cand)} candidates go to the step-response stage')
        scr = SCREEN[:-4]          # spec-grid corners; the 4 light-load cases only enter through the PM constraint
        t0 = time.time(); scored = []
        for r in cand:
            A = evaluate(kind, r[0], r[1], r[2], scr, margins=False)
            if not np.isfinite(A[:, 3]).all() or A[:, 5].max() > T_SETTLE_MAX * 1e3: continue
            scored.append((A[:, 3].max(), r))
        scored.sort(key=lambda x: x[0]); print(f'  step stage {time.time() - t0:.0f} s, {len(scored)} stable and settled')
        spec = cl.grid_cases(); ext = cl.EXT_CASES; final = []
        for w, r in scored[:60]:
            sm = summary(kind, r[0], r[1], r[2], spec, ext)
            if sm['spec_PM_min'] >= PM_MIN and sm['spec_GM_min'] >= GM_MIN and (kind == 'cc' or sm['ext_PM_min'] >= EXT_PM): final.append(sm)
        final.sort(key=lambda x: x['itae_spec_worst'])
        cur = cl.CURRENT[kind]; now = summary(kind, cur['C1'], cur['R2'], cur['Cp'], spec, ext)
        print('current:', json.dumps({k: round(v, 3) for k, v in now.items() if k != 'kind'}))
        for sm in final[:5]: print('cand:', json.dumps({k: round(v, 3) for k, v in sm.items() if k != 'kind'}))
        json.dump(dict(current=now, top=final[:5]), open(os.path.join(HERE, f'optimise_{kind}_{TAG}.json'), 'w'), indent=1)
