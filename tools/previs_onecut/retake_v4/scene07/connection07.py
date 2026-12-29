"""時刻をずらした原板と実際の露光を結び、境界と同時刻の検査を分ける。"""
from ledger07 import *
from graph07 import graph
def zoom(img,size):
    return img if img.size==size else img.resize(size,Image.Resampling.LANCZOS)
def verify_clock(folder):
    qa=folder/'qa';six=previous(folder)
    assert sha(six/'track.json')==sha(PRIOR/'track.json')==sha(HOME/'measure06/track.json')
    assert sha(six/'handles.json')==sha(PRIOR/'handles.json')==sha(folder/'guard/handles.json')
    assert sha(folder/'entry.json')==sha(MOTION/'entry.json')
    assert sha(folder/'guard/channels.json')==sha(MOTION/'guard/channels.json')
    graph(MOTION,qa)
    table=read(qa/'67.json')
    assert table==read(MOTION/'qa/67.json')
    approved={r['frame']:r for r in read(HOME/'measure06/camera.json')}
    frames=[]
    for point in table['same']:
        f=point['f'];old=approved[360+f];now=point['actual']
        delta=camdiff(old,now)
        assert max(delta.values())==0.
        if f!=int(f):continue
        i=int(f)
        a=read(six/f'frames/{360+i:04}.json')['camera']if i<=0 else None
        b=read(folder/f'frames/{i:04}.json')['state']['view']['camera']if i>=0 else None
        if a and b:assert max(camdiff(a,b).values())==0.
        camera=a or b
        errors=camdiff(camera,now)
        frames.append(dict(f=i,prior=a,current=b,error=errors,velocity=now['velocity_world_m_s'],omega=now['angular_velocity_world_rad_s'],camera=camera))
    assert len(frames)==31
    source=read(six/'frames/0360.json');entry=read(folder/'frames/0000.json')['state']
    assert source['optics']==entry['sensor']
    shared=[]
    for k,j in entry['view']['actual'].items():
        if k not in source['body']['geometry']:continue
        alt=source['body']['geometry'][k]
        assert j==dict(matrix=alt['world'],geometry=alt['geometry'])
        shared.append(k)
    assert len(shared)>=3
    times=np.arange(-15,16)
    deriv=lambda m:np.gradient(m,axis=0,edge_order=2)*30
    coords=lambda p:dict(zip('XYZ',np.array(p).T))
    col=lambda k:np.array([z[k]for z in frames])
    extract=lambda k:np.array([z['camera'][k]for z in frames])
    coord=extract('position_m')
    vel=col('velocity');spin=col('omega')
    plot(qa/'joint_actual.png','S6 → S7　撮影した両カメラ｜各整数時刻と両ガードの実接線を含む軌道',times,[
        ('m',coords(coord)),('m/s',dict(**coords(vel),speed=np.linalg.norm(vel,axis=1))),('m/s2',coords(deriv(vel))),
        ('rad/s',coords(spin)),('rad/s2',coords(deriv(spin))),('deg',dict(x=np.degrees(extract('fov_x_rad')),y=np.degrees(extract('fov_y_rad')))),
        ('focus m',dict(focus=extract('focus_m'))),('focal mm',dict(lens=extract('lens_mm'))),
        ('EV',dict(EV=extract('exposure_ev')))], [0])
    dump(qa/'joint_actual.json',dict(source=signature(six/'track.json',six/'handles.json',folder/'guard/channels.json',folder/'entry.json',HOME/'measure06/camera.json'),
        overlap=241,shared=shared,actual=frames,one_sided=table['one_sided'],speed_min=table['speed_min'],spin_min=table['spin_min']))
    print('VERIFIED boundary camera',len(frames),shared)
def balance(folder):
    qa=folder/'qa'
    checks=check(BALANCE)
    a=read(BALANCE/'source.json');b=read(folder/'source.json')
    assert {k:v for k,v in a.items()if k!='source'}=={k:v for k,v in b.items()if k!='source'}
    assert all(a['source'][k]==v for k,v in b['source'].items())
    results={};pics=[]
    for k,v in checks.items():
        f=v['frame']
        ctrl=read((BALANCE/k).with_suffix('.json'))
        base=read(folder/f'frames/{f:04}.json')
        assert canonical(ctrl['state'])==canonical(base['state'])and ctrl['state']['sensor']==base['state']['sensor']
        assert v['repeat_eval']
        for label,value in [('setting',ctrl['state']['setting']),('usual',base['state']['setting'])]:
            assert value['samples']==(14 if f<2 else 20 if f in (16,160)else 16)if label=='setting'else value['samples'] in (16,20)
        r=get(BALANCE,f,'pick');s=get(folder,f,'frames')
        delta=pair20(s,r)
        results[f]=dict(control=ctrl['samples'],main=base['samples'],difference=delta,source=ctrl['sha256'])
        if not f:results[f].update(previous=pair20(r,get(SIX,360,'frames')))
        center=scaled_center(delta['tile20_xy'],s.size)
        x,y0=center
        sub=(x,y0,x+320,y0+184)
        d=Image.fromarray(np.clip(8*abs(np.asarray(s.crop(sub),'f')-np.asarray(r.crop(sub),'f')),0,255).astype('uint8'))
        pics.extend([(f'f{f} {base["samples"]} samples {x},{y0}',s.crop(sub)),(f'{ctrl["samples"]} samples',r.crop(sub)),('8x',d)])
    sheet(qa/'sample_change.png','最も差が出た区画｜試写、別標本、絶対差を8倍',pics,3,(470,270))
    dump(qa/'sample_change.json',dict(comparisons=results,source=sha(BALANCE/'qa/capture.json')))
def scaled_center(index,size):
    x,j=index;w,h=size
    return (min(w-320,max(0,int((x+.5)*w/64-160))),min(h-184,max(0,int((j+.5)*h/36-92))))
def junction(folder):
    qa=folder/'qa';six=previous(folder);sz=dims(folder)
    pairs={};panels=[]
    for kind in ['frames','decoded']:
        pictures=[(f'06 {kind} {t}',get(six,t,kind))for t in (359,360)]
        pictures+= [(f'07 {kind} {f}',get(folder,f,kind))for f in (1,2)]
        pairs[kind]=[pair20(a[1],b[1])for a,b in zip(pictures,pictures[1:])]
        panels.extend(pictures)
    sheet(qa/'seam_motion.png','6終端から7冒頭｜上段原画、下段復号',panels,4,(490,276))
    last=get(six,360,'frames')
    main=get(folder,0,'frames');master=zoom(get(PRIOR,360,'frames'),sz)
    panels=[('06 t360',last),('07 f0',main),('06 master Lanczos',master)]
    if sz[1]==480:panels.append(('07 f0 14 samples',get(BALANCE,0,'pick')))
    crop=tuple(round(q*m)for q,m in zip((434,116,846,447),[sz[0]/1280,sz[1]/720]*2))
    summary={k:pair20(img,last)for k,img in panels}
    summary['master vs f0']=pair20(master,main)
    summary['f0 to f1']=pair20(get(folder,1,'frames'),main)
    summary['f0 reset vs old']=pair20(Image.open(qa/'reset0.png').convert('RGB'),get(six,360,'decoded'))
    sheet(qa/'same_time.png','同時刻 G2675｜S6 末尾、S7 f0、S6本番、対照',panels,len(panels),(500,281))
    sheet(qa/'same_time_crop.png','同一照準｜固定窓で金面を拡大',[(k,p.crop(crop))for k,p in panels],len(panels),(478,384))
    dump(qa/'same_time.json',dict(overview=summary,pairs=pairs))
    print('SAME',[(k,q['luma']['mae'])for k,q in summary.items()])
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    verify_clock(folder)
    if dims(folder)[1]==480:balance(folder)
    junction(folder)
