"""全コマの符号化誤差、輝度の突出・暗転、再起動と受け替えの時刻別検査。"""
from join04 import *
from rushes import tiles,spike
import gesture04
CUTS=[(1,130),(131,250),(251,357),(358,510),(511,636)]
MARKS=[16,57,87,130,164,176,182,191,196,207,270,294,307.5,381,450,495,510,520,574,585,630,634]
def box(im,c,half):
    return im.crop(tuple(round(x)for x in (*np.subtract(c,half),*np.add(c,half))))
def inspect_restart(take):
    rows=[]
    for path in sorted((take/'restart').glob('*.json')):
        b=read(path)
        f=b['frame']
        a=read(take/'frames'/path.name)
        for k in set(a)|set(b):
            if k not in ('seconds','variant','sha256'):assert a[k]==b[k],(f,k)
        A=image(take,f)
        B=image(take,f,'restart')
        v=stats(A,B)
        v.update(f=f,local=float(tiles(abs(y(A)-y(B))).max()),sha=a['sha256'],repeated=b['sha256'])
        rows.append(v)
    assert {r['f']for r in rows}>={0,1,24,34,56,115,196,270,585,636}
    assert max(r['mae']for r in rows)<.12
    dump(take/'qa/resume.json',rows)
    print('RESTART',max(rows,key=lambda r:r['mae']),flush=True)
def scan(take):
    qa=take/'qa'
    camera=read(qa/'poses.json')['rows']
    records=read(qa/'decoded.json')
    sizes=read(take/'settings.json')['resolution']
    sx,sy=np.divide(sizes,[1280,720])
    prev=None
    rows=[]
    grids=[]
    state=None
    refs={}
    for f in range(1,END+1):
        r=read(take/f'frames/{f:04}.json')
        d=records[f-1]
        shot=image(take,f)
        dec=image(take,f,'decoded')
        assert tuple(sizes)==shot.size==dec.size
        raw,decoded=y(shot),y(dec)
        pix=np.stack([raw,decoded])
        grid=np.stack([tiles(raw),tiles(decoded)])
        away=abs(decoded-raw)
        assert abs(away.mean()-d['mae'])<1.e-4
        item=dict(frame=f,pts=d['time_s'],original=r['sha256'],decoded=d['rgb_sha256'],path=r['path'],room=r['room'],
                  weights=[r.get('exterior_weight'),r.get('fully_open')],lights=r['lights'],globe=bool(r['sea']),launch=r['launch'],
                  y=pix.mean(axis=(1,2)).tolist(),bright=(pix>=249).mean(axis=(1,2)).tolist(),black=(pix<1).mean(axis=(1,2)).tolist(),
                  tile_max=grid.max(axis=(1,2)).tolist(),mae=d['mae'],max_block_error=float(tiles(away).max()))
        if prev is not None:item['adjacent']=abs(pix-prev).mean(axis=(1,2)).tolist()
        if r['framing']:
            p=np.array(r['framing']['eye_xy'])*sizes
            cx,cy=np.rint(p).astype(int)
            if 4<=cx<sizes[0]-4 and 3<=cy<sizes[1]-3:
                band=pix[:,cy-3:cy+4,cx-4:cx+5]
                item['eye']=dict(at=p.tolist(),peak=band.max(axis=(1,2)).tolist(),mean=band.mean(axis=(1,2)).tolist())
        if camera[f]['still']:
            base=image(STILL,f).resize(shot.size,Image.Resampling.LANCZOS)
            item['approved']=dict(sha=camera[f]['still'],frame=stats(shot,base),decoded=stats(dec,base))
            refs[f]=item['approved']
        state_now=(r['room'],bool(r['sea']),bool(r['channel']),r['path'],list(r['lights']))
        if state!=state_now:item['switch']=True
        state=state_now
        grids.append(grid)
        rows.append(item)
        prev=pix
    matrix=np.stack(grids)
    np.savez_compressed(qa/'tiles.npz',raw=matrix[:,0],decoded=matrix[:,1])
    for f in range(2,END):
        item=rows[f-1]
        l,c,r=matrix[f-2:f+1]
        z=spike(l,c,r)
        item['pulse']=[]
        for i in range(2):
            yy,xx=np.unravel_index(np.argmax(abs(z[i])),z[i].shape)
            item['pulse'].append(dict(col=int(xx),row=int(yy),peak=float(z[i,yy,xx]),area=float((abs(z[i])>12).mean()),
                 absolute=float(abs(z[i]).mean()),mean=float(spike(l[i].mean(),c[i].mean(),r[i].mean()))))
    cuts={}
    for start,end in CUTS:
        window=rows[start-1:end]
        mids=[r for r in window if 'pulse'in r]
        summary=[]
        for i in range(2):
            val=lambda k:np.array([r[k][i]for r in window])
            idx=np.arange(start,end+1)
            e=dict(y=span(val('y'),idx),white=span(val('bright'),idx),black=span(val('black'),idx),
                   peak=span(val('tile_max'),idx),delta=span(np.array([r.get('adjacent',[np.nan]*2)[i]for r in window]),idx))
            for key in ('peak','absolute','mean','area'):
                e[key+'_pulse']=sorted([(abs(r['pulse'][i][key]),r['frame'])for r in mids],reverse=True)[:4]
            summary.append(e)
        cuts[f'{start}-{end}']=summary
    summary=dict(cuts=cuts,switches=[r['frame']for r in rows if r.get('switch')],approved=len(refs),
        approved_mae={key:float(np.mean([r[key]['y_mae']for r in refs.values()]))for key in ('frame','decoded')},
        peak_approved={key:max((r[key]['y_mae'],f)for f,r in refs.items())for key in ('frame','decoded')},
        bias=float(np.mean([r['y'][1]-r['y'][0]for r in rows])),mae=float(np.mean([r['mae']for r in rows])),
        minimum=min(min(r['y'])for r in rows),peak_error=max((r['max_block_error'],r['frame'])for r in rows))
    dump(qa/'light.json',dict(summary=summary,rows=rows))
    print('LIGHT',{k:v for k,v in summary.items()if k!='cuts'},flush=True)
    pair=lambda fn:{name:np.array([fn(r,i)for r in rows])for i,name in enumerate(('source','decoded'))}
    panels=[(label,pair(lambda r,i:r.get(k,[np.nan,np.nan])[i]))for k,label in [('y','Y'),('adjacent','dY'),('bright','Y>=249'),('black','Y<1')]]
    panels+=[(label,pair(lambda r,i:r['pulse'][i][k] if 'pulse'in r else np.nan))for k,label in [('mean','flash'),('peak','tile'),('area','area>12')]]
    panels.append(('MAE',dict(global_y=[r['mae']for r in rows],tile_max=[r['max_block_error']for r in rows])))
    plot(qa/'brightness.png','全コマ　明暗・隣接差と前後からの突出　原画と復号、32×18領域',np.arange(1,END+1),panels,MARKS)
    for a,b,label in [(1,130,'window'),(131,234,'face'),(245,321,'stroke'),(475,526,'paper'),(550,636,'sun')]:
        cut=[(k,{t:np.asarray(data)[a-1:b]for t,data in sets.items()})for k,sets in panels]
        if label=='face':
            cut.append(('peak',dict(eye=[r['eye']['peak'][0] if 'eye'in r else np.nan for r in rows[a-1:b]])))
        plot(qa/('light_'+label+'.png'),'切替前後の明暗　F'+str(a)+'〜'+str(b),np.arange(a,b+1),cut,MARKS)
def gesture(take):
    qa=take/'qa'
    size=np.divide(read(take/'settings.json')['resolution'],[1280,720])
    raw=gesture04.samples()
    rates=np.load(HAND/'rates.npz')
    F=rates['f']
    assert len(raw)==len(F)==6401 and not any(r['issues']for r in raw)
    assert np.array_equal(F,[r['f']for r in raw])
    spans={}
    output=[]
    q=(F>=189)&(F<=204)
    t=F[q]
    macro={}
    for side in 'LR':
        for k,unit in [('rad_s','rad/s'),('rad_s2','rad/s^2')]:
            w=rates[side+'_wrist_world_'+k][q]
            macro[side+' '+unit]={**dict(zip('XYZ',w.T)), 'norm':norm(w)}
            spans[side+'_'+k]=span(norm(w),t)
    panels=list(macro.items())
    theta=rates['R_Thumb3_local_deg'][:,0]
    delta=np.diff(theta[F%1==0])
    panels+=[('deg',dict(thumb_tip=theta[q])),('mm',{d:np.minimum(6,rates[d+'_gap_mm'][q])for d in ('RIndex','RThumb','RMid')}),
        ('mm',dict(left_press=np.minimum(8,[r['d'].get('LLimb/ruler',9.)for r,take_row in zip(raw,q)if take_row])))]
    plot(qa/'regrip.png','右母指の受け替え　手首の世界角速度と角加速度、指先と三点支持、定規',t,panels,[191,195.75,196,196.25,196.75,197,197.25,198])
    projected={r['f']:r for r in read(HAND/'projected.json')}
    for f in range(130,211):
        i=np.flatnonzero(F==f)[0]
        ix=np.flatnonzero((F>=f-.25)&(F<=f+.25))
        assert np.isclose(F[ix[0]],f-.25) and np.isclose(F[ix[-1]],f+.25)
        row=dict(f=f,tip=float(theta[i]),next_deg=float(delta[f]),omega=rates['R_wrist_world_rad_s'][i].tolist(),
                 alpha=rates['R_wrist_world_rad_s2'][i].tolist(),sweep_peak=float(norm(rates['R_wrist_world_rad_s2'][ix]).max()),
                 aperture_rotation_deg=float(np.rad2deg(np.trapezoid(norm(rates['R_wrist_world_rad_s'][ix]),F[ix]/30))),
                 pencil={d:float(rates[d+'_gap_mm'][i])for d in ('RIndex','RThumb','RMid')if np.isfinite(rates[d+'_gap_mm'][i])},
                 contact=raw[i]['d'].get('LLimb/ruler'),screen={})
        for k in ('R_Thumb3','R_Index3','R_Mid3','L_Index3','R_Hand'):
            p=projected[f][k]
            xy=size*p['center']
            row['screen'][k]=dict(pixel=xy.tolist(),visible_body=p['visible'])
            if f<210:row['screen'][k]['next']=(size*np.subtract(projected[f+1][k]['center'],p['center'])).tolist()
        output.append(row)
    tips=read(HAND/'tip.json')['rows']
    stroke=[r for r in tips if 270<=r['frame']<=307.5]
    positions=np.array([r['projection']for r in stroke])*size
    visible=[min(r['parts'][k]['visible']for k in (0,1))for r in stroke]
    shaft_hidden=[r['frame']for r in stroke if not r['parts'][2]['visible']]
    assert not np.count_nonzero(np.array([r['occlusion_mm']for r in tips])[:,[0,2]])
    assert min(visible)>0
    dump(qa/'hands.json',dict(dense=sha(HAND/'complete.jsonl'),rates=sha(HAND/'rates.npz'),visibility=sha(HAND/'projected.json'),
          measurement=sha(HAND/'result.json'),limits=read(HAND/'result.json')['nearest_limit'],regrip=spans,per_frame=output,
          delta_196=float(delta[196]),line_delta=(positions[-1]-positions[0]).tolist(),pixels=float(norm(positions[-1]-positions[0])),
          shaft_4_31_to_24mm_hidden=shaft_hidden,writing_count=len(stroke),visible_min=min(visible),tip=sha(HAND/'tip.json')))
    print('HANDS',spans,delta[196],positions[-1]-positions[0],flush=True)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    inspect_restart(take)
    scan(take)
    gesture(take)

