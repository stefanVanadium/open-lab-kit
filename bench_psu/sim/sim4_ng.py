"""SIM-4 in ngspice: the psu_tb_aw.py deck with the real sense amplifiers (U29), OPA2192 Zo / Cin and the board parasitics of sim4_parasitics.py.
usage: NGLIB=<libngspice.so> OUT=<scratch dir> python3 sim4_ng.py        prints .ac margins and transient metrics, old values against final values"""
import os, re, sys, json, subprocess
from multiprocessing.pool import ThreadPool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import psu_tb_aw as tb, control_lib as cl, sim4_parasitics as m
OUT = os.environ['OUT']
OLD = dict(rff='10k', r132='3.6k', c103='220p', r135='3.3k', c104='270p', riso='100', risoc='100', cf=None)
NEW = dict(rff='33k', r132='2.2k', c103='220p', r135='2.2k', c104='560p', riso='330', risoc='330', cf='15p')

S5 = dict(NEW, rff='47k', r135='1.5k', c104='1n')          # SIM-5 values
RAMP = [(0, 0), (1, 0), (11, 30)]      # every test starts from a V_SET ramp: most operating points with the real sense amplifier do not converge
TESTS = {'T7_noload_step_0p2V': tb.TESTS['T7_noload_step_0p2V'],
 'T1_cv_load_step': dict(vset=RAMP, iset=[(0, 10)], rl=[(0, 30), (14, 30), (14.001, 3.2), (18, 3.2), (18.001, 30)], tend=24),
 'T2_cc_load_step': dict(vset=RAMP, iset=[(0, 5)], rl=[(0, 3), (14, 3), (14.001, 1.5), (18, 1.5), (18.001, 3)], tend=24),
 'T3_cv_cc_handover': dict(vset=RAMP, iset=[(0, 5)], rl=[(0, 30), (14, 30), (14.001, 3), (18, 3), (18.001, 30)], tend=24)}
TESTS['T4_short_at_60V'] = dict(vset=[(0, 0), (1, 0), (11, 60)], iset=[(0, 10)], rl=[(0, 60), (14, 60), (14.001, 0.01), (18, 0.01), (18.001, 60)], tend=24)   # ramp start: the 60 V operating point does not converge
def sub(t, a, b):
    assert a in t, a
    return t.replace(a, b)
def common(v, esr=0.1, ac=None, c91='1u'):
    t = tb.COMMON; c = m.COPPER; l = m.INDUCT; s = lambda n: f'{m.stray(n)*1e12:.2f}p'
    t = sub(t, 'Ro oi out 20', 'Ro oi out 375\nCid inp inn 1.6p\nCc1 inp 0 6.4p\nCc2 inn 0 6.4p')
    t = sub(t, 'Cout1 vpre co 200u\nResr co outn 0.1\nCout2 vpre outn 1u', f"""Cout1 pc co 200u
Resr co nc {esr}
Rpc vpre pc {c['vpre_cap']}
Rnc outn nc {c['outn_cap']}
Lpl vpre pl1 {l['lug_cap']}
Rpl pl1 pl {c['vpre_lug']}
Lnl outn nl1 {l['lug_cap']}
Rnl nl1 nl {c['outn_lug']}
Cout2 pl nl {c91}""")
    t = sub(t, 'Bload vpre outn I = v(vpre,outn)/v(rl)', 'Bload pl nl I = v(pl,nl)/v(rl)')
    t = sub(t, 'Rb1 s1 pb 0.05\nRb2 s2 pb 0.05\nRsw pb sh 0.014', f"""Rb1 s1 pb1 {0.05+c['src1']}
Lb1 pb1 pb {l['src']}
Rb2 s2 pb2 {0.05+c['src2']}
Lb2 pb2 pb {l['src']}
Rsw pb shr {0.014+c['shp']}
Rkel shr sh {c['kelvin']}""")
    t = sub(t, 'Rocp isense isf 1k', 'Rocp isense isf 20k\nRocpb isf 0 100k'); t = sub(t, 'Cocp isf 0 10n', 'Cocp isf 0 1n\nRovp vsense ovf 20k\nRovpb ovf 0 100k\nCovp ovf 0 120p')      # CR-2 protection filters
    a = t.index('Bvo vsx'); b = t.index('Cvs vsense')
    inj = 'Vinj vrx vraw dc 0 ac 1' if ac == 'cv' else 'Rinj vrx vraw 1m'
    cf = f"Cf1 vsn vraw {v['cf']}\nCf2 vsp 0 {v['cf']}" if v['cf'] else ''
    t = t[:a] + f"""R102 pl senp 100
R103 nl senn 100
R120 senp vsp 240k
R123 senn vsn 240k
C96 senp cfp 1n
C97 senn cfn 1n
R121 cfp vsp {v['rff']}
R124 cfn vsn {v['rff']}
R122 vsp 0 10k
R125 vsn vraw 10k
{cf}
X29a vsp vsn vraw OPAMP
Cs1 vsn 0 {s('VS_N')}
Cs2 vsp 0 {s('VS_P')}
Cs3 cfn 0 {s('CFF_N')}
Cs4 cfp 0 {s('CFF_P')}
{inj}
Rvs vrx vsense {v['riso']}
""" + t[b:]
    a = t.index('Bis isr0'); b = t.index('Cis2 isense')
    inj = 'Vinj irx iraw dc 0 ac 1' if ac == 'cc' else 'Rinj2 irx iraw 1m'
    t = t[:a] + f"""R127 shr shk 100
C99 shk 0 1n
R129 isn 0 1.02k
R128 iraw isn 49.9k
X29b shk isn iraw OPAMP
Cs5 isn 0 {s('IS_N')}
{inj}
Ris2 irx isense {v['risoc']}
""" + t[b:]
    t = re.sub(r'Ccv1 cvn cvrc \S+', f"Ccv1 cvn cvrc {v['c103']}", t); t = re.sub(r'Rcv2 cvrc cvout \S+', f"Rcv2 cvrc cvout {v['r132']}", t)
    t = re.sub(r'Ccc1 ccn ccrc \S+', f"Ccc1 ccn ccrc {v['c104']}", t); t = re.sub(r'Rcc2 ccrc ccout \S+', f"Rcc2 ccrc ccout {v['r135']}", t)
    return t + f"Cs6 cvout 0 {s('CV_OUT')}\nCs7 ccout 0 {s('CC_OUT')}\nCs8 passg 0 {m.stray('PASS_G')*1e12+60:.1f}p\nCs9 vsense 0 {s('VSENSE')}\nCs10 isense 0 {s('ISENSE')}\nCs11 cvn 0 {s('CV_N')}\nCs12 ccn 0 {s('CC_N')}\n"
def ng(name, text):
    p = f'{OUT}/{name}.cir'; open(p, 'w').write(text)
    if os.path.exists(p[:-3] + 'dat'): os.remove(p[:-3] + 'dat')      # never read the result of an earlier run
    r = subprocess.run([sys.executable, f'{HERE}/ng.py', p], capture_output=True, text=True); return r.stdout + r.stderr
OPT = f".options reltol=1e-3 abstol=1n vntol=1u method={os.environ.get('METHOD', 'gear')} itl4=100 itl1=1000 itl2=1000 gmin=1e-11\n"
def ac(tag, v, kind, vset, iset, rl, **kw):
    for more in (True, False):                                   # the operating point converges with one set of start values or the other
        try:
            r = ac1(tag, v, kind, vset, iset, rl, more, **kw)
            if r['iout'] and abs(r['iout'] * rl / min(vset, iset * rl) - 1) < 0.1 and r['pm'] == r['pm']: return r      # a wrong operating point is no result
        except OSError: pass
    return 'operating point did not converge'
def ac1(tag, v, kind, vset, iset, rl, more, **kw):
    V = min(vset, iset * rl); vp = V * 1.0135 + 2.63; pg = 3.95 if kind == 'cc' else 3.5; n = f'ac_{tag}_{kind}_{rl}_{iset}'; a, b = ('vraw', 'vrx') if kind == 'cv' else ('iraw', 'irx')
    extra = f' v(vsp)={vp/25} v(vsn)={vp/25} v(cvn)={V/24} v(shr)={V/rl*.0053} v(sh)={V/rl*.005} v(shk)={V/rl*.0053} v(isn)={V/rl*.0053} v(iraw)={V/rl*.265} v(irx)={V/rl*.265} v(isense)={V/rl*.265}'
    log = ng(n, f'* {n}\n' + common(v, ac=kind, **kw) + f"""
Vset vset 0 {vset/24}
Viset iset 0 {iset*0.25}
Vrl rl 0 {rl}
{OPT}.nodeset v(vpre)={vp} v(pl)={vp} v(pc)={vp} v(outn)={vp-V} v(nl)={vp-V} v(nc)={vp-V} v(senp)={vp} v(senn)={vp-V} v(passg)={pg} v(cvout)={pg-.6} v(ccout)={pg-.6} v(vraw)={V/24} v(vrx)={V/24} v(vsense)={V/24}{extra if more else ''}
.control
op
print v(pl)-v(nl) v(sh)/0.005
ac dec 200 100 20Meg
let Lg = -v({a})/v({b})
wrdata {OUT}/{n}.dat Lg
.endc
.end
""")
    d = np.loadtxt(f'{OUT}/{n}.dat'); g = d[:, 0] < 3e6; mm = cl.margins(d[g, 0], (d[:, 1] + 1j * d[:, 2])[g])
    io = re.search(r'v\(sh\)/0\.005\s*=\s*([-\d.e+]+)', log); return dict(fc_kHz=round(mm[0] / 1e3, 2), pm=round(mm[1], 1), gm=round(mm[2], 1), iout=round(float(io.group(1)), 2) if io else None)
def tran(tag, v, name, **kw):
    t = TESTS[name]; n = f'{tag}_{name}'; vo = t['vset'][0][1]
    ng(n, f'* {n}\n' + common(v, **kw) + f"""
Vset vset 0 {tb.pwl([(a, b/24) for a, b in t['vset']])}
Viset iset 0 {tb.pwl([(a, b*0.25) for a, b in t['iset']])}
Vrl rl 0 {tb.pwl(t['rl'])}
{OPT}.control
tran 0.5u {t['tend']}m 0 {1 if t['tend'] > 50 else os.environ.get('TMAX', '0.2')}u
let vo = v(pl)-v(nl)
wrdata {OUT}/{n}.dat vo v(sh) v(isf) v(vraw) v(outn)
.endc
.end
""")
    d = np.loadtxt(f'{OUT}/{n}.dat'); tt = d[:, 0] * 1e3; vout, io, isf, vr, vds = d[:, 1], d[:, 3] / 0.005, d[:, 5], d[:, 7], d[:, 9]
    if tt[-1] < t['tend'] * 0.99: return dict(error=f'stopped at {tt[-1]:.2f} ms')
    w = lambda a, b: (tt >= a) & (tt < b)
    r = dict(); e = 30.0 if name[:2] == 'T7' else 14.0
    pre = w(e - .3, e); r['ripple_before_mV'] = round(float(np.ptp(vout[pre]) * 1e3), 2)                 # sustained oscillation shows here
    r['vout'] = [round(float(x), 2) for x in (vout[w(e, t['tend'])].min(), vout[w(e, t['tend'])].max())]; r['iout_max'] = round(float(io[w(e, t['tend'])].max()), 2); r['isense_f_max'] = round(float(isf.max()), 2)
    end = w(99, 100) if t['tend'] > 50 else w(17.7, 18); r['ripple_end_mV'] = round(float(np.ptp(vout[end]) * 1e3), 2)
    tgt, x = (vout, 30.0) if name[:2] == 'T1' else (io, t['iset'][0][1]); t1 = 18.0
    if name[:2] in ('T1', 'T2', 'T3', 'T4'):
        q = w(e + .001, t1); bad = np.where(np.abs(tgt[q] - np.mean(tgt[w(t1 - .2, t1)])) > 0.01 * x)[0]; r['settle_ms'] = round(float(tt[q][bad[-1]] - e - .001), 3) if len(bad) else 0.0
    return r
if __name__ == '__main__':
    J = []; only = os.environ.get('ONLY', '')
    for tag, v in (('sim4', NEW), ('sim5', S5)):
        for e in (0.1, 0.3):
            for k, vs, i, rl in (('cv', 30, 10, 30), ('cv', 30, 10, 10), ('cv', 30, 10, 6), ('cc', 30, 1, 3), ('cc', 30, 4, 3)): J.append((f'{tag} ESR {e} .ac {k} {rl} ohm {i} A', ac, (f'{tag}{int(e*10)}', v, k, vs, i, rl), dict(esr=e)))
            for n in ('T1_cv_load_step', 'T2_cc_load_step', 'T3_cv_cc_handover', 'T4_short_at_60V', 'T7_noload_step_0p2V'): J.append((f'{tag} ESR {e} {n}', tran, (f'{tag}{int(e*10)}', v, n), dict(esr=e)))
    J = [j for j in J if only in j[0]]
    def go(j):
        try: return j[0], j[1](*j[2], **j[3])
        except Exception as x: return j[0], f'{type(x).__name__} {str(x)[:80]}'
    for a, b in ThreadPool(int(os.environ.get('JOBS', 7))).map(go, J, 1): print(f'{a:40s}', b if isinstance(b, str) else json.dumps(b))
