"""7番専用の掃引。共通の検査ソースは変更せず、このプロセスだけで口金を差し替える。"""
import sys, inspect
from pathlib import Path
import ctypes as ct
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'spray21')]
from surf59 import jet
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
    cpp=(old.HERE/'clearance.cpp').read_text().replace('port == 6','port == 7').replace('port==6','port==7')
    cpp=cpp.replace('thread a(worker),b(worker),c(worker);worker();a.join();b.join();c.join();','worker();')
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
    src=inspect.getsource(old.bake).replace('(port==4)|(port==6)','port==7')
    exec(src,vars(old))
    old.bake(jet.drops)
