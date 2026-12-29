"""従来の連続掃引検査に新しい4組の配管を加える。専用の一時ライブラリを作る。"""
from pathlib import Path
import ctypes as ct
import sys
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'spray21')]
from spindrift52 import jet
import clearance_bake as old


def build():
    lib=original()
    fittings=np.ascontiguousarray(np.load(jet.OUT.parent/'tripo26/manifolds.npy'),dtype='f').reshape(-1,9)
    lib.addFittings.argtypes=[ct.c_int,ct.c_void_p]
    lib.addFittings.restype=None
    lib.addFittings(len(fittings),fittings.ctypes.data)
    # 着水前の子は表示幅ゼロだが、衝突判定は入射粒の幅を使う。
    # そのままでは給水管へ衝突済みの親から子だけが現れる。
    check=lib.check
    ids,rank,*_=jet.fragments()
    first=np.flatnonzero(rank==0)[ids]
    def inspect(f,n,ptr,state):
        rows=np.ctypeslib.as_array((ct.c_double*(17*n)).from_address(ptr)).reshape(n,17)
        since=rows[:,16]
        for column,limit in [(12,0.),(13,1.)]:
            incoming=since<limit
            rows[incoming,column]=rows[first[incoming],column]
        check(f,n,ptr,state)
    lib.check=inspect
    return lib


if __name__=='__main__':
    jet.OUT.mkdir(exist_ok=True)
    old.OUT=jet.OUT
    old.LAST=jet.END
    old.steel_check.VALIDATE+=''' 
extern "C" void addFittings(int n, const float *data){
    stationary.b.clear();
    for(int i=0;i<n;++i){
        Tri tri{}; copy_n(data+9*i,9,tri.data);
        tri.part=200; tri.face=i; tri.port=-1;
        stationary.a.push_back(tri);
    }
    stationary.build(0,stationary.a.size());
}
'''
    original=old.build
    old.build=build
    old.bake(jet.drops)
