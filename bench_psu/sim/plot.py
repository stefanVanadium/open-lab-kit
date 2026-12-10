"""Plot the SIM results: ideal target, first design (before the anti-windup fix), hand-tuned design, current (optimised) design.
usage: python plot.py [--before DIR] [--before2 DIR] T1_cv_load_step ...
  --before  DIR   npz of the first design (before anti-windup)        -> red
  --before2 DIR   npz of the hand-tuned design (anti-windup, before optimisation) -> orange
  the current design is read from this folder (run psu_tb_aw.py with OUT=<this folder> first)  -> blue
A trace is drawn only if its npz exists."""
import numpy as np, matplotlib, sys, os, re
matplotlib.use('Agg'); import matplotlib.pyplot as plt
H=os.path.dirname(os.path.abspath(__file__))
DATA=os.environ.get('OUT',H)
src=open(f'{H}/psu_tb_aw.py').read()
TESTS=eval(re.search(r'TESTS=(\{.*?\n\})',src,re.S).group(1),{'dict':dict})
args=sys.argv[1:]; before=before2=None
while args[:1] in (['--before'],['--before2']):
    if args[0]=='--before': before=args[1]
    else: before2=args[1]
    args=args[2:]
def pw(pts,t):
    tt=[p[0]*1e-3 for p in pts]; vv=[p[1] for p in pts]
    return np.interp(t,tt,vv) if len(pts)>1 else np.full_like(t,vv[0])
TITLES={'T1':'CV: load jumps 1 A -> 10 A at 30 V (4-7 ms)','T2':'CC limit 5 A: load gets heavier (4-7 ms)',
 'T3':'CV -> CC handover, limit 5 A (4-7 ms)','T4':'Output shorted at 60 V (4-12 ms)','T5':'Start-up, VSET step','T6':'Start-up, VSET ramp 3 V/ms',
 'T7':'No load: VSET +0.2 V at 30 V (30 ms)'}
def load(folder,n):
    p=f'{folder}/{n}.npz' if folder else None
    return np.load(p) if p and os.path.exists(p) else None
for n in args:
    d=np.load(f'{DATA}/{n}.npz'); t=d['t']; T=TESTS[n]; k=n.split('_')[0]
    vset=pw(T['vset'],t); iset=pw(T['iset'],t); rl=pw(T['rl'],t)
    iv=np.minimum(vset,iset*rl); ii=iv/rl
    b1=load(before,n); b2=load(before2,n)
    f,ax=plt.subplots(2,1,figsize=(11,7),sharex=True)
    for a,key,ideal,unit in ((ax[0],'vout',iv,'V'),(ax[1],'iout',ii,'A')):
        a.plot(t*1e3,ideal,'k--',lw=1.5,label='best (ideal target)')
        if b1 is not None: a.plot(b1['t']*1e3,b1[key],color='tab:red',alpha=.8,label='worst (first design, before anti-windup)')
        if b2 is not None: a.plot(b2['t']*1e3,b2[key],color='tab:orange',lw=1.6,label='before optimisation (anti-windup, hand-tuned)')
        a.plot(t*1e3,d[key],color='tab:blue',lw=2,label='current (optimised)')
        hi=max(ideal.max(),d[key].max()); a.set_ylim(-0.05*hi-0.5,hi*1.25+1)
        a.set_ylabel(('Output voltage' if unit=='V' else 'Output current')+f' ({unit})'); a.grid(alpha=.4); a.legend(loc='upper right')
    if k=='T7':
        ax[0].set_ylim(29.9,30.55); ax[0].set_xlim(25,70)
        lo=min(d['iout'][(t>0.03)].min(),0); hi=max(d['iout'][(t>0.03)].max(),(b2['iout'][b2['t']>0.03].max() if b2 is not None else 0)); ax[1].set_ylim(lo-0.01,hi*1.2+0.01)
    ax[1].set_xlabel('time (ms)')
    f.suptitle(k+': '+TITLES.get(k,n)); f.tight_layout(); f.savefig(f'{H}/{n}.png',dpi=110); plt.close(f)
