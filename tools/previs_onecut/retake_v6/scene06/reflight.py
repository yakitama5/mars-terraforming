"""全粒子の着地点を三角面ごとに探し、初回接触で必ず打ち切る。"""
from pathlib import Path
import ctypes as ct
import subprocess
import sys
import time
import numpy as np
import deposit as bed
from deposit import eject06, sha, read, dump

CPP=Path(__file__).with_name('flight_grid.cpp')

def solver(directory):
    binary=directory/'flight_grid.dylib'
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib','-ffp-contract=off',
                    str(CPP),'-o',str(binary)],check=True)
    run=ct.CDLL(str(binary)).contacts
    q=np.ctypeslib.ndpointer(dtype='float64',flags=['C_CONTIGUOUS'])
    run.argtypes=[ct.c_int,q,q,q,ct.c_int,q,q,q,q,q,ct.POINTER(ct.c_longlong)]
    run.restype=ct.c_int
    return run

def f64(x):
    return np.ascontiguousarray(x,dtype=np.float64)

def build(index):
    bed.choose(index)
    dst=eject06.DST
    dst.mkdir(exist_ok=True)
    assert not (dst/'evidence.json').exists()
    run=solver(dst)
    audit=[]
    original=eject06.Ground

    class Surface(original):
        def __init__(self):
            super().__init__()
            self.f.a,self.flat,self.delta=map(f64,(self.f.a,self.flat,self.delta))

        def height(self,x,y,t):
            # 出発点と衝突の双方で保存されたfloat32座標そのものに沿って分割。
            a=self.f.a
            n=len(a)
            i=np.searchsorted(a,x,'right')-1
            j=np.searchsorted(a,y,'right')-1
            u=(x-a[i])/(a[i+1]-a[i])
            v=(y-a[j])/(a[j+1]-a[j])
            k=n*j+i
            m=k+np.where(u>v,1,n)
            def sample(z):
                return z[k]*(1-np.maximum(u,v))+z[m]*abs(u-v)+z[k+n+1]*np.minimum(u,v)
            return sample(self.flat)+eject06.compression(t)*sample(self.delta)

        def hit(self,p,v,begin,edge):
            assert p.shape==v.shape==(len(begin),3) and edge.shape==begin.shape
            t0=time.monotonic()
            faces=ct.c_longlong()
            duration=np.empty(len(begin))
            error=run(len(self.f.a),self.f.a,self.flat,self.delta,len(begin),f64(p),f64(v),
                      f64(begin),f64(edge),duration,ct.byref(faces))
            assert error<0,(error,p[error],v[error],begin[error])
            gap=self.clearance(p,v,begin,duration,edge)
            row=dict(paths=len(duration),tested_intervals=faces.value,
                     seconds=time.monotonic()-t0,error_mm=float(1e3*np.max(abs(gap))),
                     under_cutoff=int((duration<.0003).sum()))
            print('SOLVED',row,flush=True)
            assert row['error_mm']<1e-6
            audit.append(row)
            return duration
    try:
        eject06.Ground=Surface
        eject06.generate()
    finally:
        eject06.Ground=original
    rec=read(dst/'evidence.json')
    rec.update(solver=sha(CPP),host=sha(Path(__file__)),intervals=audit)
    dump(dst/'evidence.json',rec)

if __name__=='__main__':build(int(sys.argv[1]))
