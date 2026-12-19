
import sys,numpy as np,control_lib as cl,sim4_parasitics as sp
from multiprocessing import Pool
F=np.logspace(2,6.3,400)
S5=dict(sp.NEW,rff=47e3,r135=1.5e3,c104=1e-9)
CASES=[('cv',.02,6000),('cv',1.02,30),('cv',10.02,3),('cc',.02,6000),('cc',10.02,3)]
def one(a):
    c,seed,base=a;rng=np.random.default_rng(seed);u=lambda t:1+rng.uniform(-t,t);kw=dict(base)
    for k in('rff','r132','r135','riso'):kw[k]*=u(.015)
    for k in('c104','cf'):kw[k]*=u(.055)
    kw['c103']=220e-12*u(.055);kw['filt']=1e-9*u(.15);kw['cout']=200e-6*rng.uniform(.7,1.2);kw['esr']=float(np.exp(rng.uniform(np.log(.05),np.log(.3))))
    kw['k']=rng.uniform(.5,2);kw['zo']=375*u(.4);kw['c91']=1e-6*rng.uniform(.5,1.1);kw['cgd']=.3e-9*u(.5)
    T=rng.uniform(273,398);g=u(.3)*(300/T)     # junction 0..125 C: gm ~ 1/T at constant current
    n=sp.circuit(c[0],cl.gm_phys(c[1])*g,c[2],**kw);G,C=n.build();b=np.zeros(len(n.n),complex);b[n.n['inj']]=1
    x,o=('VINJ','VRAW') if c[0]=='cv' else ('IINJ','IRAW');r=sp.solve(G,C,b,[n.n[o],n.n[x]],F);fc,pm,gm,_=cl.margins(F,-r[:,0]/r[:,1])
    p=sp.poles(n);p=p[np.abs(p)<2*np.pi*1e9];return fc,pm,gm,float((p.real<0).all())
if __name__=='__main__':
    N=int(sys.argv[1])
    with Pool(8) as P:
        for nm,b in(('SIM-4 values',sp.NEW),('SIM-5 values',S5)):
            for c in CASES:
                fc,pm,gm,st=np.array(P.map(one,[(c,s,b) for s in range(N)],chunksize=50)).T
                print(f"{nm} {c[0]} {c[1]:5} A | unstable {int((st<1).sum())}/{N} | PM min/1%/med {pm.min():.0f}/{np.percentile(pm,1):.0f}/{np.median(pm):.0f} | GM min/1%/med {gm.min():.1f}/{np.percentile(gm,1):.1f}/{np.median(gm):.1f} | fc kHz min/med/max {fc.min()/1e3:.1f}/{np.median(fc)/1e3:.1f}/{fc.max()/1e3:.1f} | PM>=45 and GM>=6: {100*((pm>=45)&(gm>=6)).mean():.1f}%",flush=True)
