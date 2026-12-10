"""Small-signal model of the CV/CC linear stage (SIM-2). Same values as psu_tb_aw.py.

Loop gain L(s) (negative feedback when 1+L = 0 has no right-half-plane roots; PM = 180 + angle(L) at |L| = 1):
  controller   inverting PI, Zf/R1, Zf = (R2 + 1/sC1) || 1/(sCp), op-amp of finite GBW (noise gain 1 + Zf/R1)
  gate stage   the feedback is taken AFTER the series RS, so the gate sees r_d + (RS + Ro)/(1 + A beta), not RS + Ro:
               gate node with pull-up Rpu, diode r_d, 2 x Rg/2 and 2 x (Cgs + Cgd (1 + Gm Z)) (Miller)
  FET          Gm = 2 gm / (1 + gm R_deg), R_deg = 50 mOhm ballast + 2 x (14 + 5 mOhm) shared (per-FET view)
  CV plant     Gm * Z_load(s) / 24, then the 100 R / 1 nF filter (loaded by the 10k input R)
  CC plant     Gm * 0.25 V/A, then the 1k / 0.8 nF and 100 R / 1 nF filters, loaded by the 10k input R and by the
               1k / 10 nF overcurrent filter on the same node
Z_load = (RL || 10k bleeder) || (ESR + 1/(s Cout)) || 1 uF.
Miller feedback of Cgd is off by default: it fits ngspice .ac worse (ac_check.py) and gives the more optimistic GM.
Two forms of the same model: L_freq (broadcast numpy, for the grid) and L_poly (num, den) for time-domain work."""
import numpy as np
from numpy.polynomial import polynomial as Pl

R1 = 10e3; GBW = 10e6; RPU = 2.2e3; RO = 20.0; RD = 19.0; RG = 47.0
CGS = 5e-9; CGD = 1.5e-9; RDEG = 0.05 + 2 * (0.014 + 0.005); ESR = 0.1; C2 = 1e-6; RBL = 10e3
RVS, CVS = 100.0, 1e-9; RIS, CIS = 1e3, 0.8e-9; RIS2, CIS2 = 100.0, 1e-9; ROCP, COCP = 1e3, 10e-9   # OCP filter hangs on the CC sense node
K_FB = 1 / 24; K_SENSE = 0.25
RT_DIV, RB_DIV = 240e3, 10e3; RPAR_DIV = RT_DIV * RB_DIV / (RT_DIV + RB_DIV)   # sense divider top / bottom; Cff across the top: zero at 1/(RT Cff), pole at 1/((RT||RB) Cff), 25x higher
RS_DEF = {'cv': 1e3, 'cc': 330.0}
# CC mode: the saturated CV op-amp drives the CC feedback node through its 1k and the Dxcl clamp diode (~8 mA), a shunt to AC ground
RX_DEF = {'cv': None, 'cc': 1e3 + RO + 3.0}
CURRENT = {'cv': dict(C1=4.7e-9, R2=47e3, Cp=22e-12), 'cc': dict(C1=4.7e-9, R2=2.2e3, Cp=22e-12)}
# FET gm per device against total output current, measured on the IPP VDMOS model at Vds = 3 V (ac_check.fet_gm_table)
GM_TABLE = ((0.002, 0.016), (0.006, 0.047), (0.02, 0.149), (0.06, 0.411), (0.2, 1.175), (0.6, 2.804), (2, 6.375), (5, 10.822), (10, 15.53), (15, 19.02))
def gm_phys(i_total):
    """gm of one FET at a total output current (log-log interpolation of GM_TABLE)"""
    I = np.array([a for a, _ in GM_TABLE]); G = np.array([b for _, b in GM_TABLE])
    return float(np.exp(np.interp(np.log(i_total), np.log(I), np.log(G))))
GRID_GM = (2, 5, 20, 60); GRID_RL = (3, 6, 30, 300, 6000); GRID_CO = (100e-6, 200e-6, 220e-6)

def L_freq(s, kind, C1, R2, Cp, gm, RL, Cout, R1=R1, gbw=GBW, RS=None, miller=False, rpu=RPU, rdeg=RDEG, rx=-1, cff=0.0):
    """Loop gain at complex frequency s. All arguments broadcast; s should carry the frequency axis last."""
    RS = RS if RS is not None else RS_DEF[kind]
    rx = RX_DEF[kind] if rx == -1 else rx
    wg = 2 * np.pi * gbw
    Zf = (R2 + 1 / (s * C1)) / (1 + s * Cp * (R2 + 1 / (s * C1)))
    Gc = Zf / R1
    Gcl = Gc / (1 + (1 + Gc) * s / wg)                 # closed-loop gain op-amp input -> feedback node (after RS)
    q = 1 + Gc
    Zo = (RS + RO) * q * s / (q * s + wg)              # (RS + Ro) / (1 + A*beta): the feedback is taken after RS
    if rx is not None: Gcl = Gcl / (1 + Zo / rx); Zo = Zo / (1 + Zo / rx)   # shunt on the feedback node
    Rs = RD + Zo
    Gm = 2 * gm / (1 + gm * rdeg)
    Rl = 1 / (1 / RL + 1 / RBL)
    Z = 1 / (1 / Rl + s * C2 + s * Cout / (1 + s * ESR * Cout))
    X = s * (2 * CGS + 2 * CGD * ((1 + Gm * Z) if miller else 1))   # gate admittance incl. Miller
    Hg = 1 / ((1 + Rs / rpu) * (1 + X * RG / 2) + Rs * X)
    if kind == 'cv': plant = Gm * Z * K_FB * (1 + s * RT_DIV * cff) / (1 + s * RPAR_DIV * cff) / (1 + RVS / R1 + s * RVS * CVS)       # Cff lead of the divider; sense filter loaded by R1 (virtual ground)
    else:
        YB = s * CIS2 + 1 / R1 + s * COCP / (1 + s * ROCP * COCP)
        ZAB = RIS2 + 1 / YB
        plant = Gm * K_SENSE / (1 + RIS * (s * CIS + 1 / ZAB)) / (1 + RIS2 * YB)
    return Gcl * Hg * plant

def _mul(*p):
    r = np.array([1.0])
    for q in p: r = Pl.polymul(r, q)
    return r

def _add(*p):
    r = np.array([0.0])
    for q in p: r = Pl.polyadd(r, q)
    return r

def L_poly(kind, C1, R2, Cp, gm, RL, Cout, R1=R1, gbw=GBW, RS=None, miller=False, rpu=RPU, rdeg=RDEG, rx=-1, cff=0.0):
    """(num, den), ascending powers of s [rad/s], scalars only. Same model as L_freq, with the common factors
    (U+W in Gcl and Hg, Dz in the CV plant and Hg) cancelled by hand, so the closed loop has no spurious pole pairs."""
    RS = RS if RS is not None else RS_DEF[kind]
    rx = RX_DEF[kind] if rx == -1 else rx
    wg = 2 * np.pi * gbw; RSO = RS + RO
    Nc = np.array([1.0, R2 * C1]) / R1; Dc = np.array([0.0, C1 + Cp, R2 * C1 * Cp])
    U = _mul(_add(Dc, Nc), [0, 1.0]); W = wg * Dc; Rd = _add(U, W)       # Gcl = wg Nc / Rd,  Zo = RSO U / Rd
    if rx is not None: Rd = _add(Rd, (RSO / rx) * U)                     # shunt rx on the feedback node
    Gm = 2 * gm / (1 + gm * rdeg)
    Rl = 1 / (1 / RL + 1 / RBL)
    Nz = np.array([1.0, ESR * Cout]); Dz = _add(_mul([1 / Rl, C2], [1.0, ESR * Cout]), [0, Cout])
    Rn = _add(RD * Rd, RSO * U)                                          # Rs = Rn / Rd
    Xn = _mul([0, 1.0], _add((2 * CGS + 2 * CGD) * Dz, (2 * CGD * Gm) * Nz if miller else np.array([0.0])))   # X = Xn / Dz
    B = _add(_mul(_add(Rd, Rn / rpu), _add(Dz, (RG / 2) * Xn)), _mul(Rn, Xn))   # Hg = Rd Dz / B
    if kind == 'cv': return _mul(wg * Nc, [Gm * K_FB], Nz, [1.0, RT_DIV * cff]), _mul(B, [1 + RVS / R1, RVS * CVS], [1.0, RPAR_DIV * cff])
    dB = np.array([1.0, ROCP * COCP])
    nB = _add(_mul([1 / R1, CIS2], dB), [0, COCP])                        # YB = nB / dB
    E1 = _add(dB, RIS2 * nB); E2 = _add(_mul(E1, [1.0, RIS * CIS]), RIS * nB)   # sense filter = dB / E2
    return _mul(wg * Nc, [Gm * K_SENSE], Dz, dB), _mul(B, E2)

def margins(f, L):
    """(fc_highest [Hz], PM_min [deg], GM [dB], fpc [Hz]) from L(j2pi f); axis -1 is frequency. 1-D input."""
    mag = np.abs(L); ph = np.degrees(np.unwrap(np.angle(L)))
    lm = np.log(mag)
    ic = np.where(np.diff(np.sign(lm)) < 0)[0]            # downward unity-gain crossings
    if len(ic) == 0: return (np.nan, np.nan, np.nan, np.nan)
    def interp(i, y):
        t = lm[i] / (lm[i] - lm[i + 1]); return y[i] + t * (y[i + 1] - y[i]), f[i] * (f[i + 1] / f[i]) ** t
    pms = []; fcs = []
    for i in ic:
        p, fc = interp(i, ph); pms.append(180 + p); fcs.append(fc)
    ip = np.where(np.diff(np.sign(ph + 180)) < 0)[0]       # phase falls through -180
    if len(ip):
        j = ip[-1]; t = (ph[j] + 180) / (ph[j] - ph[j + 1])
        gm_db = -20 * np.log10(np.exp(lm[j] + t * (lm[j + 1] - lm[j]))); fpc = f[j] * (f[j + 1] / f[j]) ** t
    else: gm_db, fpc = np.inf, np.nan
    return (max(fcs), min(pms), gm_db, fpc)

def margins_fast(f, L):
    """Vectorised version for screening: L has shape (..., F). Returns PM_min, GM_dB, fc_max arrays of shape (...)."""
    lm = np.log(np.abs(L)); ph = np.degrees(np.unwrap(np.angle(L), axis=-1))
    d = np.diff(np.sign(lm), axis=-1) < 0
    t = lm[..., :-1] / (lm[..., :-1] - lm[..., 1:] + 1e-300)
    phc = ph[..., :-1] + t * (ph[..., 1:] - ph[..., :-1])
    pm = np.where(d, 180 + phc, np.inf).min(-1); pm = np.where(d.any(-1), pm, np.nan)
    fcs = np.where(d, f[:-1] * (f[1:] / f[:-1]) ** t, 0).max(-1)
    dp = np.diff(np.sign(ph + 180), axis=-1) < 0
    tp = (ph[..., :-1] + 180) / (ph[..., :-1] - ph[..., 1:] + 1e-300)
    gmv = -20 * np.log10(np.exp(lm[..., :-1] + tp * (lm[..., 1:] - lm[..., :-1])))
    gm = np.where(dp, gmv, np.inf).min(-1)
    return pm, gm, fcs

TGRID = np.concatenate([np.linspace(0, 100e-6, 301)[:-1], np.linspace(100e-6, 10e-3, 2400)])
def step_itae(num, den, t=TGRID, w0=1e5):
    """Closed-loop unity-feedback step response y(t) of L=num/den, ITAE = int t|1-y| dt [s^2]. nan if unstable."""
    n = np.asarray(num, float) * w0 ** np.arange(len(num)); d = np.asarray(den, float) * w0 ** np.arange(len(den))
    n = np.trim_zeros(n[::-1], 'f'); d = d[::-1]                      # descending
    dcl = d.copy(); dcl[-len(n):] += n
    if np.any(np.roots(dcl).real >= 0): return np.nan, None
    from scipy.signal import tf2ss
    A, B, C, D = tf2ss(n, dcl)
    lam, V = np.linalg.eig(A); Vi = np.linalg.inv(V)
    cb = (C @ V).ravel() * (Vi @ B).ravel()
    # s = w0 p: the step response in p-time tau equals the real one at t = tau / w0
    y = np.real((cb[:, None] * (np.exp(lam[:, None] * (t[None, :] * w0)) - 1) / lam[:, None]).sum(0))
    return float(np.trapezoid(t * np.abs(1 - y), t)), y

def grid_cases():
    return [(g, r, c) for g in GRID_GM for r in GRID_RL for c in GRID_CO]

# light-load extension: the real gm is 0.02 .. 19 S per FET, so the 2 .. 60 S grid misses the low end where the CV phase margin falls
EXT_CASES = [(g, r, c) for (g, r) in ((0.04, 6000), (0.2, 6000), (0.7, 300), (1.2, 300)) for c in (100e-6, 220e-6)]
