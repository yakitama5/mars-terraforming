"""保存せず散水リグを組み、全時刻の速度・放出時刻・実際の露光キーを検査する。"""
from pathlib import Path
import sys
import json
import hashlib
import bpy
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=ROOT/'assets/v6_retake_assets'
sys.path[:0]=[str(HERE),str(ROOT/'v3'),str(ROOT)]
import drizzle,spray


def keys(step,w,f,p,v,r,age):
    obj=w.cloud if step=='primary' else w.splash
    obj.show(f,p,v,r,1.7+5.*np.exp(-3.2*age) if step=='primary' else 1.81)
    blocks=obj.object.data.shape_keys.key_blocks
    def read(i):
        a=np.empty((len(v),6,3),'f')
        blocks[i].data.foreach_get('co',a.ravel())
        return a.astype('d').mean(1)
    a=read(0)
    b=read(1)
    active=r>.000001
    err=((b-a)*30-v)[active]
    return float(abs(err).max(initial=0.))


def inspect(step,fn,w,f,dest):
    h=.001
    p,v,r,t=fn(spray,w,f)
    a,_,_,ta=fn(spray,w,f-h)
    b,_,_,tb=fn(spray,w,f+h)
    # 周期が更新される点は別の粒。正の半径を持つ、同じ弾道上の粒だけを数える。
    live=(r>0)&(tb>ta)
    finite=(b-a)*(15/h)
    err=abs(v-finite).max(axis=1)
    reverse=(v[:,2]*finite[:,2]<0)&live
    assert not reverse.any(),(step,f,int(reverse.sum()))
    assert err[live].max(initial=0.)<1.e-5,(step,f,err[live].max())
    diag=drizzle.sample(p,v,r,t)
    diag.update(checked=int(live.sum()),velocity_error=float(err[live].max(initial=0.)),
                opposite=int(reverse.sum()))
    if f in (90,144,154,201,220,345,355,405,425,460,478,505,527):
        diag['key_error']=keys(step,w,f,p,v,r,t)
        assert diag['key_error']<.00018,(step,f,diag['key_error'])
    if f==405 and step=='primary':
        old=np.load(OUT/'reviews/I08j/water405.npz')
        ids=old['id']
        assert np.isclose(t[ids],old['age_s']).all()
        assert len(ids)==6491
        heights=np.stack([fn(spray,w,k)[0][ids,2]for k in (404,405,406)],1)
        np.savez(dest/'water405.npz',id=ids,active=live[ids],xyz_m=p[ids],v_finite=finite[ids],
                 v_shutter=v[ids],age_s=t[ids],altitudes=heights,radius=r[ids])
        diag.update(previous_visible=int(live[ids].sum()),
                    before=int(np.sum(old['v_shutter'][:,2]*old['v_finite'][:,2]<0)),
                    after=int(reverse[ids].sum()),same_error=float(err[ids].max()))
        print('F405',diag,flush=True)
    return diag


def verify(name):
    dest=OUT/'scene05'/name
    dest.mkdir(exist_ok=False)
    scene=bpy.context.scene
    w=spray.Firemain(scene,scene.objects['Cube'])
    assert w.period.max()<2.19
    assert not bpy.app.is_job_running('RENDER')
    data={}
    for f in [405,*[k for k in range(64,529)if k!=405]]:
        data[f]={key:inspect(key,fn,w,f,dest)for key,fn in [('primary',drizzle.drops),('secondary',drizzle.splinters)]}
    for k in ('primary','secondary'):
        assert data[64][k]['count']==data[528][k]['count']==0
        print(k,'samples',sum(row[k]['checked']for row in data.values()),'worst error',max(row[k]['velocity_error']for row in data.values()))
    sources=[Path(m.__file__)for m in (drizzle,spray)]+[HERE/name for name in ('wind_integral.py','scud.py','drip_test.py','deluge.py','steel_mask.py')]
    (dest/'audit.json').write_text(json.dumps(dict(frames=data,sha={s.name:hashlib.sha256(s.read_bytes()).hexdigest()for s in sources}),sort_keys=True))
    print('VERIFIED',len(data),flush=True)

if __name__=='__main__':verify(sys.argv[-1])
