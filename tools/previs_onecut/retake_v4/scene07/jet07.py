"""実カメラと支給ノズルの登録点から、投影上の三本の軸と横断形を計測。"""
from detail07 import *
def position(f,xyz,table,rows):
    cam=table[f];x=np.radians(-110.)
    rotate=np.array([[np.cos(x),-np.sin(x),0],[np.sin(x),np.cos(x),0],[0,0,1]])
    rel=(np.array(rows[f]['ship'])-cam['position_m'])/S
    p=(xyz@rotate.T+rel)@np.array(cam['camera_world'])[:3,:3]
    return p[...,:2]/-p[...,2:3]*cam['lens_mm']*1280/36*[1,-1]+[640,360]
def axial(folder,group='main'):
    optical={p['frame']:p for p in read(MOTION/'optical.json')['rows']}
    trace={p['frame']:p for p in read(MOTION/'trace.json')['samples']}
    sources=read(CACHE/'contact02/flame.json')
    centers=np.array(sources['rows'][0]['drive']['jets']['axis'])
    data=[]
    d=np.arange(0.,24.001,.125);offsets=np.arange(-4,4.01,.08)
    preview=[]
    for path in sorted((folder/'cold').glob('*.png')):
        f=int(path.stem)
        a=get(folder,f,group);b=get(folder,f,'cold');diff=np.asarray(a,'f')-np.asarray(b,'f')
        h,w=diff.shape[:2]
        if f<286:
            data.append(dict(f=f,maxY=abs(y(diff)).max(),mae=abs(y(diff)).mean()))
            continue
        projected=position(f,centers,trace,optical)
        discrepancy=np.linalg.norm(projected-np.array(optical[f]['bells'])*[1280,720],axis=-1).max()
        assert discrepancy<.003,discrepancy
        row=dict(f=f,projection_error=discrepancy,vertices=projected.tolist(),axes=[])
        panels=[]
        cold=y(b)
        for j,mouth in enumerate(centers):
            points=mouth-d[:,None]*[0.,1.,0.]
            origin=position(f,points,trace,optical)
            forward=origin[-1]-origin[0];forward/=np.linalg.norm(forward)
            across=np.array([-forward[1],forward[0]])
            lim=np.linalg.norm(position(f,points+[0.,0.,1.],trace,optical)-origin,axis=1)
            scan=origin[:,None,:]+lim[:,None,None]*offsets[None,:,None]*across
            pix=scan*[w/1280.,h/720.]
            valid=((pix>=1.5)&(pix<np.array([w,h])-1.5)).all(2)
            chip=np.zeros((*valid.shape,3),float)
            for k in range(3):chip[:,:,k][valid]=patch(diff[:,:,k],pix[valid])
            panels.append(np.clip(chip.swapaxes(0,1),0,255).astype('uint8'))
            profiles=[]
            background=np.zeros(valid.shape,float)
            background[valid]=patch(cold,pix[valid])
            # 各方向に 1.5 m を投影した保守的な円。三軸から最も近い開口までの距離を使う。
            radius=1.5*max(lim[0],np.linalg.norm(position(f,points[:1]+[1.,0.,0.],trace,optical)-origin[:1]))
            for i,z in enumerate(d):
                if not valid[i,len(offsets)//2]:continue
                sel=valid[i]&(abs(offsets)<.63)
                c=chip[i,sel].mean(0)
                radius_px=float(np.linalg.norm(origin[i]-projected,axis=1).min())
                profiles.append(dict(d=z,cold=float(background[i,sel].mean()),illuminated=float(y(c)+background[i,sel].mean()),nearest_px=radius_px,radius_px=float(radius),pos=origin[i].tolist(),center=chip[i,50].tolist(),energy=c.tolist(),L=float(y(c)),core=float(y(chip[i,50]))))
            # 旧横縞の比較。口から離れ、かつ三本が同時に画面内にある領域で計測する。
            row['axes'].append(dict(index=j,profile=profiles))
        shared=min(len(p['profile'])for p in row['axes'])
        if shared>=16:
            l=np.array([[v['L']for v in p['profile'][:shared]]for p in row['axes']])
            diff2=np.diff(l,2)[:,10:]
            coherent=np.minimum(np.maximum(diff2.min(0),0),255)+np.maximum(-diff2.max(0),0)
            row['coherent']=dict(peak=coherent.max(),at=d[11+coherent.argmax()],p95=np.percentile(coherent,95),shared_last=d[shared-1])
            clear=np.array([[v['nearest_px']>v['radius_px'] for v in p['profile'][:shared]] for p in row['axes']]).all(0)
            valid=clear[10:-2]&clear[11:-1]&clear[12:]
            if valid.any():
                row['clear']=dict(start=d[11+valid.argmax()],peak=coherent[valid].max(),at=d[11+np.argmax(coherent*valid)],p95=np.percentile(coherent[valid],95),count=int(valid.sum()))
        data.append(row)
        preview.append((f'f{f}   0 to 24 m',Image.fromarray(np.vstack(panels))))
    for j in range(0,len(preview),6):sheet(folder/f'qa/nozzle_scan{j//6+1}.png','ノズル3軸に沿う消灯差｜長手方向を右、横断±4mを縦。画外は黒',preview[j:j+6],3,(380,476))
    dump(folder/'qa/nozzle.json',data)
    print([(r['f'],round(float(r['coherent']['peak']),2))for r in data if 'coherent'in r])
if __name__=='__main__':axial(CACHE/sys.argv[1])

