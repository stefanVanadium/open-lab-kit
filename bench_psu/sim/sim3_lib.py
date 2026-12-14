"""SIM-3 small-signal side: sampled-data loop gain of a digital CV / CC controller on the SAME plant as the analog loops (control_lib constants).
Chain (controller output ug = gate-drive volts after the 1.5x op-amp stage -> V_SENSE / I_SENSE):
  PI (Tustin)  ->  one-sample compute delay z^-1  ->  DAC zero-order hold  ->  DAC filter  ->  op-amp stage pole  ->  Rser + diode + gate stage  ->  FET / output / sense filters
Open loop of the sampled loop, with the alias sum:  L*(jw) = Cd(e^{jwT}) e^{-jwT} (1/T) sum_n H(jw + j n ws),   H(s) = (1 - e^{-sT})/s * Hdac(s) Hbuf(s) P(s).
The ADC samples V_SENSE / I_SENSE directly (their 100 R / 1 nF and 1 k / 0.8 nF + 100 R / 1 nF filters are in P); no extra anti-alias filter, no averaging (see SIM3_digital_vs_analog.md)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl

GAIN_BUF = 1.5      # op-amp stage after the DAC: 0 .. 3.3 V -> 0 .. 4.95 V (the analog integrators swing 0 .. 5 V, clamped by the BAT54S)
VFS = 3.3           # ADC / DAC full scale (VDDA)
RSER = 100.0        # series resistor after the op-amp stage, before the diode-OR diode
TAU_DAC = 0.2e-6    # DAC output settling: STM32G474 DS12288 Table 74, 1.6 us typ to +-1 LSB (12 bit): 1.6 us / ln(4096) = 0.19 us, one pole
TAU_BUF = 1 / (2 * np.pi * 10e6 / GAIN_BUF)   # OPA2192 GBW 10 MHz (datasheet), closed-loop gain 1.5
CFF = 1e-9
# analog loops (schematic values): PI = Kp + Ki/s with Kp = R2/R1, Ki = 1/(R1 C1)
ANALOG = dict(cv=(3.6e3 / 10e3, 1 / (10e3 * 220e-12)), cc=(3.3e3 / 10e3, 1 / (10e3 * 270e-12)))

def plant(kind, s, gm, RL, Cout):
    """transfer from the op-amp stage output (volts, before RSER) to V_SENSE (CV) or I_SENSE (CC), both in volts. The ADC does not load the sense nodes (R1 removed)."""
    rs = cl.RD + RSER
    X = s * (2 * cl.CGS + 2 * cl.CGD)
    Hg = 1 / ((1 + rs / cl.RPU) * (1 + X * cl.RG / 2) + rs * X)
    Gm = 2 * gm / (1 + gm * cl.RDEG)
    Rl = 1 / (1 / RL + 1 / cl.RBL)
    Z = 1 / (1 / Rl + s * cl.C2 + s * Cout / (1 + s * cl.ESR * Cout))
    if kind == 'cv': return Hg * Gm * Z * cl.K_FB * (1 + s * cl.RT_DIV * CFF) / (1 + s * cl.RPAR_DIV * CFF) / (1 + s * cl.RVS * cl.CVS)
    YB = s * cl.CIS2 + s * cl.COCP / (1 + s * cl.ROCP * cl.COCP)
    ZAB = cl.RIS2 + 1 / YB
    return Hg * Gm * cl.K_SENSE / (1 + cl.RIS * (s * cl.CIS + 1 / ZAB)) / (1 + cl.RIS2 * YB)

def H_sum(kind, f, fs, gm, RL, Cout, tau_dac=TAU_DAC, nalias=30):
    """(1/T) sum_n H(jw + j n ws) on the frequency vector f [Hz]; ZOH and DAC / op-amp stage poles included, delay z^-1 and the controller not"""
    T = 1 / fs; tot = np.zeros(len(f), complex)
    for n in range(-nalias, nalias + 1):
        s = 2j * np.pi * (f + n * fs)
        zoh = (1 - np.exp(-s * T)) / (s * T)        # n = 0 at f -> 0 is 1; s = 0 never occurs because f > 0
        tot += zoh * plant(kind, s, gm, RL, Cout) / ((1 + s * tau_dac) * (1 + s * TAU_BUF))
    return tot

def controller(f, fs, Kp, Ki, Td=0.0, N=8):
    """Tustin PI (+ optional filtered derivative Kp Td s / (1 + s Td / N), also Tustin) times the one-sample compute delay"""
    z = np.exp(2j * np.pi * f / fs)
    C = Kp + Ki / fs / 2 * (z + 1) / (z - 1)
    if Td > 0:
        tf = Td / N; C = C + Kp * Td * (2 * fs) * (z - 1) / ((z + 1) + 2 * tf * fs * (z - 1))
    return C / z

def margins_d(f, L):
    """(fc [Hz], PM [deg], GM [dB]) of the sampled loop on f up to fs/2.  fc = highest downward unity crossing.
    no crossing and |L| < 1 everywhere -> PM = 180; |L| > 1 up to fs/2 -> PM = -180 (no crossover below Nyquist)."""
    mag = np.abs(L)
    if mag.max() < 1: return (np.nan, 180.0, np.inf)
    ph = np.degrees(np.unwrap(np.angle(L)))
    lm = np.log(mag); ic = np.where(np.diff(np.sign(lm)) < 0)[0]
    if len(ic) == 0: return (np.nan, -180.0, -20 * np.log10(mag[-1]))
    pms = []; fcs = []
    for i in ic:
        t = lm[i] / (lm[i] - lm[i + 1]); pms.append(180 + ph[i] + t * (ph[i + 1] - ph[i])); fcs.append(f[i] * (f[i + 1] / f[i]) ** t)
    ip = np.where(np.diff(np.sign(ph + 180)) != 0)[0]
    gm = np.inf
    if len(ip):
        j = ip[0]; t = (ph[j] + 180) / (ph[j] - ph[j + 1]); gm = -20 * np.log10(np.exp(lm[j] + t * (lm[j + 1] - lm[j])))
    return (max(fcs), min(pms), gm)

def plant_cases(kind, couts=(160e-6, 200e-6, 240e-6), gmf=(0.5, 1.0, 1.5)):
    """operating points: no load, 0.1 A, 1 A, 10 A at 30 V, bleeder 20 mA, gm from the VDMOS table x gm spread (as in mc_final.py), Cout +-20 %"""
    out = []
    for il in (0.0, 0.1, 1.0, 10.0):
        for g in gmf:
            for c in couts:
                out.append(dict(il=il, gmf=g, cout=c, gm=cl.gm_phys(il + 0.02 + 0.003) * g, RL=30 / il if il > 0 else 1e9, scale=sched_scale(il + 0.02 + 0.003)))
    return out

def margins_for(kind, fs, Kp, Ki, cases, f=None, hs=None, tau_dac=TAU_DAC, sched=False):
    f = np.logspace(0, np.log10(fs / 2 * 0.9999), 500) if f is None else f
    res = []
    for k, c in enumerate(cases):
        H = hs[k] if hs is not None else H_sum(kind, f, fs, c['gm'], c['RL'], c['cout'], tau_dac)
        res.append(margins_d(f, (c['scale'] if sched else 1.0) * controller(f, fs, Kp, Ki) * H))
    return np.array(res)

def sched_scale(i_fet_total):
    """gain schedule of the firmware: gm of the VDMOS at full load (10 A) over gm at the measured FET current (nominal table, no spread), limited to 1 .. 100"""
    return float(np.clip(cl.gm_phys(10.023) / cl.gm_phys(max(i_fet_total, 0.002)), 1.0, 100.0))

def retune(kind, fs, cases, pm_min=45.0, gm_min=6.0, tau_dac=TAU_DAC, tds=(0.0,), obj='fc', sched=False):
    """grid search of (Kp, Ki): maximise the lowest crossover frequency over the cases (obj='fc') or the integral gain Ki (obj='ki'), subject to PM >= pm_min and GM >= gm_min on every case"""
    f = np.logspace(0, np.log10(fs / 2 * 0.9999), 500)
    hs = [H_sum(kind, f, fs, c['gm'], c['RL'], c['cout'], tau_dac) for c in cases]
    sc = [c['scale'] if sched else 1.0 for c in cases]      # gain-schedule factor of each case (1 without scheduling)
    best = None
    for Td in tds:
      for Kp in np.logspace(-3, 1, 33):
        for Ki in np.logspace(1, 7, 49):
            C = controller(f, fs, Kp, Ki, Td)
            m = np.array([margins_d(f, s_ * C * H) for s_, H in zip(sc, hs)])
            if np.any(np.isnan(m[:, 1])) or m[:, 1].min() < pm_min or m[:, 2].min() < gm_min: continue
            fcmin = np.nanmin(m[:, 0]) if np.isfinite(m[:, 0]).any() else 0
            score = fcmin if obj == 'fc' else Ki
            if best is None or score > best[0]: best = (score, Kp, Ki, m[:, 1].min(), m[:, 2].min(), np.nanmax(m[:, 0]), Td)
    return best
