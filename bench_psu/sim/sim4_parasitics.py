"""SIM-4: CV / CC loops with the parasitics of the routed board (nodal small-signal model of the real circuit).

Unlike control_lib.py this keeps the real sense amplifiers (U29 with its feedback network), the OPA2192 open-loop output impedance and
input capacitance, the copper resistance and inductance of the power path and the stray capacitance of every track in the loop.
PM/GM: voltage injected between the sense amplifier and its 100 R output filter (same place as ac_final_check.py).
Local PM: return ratio of one op-amp with everything else closed. Poles: eigenvalues of the closed loop, all must have Re < 0.
usage: python3 sim4_parasitics.py      needs numpy only"""
import sys
import numpy as np
import control_lib as cl

OHM_MM = {'o': 1.9e-5 / 0.070, 'i': 1.9e-5 / 0.035}     # copper at ~40 C, ohm per square: outer 2 oz, inner 1 oz
PF_MM = {'o': 0.10, 'i': 0.13}                          # 0.2 mm track over / between planes of this stackup
# routed length per net in mm: (outer, inner, vias, pads), from the final board
TRACKS = dict(VS_N=(101.7, 19.6, 2, 5), VS_P=(34.5, 47.8, 4, 5), CFF_N=(26.2, 51.8, 9, 2), CFF_P=(72.6, 32.5, 5, 2), VRAW=(14.7, 3.0, 4, 4),
              VSENSE=(50.1, 39.6, 3, 7), CV_N=(3.9, 4.7, 2, 3), CV_RC=(5.9, 14.3, 2, 2), CV_OUT=(66.2, 46.5, 12, 5), CV_OA=(1.0, 16.7, 2, 2),
              SH_K=(3.8, 27.7, 4, 3), IS_N=(12.6, 0, 0, 3), IRAW=(6.0, 3.6, 2, 3), ISENSE=(56.9, 55.5, 13, 7), CC_N=(1.5, 13.2, 4, 4),
              CC_RC=(12.3, 17.3, 4, 2), CC_OUT=(30.6, 74.4, 12, 5), CC_OA=(0.6, 9.1, 3, 2), PASS_G=(50.4, 20.6, 8, 6), G1=(11.4, 0, 2, 2), G2=(1.2, 0, 0, 2))
def stray(net):
    o, i, v, p = TRACKS[net]; return (o * PF_MM['o'] + i * PF_MM['i'] + 0.3 * v + 0.4 * p) * 1e-12

# copper resistance from the DC solve on the filled copper (router/irdrop), ohm
COPPER = dict(vpre_lug=1.72e-3, vpre_cap=7.2e-3, outn_lug=2.7e-3, outn_cap=9.4e-3, src1=4.9e-3, src2=4.2e-3, shp=1.65e-3, kelvin=0.10e-3, pgnd=1.92e-3)
# inductance, upper estimates: 0.35 nH/mm for pours, 0.7 nH/mm for the gate tracks, 8 nH TO-220 source lead
INDUCT = dict(lug_cap=30e-9, src=20e-9, gate=50e-9, g1=8e-9, g2=2e-9)

class Net:
    def __init__(s): s.n = {}; s.e = []
    def k(s, a):
        if a == '0': return -1
        return s.n.setdefault(a, len(s.n))
    def R(s, a, b, r): s.e.append(('Y', s.k(a), s.k(b), 1 / r, 0.0))
    def C(s, a, b, c): s.e.append(('Y', s.k(a), s.k(b), 0.0, c))
    def RL(s, a, b, r, l): s.e.append(('L', s.k(a), s.k(b), s.k(f'i{len(s.e)}'), r, l))
    def VC(s, a, b, cp, cn, g, c=0.0): s.e.append(('G', s.k(a), s.k(b), s.k(cp), s.k(cn), g, c))   # current a -> b = (g + s c) v(cp, cn)
    def V(s, a, b, tag): s.e.append(('V', s.k(a), s.k(b), s.k(tag)))                                # voltage source, v(a) - v(b) = input
    def opamp(s, name, p, n, out, gbw=10e6, zo=375.0, czo=0.0, cin=(1.6e-12, 6.4e-12), a0=1e6):
        x = name + '_x'; s.opamps = getattr(s, 'opamps', {}); wg = 2 * np.pi * gbw
        s.R(x, '0', 1.0); s.C(x, '0', a0 / wg)                         # x = A(s) (p - n), integrator with 1 ohm
        s.opamps[name] = len(s.e); s.VC('0', x, p, n, a0)
        s.R(out, '0', zo); s.VC('0', out, x, '0', 1 / zo, czo); s.C(out, '0', czo)
        s.C(p, n, cin[0]); s.C(p, '0', cin[1]); s.C(n, '0', cin[1])
    def build(s, skip=None):
        N = len(s.n); G = np.zeros((N, N)); C = np.zeros((N, N))
        def st(M, i, j, v):
            if i >= 0 and j >= 0: M[i, j] += v
        for q, e in enumerate(s.e):
            if e[0] == 'Y':
                _, a, b, g, c = e
                for M, v in ((G, g), (C, c)): st(M, a, a, v); st(M, b, b, v); st(M, a, b, -v); st(M, b, a, -v)
            elif e[0] == 'L':
                _, a, b, i, r, l = e
                st(G, a, i, 1); st(G, b, i, -1); st(G, i, a, 1); st(G, i, b, -1); st(G, i, i, -r); st(C, i, i, -l)
            elif e[0] == 'G':
                if q == skip: continue
                _, a, b, p, n, g, c = e
                for M, v in ((G, g), (C, c)): st(M, a, p, v); st(M, a, n, -v); st(M, b, p, -v); st(M, b, n, v)
            else:
                _, a, b, i = e
                st(G, a, i, 1); st(G, b, i, -1); st(G, i, a, 1); st(G, i, b, -1)
        return G, C

def circuit(kind, gm, RL, par=True, zo=375.0, fzo=None, cf=0.0, riso=100.0, k=1.0, cout=200e-6, lead=None, cgd=0.3e-9, filt=1e-9, rff=10e3, r132=3.6e3, c103=220e-12, r135=3.3e3, c104=270e-12, risoc=None, filtc=None, esr=0.1, c91=1e-6):
    """par: board parasitics on; k: multiplier on stray C and L; cf: capacitor across R125 and R122 (sense amp); lead: (R, L) of each output lead, sense at the load"""
    n = Net(); z = dict(zo=zo, czo=1 / (2 * np.pi * fzo * zo) if fzo else 0.0); q = lambda x: COPPER[x] if par else 1e-6; l = lambda x: INDUCT[x] * k if par else 1e-12
    if not par: z.update(cin=(0.0, 0.0))
    # power path: P = V_PRE at the pre-regulator, PL / NL = output lugs, D = drains
    n.C('P', '0', 330e-6); n.R('P', '0', 0.05)
    n.RL('P', 'PL', q('vpre_lug'), l('lug_cap')); n.RL('D', 'NL', q('outn_lug'), l('lug_cap'))
    n.R('P', 'PC', q('vpre_cap')); n.R('D', 'NC', q('outn_cap')); n.R('PC', 'CX', esr); n.C('CX', 'NC', cout)
    n.C('PL', 'NL', c91)
    if lead: n.RL('PL', 'LP', *lead); n.RL('NL', 'LN', *lead); sp, sn = 'LP', 'LN'
    else: sp, sn = 'PL', 'NL'
    n.R(sp, sn, RL); n.R('P', 'D', 10e3)
    for i, s in ((1, 'src1'), (2, 'src2')):
        n.RL('PASS_G', f'GR{i}', 1e-3, l(f'g{i}')); n.R(f'GR{i}', f'G{i}', cl.RG + 1)
        n.C(f'G{i}', f'S{i}', cl.CGS); n.C(f'G{i}', 'D', cgd); n.VC('D', f'S{i}', f'G{i}', f'S{i}', gm)
        n.RL(f'S{i}', 'PB', 0.05 + q(s), l('src'))
        if par: n.C(f'GR{i}', '0', stray(f'G{i}') * k)
    n.R('PB', 'SH', 0.014 + q('shp')); n.R('SH', 'SHT', q('kelvin')); n.R('SHT', '0', 0.005)
    # gate node
    n.R('PASS_G', '0', cl.RPU); n.C('PASS_G', '0', 60e-12 + (stray('PASS_G') * k if par else 0))
    ctl = 'CV_OUT' if kind == 'cv' else 'CC_OUT'
    n.RL('PASS_G', 'GD', cl.RD, l('gate')); n.R('GD', ctl, 1e-3)
    # voltage sense: U29A difference amplifier
    for s, v, t in (('P', 'VS_P', sp), ('N', 'VS_N', sn)):
        n.R(t, 'SENSE_' + s, 100.0); n.R('SENSE_' + s, v, 240e3); n.C('SENSE_' + s, 'CFF_' + s, 1e-9); n.R('CFF_' + s, v, rff)
    n.R('VS_P', '0', 10e3); n.R('VS_N', 'VRAW', 10e3)
    if cf: n.C('VS_P', '0', cf); n.C('VS_N', 'VRAW', cf)
    n.opamp('U29A', 'VS_P', 'VS_N', 'VRAW', **z)
    # current sense: U29B, gain 50
    n.R('SH', 'SH_K', 100.0); n.C('SH_K', '0', 1e-9); n.R('IS_N', '0', 1.02e3); n.R('IRAW', 'IS_N', 49.9e3)
    n.opamp('U29B', 'SH_K', 'IS_N', 'IRAW', **z)
    cv, cc = kind == 'cv', kind == 'cc'
    if cv: n.V('VINJ', 'VRAW', 'inj')
    else: n.R('VINJ', 'VRAW', 1e-3)
    if cc: n.V('IINJ', 'IRAW', 'inj')
    else: n.R('IINJ', 'IRAW', 1e-3)
    n.R('VINJ', 'VSENSE', riso); n.C('VSENSE', '0', filt)
    n.R('IINJ', 'ISENSE', risoc or riso); n.C('ISENSE', '0', filtc or filt); n.R('ISENSE', 'OCF', 20e3); n.R('OCF', '0', 100e3); n.C('OCF', '0', 1e-9)      # OCP filter, CR-2
    n.R('VSENSE', 'OVF', 20e3); n.R('OVF', '0', 100e3); n.C('OVF', '0', 120e-12)      # OVP filter, CR-2
    # integrators U30: only the one in control is closed, the other is clamped
    if cv:
        n.R('VSENSE', 'CV_N', 10e3); n.C('CV_N', 'CV_RC', c103); n.R('CV_RC', 'CV_OUT', r132); n.R('CV_OA', 'CV_OUT', 1e3); n.opamp('U30', '0', 'CV_N', 'CV_OA', **z); n.C('CV_OUT', '0', 30e-12)
        n.R('ISENSE', '0', 10e3); used = ('CV_N', 'CV_RC', 'CV_OUT', 'CV_OA')
    else:
        n.R('ISENSE', 'CC_N', 10e3); n.C('CC_N', 'CC_RC', c104); n.R('CC_RC', 'CC_OUT', r135); n.R('CC_OA', 'CC_OUT', 330.0); n.opamp('U30', '0', 'CC_N', 'CC_OA', **z); n.C('CC_OUT', '0', 30e-12)
        n.R('CC_OUT', '0', 1e3 + zo + 3); n.R('VSENSE', '0', 10e3); used = ('CC_N', 'CC_RC', 'CC_OUT', 'CC_OA')
    if par:
        for t in used + ('VS_N', 'VS_P', 'CFF_N', 'CFF_P', 'VRAW', 'VSENSE', 'SH_K', 'IS_N', 'IRAW', 'ISENSE'): n.C(t, '0', stray(t) * k)
    return n

F = np.logspace(1, 6.5, 2400)                               # outer loops; the poles cover everything above
FL = np.logspace(4, 7.7, 1200)                              # local op-amp loops
def solve(G, C, b, outs, f=F):
    s = 2j * np.pi * f; r = np.empty((len(f), len(outs)), complex)
    for a in range(0, len(f), 250): r[a:a + 250] = np.linalg.solve(G[None] + s[a:a + 250, None, None] * C[None], np.broadcast_to(b[None, :, None], (len(s[a:a + 250]), len(b), 1)))[:, outs, 0]
    return r
def outer(n, kind):
    G, C = n.build(); b = np.zeros(len(n.n), complex); b[n.n['inj']] = 1
    a, o = ('VINJ', 'VRAW') if kind == 'cv' else ('IINJ', 'IRAW')
    r = solve(G, C, b, [n.n[o], n.n[a]]); return -r[:, 0] / r[:, 1]
def shorted(n):                                             # injection source = 0 V: the closed loop as built
    G, C = n.build(); return G, C
def local(n, amp):
    q = n.opamps[amp]; _, a, x, p, m, g, _ = n.e[q]; G, C = n.build(skip=q); b = np.zeros(len(n.n), complex); b[x] = g      # unit control voltage drives the integrator
    keep = [i for i in (p, m) if i >= 0]; r = solve(G, C, b, keep, FL); v = dict(zip(keep, r.T)); return -(v.get(p, 0) - v.get(m, 0))
def local_pm(L, f=FL):
    m = np.abs(L); i = np.where((m[:-1] > 1) & (m[1:] <= 1))[0]
    if not len(i): return np.nan, np.nan
    pm = [(180 - abs(np.degrees(np.angle(L[j]))), f[j]) for j in i]; return min(pm)
def poles(n):
    G, C = shorted(n); lam = np.linalg.eigvals(np.linalg.solve(G, C)); lam = lam[np.abs(lam) > 1e-13]; return -1 / lam
def report(kind, gm, RL, **kw):
    n = circuit(kind, gm, RL, **kw); fc, pm, gmdb, _ = cl.margins(F, outer(n, kind)); p = poles(n)
    osc = p[(np.abs(p.imag) > 0) & (np.abs(p) < 2 * np.pi * 5e6)]; zeta = -osc.real / np.abs(osc); j = np.argmin(zeta) if len(zeta) else None
    la = {a: local_pm(local(n, a)) for a in n.opamps}
    return dict(fc=fc, pm=pm, gm=gmdb, stable=bool((p[np.abs(p) < 2 * np.pi * 1e9].real < 0).all()), zeta=float(zeta[j]) if j is not None else 1.0, fz=float(np.abs(osc[j]) / 2 / np.pi) if j is not None else 0, local=la)

OP = [('no load (20 mA)', 0.02, 6000), ('0.1 A', 0.12, 300), ('1 A', 1.02, 30), ('10 A', 10.02, 3)]
NEW = dict(rff=33e3, r132=2.2e3, r135=2.2e3, c104=560e-12, riso=330.0, cf=15e-12)      # SIM-4 values, the defaults of circuit() are the SIM-2 values
VARIANTS = [('SIM-2 values, schematic only, ideal op-amp input, Zo 20', dict(par=False, zo=20.0))] + [(f'{a} values, board, {b}', dict(v, **w)) for b, w in
    (('ESR 0.1', {}), ('ESR 0.3', dict(esr=0.3)), ('ESR 0.05', dict(esr=0.05)), ('ESR 0.3, strays x2, Zo falling above 2 MHz', dict(esr=0.3, k=2.0, fzo=2e6)), ('2 x 0.5 m output leads, sense at the load', dict(lead=(5e-3, 0.5e-6))))
    for a, v in (('SIM-2', {}), ('SIM-4', NEW))]
def table(variants=VARIANTS):
    for name, kw in variants:
        print('\n' + name)
        for kind in ('cv', 'cc'):
            for lab, i, rl in OP:
                r = report(kind, cl.gm_phys(i), rl, **kw)
                print(f"  {kind} {lab:16s} fc {r['fc']/1e3:7.2f} kHz  PM {r['pm']:6.1f}  GM {r['gm']:5.1f} dB  stable {r['stable']}  min damping {r['zeta']:.2f} @ {r['fz']/1e3:.0f} kHz  local PM " + '  '.join(f'{a} {v[0]:.0f} @ {v[1]/1e6:.2f} MHz' for a, v in r['local'].items()))
if __name__ == '__main__':
    s = 2j * np.pi * F                                       # reference: the SIM-2 model with the final values
    print('control_lib.py (SIM-2 model)')
    for kind, p in (('cv', dict(C1=220e-12, R2=3.6e3, Cp=1e-15, cff=1e-9)), ('cc', dict(C1=270e-12, R2=3.3e3, Cp=1e-15))):
        for lab, i, rl in OP: m = cl.margins(F, cl.L_freq(s, kind, gm=cl.gm_phys(i), RL=rl, Cout=200e-6, **p)); print(f'  {kind} {lab:16s} fc {m[0]/1e3:7.2f} kHz  PM {m[1]:6.1f}  GM {m[2]:5.1f} dB')
    table()
