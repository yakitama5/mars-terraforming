"""各口共通の掃引。共通の検査ソースは変更せず、このプロセスだけで口金を差し替える。"""
import sys, inspect
from pathlib import Path
import ctypes as ct
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'spray21')]
from aerosol68 import jet
import clearance_bake as old


def build():
    lib=original()
    fittings=np.ascontiguousarray(np.load(jet.OUT.parent/'tripo26/manifolds.npy'),dtype='f').reshape(-1,9)
    lib.addFittings.argtypes=[ct.c_int,ct.c_void_p]
    lib.addFittings.restype=None
    lib.addFittings(len(fittings),fittings.ctypes.data)
    return lib


if __name__=='__main__':
    jet.OUT.mkdir(exist_ok=True)
    old.OUT=jet.OUT
    old.FIRST,old.LAST=jet.START,jet.END
    cpp=(old.HERE/'clearance.cpp').read_text()
    cpp=cpp.replace('nozzles[2]', 'nozzles[10]')
    cpp=cpp.replace('t.port == 4 ? nozzles[0] : t.port == 6 ? nozzles[1] : otherFeeds',
        't.port>=0 && t.port<10 ? nozzles[t.port] : otherFeeds')
    cpp=cpp.replace('&nozzles[0],&nozzles[1],', ''.join('&nozzles[%d],'%i for i in range(10)))
    cpp=cpp.replace('if (test(otherFeeds,0,a,b,r) || test(nozzles[port==4],0,a,b,r)) return 4;',
        'if (test(otherFeeds,0,a,b,r)) return 4; for(int j=0;j<10;++j) if(j!=port && test(nozzles[j],0,a,b,r)) return 4;')
    cpp=cpp.replace('nozzles[port==6]', 'nozzles[port]')
    cpp=cpp.replace('thread a(worker),b(worker),c(worker);worker();a.join();b.join();c.join();','thread a(worker);worker();a.join();')
    (jet.OUT/'clearance.cpp').write_text(cpp)
    old.HERE=jet.OUT
    old.steel_check.VALIDATE+="""
extern "C" void addFittings(int n, const float *data){
    stationary.b.clear();
    for(int i=0;i<n;++i){
        Tri tri{}; copy_n(data+9*i,9,tri.data);
        tri.part=200; tri.face=i; tri.port=-1;
        stationary.a.push_back(tri);
    }
    stationary.build(0,stationary.a.size());
}
"""
    original=old.build
    old.build=build
    src=inspect.getsource(old.bake).replace('(port==4)|(port==6)','np.isin(port,jet.PORTS)')
    old.jet=jet
    exec(src,vars(old))
    old.bake(jet.drops)
