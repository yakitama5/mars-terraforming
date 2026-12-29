"""追走から夕暮れ。第2章の2系統と第3章を同じ遠景材質で現像する。"""
from capture import *
from director.launch import join
import grass_exit

SELECTED={557,558,561,564,568,574,583,596,610,620,639,655,675,685,687,688,689,695,700,706,
          707,708,709,710,712,714,716,718,720,721,722,723,724}
SCRIPT=SRC/'sward37/loam.py'
END=103

def moon_pass():
    import sys
    # このファイルと同名の雲生成器は月の実装側から参照する。
    sys.path.insert(0,str(SRC/'moon24d'))
    import anchor
    assert Path(anchor.valley.__file__).resolve()==SRC/'moon24d/valley.py'
    approved=HOME/'moon04'
    source=read(approved/'light.json')
    assert source['witness']==sha(OUT/'moon24d/exposures.json')
    assert read(OUT/'moon24d/exposures.json')['code']==sha(SRC/'moon24d/anchor.py')
    assert 'CUT moon04: PASS |' in (SRC/'reviews/moon04.md').read_text()
    return anchor,{r['frame']:r for r in source['captures']}

def load_shot(folder,source):
    p=folder/f'frames/{source:04}.png'
    r=read(p.with_suffix('.json'))
    assert r['sha256']==sha(p) and r['frame']==source
    return p,r

def restore(folder,s,f):
    n=f+32 if s==2 else f
    p,r=load_shot(folder,n)
    marker=folder/'heritage.json'
    cfg=read(marker)
    assert cfg['mode']=='final'and cfg['blender']=='5.3.1' and cfg['chapter']==s
    assert cfg['device']=='Apple M5 Pro Metal' and cfg['oidn_gpu'] and cfg['resolution']==[1280,720]
    assert (cfg['samples'],cfg['fps'],cfg['shutter'],cfg['position'])==(32,30,.5,'CENTER')
    assert cfg['loam_sha256']==r['loam_sha256']==cfg['loam']['script']
    assert cfg['loam']['commit']==nanokit.PIN and sha(marker)==r['heritage_sha256']
    old=prior()[number(s,f)-1]
    original=BASE/old['input']
    assert sha(original)==old['input_hash']==old['source']==r['source_png']
    record=original.with_suffix('.json')
    base=read(record)
    assert sha(BASE/r['reference_path'])==r['reference_sha256']
    assert base['camera']==r['camera'] and r['samples']==32
    assert base['frame']==n and r['camera']['shutter_frames']==.5
    for key in ('lighting','field_block','layer_counts','culled','visible','lamps','sea','sky','grass','grain','glare'):
        if key in base:assert base[key]==r[key],(key,n)
    return p,dict(input=p,rendered=True,receipt=sha(p.with_suffix('.json')),settings=sha(marker),
            recipe=cfg['loam_sha256'],input_hash=r['sha256'],original=record,shared=sha(record),
            samples=32,seconds=r['seconds'],physical_frame=n)

def devices(folder,s):
    frames=sorted(int(p.stem)for p in (folder/'frames').glob('*.json'))
    log=folder/'cycles.log'
    with log.open(errors='replace')as file: readings=collect(file,frames,'Apple M5 Pro')
    for a in readings:
        path,r=load_shot(folder,a['frame'])
        assert abs(r['seconds']-a['seconds'])<.00051
        a.update(receipt=sha(path.with_suffix('.json')),hash=r['sha256'])
    return frames,dict(folder=folder,scene=s,log=sha(log),measured=readings,seconds=sum(x['seconds']for x in readings))

def measure(a):
    y=cv2.transform(a.astype('f'),np.array([[.0722,.7152,.2126]],'f'))
    near,edge,far=[y[j:j+30,690:870]for j in (240,195,115)]
    return dict(medians=[float(np.median(r))for r in (far,edge,near)],
                spread=[np.percentile(r,[10,90]).tolist()for r in (far,edge,near)])

def width(folder,n):
    path=folder/'frames'
    frames=sorted(int(p.stem)for p in path.glob('*.json'))
    if n:assert frames==list(range(557,722))
    return frames

def make_roll(s,folder,bridge,version,full):
    target=HOME/version
    make(target)
    path=bridge/f'S{s}'
    passives,device=devices(path,s)
    common=sha(SCRIPT)
    crest=read(path/'heritage.json')
    assert crest['loam_sha256']==common
    foliage=crest['loam']['thicket']
    assert foliage['script']==sha(SRC/'grass55/grazing.py')
    assert foliage['phase_offset']==0
    assert foliage==read(bridge/'S2/heritage.json')['loam']['thicket']
    assert foliage==read(folder/'valley.json')['thicket']
    if s==2:
        frames=width(folder,full)
        hardware=metal.inspect(folder,2,frames)
        assert read(folder/'valley.json')['script']==sha(folder/'valley_loam.py')==common
        assert [i-32 for i in passives if i<=753]==[f for f in frames if f>706]
        frames.extend(i-32 for i in passives if i>753)
        if full:assert frames==list(range(557,725))
    else:
        frames=passives
        hardware=device
        if full:assert frames==list(range(1,END+1))
        sky,moon=moon_pass()
    def frame(f):
        g=number(s,f)
        col=f'{g:04}.png'
        old=FIRST/'plates'/col
        ref=read(FIRST/f'log/{g:04}.json')
        assert ref['scene']==s and ref['frame']==f and sha(old)==ref['source']
        a=get(old)
        transition=1.
        receipt=None
        if s==2 and f<=721:
            p,primary=negative.fresh(folder,2,f,False)
            raw=get(p)
            primary.update(input=p,rendered=True,emulsion=emulsion(s,f))
            if f>706:
                # 既にBlenderの時計は旧原画と揃っている。植物に改めて32コマ加えない。
                assert abs(read(p.with_suffix('.json'))['actual_frame']-(f+32))<1.e-4
            if f>=706:
                primary['lighting_overlap']=grass_exit.comply(f,p)
            if f>706:
                past,receipt=restore(path,s,f)
                assert receipt['recipe']==common
                assert np.allclose(read(p.with_suffix('.json'))['camera']['camera_world'],
                    read(past.with_suffix('.json'))['camera']['camera_world'],rtol=0.,atol=5.e-5)
                raw=join(raw,get(past),grass_exit.factor(f))
            if f<563:transition=film.smooth(f,557,563)
        else:
            p,primary=restore(path,s,f)
            raw=get(p)
            if s==3 and f>=96:transition=1.-film.smooth(f,96,END)
        assert raw.shape==a.shape==(720,1280,3)
        b=join(a,stock.finish(raw,s,f),transition)
        retained=None
        if s==3 and f>=32:
            row=moon[f]
            assert row['original']==ref['source'] and sha(BASE/row['negative'])==row['source']
            check=get(BASE/row['negative'])
            assert np.array_equal(sky.apply(a,s,f),check)
            b=sky.apply(b,s,f)
            if f==END:assert np.array_equal(b,check)
            retained=dict(fixed=row['source'],max_delta=int(cv2.absdiff(b,check).max()))
        link(old,target/'before'/col)
        write(target/'after'/col,b)
        d=cv2.absdiff(a,b)
        r=dict(frame=f,scene=s,G=g,negative=p,exposure=primary,overlap=receipt,weight=transition,
               first=sha(FIRST/f'log/{g:04}.json'),original=ref['source'],source=sha(target/'after'/col),
               mean_change=float(d.mean()),max_change=int(d.max()))
        if retained:r['checked_moon']=retained
        if 1075<=g<=1105:r['ridges']=[measure(x) for x in (a,b)]
        obs=pair(target,a,b,r,f) if s==3 or f in SELECTED or not full else None
        return r,obs
    with ThreadPoolExecutor(3)as pool:items=list(pool.map(frame,frames))
    if full:
        boundary=items[0 if s==2 else -1][0]
        if s==2:assert boundary['max_change']==0
        else:
            assert boundary['checked_moon']['max_delta']==0
            for f in range(END+1,278):
                row=moon[f]
                col=f"{row['G']:04}.png"
                a=FIRST/'plates'/col
                b=BASE/row['negative']
                assert row['source']==sha(b) and row['original']==sha(a)
                link(a,target/'before'/col)
                link(b,target/'after'/col)
                items.append((row,None))
    record(target,[a for a,b in items],[b for a,b in items if b],scene=s,take=folder.name if s==2 else bridge.name,
         bridge=bridge.name,hardware=hardware,twilight=device,base='C',loam=common,full=full,
         core=sha(SRC/'director/prepare.py'),code=sha(Path(__file__)))

def run(take,old,chase,night,mode='pilot'):
    assert all(x.isidentifier() for x in (take,old,chase,night))and mode in ('pilot','full')
    assert chase.startswith('sward') and night.startswith('dusk')
    folder=OUT/'scene02'/take
    bridge=OUT/'heritage38'/old
    for scene,name in ((2,chase),(3,night)):
        make_roll(scene,folder,bridge,name,mode=='full')

if __name__=='__main__':run(*sys.argv[1:])
