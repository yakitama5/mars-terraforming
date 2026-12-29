"""評価した168実頂点から外周・内周を抽出し、各輪の56線分を4分割。5口を個別に追跡して芯と壁の明暗を測る。"""
from proof05 import *
def roundtrip(points,radii,center,threshold):
    x=np.unique(points[(radii>2.396)==threshold],axis=0)
    assert len(x)==56
    order=np.arctan2(x[:,1]-center[1],x[:,0]-center[0]).argsort()
    x=x[order]
    q=np.stack([(1-a)*x+a*np.roll(x,-1,axis=0) for a in (0,.25,.5,.75)],axis=1).reshape(-1,2)
    assert len(q)>=168
    return q
def aperture(take,qa,group,source):
    evidence=read(source/'fx_check.json')
    ports=evidence['port']
    rows=[];entries=[];annotated=[]
    for n in range(329,342):
        f=n-97
        raw=image(take,f,group)
        pw,ph=raw.size
        scale=np.array([pw/1280,ph/720])
        screen=raw.copy()
        dr=ImageDraw.Draw(screen)
        frame={'frame':f,'n':n,'ports':[]}
        intens=y(raw)
        rings=[];all_cores=[]
        for sample in [r for r in ports if r['n']==n]:
            i=sample['i'];center=np.array(sample['center'])*scale
            vertices=np.asarray(sample['pixels'])*scale
            radius=np.array(sample['radii'])
            outer=roundtrip(vertices,radius,center,True)
            inner=roundtrip(vertices,radius,center,False)
            def readout(r):
                pos=center+(inner-center)[None,:,:]*np.array(r)[:,None,None]
                x,y0=np.moveaxis(np.floor(pos).astype(int),2,0)
                return intens[np.clip(y0,0,ph-1),np.clip(x,0,pw-1)]
            wall=np.median(readout([.846,.913,.955,.985]),axis=0)
            core=np.median(readout([0.,.09,.22,.31]))
            valid=np.logical_and((outer>=0).all(axis=1),(outer<[pw,ph]).all(axis=1))
            gap=np.minimum(outer,np.array([pw,ph])-outer).min()
            for p in outer[::4]:
                dr.point(tuple(p),fill='#6bd8f6')
            dr.text(tuple(center),str(i),fill='white',font=FONT,stroke_width=2,stroke_fill='#102233')
            rings.append(outer)
            all_cores.append(center)
            frame['ports'].append(dict(id=i,center=center.tolist(),boundary_samples=len(outer),valid=valid.mean(),gap=gap,core=core,
                wall=np.median(wall),contrast=core-np.median(wall),arc32=(core-wall>=32).mean(),rim_percentile=np.percentile(wall,[5,25,50,75,95]).tolist()))
            if 332<=n<=338:
                d=round(max(norm for norm in np.linalg.norm(outer-center,axis=1)))*1.1
                x,y0=center
                entries.append((f'n{n}   #{i}    {core:.0f}/{np.median(wall):.0f}',raw.crop((x-d,y0-d,x+d,y0+d))))
        frame['distances']=[]
        for i,a in enumerate(rings):
            for j,b in enumerate(rings[:i]):
                frame['distances'].append(dict(ids=[i,j],center_px=np.linalg.norm(all_cores[i]-all_cores[j]),
                      rim_px=np.linalg.norm(a[:,None,:]-b[None,:,:],axis=2).min()))
        annotated.extend([(f'n{n} / f{f}',raw),(f'n{n}   measured edge',screen)])
        rows.append(frame)
    dump(qa/f'nozzles_{group}.json',rows)
    for j in range(0,len(annotated),8):
        sheet(qa/f'aperture_{group}_{j//8+1}.png','5口の実投影　青の点は評価後の口縁',annotated[j:j+8],2,(740,416))
    for j in range(0,len(entries),20):
        sheet(qa/f'ports_{group}_{j//20+1}.png','各ベルの内側と熱芯　番号は中央、+X、−X、+Y、−Y　数値は芯と壁の輝度',entries[j:j+20],5,(340,340))
    return rows
def patch(take,qa,group,source):
    poses={r['frame']:r for r in read(HERE/'motion02/trace.json')}
    choices=read(source/'witness.json')
    variants=[]
    for rec in choices:
        if len(rec['rays'])!=9:continue
        values=[]
        for n in range(239,247):
            f=n-97;r=poses[f]
            xyz=np.array([ray['world'] for ray in rec['rays']])
            C=np.linalg.inv(r['camera_world'])
            loc=xyz@C[:3,:3].T+C[:3,3]
            pixels=np.array([640,360])+loc[:,:2]*[-1.,1.]*(1280/36*r['lens_mm'])/loc[:,2:]
            raw=image(take,f,group)
            w,h=raw.size
            p=pixels*[w/1280,h/720]
            mask=Image.new('L',(w,h),0)
            ImageDraw.Draw(mask).polygon([tuple(p[i])for i in [0,2,8,6]],255)
            # 3×3実面アンカー上の20×20pxを各軸2倍標本。移動する画素境界による段差を防ぐ。
            lum=y(raw)
            u,v=np.meshgrid((np.arange(40)+.5)/20,(np.arange(40)+.5)/20,indexing='ij')
            a,b=u.astype(int),v.astype(int)
            def mix(grid,a,b,u,v):
                return ((1-u)*(1-v)*grid[a,b]+u*(1-v)*grid[a+1,b]+(1-u)*v*grid[a,b+1]+u*v*grid[a+1,b+1])
            q=mix(p.reshape(3,3,2),a,b,(u-a)[:,:,None],(v-b)[:,:,None])-.5
            x,y0=np.moveaxis(q,2,0)
            i,j=x.astype(int),y0.astype(int)
            assert i.min()>=0 and j.min()>=0 and i.max()+1<w and j.max()+1<h
            I=mix(lum.T,i,j,x-i,y0-j)
            values.append(dict(n=n,pixels=p.tolist(),area=int((np.asarray(mask)>0).sum()),samples=I.size,luminance=I.mean(),sigma=I.std()))
        delta=np.diff([v['luminance']for v in values])
        variants.append(dict(x=rec['center'],names=sorted({a['name']for a in rec['rays']}),frames=values,delta=delta.tolist(),step=max(abs(delta[:5]))))
    dump(qa/f'skin_{group}.json',variants)
    return variants
