"""SIM-2: analog front-end (protection divider / shunts, ADG1408 mux, OPA2188 gain + buffer).

Uses the TI PSpice OPAx188 macro-model (models/OPAx188.LIB, SBOMAO2C, 2022)
in ngspice compatibility mode (ng.py sets ngbehavior=ps). ADG1408 is
behavioural: Ron = 5 Ohm (4-6 Ohm typ at +/-12 V), leakage injected as a
current source for the sensitivity tests. Relay contacts 20 mOhm, shunts /
divider / mux Ron / feedback values mirror protection.kicad_sch.

Tests:
  A1 DC transfer all ranges (and the two schematic bugs: COM floating,
     MA_4M not on the mux)
  A2 small-signal bandwidth of every gain tap (OPA2188 GBW 2 MHz)
  A3 large-signal 100 kHz full-scale sine (slew limit 0.8 V/us)
  A4 step settling to 0.1 % and 0.01 %
  A5 static error from OPA input bias current and ADG1408 leakage
Usage: python3 afe_tb.py   (writes results_afe.json + A*.png here; raw files in $OUT)
"""
import json, os, re, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', '/tmp/opencode/mm_sim')
os.makedirs(OUT, exist_ok=True)
NG = os.path.join(HERE, 'ng.py')
NGLIB = os.environ.get('NGLIB', '/usr/lib64/libngspice.so.0')
LIB = os.path.join(HERE, 'models', 'OPAx188.LIB')

R_TOP = 10e6
R_BOT_300 = 84.5e3
R_BOT_20 = 1.43e6
MUX_RON = 5.0
RP = 1e3
RG = 1e3
R_SH_10A = 0.01
R_SH_MA = 0.1
R_SH_4M = 10.0
RX = dict(g1='1m', g10='9.09k', g101='100k', g25='24k', g629='61.9k')


def netlist(mode, drive=0.0, fixed4=True, tie=1e-3, leak=0.0, rf=None,
            analysis='op', ac_or_freq='', sine_amp=0.0, step_amp=0.0):
    """mode: 300v, 20v, 2v, 200mv, 10a, 400ma, 4ma or 'gain' (no front end)."""
    if mode in ('300v', '20v', '2v', '200mv'):
        bottom = R_BOT_300 if mode == '300v' else R_BOT_20
        rf_map = {'300v': '1m', '20v': '1m', '2v': '9.09k', '200mv': '100k'}
        if mode != 'gain':
            rf = rf_map[mode]
        src = f'Vsrc src com DC {drive} AC 1\nRin_src src in_hi 0.05'
        network = f'Rtop in_hi div {R_TOP}\nRbot div com {bottom}'
        mux_src, has_div = 'div', True
    elif mode == '400ma':
        rf = rf or '61.9k'
        src = f'Iin com src DC {drive}'
        network = f'Rin_src src j3 0.05\nRk3 j3 sense_ma 0.02\nRsh_ma sense_ma com {R_SH_MA}'
        mux_src, has_div = 'sense_ma', False
    elif mode == '4ma':
        rf = rf or '61.9k'
        src = f'Iin com src DC {drive}'
        network = (f'Rin_src src j3 0.05\nRk3 j3 ma_4m 0.02\n'
                   f'Rsh_4m ma_4m com {R_SH_4M}\nRsh_ma sense_ma com {R_SH_MA}')
        mux_src, has_div = ('ma_4m' if fixed4 else 'sense_ma'), False
    elif mode == '10a':
        rf = rf or '24k'
        src = f'Iin com src DC {drive}'
        network = (f'Rin_src src j4 0.005\nRfuse j4 sense_10a 0.005\n'
                   f'Rsh_10a sense_10a com {R_SH_10A}')
        mux_src, has_div = 'sense_10a', False
    elif mode == 'gain':
        rf = rf or '1m'
        src = f'Vsrc func_out 0 DC 0 AC 1\n'
        network = f'Vsrc2 src com DC 0\nRcom2 src 0 1\n'
        mux_src, has_div = 'func_out', False
    else:
        raise ValueError(mode)

    leakline = f'Ileak func_out 0 {leak}' if leak else ''
    if mode == 'gain':
        front = 'Rcom com 0 0.001\nRin_src src in_hi 1\nRtop in_hi 0 1e9\nRbot 0 com 1e9\nRmux 0 func_out 1e9\n' + leakline
    else:
        front = f'Rcom com 0 {tie}\n{src}\n{network}\nRmux {mux_src} func_out {MUX_RON}\n{leakline}'

    ctrl = f'''op
print v(out_buf)
print v(out_a)
print v(vin_amp)
print v(g)
print v(com)'''
    if analysis == 'ac':
        ctrl = f'''op
ac dec 25 1 3Meg
wrdata {OUT}/afe_ac.dat v(out_buf)'''
    elif analysis == 'sine':
        ctrl = f'''tran 0.02u 0.2m uic
wrdata {OUT}/afe_sine.dat v(func_out) v(out_buf)'''
    elif analysis == 'step':
        ctrl = f'''tran 0.1u 1m uic
wrdata {OUT}/afe_step.dat v(func_out) v(out_buf)'''

    extra = ''
    if analysis == 'sine':
        extra = f'\nVsin func_out 0 DC 0 SIN(0 {sine_amp} 100k)'
        if mode == 'gain':
            src = ''
    if analysis == 'step':
        extra = '\nVstep func_out 0 DC 0 PWL(0 0 10u 0 10.01u ' + f'{step_amp} 1m {step_amp})'
        if mode == 'gain':
            src = ''
    cir = f'''* afe {mode} {analysis}
.include {LIB}
Vp vp 0 12
Vn vn 0 -12
{front}
{src if mode == 'gain' else ''}
RP func_out vin_amp 1k
XU4 vin_amp g vp vn out_a OPAx188
Rron out_a fb_r {MUX_RON}
Rf fb_r g {rf}
Rg g 0 {RG}
XU4B out_a out_buf vp vn out_buf OPAx188
Rload out_buf 0 10k
{extra}
.options reltol=1e-6 abstol=1e-12 vntol=1e-6 method=gear itl4=100
.control
{ctrl}
.endc
.end
'''
    return cir


def run(cir, name):
    p = os.path.join(OUT, name + '.cir')
    open(p, 'w').write(cir)
    r = subprocess.run([sys.executable, NG, p], capture_output=True, text=True,
                       env=dict(os.environ, NGLIB=NGLIB))
    return r.stdout + r.stderr


def dc(mode, drive, **kw):
    log = run(netlist(mode, drive, **kw), 'afe_dc')
    vals = {}
    for n in ('out_buf', 'out_a', 'vin_amp', 'g', 'com'):
        m = re.findall(r'v\(' + n + r'\) = ([-\d.eE+]+)', log)
        vals[n] = float(m[-1]) if m else None
    return vals, log


def ac_gain(rf):
    log = run(netlist('gain', rf=rf, analysis='ac'), 'afe_ac')
    d = np.loadtxt(f'{OUT}/afe_ac.dat')
    f = d[:, 0]
    v = d[:, 1] + 1j * d[:, 2]
    mag = np.abs(v)
    ref = float(np.interp(100.0, f, mag))
    lo = 0.70710678 * ref
    # last frequency where magnitude is >= -3 dB
    idx = np.where(mag >= lo)[0]
    f3 = float(f[idx[-1]]) if len(idx) else None
    return dict(gain_lf=ref, f3db_hz=f3, f=f.tolist(), mag_db=(20*np.log10(mag)).tolist())


def sine_rms(rf, amp):
    log = run(netlist('gain', rf=rf, analysis='sine', sine_amp=amp), 'afe_sine')
    d = np.loadtxt(f'{OUT}/afe_sine.dat')
    t = d[:, 0]
    vin = d[:, 1]
    vo = d[:, 3]
    w = t >= 0.1e-3
    rms_o = float(np.sqrt(np.trapezoid(vo[w]**2, t[w]) / (t[w][-1] - t[w][0])))
    rms_i = float(np.sqrt(np.trapezoid(vin[w]**2, t[w]) / (t[w][-1] - t[w][0])))
    return dict(rms_in=rms_i, rms_out=rms_o, peak_out=float(vo[w].max()),
                gain_rms=rms_o / rms_i, t=t.tolist(), vin=vin.tolist(), vo=vo.tolist())


def step_settle(rf, amp):
    log = run(netlist('gain', rf=rf, analysis='step', step_amp=amp), 'afe_step')
    d = np.loadtxt(f'{OUT}/afe_step.dat')
    t = d[:, 0]
    vo = d[:, 3]
    final = float(np.mean(vo[t >= 0.9e-3]))
    def settle(frac):
        tol = frac * abs(final)
        bad = np.where(np.abs(vo - final) > tol)[0]
        if len(bad) == 0:
            return 0.0
        return float(t[bad[-1] + 1] - 10e-6) * 1e6
    return dict(final_v=final, t01_us=settle(0.001), t005_us=settle(0.0005),
                t001pct_us=settle(1e-4), t0001pct_us=settle(1e-5),
                t=t.tolist(), vo=vo.tolist(), vin=d[:, 1].tolist())


def main():
    res = {}

    # --- A1: DC transfer (fixed COM tie, fixed 4 mA mux)
    cases = [('300v', 298.36, 2.5), ('20v', 19.98, 2.5), ('2v', 1.98, 2.5),
             ('200mv', 0.198, 2.5), ('10a', 10.0, 2.5), ('400ma', 0.4, 2.5),
             ('4ma', 0.004, 2.5)]
    dc_res = {}
    for mode, drive, target in cases:
        v, log = dc(mode, drive)
        dc_res[mode] = dict(drive=drive, target_v=target, out_buf_v=v['out_buf'],
                            vin_amp_v=v['vin_amp'],
                            err_v=(v['out_buf'] - target) if v['out_buf'] is not None else None,
                            err_pct=((v['out_buf'] - target) / target * 100) if v['out_buf'] is not None else None)
    # the two wiring bugs
    v, _ = dc('4ma', 0.004, fixed4=False)
    dc_res['4ma_old_mux_S2'] = dict(drive=0.004, target_v=2.5, out_buf_v=v['out_buf'],
                                     err_pct=100 * (v['out_buf'] - 2.5) / 2.5 if v['out_buf'] is not None else None)
    v, _ = dc('2v', 1.98, tie=100e6)
    dc_res['2v_com_100M'] = dict(drive=1.98, target_v=2.5, out_buf_v=v['out_buf'],
                                 err_pct=100 * (v['out_buf'] - 2.5) / 2.5 if v['out_buf'] is not None else None)
    res['dc'] = dc_res

    # --- A5: leakage sensitivity on the 200 mV range (tap source Z = 10M || 1.43M)
    leak_res = {}
    v0, _ = dc('200mv', 0.198, leak=0)
    for i in (1e-10, -1e-10, 1e-9, -1e-9):
        v, _ = dc('200mv', 0.198, leak=i)
        tag = f'{i*1e9:+.1f}nA'
        leak_res[tag] = dict(out_buf_v=v['out_buf'],
                             err_vs_noleak_v=v['out_buf'] - v0['out_buf'],
                             err_pct_fs=100 * (v['out_buf'] - v0['out_buf']) / 2.5)
    res['leakage_200mv'] = leak_res

    # --- A2: small-signal bandwidth of every gain tap
    bw = {}
    for name, rf in RX.items():
        r = ac_gain(rf)
        bw[name] = dict(rf=rf, gain_lf=r['gain_lf'], f3db_hz=r['f3db_hz'])
    res['bandwidth'] = bw

    # --- A3: 100 kHz full-scale sine on the 200 mV range (gain 101 -> 2.5 Vrms target)
    fs_rms_target = 2.5
    amp101 = fs_rms_target * np.sqrt(2) / 101.0
    # gain stage only (feedback 100k): input 35 mVpk -> output ~3.54 Vpk
    sine101 = sine_rms('100k', amp101)
    # simpler: drive gain=1 with 3.536 Vpk -> output ~3.54 Vpk (same output swing)
    sine_g1 = sine_rms('0', fs_rms_target * np.sqrt(2))
    res['sine_100k'] = dict(
        gain101=dict(rms_out=sine101['rms_out'], target_rms=fs_rms_target,
                     fraction=100 * sine101['rms_out'] / fs_rms_target,
                     peak_out=sine101['peak_out']),
        gain1=dict(rms_out=sine_g1['rms_out'], target_rms=fs_rms_target,
                   fraction=100 * sine_g1['rms_out'] / fs_rms_target,
                   peak_out=sine_g1['peak_out']))
    np.savez(f'{OUT}/sine_100k.npz', t_g1=sine_g1['t'], vo_g1=sine_g1['vo'],
             t_101=sine101['t'], vo_101=sine101['vo'])

    # --- A4: step settling (2.5 V output step) for gain 1, 10.09, 101
    steps = {}
    for name, rf, amp in (('g1', '1m', 2.5), ('g10', '9.09k', 2.5 / 10.0955),
                          ('g101', '100k', 2.5 / 101.005)):
        r = step_settle(rf, amp)
        steps[name] = {k: r[k] for k in ('final_v', 't01_us', 't005_us',
                                          't001pct_us', 't0001pct_us')}
        np.savez(f'{OUT}/step_{name}.npz', t=r['t'], vo=r['vo'])
    res['step'] = steps

    json.dump(res, open(os.path.join(HERE, 'results_afe.json'), 'w'), indent=1)

    # --- plots
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for name, rf in RX.items():
        r = ac_gain(rf)
        f = np.array(r['f'])
        db = np.array(r['mag_db'])
        w = (f >= 100) & (f <= 2e6)
        ax.semilogx(f[w], db[w] - 20 * np.log10(r['gain_lf']), lw=1.6,
                    label=f"{name}: gain {r['gain_lf']:.2f}, -3 dB {r['f3db_hz']/1e3:.1f} kHz")
    ax.axhline(-3, color='k', lw=.7, ls='--')
    ax.set_xlabel('frequency (Hz)')
    ax.set_ylabel('normalised gain (dB)')
    ax.set_title('OPA2188 gain stage + buffer, small-signal bandwidth (TI OPAx188 model)')
    ax.grid(which='both', alpha=.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'A1_bandwidth.png'), dpi=110)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    d = np.load(f'{OUT}/sine_100k.npz')
    ax.plot(d['t_g1'] * 1e6, d['vo_g1'], lw=1.4, label='gain 1, 3.54 Vpk input (2.5 Vrms target)')
    ax.plot(d['t_101'] * 1e6, d['vo_101'], lw=1.4, label='gain 101, same 2.5 Vrms output target')
    ax.set_xlim(100, 200)
    ax.set_xlabel('time (us)')
    ax.set_ylabel('V_out (V)')
    ax.set_title('100 kHz full-scale sine, OPA2188 slew limit (0.8 V/us)')
    ax.grid(alpha=.4)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'A2_slew_100k.png'), dpi=110)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    for name in ('g1', 'g10', 'g101'):
        d = np.load(f'{OUT}/step_{name}.npz')
        ax.plot(d['t'] * 1e6, d['vo'], lw=1.4,
                label=f"{name}: 0.1 % {steps[name]['t01_us']:.1f} us, 0.01 % {steps[name]['t001pct_us']:.1f} us")
    ax.set_xlim(0, 200)
    ax.set_xlabel('time (us)')
    ax.set_ylabel('V_out (V)')
    ax.set_title('2.5 V output step settling')
    ax.grid(alpha=.4)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, 'A3_step.png'), dpi=110)
    plt.close(fig)

    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
