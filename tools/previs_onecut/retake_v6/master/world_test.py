"""塔を基準にした機体の評価位置・世界変換・予定軌道を全撮影分照合。"""
from timeline import *
import numpy as np

def check(take,complete):
    folder=OUT/'scene05'/take
    sample=[]
    for f in range(17,748):
        p=folder/f'frames/{f:04}.json'
        if not p.exists()and not complete:break
        item=read(p)
        assert item['frame']==f
        state=item['vfx']
        xyz=np.array(state['evaluated'])
        expected=np.array([0.,0.,ascent.height(f)])
        local=float(np.max(np.abs(xyz-expected)))
        assert local<1.e-4
        info=state['placement_check']
        root=np.array(info['origin'])
        body=np.array(info['vehicle'])
        # 逆行列をワールドのまま掛けず、並進を先に相殺し、軸の三成分だけを解く。
        rot=root[:3,:3]
        dx=body[:3,3]-root[:3,3]
        solved=np.linalg.solve(rot,dx)
        assert np.allclose(solved,info['inverse'],atol=1.e-7,rtol=0)
        err=np.abs(dx-rot@xyz)
        assert abs(float(np.max(err))-info['global_error_m'])<1.e-8
        assert float(np.max(err))<=info['bound_m']
        if f<=345:assert np.all(xyz==0.)
        sample.append(dict(frame=f,local_mm=1000.*local,world_mm=float(1000.*np.max(err)),
            solved_mm=float(1000.*np.max(np.abs(solved-expected))),position=xyz.tolist()))
    assert sample
    peaks={k:max(sample,key=lambda s:s[k])for k in ('local_mm','world_mm','solved_mm')}
    if complete:
        assert len(sample)==731 and np.all(np.diff([r['position'][2] for r in sample[345-17:]])>0.)
        dump(folder/'qa/world.json',dict(n=len(sample),sample=sample,peaks=peaks))
    print('VERIFIED',len(sample),[(k,round(v[k],6),v['frame'])for k,v in peaks.items()])

if __name__=='__main__':check(sys.argv[1],'partial' not in sys.argv)
