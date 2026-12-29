from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'director'))
import launch as l
import numpy as np,cv2
def legacy():
    # 旧版はレシピのハッシュを照合し、現行の製作コードと別にロードする。
    import importlib.util
    root=out/'archive'
    recipe=l.read(l.HOME/'plume05/recipe.json')
    for f in ('plume27/volume.py','plume27/transport.cpp','depth63/contact.hpp'):
        assert l.sha(root/f)==recipe[f'retake_v6/{f}']
    spec=importlib.util.spec_from_file_location('old_volume',root/'plume27/volume.py')
    old=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    l.shutter.volume=l.volume=old
    return old

v=l.volume
out=l.OUT/'fog74'
src=l.OUT/'scene05/launch26WYZ'
frames=l.warm(src)
more=np.load(src/'manifolds.npy',mmap_mode='r')
shoot=l.shutter.shoot
l.shutter.shoot=lambda *args,**kw:shoot(*args,threads=4)
layers=v.layers
integrate=v.integrate
expose=v.expose
def rgba(p):
    y=p.astype('f')@np.array([.0722,.7152,.2126],'f')
    d=(cv2.medianBlur(y,5)-y)[425:458,865:925]
    print('dark',(d>10).sum(),d.max(),y[437,878],flush=True)
def diag(key,r):
    print(key,r[437,878],np.median(r[435:440,876:881],axis=(0,1)),flush=True)
def trace(r,a,z,d):
    diag('z',z)
    diag('ray',r)
    integrate(r,a,z,d)
    diag('lens',r)
def water(*args,**kw):
    q,f=layers(*args,**kw)
    if q.shape==(720,1280):
        diag('water',q)
        diag('distance',f)
    if mode=='dry':q.fill(0)
    return q,f
def calc(img,r,*args,**kw):
    p,s=expose(img,r,*args,**kw)
    diag('final',r)
    rgba(p)
    for i in ('heat','trans','scatter'):
        b=r.copy()
        if i=='heat':b[:,:,4:6]=0
        if i=='trans':b[:,:,3]=1
        if i=='scatter':b[:,:,:3]=0
        print(i,end=' ')
        rgba(expose(img,b,*args,**kw)[0])
    return p,s
if __name__=='__main__':
    mode=sys.argv[1]
    if mode in ('base','dry','old'):
        v=legacy()
        layers,integrate,expose=v.layers,v.integrate,v.expose
    if mode in ('dry','base','test'):
        v.layers=water
        v.integrate=trace
        v.expose=calc
    for f in map(int,sys.argv[2:]):
        start=time.monotonic()
        _,b,p,stamp,stats=l.process(src,frames,f-l.cut.SHIFT,True,False,more)
        print(f,mode,time.monotonic()-start,flush=True)
        old=l.get(l.HOME/f"plume05/after/{stamp['G']:04}.png")
        assert np.array_equal(b,l.get(l.HOME/f"plume05/before/{stamp['G']:04}.png"))
        if mode in ('base','old'):assert np.array_equal(old,p)
        print('diff',cv2.absdiff(old,p).mean(),cv2.absdiff(old,p).max())
        rgba(p)
        cv2.imwrite(str(out/f'{mode}{f}.png'),p)
        cv2.imwrite(str(out/f'small{f}.png'),cv2.resize(np.hstack((old,p)),(480,135),interpolation=cv2.INTER_AREA))
