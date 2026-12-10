"""Validate the small-signal model against ngspice: closed-loop-biased .ac with a voltage injected in the loop
(Bvs for CV, Bis for CC), L = -v(return)/v(injected). Compares crossover / PM / GM and the gain curve.
usage: NGLIB=<libngspice.so> python3 ac_check.py     (needs numpy; control_lib is imported from this folder)
Work files go to a temporary directory."""
import os, sys, re, shutil, tempfile, importlib.util, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import control_lib as cl
tmp = tempfile.mkdtemp(prefix='psu_ac_')
shutil.copy(f'{HERE}/ng.py', tmp)
spec = importlib.util.spec_from_file_location('psu_tb_aw', f'{HERE}/psu_tb_aw.py')
tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
IPP = re.search(r'\.model IPP VDMOS\(.*\)', tb.COMMON).group(0)

def spice(text, name):
    p = f'{tmp}/{name}.cir'; open(p, 'w').write(text)
    import subprocess
    r = subprocess.run([sys.executable, f'{tmp}/ng.py', p], capture_output=True, text=True)
    return r

def fet_gm_table():
    """per-FET gm(Id) at Vds = 3 V from a DC sweep of the same VDMOS model"""
    spice(f'* gm\n{IPP}\nVd d 0 3\nVg g 0 3.5\nM1 d g 0 IPP\n.control\ndc Vg 2.8 4.6 0.005\nwrdata {tmp}/gm.dat i(Vd)\n.endc\n.end\n', 'gm')
    d = np.loadtxt(f'{tmp}/gm.dat'); vg, i = d[:, 0], -d[:, 1]
    return i[1:-1], np.gradient(i, vg)[1:-1]

def loop(kind, vset, iset, rl, cout, inj=True):
    com = tb.COMMON.replace('{COUT}', '').replace('Cout1 vpre co 200u', f'Cout1 vpre co {cout}')
    assert f'Cout1 vpre co {cout}' in com
    if kind == 'cv':
        anchor, repl = 'Bvs vsr 0 V = v(vpre,outn)/24', 'Bvs vsi 0 V = v(vpre,outn)/24\nVinj vsr vsi dc 0 ac 1'
        if os.environ.get('CFF'):   # Cff study: divider with Cff across the 240k top resistor, ideal buffer (the diff amp), DC ratio kept at 1/24
            com = com.replace(anchor, 'Bvo vsx 0 V = v(vpre,outn)\nRtd vsx vdiv 240k\nCff vsx vdiv ' + os.environ['CFF'] + '\nRbd vdiv 0 10k\nBvs vsr 0 V = v(vdiv)*25/24')
            anchor, repl = 'Bvs vsr 0 V = v(vdiv)*25/24', 'Bvs vsi 0 V = v(vdiv)*25/24\nVinj vsr vsi dc 0 ac 1'
        com = com.replace(anchor, repl); a, b = 'vsi', 'vsr'
    else:
        com = com.replace('Bis isr0 0 V = 50*v(sh)', 'Bis isi 0 V = 50*v(sh)\nVinj isr0 isi dc 0 ac 1'); a, b = 'isi', 'isr0'
    V = min(vset, iset * rl); vp = V * 1.0135 + 2.63; pg = 3.95 if kind == 'cc' else 3.5   # nodesets only help the CC op point
    nodeset = f'.nodeset v(passg)={pg} v(outn)={vp - V} v(vpre)={vp} v(cvout)={pg - 0.6} v(ccout)={pg - 0.6}' if kind == 'cc' else ''
    cir = f'* ac {kind}\n' + com + f'''
Vset vset 0 {vset/24}
Viset iset 0 {iset*0.25}
Vrl rl 0 {rl}
.options reltol=1e-3 abstol=1n vntol=1u method=gear itl4=100
{nodeset}
.control
op
print v(vpre)-v(outn) v(sh)/0.005 v(passg)
ac dec 60 1 10Meg
let Lg = -v({a})/v({b})
wrdata {tmp}/ac_{kind}.dat Lg v(cvoa) v(vsense) v(passg) v(sh) v(cvout)
.endc
.end
'''
    if os.path.exists(f'{tmp}/ac_{kind}.dat'): os.remove(f'{tmp}/ac_{kind}.dat')
    r = spice(cir, 'ac_' + kind)
    d = np.loadtxt(f'{tmp}/ac_{kind}.dat')
    m = re.findall(r'(v\(vpre\)-v\(outn\)|v\(sh\)/0\.005|v\(passg\))\s*=\s*([-\d.e+]+)', r.stdout)
    return d[:, 0], d[:, 1] + 1j * d[:, 2], {k: float(v) for k, v in m}

if __name__ == '__main__':
    gi, ggm = fet_gm_table()
    # the .op of the full netlist does not converge near 10 A (VDMOS model), so the grid stops at the currents that do
    CASES = [('cv', 30, 10, 30, '200u'), ('cv', 30, 10, 10, '200u'), ('cv', 30, 10, 6, '200u'), ('cv', 30, 10, 6000, '200u'),
             ('cv', 30, 10, 30, '100u'), ('cv', 30, 10, 30, '220u'), ('cv', 30, 10, 10, '220u'),
             ('cc', 30, 0.5, 3, '200u'), ('cc', 30, 1, 3, '200u'), ('cc', 30, 2, 3, '200u'), ('cc', 30, 3, 3, '200u'), ('cc', 30, 4, 3, '200u')]
    rows = []
    for kind, vset, iset, rl, co in CASES:
        try: f, L, op = loop(kind, vset, iset, rl, co)
        except (OSError, ValueError): print('op did not converge:', kind, vset, iset, rl, co); continue
        cout = float(co.replace('u', 'e-6'))
        iout = op.get('v(sh)/0.005', np.nan); gm = float(np.interp(iout / 2, gi, ggm))
        s = 2j * np.pi * f; p = dict(cl.CURRENT[kind])
        for key, env in (('C1', 'CCV1' if kind == 'cv' else 'CCC1'), ('R2', 'RCV2' if kind == 'cv' else 'RCC2'), ('Cp', 'CCVP' if kind == 'cv' else 'CCCP')):
            if env in os.environ:   # candidate values given as environment variables, same names as psu_tb_aw.py
                x = os.environ[env]; p[key] = float(x[:-1]) * {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'k': 1e3}[x[-1]] if x[-1] in 'fpnuk' else float(x)
        cf = {'cff': float(os.environ['CFF'][:-1]) * {'p': 1e-12, 'n': 1e-9}[os.environ['CFF'][-1]]} if os.environ.get('CFF') and kind == 'cv' else {}
        Lm = cl.L_freq(s, kind, gm=gm, RL=rl, Cout=cout, miller=True, **cf, **p); Ln = cl.L_freq(s, kind, gm=gm, RL=rl, Cout=cout, miller=False, **cf, **p)   # 'model' = with Cgd Miller feedback, default model = without
        band = (f > 100) & (f < 2e5)
        dev = lambda X: float(np.max(np.abs(20 * np.log10(np.abs(X[band]) / np.abs(L[band])))))
        rows.append(dict(kind=kind, vset=vset, iset=iset, RL=rl, Cout=co, Iout=round(iout, 3), gm_fet=round(gm, 2),
                         spice=[round(float(x), 1) for x in cl.margins(f, L)], model_with_miller=[round(float(x), 1) for x in cl.margins(f, Lm)],
                         model=[round(float(x), 1) for x in cl.margins(f, Ln)],
                         max_dev_dB_with_miller=round(dev(Lm), 1), max_dev_dB_no_miller=round(dev(Ln), 1)))
        np.savez(f'{tmp}/L_{kind}_{rl}_{co}_{iset}.npz', f=f, L=L, Lm=Lm, Ln=Ln)
    for r in rows: print(json.dumps(r))
    if os.environ.get('KEEP'): print('files in', tmp)
    else: shutil.rmtree(tmp)
