"""Run the ngspice transient tests T1..T6 for several parameter sets in parallel (through ng_worker.py) and tabulate them.
usage: NGLIB=<libngspice.so> python verify_ng.py "name;CCV1=4.7n;RCV2=47k;..." "name2;..." [--plot out.png]
The first set is the reference.  Env names are those of psu_tb_aw.py (CCV1 RCV2 CCVP CCC1 RCC2 CCCP RSCV RS COUT RPU CATRK).
Works in a temporary directory; needs numpy (and matplotlib for --plot)."""
import os, sys, json, subprocess, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7']

def run_jobs(jobs, workers=6):
    """jobs: list of dicts for ng_worker.py (env, subs, tests, save). Returns the list of metric dicts (None on failure)."""
    tmp = tempfile.mkdtemp(prefix='psu_ng_'); procs = []; out = [None] * len(jobs)
    try:
        for i, j in enumerate(jobs):
            j = dict(j, outdir=f'{tmp}/w{i}'); p = f'{tmp}/job{i}.json'; json.dump(j, open(p, 'w'))
            procs.append((i, p))
        running = []
        def reap(block):
            for k, (i, pr) in list(enumerate(running)):
                if block or pr.poll() is not None:
                    so, se = pr.communicate()
                    try: out[i] = json.loads(so.strip().split('\n')[-1])
                    except Exception: out[i] = None
                    running.pop(k); return True
            return False
        for i, p in procs:
            while len(running) >= workers:
                if not reap(False): running[0][1].wait()
            running.append((i, subprocess.Popen([sys.executable, f'{HERE}/ng_worker.py', p], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=os.environ)))
        while running: reap(True)
        if any(j.get('save') for j in jobs):      # hand the traces over before the temp dir goes
            for i, j in enumerate(jobs):
                if j.get('save'):
                    for n in os.listdir(f'{tmp}/w{i}'):
                        if n.endswith('.npz'): out[i]['_' + n[:2]] = dict(np.load(f'{tmp}/w{i}/{n}'))
        return out
    finally: shutil.rmtree(tmp)

def parse(spec):
    name, *kv = spec.split(';'); return name, dict(x.split('=', 1) for x in kv)

if __name__ == '__main__':
    args = sys.argv[1:]; plot = None
    if '--plot' in args: k = args.index('--plot'); plot = args[k + 1]; args = args[:k] + args[k + 2:]
    sets = [parse(a) for a in args]
    res = run_jobs([dict(env=e, tests=TESTS, save=bool(plot)) for _, e in sets], workers=4)
    rows = [('T1 CV load step 1 -> 10 A, 30 V', 'T1', 'Vout min [V]', 'vout_min_after'), ('', 'T1', 'Vout max [V]', 'vout_max_after'), ('', 'T1', 'settle 1% [ms]', 'settle_1pct_ms'),
            ('T2 CC load step, ISET 5 A', 'T2', 'Iout peak [A]', 'iout_peak'), ('', 'T2', 'time above 5.5 A [us]', 'above_thr_us'),
            ('T3 CV -> CC handover, ISET 5 A', 'T3', 'Iout peak [A]', 'iout_peak'), ('', 'T3', 'time above 5.5 A [us]', 'above_thr_us'), ('', 'T3', 'settle 1% [ms]', 'settle_1pct_ms'),
            ('T4 short at 60 V', 'T4', 'Iout peak [A]', 'iout_peak'), ('', 'T4', 'time above 11 A [us]', 'above_thr_us'),
            ('T5 start-up, VSET step 0 -> 30 V', 'T5', 'Vout max [V]', 'vout_max_after'), ('', 'T5', 'settle 1% [ms]', 'settle_1pct_ms'),
            ('T6 start-up, ramp 3 V/ms', 'T6', 'Vout max [V]', 'vout_max_after'), ('', 'T6', 'settle 1% [ms]', 'settle_1pct_ms'),
            ('T7 no load, VSET +0.2 V at 30 V', 'T7', 'overshoot [%]', 'overshoot_pct'), ('', 'T7', 'settle 1% [ms]', 'settle_1pct_ms')]
    print('| test | quantity | ' + ' | '.join(n for n, _ in sets) + ' |'); print('|---|---|' + '---|' * len(sets))
    for t, k, q, key in rows:
        cells = []
        for r in res: cells.append('fail' if r is None or k not in r else f'{r[k][key]:.3g}')
        print(f'| {t} | {q} | ' + ' | '.join(cells) + ' |')
    if plot:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        fig, axs = plt.subplots(2, 2, figsize=(12, 7))
        for col, (k, key, ttl, lo, hi) in enumerate((('T1', 'vout', 'T1: Vout, load 1 A -> 10 A at 30 V', 3.5, 7.5), ('T3', 'iout', 'T3: Iout, CV -> CC handover, limit 5 A', 3.5, 7.5))):
            for (n, _), r in zip(sets, res):
                if r is None: continue
                d = r['_' + k]; t = d['t'] * 1e3
                for row in (0, 1):
                    m = (t > (3.9 if row else lo)) & (t < (5.5 if row else hi))
                    axs[row, col].plot(t[m], d[key][m], label=n, lw=1.6)
            axs[0, col].set_title(ttl); axs[1, col].set_title('zoom on the first 1.5 ms after the step')
            for row in (0, 1): axs[row, col].set_xlabel('time (ms)'); axs[row, col].set_ylabel('Vout (V)' if key == 'vout' else 'Iout (A)'); axs[row, col].grid(alpha=.4); axs[row, col].legend()
        fig.tight_layout(); fig.savefig(plot, dpi=110)
