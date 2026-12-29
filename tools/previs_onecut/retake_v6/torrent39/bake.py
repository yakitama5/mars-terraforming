"""従来の連続掃引検査に新しい4組の配管を加える。専用の一時ライブラリを作る。"""
from pathlib import Path
import ctypes as ct
import sys
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'spray21')]
from torrent39 import jet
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
