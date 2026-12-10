"""Plot SIM-1 results: ideal target vs. the first design (before the anti-windup fix) vs. the current schematic.
usage: python3 plot.py [--before DIR] T1_cv_load_step ...   (DIR holds npz files from the first design run)"""
import numpy as np, matplotlib, sys, os, re, ast
matplotlib.use('Agg'); import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))
src=open(f'{H}/psu_tb_aw.py').read()
TESTS=eval(re.search(r'TESTS=(\{.*?\n\})',src,re.S).group(1),{'dict':dict})
args=sys.argv[1:]; before=None
if args[:1]==['--before']: before=args[1]; args=args[2:]
def pw(pts,t):
    tt=[p[0]*1e-3 for p in pts]; vv=[p[1] for p in pts]
    return np.interp(t,tt,vv) if len(pts)>1 else np.full_like(t,vv[0])
TITLES={'T1':'CV: load jumps 1 A -> 10 A at 30 V (4-7 ms)','T2':'CC limit 5 A: load gets heavier (4-7 ms)',
 'T3':'CV -> CC handover, limit 5 A (4-7 ms)','T4':'Output shorted at 60 V (4-12 ms)','T5':'Start-up, VSET step','T6':'Start-up, VSET ramp 3 V/ms'}
for n in args:
    d=np.load(f'{H}/{n}.npz'); t=d['t']; T=TESTS[n]
    vset=pw(T['vset'],t); iset=pw(T['iset'],t); rl=pw(T['rl'],t)
    iv=np.minimum(vset,iset*rl); ii=iv/rl
    b=None
    if before and os.path.exists(f'{before}/{n}.npz'): b=np.load(f'{before}/{n}.npz')
    f,ax=plt.subplots(2,1,figsize=(11,7),sharex=True)
    for a,key,ideal,unit in ((ax[0],'vout',iv,'V'),(ax[1],'iout',ii,'A')):
        a.plot(t*1e3,ideal,'k--',lw=1.5,label='best (ideal target)')
        if b is not None: a.plot(b['t']*1e3,b[key],color='tab:red',alpha=.8,label='worst (first design, before fix)')
        a.plot(t*1e3,d[key],color='tab:blue',lw=2,label='current (schematic now)')
        hi=max(ideal.max(),d[key].max()); a.set_ylim(-0.05*hi-0.5,hi*1.25+1)
        a.set_ylabel(('Output voltage' if unit=='V' else 'Output current')+f' ({unit})'); a.grid(alpha=.4); a.legend(loc='upper right')
    ax[1].set_xlabel('time (ms)')
    f.suptitle(n.split('_')[0]+': '+TITLES.get(n.split('_')[0],n)); f.tight_layout(); f.savefig(f'{H}/{n}.png',dpi=110); plt.close(f)
