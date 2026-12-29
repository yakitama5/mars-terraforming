from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'master'))
from timeline import *
import numpy as np
D=OUT/'streak71'
sys.path.insert(0,str(D/'src'))
from plume27 import shutter,volume,ember
from depth26 import solids
from waterline49 import waterfront
volume.RESULT=solids.OUT=waterfront.OUT=D
assert volume.HOME.parent==D/'src'
take=OUT/'scene05/launch26WYA'
prior=OUT/'director/plume03'
more=np.load(take/'manifolds.npy',mmap_mode='r')
# 旧版の撮影関数と合成器を保存し、火花の実装だけを差し替える。
import importlib,plume27
plume27.__path__=[str(ROOT/'plume27')]
for mod in ('ember','spark_psf','shutter'):
    sys.modules.pop('plume27.'+mod,None)
candidate=importlib.import_module('plume27.shutter')
improved=importlib.import_module('plume27.ember')
for f in map(int,sys.argv[1:]):
    row=read(take/f'frames/{f:04}.json')
    a=f-144
    img=get(prior/f'before/{1933+f}.png')
    old=get(prior/f'after/{1933+f}.png')
    start=time.monotonic()
    file=D/f'{f}.npz'
    if not file.exists():
        frames=[]
        shade=volume.shade
        def log(*args,**kwargs):
            v,c,z=shade(*args,**kwargs)
            frames.append((c,z,v[:,:,7].copy()))
            return v,c,z
        volume.shade=log
        (v,c,z),travel,n=shutter.shoot(row,1280,720,a,more,threads=2)
        volume.shade=shade
        np.savez(file,v=v,travel=travel,cs=[q[0] for q in frames],zs=[q[1] for q in frames],gs=[q[2] for q in frames])
    with np.load(file) as cache:
        v,travel,cs,zs,gs=[cache[k] for k in ('v','travel','cs','zs','gs')]
    c,z=cs[len(cs)//2],zs[len(zs)//2]
    def calc(fun,travel):
        volume.arclight=fun
        return volume.expose(img,v,z,c,a,travel=travel)[0]
    start0=time.monotonic()
    original=calc(ember.arclight,travel)
    oldtime=time.monotonic()-start0
    dark=calc(lambda *args:(None,{}),travel)
    print(f,round(time.monotonic()-start,3),np.max(np.abs(original.astype(float)-old)),flush=True)
    if f==265:
        for val in (old,original,dark):
            print(cv2.cvtColor(val,cv2.COLOR_BGR2GRAY)[516:521,795:800])
        print(zs[:,516,795:800])
    # 実際の撮影関数へ同じ各時刻の深度・蒸気だけを戻す。噴流は旧版で固定。
    from unittest.mock import patch
    chunks=iter(zip(cs,zs,gs))
    def reuse(*args,**kwargs):
        sub_camera,sub_depth,fog=next(chunks)
        return np.broadcast_to(fog[:,:,None],v.shape),sub_camera,sub_depth
    with patch.object(volume,'shade',reuse):
        _,integrated,count=candidate.shoot(row,1280,720,a,more,threads=2)
    assert count==len(cs) and next(chunks,None) is None
    start=time.monotonic()
    edges=[volume.coordinates(shutter.exposure(row,a)(t),1280,720) for t in np.linspace(-.25,.25,len(cs)+1)]
    spark=improved.SparkExposure()
    n=len(cs)
    for j,(c1,z1,g) in enumerate(zip(cs,zs,gs)):
        spark.add(a+.5*((j+.5)/n-.5),z1,c1,g,edges[j:j+2],n,j)
    out=calc(improved.arclight,spark)
    newtime=time.monotonic()-start
    assert np.array_equal(out,calc(improved.arclight,integrated))
    print('new',newtime,spark.details,spark.light.sum() if spark.light is not None else None)
    if f==265:print(cv2.cvtColor(out,cv2.COLOR_BGR2GRAY)[516:521,795:800])
    cv2.imwrite(str(D/f'new{f}.png'),out)
    sheet=np.hstack([val[460:600,675:910]for val in (old,dark,out)])
    cv2.imwrite(str(D/f'crop{f}.png'),sheet)
    cv2.imwrite(str(D/f'thumb{f}.png'),cv2.resize(np.hstack((old,out)),(480,135),interpolation=cv2.INTER_AREA))
    d=cv2.absdiff(out,old)
    print('difference',d.max(),d.mean(),(d.max(axis=2)>20).sum())
    assert np.array_equal(old,original)
    oldflux=ember.arclight(a,z,c,v,travel)[1]['flux']
    def gray(p):
        return cv2.cvtColor(p,cv2.COLOR_BGR2GRAY).astype(float)
    masks=[]
    def summary(p):
        y=gray(p)
        prominence=y[:,1:-1]-.5*(y[:,:-2]+y[:,2:])
        excess=prominence[516:521,796]
        # 左右の平均を20階調超える火花由来の縦5画素を全画面で数える。
        vertical=cv2.erode(np.minimum(prominence,(y-gray(dark))[:,1:-1]),np.ones((5,1),'u1'))
        masks.append(vertical>20)
        return dict(triple=y[516,796:799].tolist(),excess=excess.tolist(),
                    maximum=float(vertical.max()),streaks=int((vertical>20).sum()))
    record=dict(frame=f,oldtime=oldtime,newtime=newtime,old=summary(old),off=summary(dark),new=summary(out),
                flux_ratio=float(spark.finish()[1]['flux']/oldflux),mean=float(d.mean()),
                changed20=int((d.max(axis=2)>20).sum()),depth=zs[:,516,797].tolist())
    record["new_streaks"]=int((masks[-1]&~masks[0]).sum())
    print(f,record["old"]["streaks"],record["new"]["streaks"],record["new_streaks"],record["flux_ratio"],record["changed20"],oldtime,newtime)
    assert record["new_streaks"]==0 and abs(record["flux_ratio"]-1)<.03
    if f==265:
        assert record["old"]["maximum"]>50 and record["new"]["maximum"]<10
    dump(D/f'check{f}.json',record)
