"""ベルの外周・上昇速度・光量差を現像後のフレームと照合する。"""
import json
import subprocess
import sys
import numpy as np
from release import read
from encode import OUT,command,digest
from workshop_motion import rotation
from emitter_log import light_counts


def optics(rows,cape):
    # 投影位置だけでは煙に隠れた口縁を合格にできない。輪郭は原画で併せて確認する。
    basis=rotation(cape['orientation'])
    az=np.arange(128)*np.pi/64
    centres=np.array([cape['moored_local']['F1 port '+str(i)] for i in range(5)])[:,:3,3]
    rim=2.536*np.array([np.cos(az),np.sin(az),0.*az]).T
    ring=np.concatenate((np.zeros((1,3)),rim))
    locations=ring[None,:,:]+centres[:,None,:]
    values=[]
    for r in rows:
        n=r['frame']
        t=max(0.,(n-248.5)/30.)
        h=t*t*(1.675+.04*t)
        xyz=(locations+np.array([0.,0.,h]))@basis.T+cape['origin']
        m=np.array(r['camera_world'])
        p=(xyz-m[:3,3])@m[:3,:3]
        k=-r['lens_mm']/r['sensor_mm']*1280.
        uv=p[:,:,:2]/p[:,:,2:]*np.array([k,-k])+np.array([640.,360.])
        bounds=np.array([uv.min((0,1)),uv.max((0,1))])
        inside=(p[:,:,2].max()<0 and bounds.min()>=0 and
                bounds[1,0]<1280 and bounds[1,1]<720)
        axis=(np.array(cape['origin'])-m[:3,3])@basis
        above=h+axis[2]
        tilt=float(np.degrees(np.arctan2(above,np.linalg.norm(axis[:2]))))
        values.append(dict(frame=n,height=h,speed=t*(3.35+.12*t),elevation=tilt,
                  bounds=bounds.round(2).tolist(),centres=uv[:,0,:].round(2).tolist(),inside=bool(inside)))
    return values


def white_island(mask):
    """8近傍。各行の同色スパン間の連結だけをたどる。"""
    if not mask.any():
        return 0
    lengths=[]
    parents=[]
    def top(x):
        while parents[x]!=x:
            parents[x]=parents[parents[x]]
            x=parents[x]
        return x
    old=[]
    for line in mask:
        if not line.any():
            old=[]
            continue
        spans=np.flatnonzero(np.diff(np.r_[False,line,False])).reshape(-1,2)
        active=[]
        j=0
        for a,b in spans:
            u=len(parents)
            parents.append(u)
            lengths.append(int(b-a))
            active.append((u,a,b))
            while j<len(old) and old[j][2]<a:
                j+=1
            i=j
            while i<len(old) and old[i][1]<=b:
                v=top(old[i][0])
                if u!=v:
                    parents[v]=u
                    lengths[u]+=lengths[v]
                i+=1
        old=active
    return max(lengths)


def histogram(p):
    hist=np.bincount(p.ravel(),minlength=256).cumsum()
    return [int(v) for v in np.searchsorted(hist,np.array([.01,.5,.95,.99])*p.size)]


def rings(row,ports,cape,height,image):
    """5基の開口それぞれで熱芯と壁内側の実画の明暗差を方位ごとに測定。"""
    basis=rotation(cape['orientation'])
    camera=np.asarray(row['camera_world'])
    a=np.arange(80)*np.pi/40.
    radius=np.array([.0,.21,.51,.72,1.994,2.101,2.226,2.294])
    xy=np.array([np.cos(a),np.sin(a),0*a]).T[:,None,:]*radius[:,None]
    p=ports[:,None,None,:]+xy+np.array([0.,0.,height])
    view=(p@basis.T+cape['origin']-camera[:3,3])@camera[:3,:3]
    f=-row['lens_mm']/row['sensor_mm']
    h,w=image.shape[:2]
    projected=view[...,:2]/view[...,2:]*np.array([w*f,-w*f])+np.array([w/2,h/2])
    if (view[...,2].max()>=0 or projected.min()<0 or np.any(projected>=[w,h])):
        return []
    x,y=np.moveaxis(projected.astype(int),-1,0)
    values=image[y,x]@np.array([.2126,.7152,.0722])
    core=np.median(values[:,:,:4],axis=(1,2))
    edge=np.median(values[:,:,4:],axis=2)
    return [dict(port=k,core_Y=round(float(c),2),rim_Y=round(float(np.median(v)),2),
                 fraction_above_32=float((c-v>=32).mean())) for k,(c,v) in enumerate(zip(core,edge))]


def streak(rows,stride):
    # 霞の中で芯だけが5つ見える状態を検出。読める縁の最終判断は目視で行う。
    groups=[]
    for row in rows:
        rim=row.get('rims',[])
        if len(rim)!=5 or any(q['fraction_above_32']<.21 for q in rim):
            continue
        if not groups or row['frame']!=groups[-1][-1]+stride:
            groups.append([])
        groups[-1].append(row['frame'])
    return max(groups,key=len,default=[])


def sample(n,img):
    y=np.rint(.2126*img[:,:,0]+.7152*img[:,:,1]+.0722*img[:,:,2]).astype(np.uint8)
    tests=(img>=250).all(axis=2)
    h,w=y.shape
    # 点火の瞬間はカメラと外板が静止。カメラ正面の継ぎ目の脇を同じ画角で測る。
    panel=y[round(200*h/720):round(220*h/720),round(740*w/1280):round(760*w/1280)]
    grid=[]
    for band in np.array_split(img,3,axis=0):
        for block in np.array_split(band,4,axis=1):
            grid.append([round(float(x.mean()),3) for x in np.moveaxis(block,2,0)])
    return dict(frame=n,hist=[histogram(c) for c in [*np.moveaxis(img,2,0),y]],
                white=float(tests.mean()),clipped=float(np.mean(y>=250)),
                patch=white_island(tests)/(w*h),crushed=float(np.mean((img<=5).all(axis=2))),
                mean=float(y.mean()),sigma=float(y.std()),zones=grid,
                panel_Y=float(panel.mean()) if panel.size else None)


def plate_steps(stats,mode):
    """5基点火時に、反対側の外板が瞬時に暗くなる現象を検出する。"""
    frames={'keys':[239,240,241,242,243,244],
            'preview':[239,241,243],'final':list(range(239,250))}[mode]
    rows={p['frame']:p['panel_Y'] for p in stats if p['frame'] in frames}
    if sorted(rows)!=frames:
        raise ValueError('点火前後の外板測光に欠測')
    delta=[(rows[j]-rows[i])/(j-i) for i,j in zip(frames,frames[1:])]
    return dict(levels=rows,per_frame=delta,
                peak=max(abs(t) for t in delta),valid=all(abs(t)<4. for t in delta))


def photometry(folder,paths,rows,apertures,cape,mp4=False):
    w,h=read(folder/'settings.json')['size']
    source=folder.with_suffix('.mp4')
    ports=np.array([cape['moored_local']['F1 port '+str(k)] for k in range(5)])[:,:3,3]
    reports=[]
    if mp4:
        args=command('-i',source)
    else:
        # ffmpeg の連番範囲外のキーフレームは concat に時系列で渡す。
        table=folder/'luminance.txt'
        table.write_text(''.join("file '"+p.name+"'\n" for p in paths))
        args=command('-f','concat','-safe','1','-i',table,'-vf','setpts=N/(25*TB)')
    with subprocess.Popen([*args,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],
                          stdout=subprocess.PIPE) as proc:
        for path in paths:
            data=proc.stdout.read(w*h*3)
            img=np.frombuffer(data,dtype=np.uint8).reshape(h,w,3)
            n=int(path.stem)
            if n>=180 or not mp4:
                q=sample(n,img)
                if 329<=n<=341:
                    q['rims']=rings(rows[n-1],ports,cape,apertures[n-1]['height'],img)
                reports.append(q)
        if proc.stdout.read(1) or proc.wait():
            raise ValueError('輝度検査で復号枚数が一致しない')
    return reports


def check(folder):
    config=read(folder/'settings.json')
    entry=read(folder/'cape_entry.json')
    safety=read(folder/'clearance.json')
    mode=config['mode']
    if entry['errors'] or safety['errors'] or safety['samples']!=1444:
        raise ValueError('発射場またはカメラの軌道')
    rows=read(folder/'camera.json')['rows']
    apertures=optics(rows,entry['state'])
    paths=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    with folder.with_suffix('.log').open() as src:
        lights=light_counts(src)
    if not paths or any(lights.get(int(p.stem),(None,None))[1]!=digest(p) for p in paths):
        raise ValueError('光源数と原画の対応')
    args=folder,paths,rows,apertures,entry['state']
    raw=photometry(*args)
    movie=photometry(*args,True) if mode in ('preview','final') else []
    errors=[]
    def probe(name,ok):
        if not ok:
            errors.append(name)
    probe('レンズ・カメラ時刻',len(apertures)==360 and all(t['frame']==i for i,t in enumerate(apertures,1)))
    probe('5基の開口',all(t['inside'] for t in apertures if 329<=t['frame']<=341))
    slopes=np.diff([r['exposure_ev'] for r in rows])
    probe('露出',np.abs(slopes).max()<.05)
    probe('あおりを止めずに抜ける',min(np.linalg.norm(r['velocity_world_m_s']) for r in rows[-7:])>.1)
    probe('点火時の座標',np.abs(np.ptp([r['position_m'] for r in rows[240:300]],axis=0)).max()<.00025)
    measures=[]
    for item in paths:
        n=int(item.stem)
        meta=read(item.with_suffix('.json'))
        hidden=meta['hidden']
        fx=hidden['fx']
        if (n<=240 and (fx['thrust']>0. or fx['active'].get('fuel',0))
                or 244<=n<=337 and fx['active'].get('fuel',0)!=5
                or n>=358 and (not fx['daylight']['occluded'] or fx['daylight']['external']>0.
                    or fx['veil']['foreground']['extinction']<7.
                    or fx['veil']['sparks']<1 or fx['veil']['ash']<1)):
            errors.append(['点火・遮蔽・火の粉',n])
        if (hidden['gap_mm']>.1 or (n and abs(hidden['height_m']-apertures[n-1]['height'])>.0001)
                or meta['sha256']!=digest(item) or not hidden['ray_march']):
            errors.append(['段間・高さ・原画・体積',n])
        measures.append([n,*hidden['off'],hidden['height_m'],hidden['gap_mm']])
    brightest=[]
    for source,stats in [('PNG',raw),('H.264',movie)]:
        if not stats:
            continue
        peak={k:max([row[k],row['frame']] for row in stats) for k in ('white','patch','clipped','crushed')}
        step=2 if mode=='preview' else 1
        readable=streak(stats,step)
        plate=plate_steps(stats,mode)
        brightest.append(dict(source=source,rims=readable,plate=plate,**peak))
        probe(source+'の点火時外板の暗転',plate['valid'])
        probe(source+'の飽和',peak['white'][0]<.01 and peak['patch'][0]<.003)
        for row in stats:
            if row['frame']>=348:
                probe(source+'の陰影 '+str(row['frame']),row['sigma']>=25.)
    if mode in ('preview','final'):
        step=2 if mode=='preview' else 1
        probe('全時刻',list(range(1,361,step))==[r['frame'] for r in raw])
    result=dict(verdict='FAIL' if errors else 'PASS',errors=errors,exposure_step=float(np.abs(slopes).max()),
                emitters={i:lights[i][0] for i in sorted(lights)},
                peaks=brightest,geometry=measures,camera=apertures,raw=raw,decoded=movie)
    (folder/'pressure_checks.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    print(errors[:12],brightest)
    if errors:
        raise ValueError(errors[:8])


if __name__=='__main__':
    check(OUT/sys.argv[1])
