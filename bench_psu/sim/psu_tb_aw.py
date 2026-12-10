"""bench_psu linear stage testbench (ngspice via libngspice). Values mirror sheets/linear.py and prereg.py.
LM5177 is behavioural: it regulates FB = ATRK at ~5 kHz bandwidth, sources up to 15 A, sinks 0 A (worst case for SOA).
Op-amps: single-pole macro, 10 MHz GBW, rails -4.9 / 11.9 V, internal clamp (no unrealistic wind-up)."""
import subprocess, sys, os, numpy as np, json
HERE=os.path.dirname(os.path.abspath(__file__))
COMMON_T='''
.model DSW D(Is=2n N=1.9 Rs=0.5 Cjo=2p)
.model DSCH D(Is=50u N=1.05 Rs=10m Cjo=300p)
.model DZ12 D(Is=1n Rs=5 Bv=12 Ibv=1m Cjo=50p)
.model DID D(Is=1e-14 N=0.1)
.model DBAT D(Is=2e-7 N=1.02 Rs=1 Cjo=10p)
.model IPP VDMOS(Vto=3.2 Kp=25 Rd=2m Rs=1m Rg=1 lambda=0.002 Cgdmax=1.5n Cgdmin=15p a=0.4 Cgs=5n Cjo=1.2n Is=1e-11 Rb=3m ksubthres=0.12)
.subckt OPAMP inp inn out
G1 0 int inp inn 1000
R1 int 0 1k
C1 int 0 15.9u
D1 int ch DID
Vch ch 0 12.5
D2 cl int DID
Vcl cl 0 -5.5
Bo oi 0 V = max(-4.9, min(11.9, v(int)))
Ro oi out 20
.ends
V12 v12 0 12
* --- LM5177 behavioural: FB = V_PRE/62.73 regulated to ATRK
Batrk atr0 0 V = min(1.0, (v(vpre)-v(outn))*10/619 + 0.0319 + 0.010)
Ratrk atr0 atrk 1k
Catrk atrk 0 {CATRK}
Bpre 0 vpre I = max(0, min(15, 10.4*(v(atrk)*62.73 - v(vpre))))
Cpre vpre 0 330u
Rpre vpre 0 1Meg
* --- output
Cout1 vpre co {COUT}
Resr co outn 0.1
Cout2 vpre outn 1u
Rbl vpre outn 10k
{BLEED}
Dclp1 outn vpre DSCH
Dclp2 0 outn DSCH
Bload vpre outn I = v(vpre,outn)/v(rl)
* --- pass stage (2x IPP075N15N3G, 47R gate, 2x0R1 ballast each)
Rpu v12 passg {RPU}
Rg1 passg g1 47
Rg2 passg g2 47
M1 outn g1 s1 IPP
M2 outn g2 s2 IPP
Rb1 s1 pb 0.05
Rb2 s2 pb 0.05
Rsw pb sh 0.014
Rsh sh 0 0.005
* --- sense
{FBNET}
Rvs vsr vsense 100
Cvs vsense 0 1n
Bis isr0 0 V = 50*v(sh)
Ris isr0 isr 1k
Cis isr 0 0.8n
Ris2 isr isense 100
Cis2 isense 0 1n
Rocp isense isf 1k
Cocp isf 0 10n
V5 v5 0 5
* --- CV integrator, anti-windup: 1k series, feedback and BAT54S clamp (AGND / +5V) at the node after it
Rcv1 vsense cvn 10k
Ccv1 cvn cvrc {CCV1}
Rcv2 cvrc cvout {RCV2}
Ccv2 cvn cvout {CCVP}
Xcv vset cvn cvoa OPAMP
Rcvs cvoa cvout {RSCV}
{XCL}
Dcvh cvout v5 DBAT
Dcvl 0 cvout DBAT
Dcv passg cvout DSW
* --- CC integrator + foldback
Rcc1 isense ccn 10k
Ccc1 ccn ccrc {CCC1}
Rcc2 ccrc ccout {RCC2}
Ccc2 ccn ccout {CCCP}
Xcc iset ccn ccoa OPAMP
Rccs ccoa ccout {RS}
Dcch ccout v5 DBAT
Dccl 0 ccout DBAT
Dcc passg ccout DSW
Dfz foldz outn DZ12
Rfz foldz ccn 270k
'''
AW=os.environ.get('AW','1')=='1'
COMMON=COMMON_T.replace('{RS}',os.environ.get('RS','330')).replace('{RPU}',os.environ.get('RPU','2.2k'))
for _k,_d in (('CATRK','10n'),('COUT','200u'),('RSCV','1k'),('XCL','Dxcl cvout ccout DBAT'),('CCV1','220p'),('RCV2','3.6k'),('CCVP','1f'),('CCC1','270p'),('RCC2','3.3k'),('CCCP','1f')): COMMON=COMMON.replace('{'+_k+'}',os.environ.get(_k,_d))
# Sense path: the schematic's diff amp gives V_SENSE = Vout/24.  Cff (CFF, default 1n) sits across the 240k input resistors; modelled as the differential
# network 240k || Cff over 10k with an ideal buffer (gain 25/24, so the DC ratio stays 1/24).  CFF=0 gives the plain ideal Vout/24 source.
# Bleeder: ideal constant current sink V_PRE -> OUT_N (IBLEED, default 20 mA; the schematic has 2 x BSP135 + 82R, about 10 mA each).  IBLEED=0 removes it.
_cff = os.environ.get('CFF', '1n'); _ib = os.environ.get('IBLEED', '0.02')
_fb = 'Bvs vsr 0 V = v(vpre,outn)/24' if _cff in ('0', '') else f'Bvo vsx 0 V = v(vpre,outn)\nRtd vsx vdiv 240k\nCff vsx vdiv {_cff}\nRbd vdiv 0 10k\nBvs vsr 0 V = v(vdiv)*25/24'
COMMON=COMMON.replace('{FBNET}',_fb).replace('{BLEED}','' if float(_ib or 0)==0 else f'Bbleed vpre outn I = {_ib}')
OUT=os.environ.get('OUT',HERE)   # where the .cir/.dat/.npz files go (default: this folder; delete them before committing)
def pwl(pts): return 'PWL(' + ' '.join(f'{t}m {v}' for t,v in pts) + ')'
TESTS={
 'T1_cv_load_step':   dict(vset=[(0,30)], iset=[(0,10)], rl=[(0,30),(4,30),(4.001,3),(7,3),(7.001,30)], tend=10),
 'T2_cc_load_step':   dict(vset=[(0,30)], iset=[(0,5)],  rl=[(0,3),(4,3),(4.001,1.5),(7,1.5),(7.001,3)], tend=10),
 'T3_cv_cc_handover': dict(vset=[(0,30)], iset=[(0,5)],  rl=[(0,30),(4,30),(4.001,3),(7,3),(7.001,30)], tend=10),
 'T4_short_at_60V':   dict(vset=[(0,60)], iset=[(0,10)], rl=[(0,60),(4,60),(4.001,0.01),(12,0.01),(12.001,60)], tend=16),
 'T5_startup_30V':    dict(vset=[(0,0),(2,0),(2.001,30)], iset=[(0,10)], rl=[(0,30)], tend=8),
 'T6_startup_ramp_3V_per_ms': dict(vset=[(0,0),(2,0),(12,30)], iset=[(0,10)], rl=[(0,30)], tend=16),
 'T7_noload_step_0p2V': dict(vset=[(0,0),(2,0),(12,30),(30,30),(30.001,30.2)], iset=[(0,10)], rl=[(0,6000)], tend=100),   # ramp first: the operating point at no load does not converge at 30 V
}
def run(name,t):
    vo0=t['vset'][0][1]
    # operating point help: the divider node and the output at the first VSET value; if ngspice still fails, retry with higher iteration limits
    nodeset=f'.nodeset v(vdiv)={vo0/25} v(vsx)={vo0}\n' if (_cff not in ('0','') and vo0>0) else ''
    for attempt in (0,1):
        cir=f'* {name}\n'+COMMON+f'''
Vset vset 0 {pwl([(a,b/24) for a,b in t['vset']])}
Viset iset 0 {pwl([(a,b*0.25) for a,b in t['iset']])}
Vrl rl 0 {pwl(t['rl'])}
.options reltol=1e-3 abstol=1n vntol=1u method=gear itl4=100{' itl1=1000 itl2=1000 gmin=1e-11' if attempt else ''}
{nodeset}.control
tran 0.5u {t['tend']}m
wrdata {OUT}/{name}.dat v(vpre) v(outn) v(sh) v(s1) v(pb) v(isf) v(passg) v(cvout) v(ccout) v(atrk)
.endc
.end
'''
        p=f'{OUT}/{name}.cir'; open(p,'w').write(cir)
        r=subprocess.run([sys.executable,f'{HERE}/ng.py',p],capture_output=True,text=True,env=os.environ)
        if 'source stepping failed' not in r.stdout+r.stderr: break
    d=np.loadtxt(f'{OUT}/{name}.dat'); t_=d[:,0]
    v=lambda k: d[:,1+2*k]
    vpre,outn,sh,s1,pb,isf,pg,cvo,cco,atr=[v(k) for k in range(10)]
    vout=vpre-outn; iout=sh/0.005; i1=(s1-pb)/0.05; p1=(outn-s1)*i1
    return dict(t=t_,vout=vout,iout=iout,vds=outn,p1=p1,i1=i1,isf=isf,vpre=vpre,pg=pg,cvo=cvo,cco=cco,atr=atr,log=r.stdout[-1500:]+r.stderr[-800:])
if __name__=='__main__':
    res={}
    for n,t in TESTS.items():
        R=run(n,t); np.savez(f'{OUT}/{n}.npz',**{k:R[k] for k in R if k!='log'})
        tt=R['t']*1e3
        def win(a,b): return (tt>=a)&(tt<b)
        m=dict(log_tail=R['log'][-300:])
        m['vout_before']=float(np.mean(R['vout'][win(3.5,4)])); m['iout_before']=float(np.mean(R['iout'][win(3.5,4)]))
        m['vout_min_after']=float(R['vout'][win(4,7)].min()); m['vout_max_after']=float(R['vout'][win(4,t['tend'])].max())
        m['iout_max']=float(R['iout'].max()); m['iout_end_step']=float(np.mean(R['iout'][win(6.5,7)]))
        m['vds_ss']=float(np.mean(R['vds'][win(3.5,4)])); m['vds_max']=float(R['vds'][tt>1].max())
        m['p_fet_max']=float(R['p1'][tt>1].max())
        dt=np.diff(R['t']); m['e_fet_after_4ms_J']=float(np.sum((R['p1'][1:]*dt)[tt[1:]>4]))
        m['isense_f_max']=float(R['isf'][tt>1].max()); m['ocp_trip']=m['isense_f_max']>2.755
        if n.startswith('T7'):
            pre=float(np.mean(R['vout'][win(29.5,30)])); end=float(np.mean(R['vout'][win(95,100)]))
            m['vout_max_after']=float(R['vout'][win(30,100)].max()); m['overshoot_pct']=100*(m['vout_max_after']-end)/(end-pre)
        res[n]=m
    json.dump(res,open(f'{OUT}/results_'+os.environ.get('TAG','x')+'.json','w'),indent=1)
    for n,m in res.items(): print(n, {k:(round(v,3) if isinstance(v,float) else v) for k,v in m.items() if k!='log_tail'})
