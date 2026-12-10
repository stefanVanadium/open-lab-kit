import numpy as np, itertools
f=np.logspace(0,7,20000); s=2j*np.pi*f
C=101e-6; import os; CO=float(os.environ.get('CO','100e-6')); GBW=10e6; Cg=2*5.5e-9
def Gc(R1,C1,R2,Cp,Rs,Rpu):
    Zf=1/(1/(R2+1/(s*C1))+s*Cp); ideal=Zf/R1
    Rg=47/2+Rs/2   # gate driven through diode + series R (approx)
    return ideal/(1+(1+ideal)*s/(2*np.pi*GBW))/(1+s*Rg*Cg)
def pm(T):
    i=np.where(np.diff(np.sign(np.abs(T)-1)))[0]
    if len(i)==0: return (None,None)
    k=i[-1]; return (round(f[k]), round(180+np.degrees(np.angle(T[k])),1))
def worst(cv,cc):
    r=[]
    for gm in (2,20,60):
        gme=gm/(1+gm*0.05)*2
        for RL in (3,30,6000):
            ZL=1/(1/RL+1/(0.1+1/(s*CO))+s*1e-6)
            r.append(('cv',gm,RL)+pm(Gc(*cv)*gme*ZL/24)); r.append(('cc',gm,RL)+pm(Gc(*cc)*gme*0.25))
    return r
for name,cv,cc in [('now',(10e3,68e-9,10e3,100e-12,330,2.2e3),(10e3,39e-9,100,100e-12,330,2.2e3)),
                   ('A',(10e3,4.7e-9,47e3,22e-12,330,2.2e3),(10e3,4.7e-9,2.2e3,22e-12,330,2.2e3)),
                   ('B',(10e3,10e-9,22e3,47e-12,330,2.2e3),(10e3,10e-9,1e3,47e-12,330,2.2e3))]:
    r=worst(cv,cc)
    cvs=[x for x in r if x[0]=='cv']; ccs=[x for x in r if x[0]=='cc']
    print(name,'CV fc',min(x[3] or 0 for x in cvs),'-',max(x[3] or 0 for x in cvs),'PMmin',min(x[4] for x in cvs if x[4] is not None),
          '| CC fc',min(x[3] or 0 for x in ccs),'-',max(x[3] or 0 for x in ccs),'PMmin',min(x[4] for x in ccs if x[4] is not None))
