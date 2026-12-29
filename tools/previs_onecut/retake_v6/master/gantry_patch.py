"""発射塔の赤い設備室を追跡。前後にない暗い斑を記録し、同時刻の高密度露光で検算。"""
from timeline import *
from gates import book
from dark_patch import dark_patch
from device_log import collect
from rounds import lensfilm,nanokit
import numpy as np
import stock
import os

FRAMES=range(13,25)
def name(f):return f"{number(5,f):04}"

def inspect(fetch):
    gray={}
    details={}
    for f in FRAMES:
        frame=fetch(f)
        if frame.shape[0]!=480:frame=cv2.resize(frame,(854,480),interpolation=cv2.INTER_AREA)
        gray[f]=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    guide=gray[17][48:127,458:537]
    samples={}
    for f,im in gray.items():
        response=cv2.matchTemplate(im[18:158,420:575],guide,cv2.TM_CCOEFF_NORMED)
        _,peak,_,(x,y)=cv2.minMaxLoc(response)
        assert peak>.78,(f,peak)
        x,y=x-38,y-30
        region=im[y+88:y+96,x+497:x+516]
        samples[f]=region
        details[f]=dict(x=x,y=y,correlation=peak,mean=float(region.mean()))
    for f in range(14,24):
        details[f]['patch']=dark_patch(*(samples[k] for k in (f-1,f,f+1)))
    return details

def scan(stage,index,source):
    root=book(stage,index)
    fetch=lambda f:get(root/source/(name(f)+'.png'))
    report=inspect(fetch)
    print(stage,source,[(f,round(r['mean'],2))for f,r in report.items()if 15<=f<=20])
    print([(k,v['patch'])for k,v in report.items() if v.get('patch')])
    dump(root/f'gantry_{source}.json',report)

def soft(x):
    u=np.clip(x,0,1)
    return u**3*(10+u*(-15+6*u))

def frame_check(a,b,same=False):
    for k in ('frame','G','sim','group','shutter','seed','mode','assembly'):
        assert a[k]==b[k],k
    for k in ('camera_world','lens_mm','shift','focus_m','exposure_ev','fstop'):
        assert np.max(np.abs(np.subtract(a['camera'][k],b['camera'][k])))<1.e-6,k
    if same:
        assert a['size']==b['size'] and a['samples']==b['samples']
    else:
        assert a['size']==[854,480] and b['size']==[1280,720]
        assert b['samples']>a['samples']
    assert b['shutter']==.5 and b['denoise']=='OPENIMAGEDENOISE'
    assert a['vfx']['evaluated']==b['vfx']['evaluated']==[0.,0.,0.]

def prepare(index,take,version):
    root=book('B',index)
    out=root/version
    for s in ('before','after','pairs'):(out/s).mkdir(exist_ok=True,parents=True)
    src=OUT/'scene05'/take
    exact=take.startswith('previewSignal')
    with (src/'measured.log').open() as log:devices=collect(log,range(17,21),'Apple M5 Pro')
    before,after={},{}
    observations=[]
    captures=[]
    for f in FRAMES:
        key=name(f)
        oldfile=root/f'plates/{key}.png'
        original=get(oldfile)
        picture=original
        log=read(root/f'log/{key}.json')
        assert log['source']==sha(oldfile) and log['frame']==f
        dest=out/f'before/{key}.png'
        if not dest.exists():os.link(oldfile,dest)
        assert sha(dest)==sha(oldfile)
        if 17<=f<=20:
            raw=BASE/log['input']
            source=src/f'frames/{f:04}.png'
            a,b=map(lambda p:read(p.with_suffix('.json')),(raw,source))
            frame_check(a,b,exact)
            assert a['sha256']==sha(raw) and b['sha256']==sha(source)
            assert b['source']==sha(src/'negative.json') and b['settings']==sha(src/'settings.json')
            native=get(source)
            preview=get(raw)
            test=cv2.resize(native,(854,480),interpolation=cv2.INTER_AREA)
            assert np.array_equal(stock.finish(preview,5,f),original)
            captures.append(dict(frame=f,source=source,hash=sha(source),receipt=sha(source.with_suffix('.json')),
                                 proxy=a['samples'],native=b['samples']))
            if f==17 and exact:
                # 角の丸みを保持して同一の露光を撮り直す。領域補間や旧原画との合成は行わない。
                picture=stock.finish(native,5,f)
                diff=cv2.absdiff(picture,native)
                metrics=dict(grade_mae=float(np.mean(diff)),grade_max=int(diff.max()),
                    grade_clipping=int(np.sum((picture==255)&(native!=255))),mean_rgb=list(cv2.mean(picture)[:3][::-1]))
            elif f==17:
                # 同一露光・同一のカメラ。塔の上部だけを高密度標本から解像する。
                y,x=np.indices(original.shape[:2],dtype='f')
                mask=soft((35.-np.abs(x-499.))/10.)*soft((21.-np.abs(y-92.))/10.)
                better=stock.finish(test,5,f)
                picture=np.rint(original+(better.astype('f')-original)*mask[:,:,None]).astype('uint8')
                assert np.all(picture[mask==0]==original[mask==0])
                assert np.all(picture[mask==1]==better[mask==1])
                assert not ((picture==255)&(original!=255)).any()
                diff=cv2.absdiff(picture,preview)
                metrics=dict(grade_mae=float(np.mean(diff)),grade_max=int(diff.max()),
                     grade_clipping=int(np.sum((picture==255)&(preview!=255))),
                     mean_rgb=list(cv2.mean(picture)[:3][::-1]))
        before[f]=original
        after[f]=picture
        target=out/f'after/{key}.png'
        pair=out/f'pairs/{f:04}.png'
        if f==17:
            assert cv2.imwrite(str(target),picture,[cv2.IMWRITE_PNG_COMPRESSION,2])
        elif not target.exists():os.link(oldfile,target)
        assert cv2.imwrite(str(pair),cv2.hconcat((original,picture)))
        observations.append(dict(frame=f,pair=pair,sha=sha(pair),original=sha(oldfile),source=sha(target),
                                 compare=lensfilm.compare(original[:,:,::-1],picture[:,:,::-1])))
    a=inspect(before.__getitem__)
    b=inspect(after.__getitem__)
    print('DARK',a[17],b[17])
    proof=out/'light.json'
    dump(proof,dict(exact=exact,take=take,program=sha(Path(__file__)),devices=devices,old=a,new=b,metrics=metrics,captures=captures))
    dump(out/'compare.json',dict(kit=nanokit.PIN,proof=sha(proof),observations=observations))

def use(index,version):
    root=book('B',index)
    out=root/version
    proof=out/'light.json'
    report=read(proof)
    pair=read(out/'compare.json')
    assert report['program']==sha(Path(__file__)) and pair['proof']==sha(proof)
    assert not (root/'order.json').exists() and not(root/'encoded.json').exists()
    assert report['old']['17']['patch'] and not report['new']['17']['patch']
    for r in pair['observations']:
        f=r['frame']
        if f!=17:
            assert r['source']==r['original']
            continue
        key=name(f)
        file=root/f'plates/{key}.png'
        log=root/f'log/{key}.json'
        meta=read(log)
        assert meta['source']in (r['source'],r['original'])
        assert sha(file)in (r['source'],r['original'])
        source=out/f'after/{key}.png'
        assert sha(source)==r['source'] and sha(out/f'before/{key}.png')==r['original']
        tmp=file.with_suffix('.signal.png')
        if not tmp.exists():os.link(source,tmp)
        assert sha(tmp)==r['source']
        tmp.replace(file)
        if report.get('exact'):
            from negative import fresh
            origin,record=fresh(OUT/'scene05'/report['take'],5,f,True)
            assert sha(origin)==report['captures'][0]['hash']
            assert np.array_equal(stock.finish(get(origin),5,f),get(source))
            if 'first_negative' not in meta:
                meta['first_negative']={p:meta[p] for p in ('input',*record)}
            meta.update(input=origin,**record)
        meta.update(report['metrics'],source=r['source'],tower_plate=sha(proof),first_exposure=r['original'])
        dump(log,meta)
    print('VERIFIED',version)
if __name__=='__main__':{'scan':scan,'prepare':prepare,'use':use}[sys.argv[1]](*sys.argv[2:])
