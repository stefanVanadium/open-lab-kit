"""ngspice .ac check of the small-signal model at the FINAL design (psu_tb_aw.py defaults: Cff network, 20 mA bleeder, CV 220p/3.6k, CC 270p/3.3k).
ac_check.py only injects into the old Bvs source (no Cff network), so it cannot be used for the final CV loop; this file does the injection in the Cff network's buffer source.
usage: NGLIB=<libngspice.so> python ac_final_check.py     prints crossover / PM / GM of ngspice and of control_lib (gm from the bias current, same as mc_final.py)"""
import os, sys, json, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ac_check as ac, control_lib as cl
tb = ac.tb; tmp = ac.tmp

def ngspice_loop(kind, vset, iset, rl, cout='200u'):
    com = tb.COMMON.replace('{COUT}', '')
    assert f'Cout1 vpre co {cout}' in com
    if kind == 'cv':
        anchor = 'Bvs vsr 0 V = v(vdiv)*25/24'; assert anchor in com, 'Cff network not in the netlist'
        com = com.replace(anchor, 'Bvs vsi 0 V = v(vdiv)*25/24\nVinj vsr vsi dc 0 ac 1'); a, b = 'vsi', 'vsr'
    else:
        anchor = 'Bis isr0 0 V = 50*v(sh)'; assert anchor in com
        com = com.replace(anchor, 'Bis isi 0 V = 50*v(sh)\nVinj isr0 isi dc 0 ac 1'); a, b = 'isi', 'isr0'
    V = min(vset, iset * rl); vp = V * 1.0135 + 2.63; pg = 3.95 if kind == 'cc' else 3.5
    nodeset = f'.nodeset v(vpre)={vp} v(outn)={vp - V} v(passg)={pg} v(cvout)={pg - 0.6} v(ccout)={pg - 0.6} v(vdiv)={V / 25} v(vsx)={V}'
    cir = f'* ac {kind}\n' + com + f'''
Vset vset 0 {vset/24}
Viset iset 0 {iset*0.25}
Vrl rl 0 {rl}
.options reltol=1e-3 abstol=1n vntol=1u method=gear itl4=100 itl1=1000 itl2=1000 gmin=1e-11
{nodeset}
.control
op
print v(vpre)-v(outn) v(sh)/0.005 v(passg)
ac dec 60 1 10Meg
let Lg = -v({a})/v({b})
wrdata {tmp}/acf_{kind}.dat Lg
.endc
.end
'''
    p = f'{tmp}/acf_{kind}.dat'
    if os.path.exists(p): os.remove(p)
    r = ac.spice(cir, 'acf_' + kind); d = np.loadtxt(p)
    import re
    m = dict(re.findall(r'(v\(vpre\)-v\(outn\)|v\(sh\)/0\.005)\s*=\s*([-\d.e+]+)', r.stdout))
    return d[:, 0], d[:, 1] + 1j * d[:, 2], {k: float(v) for k, v in m.items()}

if __name__ == '__main__':
    rows = []
    for kind, vset, iset, rl in (('cv', 30, 10, 30), ('cv', 30, 10, 10), ('cv', 30, 10, 6), ('cc', 30, 1, 3), ('cc', 30, 2, 3), ('cc', 30, 4, 3)):
        try: f, L, op = ngspice_loop(kind, vset, iset, rl)
        except Exception as e: print('no result', kind, rl, type(e).__name__, str(e)[:100]); continue
        iout = op.get('v(sh)/0.005', np.nan); itot = iout + 0.02 + 0.003 if kind == 'cv' else iout + 0.003      # bleeder 20 mA is in the netlist; in CC the output current is set by the loop
        itot = iout + 0.02 + 0.003
        gm = cl.gm_phys(itot); s = 2j * np.pi * f
        if kind == 'cv': Lm = cl.L_freq(s, 'cv', 220e-12, 3.6e3, 1e-15, gm, rl, 200e-6, cff=1e-9)
        else: Lm = cl.L_freq(s, 'cc', 270e-12, 3.3e3, 1e-15, gm, rl, 200e-6)
        band = (f > 100) & (f < 2e5)
        dev = float(np.max(np.abs(20 * np.log10(np.abs(Lm[band]) / np.abs(L[band])))))
        rows.append(dict(kind=kind, RL=rl, Iout=round(iout, 3), gm=round(gm, 2), spice=[round(float(x), 1) for x in cl.margins(f, L)], model=[round(float(x), 1) for x in cl.margins(f, Lm)], max_dev_dB_100Hz_200kHz=round(dev, 1)))
    for r in rows: print(json.dumps(r))
    shutil.rmtree(tmp, ignore_errors=True)
