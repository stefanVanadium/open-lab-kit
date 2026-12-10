"""Run an ngspice netlist through KiCad's libngspice (no ngspice binary needed).
usage: python3 ng.py netlist.cir   (the netlist's .control block does the analysis and wrdata)"""
import ctypes, sys, os
LIB=os.environ.get('NGLIB')
ng=ctypes.CDLL(LIB)
log=[]
SC=ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
SS=ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
CE=ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
def sc(s,i,p): log.append(s.decode(errors='replace')); return 0
def ss(s,i,p): return 0
def ce(a,b,c,i,p): return 0
cbs=[SC(sc),SS(ss),CE(ce)]
ng.ngSpice_Init(cbs[0],cbs[1],cbs[2],None,None,None,None)
ng.ngSpice_Command(f'source {sys.argv[1]}'.encode())
out='\n'.join(log)
print('\n'.join(l for l in log if any(k in l.lower() for k in ('error','warning','meas','=','fail'))) [-6000:])
