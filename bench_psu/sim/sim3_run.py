"""SIM-3 driver. usage: NGLIB=<libngspice.so> python sim3_run.py margins|runs|plots [scratch_dir]
margins: small-signal sampled-data margins (sim3_lib) of the straight Tustin transcription and of the re-tuned PIs -> sim3_margins.json
runs:    ngspice co-simulation of T1 .. T7 for the analog loop and every digital configuration (sim3_cosim.py), in parallel -> sim3_results.json
plots:   SIM3_T*.png, analog against digital, from the traces kept in scratch_dir"""
import os, sys, json, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FS = (50e3, 200e3, 1e6); BITS = (12, 16); TESTS = ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7']

def margins():
    import sim3_lib as L
    out = {}; cases = {k: L.plant_cases(k) for k in ('cv', 'cc')}
    for fs in FS:
        for k in ('cv', 'cc'):
            Kp, Ki = L.ANALOG[k]; L.CFF = 1e-9 if k == 'cv' else 0.0
            m = L.margins_for(k, fs, Kp, Ki, cases[k])
            out[f'straight|{k}|{int(fs)}'] = dict(Kp=Kp, Ki=Ki, pm_min=float(m[:, 1].min()), gm_min=float(m[:, 2].min()), cff=L.CFF)
            for cff in ((1e-9, 0.0) if k == 'cv' else (0.0,)):
                L.CFF = cff; b = L.retune(k, fs, cases[k], tds=(0.0,))
                out[f'retuned|{k}|{int(fs)}|cff{cff:g}'] = None if b is None else dict(fc_min=b[0], Kp=b[1], Ki=b[2], pm_min=b[3], gm_min=b[4], fc_max=b[5])
            L.CFF = 1e-9
        L.CFF = 0.0; b = L.retune('cv', fs, cases['cv'], obj='ki', sched=True)     # CV with the load-current gain schedule, no Cff
        out[f'retuned|cv|{int(fs)}|cff0|sched'] = dict(fc_min=b[0], Kp=b[1], Ki=b[2], pm_min=b[3], gm_min=b[4], fc_max=b[5]); L.CFF = 1e-9
        print('margins', int(fs), flush=True)
    json.dump(out, open(f'{HERE}/sim3_margins.json', 'w'), indent=1); return out

def configs():
    m = json.load(open(f'{HERE}/sim3_margins.json')); C = {'analog': 'analog'}
    for fs in FS:
        v, i = m[f'retuned|cv|{int(fs)}|cff0'], m[f'retuned|cc|{int(fs)}|cff0']
        vs = m[f'retuned|cv|{int(fs)}|cff0|sched']
        for b in BITS: C[f'D{int(fs / 1e3)}k_{b}'] = dict(fs=fs, adc_bits=b, dac_bits=b, Kpv=vs['Kp'], Kiv=vs['Ki'], Kpi=i['Kp'], Kii=i['Ki'], cff=0, sched_cv=True)
        C[f'U{int(fs / 1e3)}k_12'] = dict(fs=fs, adc_bits=12, dac_bits=12, Kpv=v['Kp'], Kiv=v['Ki'], Kpi=i['Kp'], Kii=i['Ki'], cff=0)   # same without the schedule
    for fs in (200e3, 1e6):   # the analog PIs transcribed with Tustin, board as built (Cff 1 nF)
        Kpv, Kiv = __import__('sim3_lib').ANALOG['cv']; Kpi, Kii = __import__('sim3_lib').ANALOG['cc']
        C[f'S{int(fs / 1e3)}k_12'] = dict(fs=fs, adc_bits=12, dac_bits=12, Kpv=Kpv, Kiv=Kiv, Kpi=Kpi, Kii=Kii, cff=1e-9)
    return C

def runs(scratch):
    C = configs(); jobs = []
    for name, cfg in C.items():
        for t in TESTS: jobs.append((name, t, cfg))
    tmp = tempfile.mkdtemp(prefix='s3job_'); res = {}; running = []
    def start(name, t, cfg):
        out = f'{scratch}/{name}'; os.makedirs(out, exist_ok=True); p = f'{tmp}/{name}_{t}.json'
        json.dump(dict(name=name, test=t, cfg=cfg, outdir=out), open(p, 'w'))
        return (name, t, subprocess.Popen([sys.executable, f'{HERE}/sim3_cosim.py', p], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=os.environ))
    def reap(block):
        for k, (n, t, pr) in enumerate(running):
            if block or pr.poll() is not None:
                so, se = pr.communicate()
                try: res[f'{n}|{t}'] = json.loads(so.strip().split('\n')[-1])
                except Exception: res[f'{n}|{t}'] = dict(failed=True, err=(se or so)[-300:])
                running.pop(k); print(n, t, res[f'{n}|{t}'], flush=True); return True
        return False
    import time
    for j in jobs:
        while len(running) >= 6:
            if not reap(False): time.sleep(0.5)
        running.append(start(*j))
    while running:
        if not reap(False): time.sleep(0.5)
    json.dump(dict(configs=C, results=res), open(f'{HERE}/sim3_results.json', 'w'), indent=1)

if __name__ == '__main__':
    if sys.argv[1] == 'margins': margins()
    elif sys.argv[1] == 'runs': runs(sys.argv[2])
