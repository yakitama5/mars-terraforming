"""CPU専用。既存の検査用三角形を読み、個別撮影時には不要な接触履歴を圧縮する。"""
import ctypes as ct
import json
import subprocess
import sys
import numpy as np
from clearance import HERE, ROOT, OUT, FIRST, LAST, signature

sys.path.insert(0, str(HERE.parent/'scene05'))
import steel_native
import steel_check

STEEL = ROOT/'steel01'


def build():
    OUT.mkdir(exist_ok=True)
    code = (steel_native.ENGINE.split('struct Track{')[0] + steel_check.VALIDATE
            + (HERE/'clearance.cpp').read_text())
    path = OUT/'clearance.dylib'
    subprocess.run(['clang++', '-O3', '-std=c++17', '-dynamiclib', '-x', 'c++', '-',
                    '-o', str(path)], text=True, input=code, check=True)
    lib = ct.CDLL(str(path))
    lib.setup.argtypes = [ct.c_char_p]
    lib.pose.argtypes = [ct.c_int, ct.c_void_p, ct.c_double]
    lib.check.argtypes = [ct.c_int, ct.c_int, ct.c_void_p, ct.c_void_p]
    lib.audit.argtypes = [ct.c_int, ct.c_int, ct.c_void_p]
    lib.setup.restype = lib.pose.restype = lib.check.restype = None
    lib.setup(bytes(STEEL))
    return lib


class Supports:
    def __init__(self):
        self.arms = []
        self.previous = None
        with np.load(ROOT/'previewJet15R/release.npz') as data:
            self.frames = data['frames']
            for j in range(4):
                k = f'jaw{j}_'
                assert np.allclose(data[k+'direction'], [0, 0, 1])
                for i in range(len(data[k+'names'])):
                    v = data[k+str(i)].astype(float)
                    t = data[k+str(i)+'_faces']
                    self.arms.append((v, t, data[k+'bind'].astype(float),
                                      data[k+'rotation'], data[k+'stroke']*(i == 1)))

    def update(self, lib, f):
        # 各頂点が中央姿勢から動ける最大距離を加算。角度とストロークは表の全節点を含む。
        lo, hi = np.clip([f-1, f+.25], self.frames[0], self.frames[-1])
        if self.previous == (lo, hi):
            return
        self.previous = lo, hi
        times = np.r_[.5*(lo+hi), lo, hi, self.frames[(self.frames>lo)&(self.frames<hi)]]
        triangles = []
        margin = 0.
        for v, ids, bind, rotation, stroke in self.arms:
            angle = np.interp(times, self.frames, rotation)
            slide = np.interp(times, self.frames, stroke)
            reach = np.linalg.norm(v[:, :2], axis=1).max()
            error = reach*abs(angle-angle[0]) + abs(slide-slide[0])
            margin = max(margin, np.linalg.norm(bind[:3, :3], 2)*error.max())
            c, s = np.cos(angle[0]), np.sin(angle[0])
            pos = v @ [[c, s, 0], [-s, c, 0], [0, 0, 1]]
            pos[:, 2] += slide[0]
            triangles.append((pos @ bind[:3, :3].T + bind[:3, 3])[ids])
        p = np.ascontiguousarray(np.vstack(triangles), dtype='f')
        lib.pose(len(p), p.ctypes.data, margin)


def bake(drops):
    lib = build()
    arms = Supports()
    visible, signatures, frames = [], [], {}
    first = max(1, FIRST - int(np.ceil(np.max(drops(FIRST)['age'])*30)))
    state = None
    audited = 0
    for f in range(first, LAST+1):
        d = drops(f)
        p, age, port = d['p'], d['age'], d['port']
        radius = d['r'] * np.maximum(1., d['ratio'])
        if state is None:
            state = np.full(len(age), 5, 'i')
            prev, width, birth = p, radius, np.full_like(age, -np.inf)
        assert np.all((port==4)|(port==6)) and np.all(age>=0)
        born = f - 30*age
        new = np.abs(born-birth) > 1.e-4
        state[new] = 5
        stopped = (state>=1)&(state<=4)
        start = np.where(new[:, None], d['origin'], prev)
        rows = np.ascontiguousarray(np.column_stack((start, p, d['v'], d['landing_point'], radius,
                                    np.where(new, radius, width), age, port,
                                    30*(age-d['time']))), dtype='d')
        assert np.isfinite(rows).all() and np.min(radius)>=0
        arms.update(lib, f)
        lib.check(f, len(rows), rows.ctypes.data, state.ctypes.data)
        assert np.all((state[stopped]>=1)&(state[stopped]<=4))
        prev, width, birth = p, radius, born
        if f < FIRST:
            continue
        mask = state==0
        visible.append(np.packbits(mask))
        signatures.append(signature(d))
        active = d['r']>0
        live = mask & active
        check = np.ascontiguousarray(np.column_stack((p[live], d['v'][live], radius[live])), dtype='d')
        if lib.audit(f, len(check), check.ctypes.data):
            raise ValueError(f'F{f} で表示粒の実露光が設備に干渉')
        audited += len(check)
        counts = np.bincount(state[active], minlength=7)
        frames[f] = [int(active.sum()), *counts.tolist(), int((active & mask & d['hit']).sum())]
        if f % 20 == 0:
            print(f, frames[f], flush=True)
    report = dict(first=first, audited=audited, violations=0, columns=['raw','visible','steel','arms','ship','feeds','gate',
                                        'floor','visible_after_splash'], frames=frames,
                  totals=np.sum(list(frames.values()), axis=0).tolist())
    np.savez_compressed(OUT/'mask.npz', visible=visible, signatures=signatures)
    (OUT/'result.json').write_text(json.dumps(report, indent=1))
    print(report['totals'])


if __name__ == '__main__':
    from flow import drops
    bake(drops)
