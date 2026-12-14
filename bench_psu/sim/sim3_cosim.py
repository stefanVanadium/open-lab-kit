"""SIM-3 ngspice co-simulation: the analog CV / CC integrators of psu_tb_aw.py are replaced by a firmware model (python) that samples V_SENSE / I_SENSE / OUT_N,
quantises them, runs two Tustin PIs with min() selection and anti-windup, and drives the gate-drive node through a DAC.  The plant is the unchanged ngspice netlist
(psu_tb_aw.COMMON: LM5177 behavioural, 2 x IPP075N15N3 VDMOS, 200 uF, sense filters, diode-OR, bleeder, Cff when CFF != 0).
Mechanism: ngspice external voltage source (ngSpice_Init_Sync) for the DAC node, SendData callback for the plant signals; samples are interpolated to the exact sample instants.
Timing: sample at t_k = k Ts, result applied at t_k + Ts (one-sample compute delay), held (ZOH), then DAC settling (RC, tau 0.2 us) and the op-amp stage pole (RC 24 ns).
usage: NGLIB=<libngspice.so> python sim3_cosim.py job.json     job = {"name", "test", "cfg": {...} | "analog", "outdir"}   prints one JSON line of metrics, writes <outdir>/<name>_<test>.npz"""
import os, sys, json, bisect, ctypes, importlib.util
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
GAIN_BUF = 1.5; VFS = 3.3; UMAX = GAIN_BUF * VFS; RSER = 100.0; RDAC, CDAC = 100.0, 2e-9; RBW, CBW = 1e3, 23.9e-12   # tau DAC 0.2 us, op-amp stage pole 6.7 MHz (same constants as sim3_lib.py)

# the tests of SIM-1 with a VSET ramp in front where the original starts in regulation (as in X4 of ng_worker.py), the event time ev [ms] moves by +10 ms (T1 .. T3) and +20 ms (T4)
TESTS3 = {
 'T1': dict(vset=[(0, 0), (2, 0), (12, 30)], iset=[(0, 10)], rl=[(0, 30), (14, 30), (14.001, 3), (17, 3), (17.001, 30)], tend=20, ev=14.0),
 'T2': dict(vset=[(0, 0), (2, 0), (12, 30)], iset=[(0, 5)], rl=[(0, 3), (14, 3), (14.001, 1.5), (17, 1.5), (17.001, 3)], tend=20, ev=14.0),
 'T3': dict(vset=[(0, 0), (2, 0), (12, 30)], iset=[(0, 5)], rl=[(0, 30), (14, 30), (14.001, 3), (17, 3), (17.001, 30)], tend=20, ev=14.0),
 'T4': dict(vset=[(0, 0), (2, 0), (22, 60)], iset=[(0, 10)], rl=[(0, 60), (24, 60), (24.001, 0.01), (32, 0.01), (32.001, 60)], tend=36, ev=24.0),
 'T5': dict(vset=[(0, 0), (2, 0), (2.001, 30)], iset=[(0, 10)], rl=[(0, 30)], tend=8, ev=2.001),
 'T6': dict(vset=[(0, 0), (2, 0), (12, 30)], iset=[(0, 10)], rl=[(0, 30)], tend=16, ev=12.0),
 'T7': dict(vset=[(0, 0), (2, 0), (12, 30), (30, 30), (30.001, 30.2)], iset=[(0, 10)], rl=[(0, 6000)], tend=100, ev=30.001),
}
REMOVE = {'Rcv1', 'Ccv1', 'Rcv2', 'Ccv2', 'Xcv', 'Rcvs', 'Dxcl', 'Rcc1', 'Ccc1', 'Rcc2', 'Ccc2', 'Xcc', 'Rccs', 'Dcch', 'Dccl', 'Dcc', 'Dfz', 'Rfz'}

def load_tb():
    spec = importlib.util.spec_from_file_location('psu_tb_aw', f'{HERE}/psu_tb_aw.py'); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb); return tb

def pwl(pts): return 'PWL(' + ' '.join(f'{t}m {v}' for t, v in pts) + ')'

def metrics(test, t, vout, iout, isf, ev):
    tm = t * 1e3; m = {}
    win = lambda a, b: (tm >= a) & (tm < b)
    def settle(x, fin, tol, a, b):   # time [us] from ev until x stays inside fin +- tol until b; nan if not settled
        w = win(a, b); bad = np.where(np.abs(x[w] - fin) > tol)[0]
        if len(bad) == 0: return 0.0
        if bad[-1] >= w.sum() - 1: return float('nan')
        return float((tm[w][bad[-1] + 1] - ev) * 1e3)
    def above(x, thr, a, b):
        w = win(a, b)[1:]; return float(np.sum(np.diff(t)[w & (x[1:] > thr)]) * 1e6)
    if test == 'T1':
        w = win(ev, ev + 3); m.update(vmin=float(vout[w].min()), vmax=float(vout[w].max()), settle_us=settle(vout, 30, 0.3, ev, ev + 3), pp_before_mV=float(1e3 * np.ptp(vout[win(ev - 1, ev)])))
    elif test in ('T2', 'T3'):
        w = win(ev, ev + 3); m.update(ipeak=float(iout[w].max()), above_5p5_us=above(iout, 5.5, ev, ev + 3))
        if test == 'T3': m['settle_us'] = settle(iout, 5, 0.05, ev, ev + 3)
    elif test == 'T4':
        w = win(ev, ev + 8); m.update(ipeak=float(iout[w].max()), above_11_us=above(iout, 11, ev, ev + 8), isf_max=float(isf[w].max()), ocp_trip=bool(isf[w].max() > 2.755))
    elif test == 'T5': m.update(vmax=float(vout[win(ev, 8)].max()), settle_us=settle(vout, 30, 0.3, ev, 8))
    elif test == 'T6': m.update(vmax=float(vout[win(2, 16)].max()), settle_us=settle(vout, 30, 0.3, 12, 16))
    elif test == 'T7':
        pre = float(np.mean(vout[win(29.5, 30)])); end = float(np.mean(vout[win(95, 100)])); vm = float(vout[win(30, 100)].max())
        m.update(vmax=vm, overshoot_pct=100 * (vm - end) / (end - pre), pp_noload_mV=float(1e3 * np.ptp(vout[win(90, 100)])))
    m['t_end_ms'] = float(tm[-1]); return m

# ---------------------------------------------------------------- analog baseline
def run_analog(test, outdir):
    tb = load_tb(); tb.HERE = outdir; tb.OUT = outdir
    import shutil; shutil.copy(f'{HERE}/ng.py', outdir)
    T = TESTS3[test]; R = tb.run('S3_' + test, T)
    return R['t'], R['vout'], R['iout'], R['isf'], R['pg'], R['cvo']

# ---------------------------------------------------------------- firmware model
class Firmware:
    def __init__(s, cfg, T):
        s.fs = cfg['fs']; s.Ts = 1 / s.fs; s.adc_lsb = VFS / 2 ** cfg['adc_bits']; s.adc_max = 2 ** cfg['adc_bits'] - 1; s.dac_n = 2 ** cfg['dac_bits'] - 1
        s.sf = 100.0; s.g = cfg; s.T = T; s.Iv = s.Ii = 0.0; s.evp = s.eip = 0.0; s.times = [0.0]; s.vals = [0.0]; s.k = 0; s.log = []
    def q(s, v): return float(np.clip(np.round(v / s.adc_lsb), 0, s.adc_max) * s.adc_lsb)
    def ref(s, pts, t): return float(np.interp(t * 1e3, [a for a, _ in pts], [b for _, b in pts]))
    def sample(s, tk, y):
        c = s.g; Ts = s.Ts
        yv, yi = s.q(y['vsense']), s.q(y['isense']); vds = s.q(y['outn'] / 63.0 * VFS) / VFS * 63.0       # OUT_N through a 63 V : 3.3 V divider for the foldback
        vref = s.ref(s.T['vset'], tk) / 24; fold = max(0.0, (vds - 12.6) / 6.75); iref = 0.25 * max(0.0, s.ref(s.T['iset'], tk) - fold)
        ev, ei = vref - yv, iref - yi
        kpv, kiv = c['Kpv'], c['Kiv']
        if c.get('sched_cv'):      # CV gains x gm(10 A) / gm(measured FET current), low-passed with 1 ms; same table as sim3_lib.sched_scale
            import sim3_lib as L
            s.sf += (L.sched_scale(yi / 0.25 + 0.023) - s.sf) * (1 - np.exp(-Ts / 1e-3)); kpv, kiv = kpv * s.sf, kiv * s.sf
        s.Iv += kiv * Ts / 2 * (ev + s.evp); s.Ii += c['Kii'] * Ts / 2 * (ei + s.eip); s.evp, s.eip = ev, ei
        ucv, ucc = kpv * ev + s.Iv, c['Kpi'] * ei + s.Ii
        u = min(ucv, ucc, UMAX); u = max(u, 0.0)
        # anti-windup: an integrator whose output is more than 0.3 V above the selected one (or beyond the DAC range) is pulled back to that value (the analog Dxcl clamp does the same)
        if ucv > u + 0.3: s.Iv = u + 0.3 - kpv * ev
        if ucc > u + 0.3: s.Ii = u + 0.3 - c['Kpi'] * ei
        if ucv < 0: s.Iv = -kpv * ev
        if ucc < 0: s.Ii = -c['Kpi'] * ei
        code = int(round(np.clip(u / GAIN_BUF, 0, VFS) / VFS * s.dac_n)); ug = code / s.dac_n * VFS * GAIN_BUF
        s.times.append(tk + Ts); s.vals.append(ug)      # one-sample compute delay
    def vdac(s, t): return s.vals[bisect.bisect_right(s.times, t) - 1]

def run_digital(test, cfg, outdir):
    tb = load_tb(); T = TESTS3[test]; Ts = 1 / cfg['fs']; tmax = min(0.5e-6, Ts / 4)
    keep = [l for l in tb.COMMON.split('\n') if (l.split() or [''])[0] not in REMOVE]
    stage = f'''
Vdac dacin 0 dc 0 external
Rdac dacin dacf {RDAC}
Cdac dacf 0 {CDAC}
Rbw dacf dacg {RBW}
Cbw dacg 0 {CBW}
Ebuf bufo 0 dacg 0 1
Rser bufo cvout {RSER}
Vset vset 0 {pwl([(a, b / 24) for a, b in T['vset']])}
Vrl rl 0 {pwl(T['rl'])}
.options reltol=1e-3 abstol=1n vntol=1u method=gear itl4=100 itl1=1000 itl2=1000 gmin=1e-11
.save v(vpre) v(outn) v(sh) v(isf) v(passg) v(cvout) v(vsense) v(isense)
.tran {tmax} {T['tend']}m 0 {tmax}
.end
'''
    net = ('* sim3 digital\n' + '\n'.join(keep) + stage).split('\n')
    ng = ctypes.CDLL(os.environ['NGLIB']); fw = Firmware(cfg, T)
    class VecValue(ctypes.Structure): _fields_ = [('name', ctypes.c_char_p), ('creal', ctypes.c_double), ('cimag', ctypes.c_double), ('is_scale', ctypes.c_bool), ('is_complex', ctypes.c_bool)]
    class VecValuesAll(ctypes.Structure): _fields_ = [('veccount', ctypes.c_int), ('vecindex', ctypes.c_int), ('vecsa', ctypes.POINTER(ctypes.POINTER(VecValue)))]
    P = ctypes.POINTER; dbl = ctypes.c_double; vp = ctypes.c_void_p
    SC = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, vp); CE = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, vp)
    SD = ctypes.CFUNCTYPE(ctypes.c_int, P(VecValuesAll), ctypes.c_int, ctypes.c_int, vp); SI = ctypes.CFUNCTYPE(ctypes.c_int, vp, ctypes.c_int, vp); BG = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, vp)
    VS = ctypes.CFUNCTYPE(ctypes.c_int, P(dbl), dbl, ctypes.c_char_p, ctypes.c_int, vp); SY = ctypes.CFUNCTYPE(ctypes.c_int, dbl, P(dbl), dbl, ctypes.c_int, ctypes.c_int, ctypes.c_int, vp)
    log = []; rows = []; st = dict(names=None, prev=None, nextk=0)
    def sc(s, i, p): log.append(s.decode(errors='replace')); return 0
    def ce(a, b, c, i, p): return 0
    def si(pi, i, p): return 0
    def bg(a, i, p): return 0
    def sd(pv, n, i, p):
        v = pv.contents; r = [v.vecsa[k].contents.creal for k in range(v.veccount)]
        if st['names'] is None:
            st['names'] = [v.vecsa[k].contents.name.decode().lower() for k in range(v.veccount)]
            st['ix'] = {n_: k for k, n_ in enumerate(st['names'])}; st['tcol'] = [k for k, n_ in enumerate(st['names']) if n_ == 'time'][0]
        ix = st['ix']; t = r[st['tcol']]; pr = st['prev']
        while pr is not None and st['nextk'] * fw.Ts <= t:
            tk = st['nextk'] * fw.Ts; f = (tk - pr[0]) / (t - pr[0]) if t > pr[0] else 1.0
            y = {n_: pr[1][ix[n_]] + f * (r[ix[n_]] - pr[1][ix[n_]]) for n_ in ('vsense', 'isense', 'outn')}
            fw.sample(tk, y); st['nextk'] += 1
        if pr is None: fw.sample(0.0, {n_: r[ix[n_]] for n_ in ('vsense', 'isense', 'outn')}); st['nextk'] = 1
        st['prev'] = (t, r); rows.append(r); return 0
    def vs(val, t, name, i, p): val[0] = fw.vdac(t); return 0
    def isr(val, t, name, i, p): val[0] = 0.0; return 0
    def sy(t, dt, old, redo, loc, i, p): return 0
    cbs = [SC(sc), SC(sc), CE(ce), SD(sd), SI(si), BG(bg)]
    ng.ngSpice_Init(*cbs, None); ext = [VS(vs), VS(isr), SY(sy)]; ng.ngSpice_Init_Sync(ext[0], ext[1], ext[2], None, None)
    arr = (ctypes.c_char_p * (len(net) + 1))(*[x.encode() for x in net], None); ng.ngSpice_Circ(arr); ng.ngSpice_Command(b'run')
    if os.environ.get('S3DEBUG'): print('\n'.join(log[-40:]), file=sys.stderr)
    if not rows: raise RuntimeError('no data: ' + ' | '.join(l for l in log if 'rror' in l or 'ail' in l)[:500])
    D = np.array(rows); ix = st['ix']; col = lambda n_: D[:, ix[n_]]
    vpre, outn, sh = col('vpre'), col('outn'), col('sh')
    return col('time'), vpre - outn, sh / 0.005, col('isf'), col('passg'), col('cvout'), fw

def main(job):
    os.makedirs(job['outdir'], exist_ok=True); test = job['test']; ev = TESTS3[test]['ev']
    if job['cfg'] == 'analog': t, vout, iout, isf, pg, cvo = run_analog(test, job['outdir']); extra = {}
    else:
        t, vout, iout, isf, pg, cvo, fw = run_digital(test, job['cfg'], job['outdir'])
        extra = dict(n_samples=fw.k, dac_codes_used=len(set(fw.vals)))
    np.savez_compressed(f"{job['outdir']}/{job['name']}_{test}.npz", t=t, vout=vout, iout=iout, isf=isf, pg=pg, cvo=cvo)
    m = metrics(test, t, vout, iout, isf, ev); m.update(extra); m['complete'] = bool(m['t_end_ms'] >= TESTS3[test]['tend'] - 0.01)
    print(json.dumps(m))

if __name__ == '__main__':
    job = json.load(open(sys.argv[1]))
    if job['cfg'] != 'analog':
        os.environ.setdefault('CFF', str(job['cfg'].get('cff', 0)))
    elif 'env' in job: os.environ.update(job['env'])
    main(job)
