
import sys,itertools,numpy as np,control_lib as cl,sim4_parasitics as sp
from multiprocessing import Pool
F=np.logspace(2,6.3,350)
def mar(kind,i,RL,kw):
    n=sp.circuit(kind,cl.gm_phys(i),RL,**kw);G,C=n.build();b=np.zeros(len(n.n),complex);b[n.n['inj']]=1
    a,o=('VINJ','VRAW') if kind=='cv' else ('IINJ','IRAW')
    r=sp.solve(G,C,b,[n.n[o],n.n[a]],F);fc,pm,gm,_=cl.margins(F,-r[:,0]/r[:,1]);p=sp.poles(n);p=p[np.abs(p)<2*np.pi*1e9];return fc,pm,gm,bool((p.real<0).all())
def itae(kind,i,RL,kw,T=400e-6,N=1600):
    # disturbance step: CV 1 A load current between the lugs, CC 1 V in series is approximated by the same current step; error = sensed quantity
    n=sp.circuit(kind,cl.gm_phys(i),RL,**kw);G,C=n.build();b=np.zeros(len(n.n));b[n.n['PL']]=-1;b[n.n['NL']]=1
    h=T/N;A=np.linalg.inv(G+C/h);x=np.zeros(len(b));J=0;pk=0;q=(lambda x:(x[n.n['PL']]-x[n.n['NL']])*1e3) if kind=='cv' else (lambda x:x[n.n['ISENSE']]*4e3)
    for k in range(N):
        x=A@(b+C@x/h);e=abs(q(x));J+=e*(k+1)*h*h;pk=max(pk,e)
    return J*1e9,pk   # mV or mA for a 1 A step
ESR=(.05,.1,.3);OP=((.02,6000),(1.02,30),(10.02,3))
def job(a):
    kind,kw=a;base=dict(sp.NEW);base.update(kw);W=[]
    for e in ESR:
        for i,RL in OP:
            m=mar(kind,i,RL,dict(base,esr=e))
            if not m[3] or m[1]<50 or m[2]<10: return None
            W.append(m)
    J=[itae(kind,i,RL,dict(base,esr=e)) for e in (.1,.3) for i,RL in OP[1:]]
    return kind,kw,min(w[1] for w in W),min(w[2] for w in W),sum(j[0] for j in J),[round(j[1],1) for j in J]
def show(nm,kw):
    for kind in('cv','cc'):
        for e in ESR:
            print(nm,kind,'ESR',e,' '.join('%gA fc %.1fk PM %.0f GM %.1f |'%((i,)+(lambda m:(m[0]/1e3,m[1],m[2]))(mar(kind,i,RL,dict(kw,esr=e)))) for i,RL in OP),'ITAE',['%.0f/%.0f'%itae(kind,i,RL,dict(kw,esr=e)) for i,RL in OP[1:]],flush=True)
if __name__=='__main__':
    show('SIM-4',sp.NEW)
    g=[('cv',dict(r132=r,c103=c,rff=f,filt=q)) for r in (1e3,1.5e3,2.2e3,3.3e3) for c in (150e-12,220e-12,330e-12) for f in (33e3,47e3,68e3,100e3) for q in (.47e-9,1e-9,2.2e-9)]+[('cc',dict(r135=r,c104=c,filtc=q)) for r in (1e3,1.5e3,2.2e3,3.3e3) for c in (330e-12,470e-12,560e-12,1e-9) for q in (1e-9,2.2e-9,4.7e-9,10e-9)]
    with Pool(8) as p: R=[r for r in p.map(job,g,chunksize=2) if r]
    for k in('cv','cc'):
        q=sorted((r for r in R if r[0]==k),key=lambda r:r[4]);print(k,'feasible',len(q))
        for r in q[:8]: print('  ',{a:float('%.3g'%b) for a,b in r[1].items()},'PMmin %.0f GMmin %.1f ITAE %.0f'%r[2:5],'peak',r[5])
