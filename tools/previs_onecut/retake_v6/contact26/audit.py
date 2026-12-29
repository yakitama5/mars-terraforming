from pathlib import Path
import sys,json,subprocess,ctypes as ct,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
R=HERE.parent
V=R.parent/'assets/v6_retake_assets'
OUT=V/'contact26'
STEEL=V/'scene05/steel01'
sys.path[:0]=[str(R/'spray21'),str(R/'scene05'),str(R/'ignition26')]
import steel_native,steel_check,clearance_bake,clearance,flow,facet,brine
MODEL=V/'tripo26/manifolds.npy'
def build():
    src=steel_native.ENGINE.split('struct Result{')[0]+steel_check.VALIDATE+(HERE/'test.cpp').read_text()
    libpath=OUT/'test.dylib'
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib','-x','c++','-','-o',str(libpath)],input=src,text=True,check=True)
    lib=ct.CDLL(str(libpath))
    for name in ['init','inspect','trace','segments']:
        fn=getattr(lib,name)
        fn.argtypes=[ct.c_int,ct.c_void_p]+([] if name=='init' else [ct.c_void_p])
        fn.restype=None
    t=np.load(MODEL)
    assert t.dtype==np.float32 and len(t)%4==0
    lib.init(len(t)//4,np.ascontiguousarray(t).ctypes.data)
    return lib

def old(lib):
    table=np.memmap(STEEL/'exposures.bin',mode='r',dtype='f').reshape(-1,10)
    hit=np.zeros(len(table),'i')
    lib.inspect(len(table),table.ctypes.data,hit.ctypes.data)
    for k in range(3):
        m=(table[:,0]>=195)&(table[:,1]==k)
        h=table[m&(hit>0)]
        print(k,m.sum(),len(h),np.unique(h[:,0]),np.unique(hit[m],return_counts=True),flush=True)
    np.save(OUT/'hits.npy',hit)
    q=np.load(STEEL/'tracks.npy')
    assert q.dtype==np.float64 and q.flags.c_contiguous
    time=np.full(len(q),np.inf)
    lib.trace(len(q),q.ctypes.data,time.ctypes.data)
    np.save(OUT/'times.npy',time)
    print(np.unique(q[np.isfinite(time),2],return_counts=True))
if __name__=='__main__':old(build())
