"""飛砂が計測した地表へ戻るまでの全IDの運動と再投影。"""
from eject06 import *
from proof06 import plot
def test(motion):
    ground=Ground()
    c=Cloud(ground)
    y=ground.f.sample(*c.p[:,:2].T)
    q=ground.f.sample(*c.p[:,:2].T,True)
    x=ground.height(*c.p[:,:2].T,c.born)
    err=abs(x-y-(q-y)*compression(c.born))
    print('STEP born',err.max(),flush=True)
    rows=[]
    worst=0.;n=0
    for i in range(94*8,176*8+1):
        t=i/8
        dt=(t-c.born)/30
        floating=(t>=c.born)&(t<c.stop)
        ids=np.flatnonzero(floating)
        a=np.minimum(dt[ids],c.first[ids])
        b=dt[ids]-a
        p=c.p[ids]+a[:,None]*c.v[ids]+b[:,None]*c.rebound[ids]
        p[:,2]-=.81*(a*a+b*b)
        d=p[:,2]-c.edge[ids]-ground.height(*p[:,:2].T,t)
        below=int((d<-.00000005).sum())
        v=float(d.min(initial=0.))
        worst=min(worst,v);n+=below
        counts=[[int((floating&m).sum()),int(((t>=c.stop)&m).sum())]for m in [~c.phase,c.phase]]
        rows.append(dict(t=t,count=c.count(t),phase=counts,total=len(ids),below=below,clear_mm=v*1000))
    print('VERIFIED below',n,worst,flush=True)
    cameras=read(motion/'camera.json')
    times={r['frame']:r for r in cameras}
    paths=[]
    for phase in (False,True):
        for j in range(3):
            mask=(c.phase==phase)&(c.level==j)&(c.v[:,2]>.47)&(c.first>.35)
            ids=np.flatnonzero(mask)
            for idx in ids[np.linspace(0,len(ids)-1,6).astype('i')]:
                t=np.arange(np.ceil(c.born[idx]*8),np.floor(c.stop[idx]*8)+1)/8
                a=np.minimum((t-c.born[idx])/30,c.first[idx])
                b=(t-c.born[idx])/30-a
                x=c.p[idx]+a[:,None]*c.v[idx]+b[:,None]*c.rebound[idx]
                x[:,2]-=.81*(a*a+b*b)
                coords=[]
                for f,p in zip(t,x):
                    cam=times[f]
                    point=(p*S-np.array(cam['position_m']))@np.array(cam['camera_world'])[:3,:3]
                    pixel=np.array([640.,360.])+point[:2]*np.array([1.,-1.])*cam['lens_mm']*1280/36/-point[2]
                    coords.append(pixel)
                paths.append(dict(phase=int(phase),grade=j,id=int(idx),t=t.tolist(),xyz=x.tolist(),projected=np.array(coords).tolist()))
    qa=motion/'qa';qa.mkdir(exist_ok=True)
    dump(qa/'grains.json',dict(origin_error_m=err.max(),worst_mm=worst*1000,below=n,rows=rows,paths=paths,integrals=sha(DST/'evidence.json')))
    x=np.array([r['t']for r in rows])
    labels=['fine','clumps','coarse']
    panel=lambda field,k:{label:[r[field][i][k]for r in rows]for i,label in enumerate(labels)}
    plot(qa/'grains.png','真空の二回の噴出　発生・運動・再着地と地表の隙間',x,[
      ('airborne',panel('count',0)),('landed',panel('count',1)),('airborne',{k:[r['phase'][j][0]for r in rows]for j,k in enumerate(['impact','press'])}),
      ('mm',dict(lower=[r['clear_mm']for r in rows]))],[94,101,125,143,149])
    for phase in (0,1):
        entries=[e for e in paths if e['phase']==phase and e['grade']==1]
        t=np.arange(min(e['t'][0]for e in entries)*8,max(e['t'][-1]for e in entries)*8+1)/8
        extract=lambda key,k:{str(e['id']):np.interp(t,e['t'],np.array(e[key])[:,k])for e in entries}
        plot(qa/f'arc{phase}.png','代表凝集体　局所座標と実カメラ投影　曲線の範囲外は端点保持',t,[
            ('m x',extract('xyz',0)),('m y',extract('xyz',1)),('m z',extract('xyz',2)),
            ('px x',extract('projected',0)),('px y',extract('projected',1))],[94,101,124,143,149])
if __name__=='__main__':test(HOME/sys.argv[1])
