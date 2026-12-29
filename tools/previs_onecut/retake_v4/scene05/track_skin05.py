"""点火後も同じ外板を投影。旧作の射場座標へ移して比較し、露光・投射灯・高輝度点の影響を記録する。"""
from screen05 import *
from window05 import FIRST
def project(cam,xyz,lens,size):
    m=np.linalg.inv(cam)
    p=xyz@m[:3,:3].T+m[:3,3]
    return ([640,360]+p[:,:2]*[-1.,1.]*(1280/36*lens)/p[:,2:])*(np.array(size)/[1280,720])
def sample(xy,raw):
    def interp(grid,a,b,u,v):
        return (1-u)*(1-v)*grid[a,b]+u*(1-v)*grid[a+1,b]+(1-u)*v*grid[a,b+1]+u*v*grid[a+1,b+1]
    u,v=np.meshgrid((np.arange(40)+.5)/20,(np.arange(40)+.5)/20,indexing='ij')
    i,j=u.astype(int),v.astype(int)
    x0=interp(xy.reshape(3,3,2),i,j,(u-i)[:,:,None],(v-j)[:,:,None])-.5
    x,z=np.moveaxis(x0,2,0)
    a,b=x.astype(int),z.astype(int)
    return interp(y(raw).T,a,b,x-a,z-b).T
def audit(take):
    qa=take/'qa'
    trace={r['frame']:r for r in read(MEASURE/'trace.json')}
    r=trace[143]
    basis=np.array(r['local'])@np.linalg.inv(r['camera_world'])
    prior=read(OLD/'cape_entry.json')['state']
    q=prior['orientation']
    a=2*np.arctan2(q[3],q[0])
    R=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    old={r['frame']:r for r in read(OLD/'camera.json')['rows']}
    anchors=read(STILL/'witness.json')
    rows=[];prev={};entries=[];dots=[];native=[]
    controls=read(qa/'capture.json')['files']
    baseline=read(qa/'skin_frames.json')
    for f in range(142,156):
        n=f+97
        state=read(take/f'frames/{f:04}.json')
        cam=state['camera']
        v=state['vfx']
        oldcam=np.array(old[n]['camera_world'])
        oldcam[:3,3]-=prior['origin']
        oldcam[:3]=R@oldcam[:3]
        record=dict(f=f,n=n,ev=cam['exposure_ev'],thrust=v['thrust'],emission={k:d['power']for k,d in state['lights'].items()},
                    count=controls[f'frames/{f:04}.png']['lights'],height=v['height'],cap=state['samples'],source={})
        for name,img in [('v3',Image.open(OLD/f'{n:04}.png').convert('RGB')),('still',image(STILL,f)),('first',image(FIRST,f)),('window',image(take,f)),('movie',image(take,f-1,'decoded'))]:
            xy0=None
            out={}
            for region in anchors:
                k=region['center']
                xyz=np.array([p['world']for p in region['rays']])
                local=xyz@basis[:3,:3].T+basis[:3,3]
                local[:,2]+=v['height']
                xyz[:,2]+=v['height']
                if name=='v3':xy=project(oldcam,local,old[n]['lens_mm'],img.size)
                else:xy=project(cam['camera_world'],xyz,cam['lens_mm'],img.size)
                g=sample(xy,img)
                if name=='window' and f<=149:
                    tgt=next(a for a in baseline if a['x']==k)['frames'][f-142]['luminance']
                    assert abs(g.mean()-tgt)<1e-4
                d=g-prev.get((name,k),g)
                out[k]=dict(xy=xy[4].tolist(),Y=g.mean(),sigma=g.std(),p=np.percentile(g,[5,50,95]).tolist(),
                      delta=d.mean(),mad=abs(d).mean(),negative=(d<0).mean(),pstep=np.percentile(d,[5,50,95]).tolist(),
                      tiles=d.reshape(4,10,4,10).mean(axis=(1,3)).tolist())
                prev[name,k]=g
                if k in (709,805) and 147<=f<=152 and name in ('first','window','movie'):
                    cx,cz=map(int,xy[4])
                    crop=img.crop((cx-14,cz-10,cx+14,cz+10))
                    out[k]['native']=dict(left=cx-14,top=cz-10,Y=y(crop).tolist())
                    out[k]['dot']=y(crop)[140-cz+10,473-cx+14]if k==709 else None
                    native.append((f'{name}   f{f}   x{k}',crop.resize((336,240),Image.Resampling.NEAREST)))
                if k==709:
                    xy0=xy.copy()
                    if 146<=f<=151:
                        norm=img.resize((1280,720),Image.Resampling.LANCZOS)
                        ed=ImageDraw.Draw(norm)
                        X=xy*[1280/img.width,720/img.height]
                        ed.line([tuple(X[i])for i in [0,2,8,6,0]],fill='#03feed')
                        if name=='v3':ed.rectangle((740,200,760,220),outline='#ff8149')
                        xx,zz=np.rint(X[4]).astype(int)
                        entries.append((f'{name}   f{f}    {g.mean():.2f}',norm.crop((xx-75,zz-52,xx+90,zz+52))))
                    if f in [148,149]:
                        dots.append((f'{name}   f{f}',Image.fromarray(np.uint8(np.clip(g,0,255))).convert('RGB')))
                        if f==149:
                            tint=np.stack((np.maximum(d,0)*7,np.maximum(-d,0)*5,np.maximum(-d,0)*7),axis=2)
                            dots.append((f'{name}    {d.mean():+.2f}',Image.fromarray(np.uint8(np.clip(tint,0,255)))))
            if name=='v3':
                record['fixed']=y(img)[200:220,740:760].mean()
                record['old_sha']=sha(OLD/f'{n:04}.png')
            record['source'][name]=out
        rows.append(record)
    for j in (0,15):sheet(qa/f'follow_{1+j//15}.png','同じ外板の投影　水色がx709、橙は旧版の判定位置',entries[j:j+15],5,(360,227))
    sheet(qa/'follow_3.png','実面の拡大　上からF148、F149、差　青が暗化、赤が明化',dots[:5]+dots[5::2]+dots[6::2],5,(265,265))
    for k in (0,1):
        sheet(qa/f'pixels_{k}.png','実画素の拡大　各列は初回、再撮、再撮の動画復号',native[k::2],3,(336,240))
    plot(qa/'follow.png','カメラ別の投影と機体の照明　線は点火、F148→149、支持解除',np.arange(142,156),[
      *[(f'Y {k}',{name:[z['source'][name][k]['Y']for z in rows]for name in ['v3','still','first','window','movie']})for k in (683,709,730,750)],
      ('Y delta',{name:[z['source'][name][709]['delta']for z in rows]for name in ['v3','still','first','window','movie']}),
      ('EV',dict(exposure=[z['ev']for z in rows])),('gas',dict(thrust=[z['thrust']for z in rows])),
      ('power',{key:[z['emission'][key]for z in rows]for key in ['Deflector blaze','Ground bounce','F-1 radiation']})],[144,148.5,151.5])
    dump(qa/'follow.json',dict(anchors=anchors,basis=basis.tolist(),rows=rows,
         inputs={str(p.relative_to(BASE)):sha(p)for p in [OLD/'camera.json',OLD/'cape_entry.json',MEASURE/'trace.json',STILL/'witness.json',Path(__file__)]}))
    dump(qa/'follow_sha.json',{p.name:sha(p)for p in [*sorted(qa.glob('pixels_*.png')),*sorted(qa.glob('follow*.png')),qa/'follow.json',qa/'supplement.json']})
if __name__=='__main__':audit(HERE/sys.argv[1])
