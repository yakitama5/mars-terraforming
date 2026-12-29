"""放水後の寿命を粒IDごとに照合し、腕を抜けた指摘420点の同一性と吸収を確認する。"""
import bpy
import sys
from pathlib import Path
import numpy as np
import json,importlib.util

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/'scene05'
sys.path[:0]=[str(TOOLS),str(HERE)]
import deluge_bake as source
import deluge
from absorption import check_absorption


def reference():
    p=source.ROOT/'previewJet15R/source/drizzle.py'
    assert source.sha(p)==json.loads((source.ROOT/'previewJet15R/negative.json').read_text())['programs']['drizzle.py']
    spec=importlib.util.spec_from_file_location('previous_drops',p)
    previous=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    return previous


def flight(name,final):
    assert bpy.app.background
    steel=name not in ('life01','life02')
    if steel:
        from steel_mask import gate
    else:
        deluge.TABLE=deluge.ARMS
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    dest=source.ROOT/name
    dest.mkdir(exist_ok=True)
    previous=reference()
    before=source.ROOT.parent/'reviews/I08k/inside.npz'
    with np.load(before) as z:
        bad={int(k[1:]):z[k]for k in z.files if k.startswith('f')}
    w,b=source.rig()
    stats={}
    active=[]
    recorded={}
    obstructions={}
    hidden={}
    if steel:
        with np.load(source.ROOT.parent/'reviews/I08l/tower.npz')as z:
            sample=np.unique(z['crossings'][:,:9],axis=0)
            assert len(sample)==48
    class Exposures:
        def show(self,f,p,v,width,ratio):
            self.r=width
            self.p=p
            self.v=v
            return int((width>0).sum())
    b.frames=Exposures()
    def follow(kind):
        opened=None
        previous_age=None
        hidden[kind]=0
        for f in (range(254,479)if kind=='rebound'else range(65,528)):
            if kind=='rebound':
                p,v,r,t=source.raw(w,b,kind,f)[:4]
            else:
                method='drops'if kind=='primary'else 'splinters'
                p,v,r,t=getattr(previous,method)(source.spray,w,f)
            after=deluge.absorb(kind,f,t,r)
            if steel and kind=='primary'and f==405:
                ids=sample[:,0].astype(int)
                values=np.c_[p[ids],v[ids],r[ids],t[ids]]
                assert abs(values-sample[:,1:]).max()<1.e-5
                assert np.all(r[ids]>0.) and not after[ids].any()
                obstructions.update(frame=f,ids=ids.tolist(),remaining=0)
            if final:
                if kind=='rebound':
                    b.update(f)
                    da,dv,dr=b.frames.p,b.frames.v,b.frames.r
                else:
                    da,dv,dr,dt=getattr(source.drizzle,method)(source.spray,w,f)
                    assert np.array_equal(t,dt)
                assert np.array_equal(p,da)and np.array_equal(v,dv)
                assert np.max(abs(after-dr),initial=0.)<1.e-15
                assert np.array_equal(after>0,dr>0)
                recorded.setdefault(f,{})[kind]=source.drizzle.sample(da,dv,dr,t)
            if kind=='primary'and f in bad:
                row=bad[f];idx=row[:,0].astype(int)
                assert np.max(abs(np.c_[p[idx],v[idx],t[idx],r[idx]]-row[:,2:10]))<.00001
                assert np.all(r[idx]>0) and not after[idx].any(),(f,idx[after[idx]>0])
                active.append(dict(frame=f,ids=idx.tolist(),original=len(idx),remaining=0))
            if steel:
                visible=gate(kind,f,t,r)
                allow=gate(kind,f,t,np.ones_like(r))>0
                assert np.array_equal(r*allow,visible)
                if opened is not None:
                    # 同じ周期内で口金を抜けた粒が、開放判定だけで消えてはならない。
                    assert not ((t>=previous_age)&opened&~allow).any()
                opened=allow
                previous_age=t.copy()
                hidden[kind]+=int(((r>0)&~allow).sum())
                assert np.array_equal(after,deluge.contact(kind,f,t,visible))
                yield f,t,visible,after
            else:
                yield f,t,r,after
    for kind in ('primary','secondary','rebound'):
        stats[kind]=check_absorption(follow(kind))
        print('LIFE',kind,stats[kind],flush=True)
    assert sum(q['original'] for q in active)==420
    report=dict(total=stats,original=source.sha(before),spot=active,frames=recorded,
                table=source.sha(deluge.TABLE),method=source.sha(Path(__file__)),implemented=final)
    if steel:
        assert len(obstructions['ids'])==48
        report.update(tower=obstructions,not_released=hidden)
    (dest/'history.json').write_text(json.dumps(report,indent=1)+'\n')
    print('HISTORY',len(recorded),'420 / 420',flush=True)


if __name__=='__main__':flight(sys.argv[-2],sys.argv[-1]=='final')
