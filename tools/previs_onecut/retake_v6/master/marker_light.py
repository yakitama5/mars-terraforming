"""灯火の焦点・遮蔽を含む別露光を、同じ時刻の画に重ねる。補間や過去コマの光は使わない。"""
from timeline import *
from gates import book
from device_log import collect
from gantry_patch import soft
from project_points import project_points
from spot import spot
import lamp_filter
from rounds import lensfilm,nanokit
import os
import numpy as np
import stock

SITE = OUT/'scene05'
BOUNDS = SITE/'survey01/bounds.json'
LAMP = next(p for p in read(BOUNDS) if p['name']=='S04_LUT_Beacon')
CENTER = np.r_[np.mean([LAMP['lo'],LAMP['hi']],axis=0),1.]
VIEW = range(631,687)
LIGHT = range(633,685)

def position(row):
    cam=row['camera']
    a=np.array(row['vfx']['placement_check']['origin'])@CENTER
    w,h=row['size']
    xy,inside,z=project_points(cam['camera_world'],cam['projection'],[a[:3]],w,h)
    assert inside[0] and z[0]>0
    return xy[0]

def measure(bgr,p):
    ratio=bgr.shape[0]/480.
    x,y=np.floor(p).astype('i')-18
    s=spot(bgr[y:y+36,x:x+36,::-1],p-[x,y],4.5*ratio,8.*ratio)
    s['unit_flux']=s['flux']/ratio**2
    if s['xy'] is not None:s['xy']=(np.array(s['xy'])+[x,y]).tolist()
    return s

def closeup(f,src,a,raw,xy):
    fn=src/f'frames/{f:04}.png'
    b=read(fn.with_suffix('.json'))
    assert b['frame']==f and b['G']==number(5,f)
    for k in ('frame','G','group','mode','seed','sim','shutter','assembly'):
        assert a[k]==b[k],(k,f)
    for key in ('camera_world','lens_mm','shift','focus_m','fstop','exposure_ev'):
        assert np.max(np.abs(np.subtract(a['camera'][key],b['camera'][key])))<1.e-6,(f,key)
    assert b['size']==[1280,720] and b['shutter']==.5 and b['gpu_oidn'] and b['oidn_enabled']
    assert b['denoise']=='OPENIMAGEDENOISE' and b['device']=='GPU' and b['adaptive']==False
    assert b['samples']>=256 and b['program']==sha(HERE/'marker_pass.py')
    assert b['projection']==sha(HERE/'project_points.py') and b['bounds']==sha(BOUNDS)
    assert b['settings']==sha(src/'settings.json') and b['source']==sha(src/'optical.json')
    assert read(src/'optical.json')['base']==sha(src/'negative.json') and sha(fn)==b['sha256']
    wide=get(fn)
    native=position(b)
    assert np.linalg.norm(native-b['light_center'])<.0001
    margin=np.r_[native-b['region'][:2],b['region'][2:]-native]
    assert margin.min()>=60
    h,w=raw.shape[:2]
    # 854/480と1280/720の縦横比はわずかに違う。実カメラで投影位置を照合する。
    projected=native*[w/1280,h/720]
    registration=float(np.linalg.norm(projected-xy))
    assert registration<.12,(xy,projected,registration)
    local=wide if h==720 else cv2.resize(wide,(w,h),interpolation=cv2.INTER_AREA)
    if h==480:local=lamp_filter.reduce_lamp(local,wide,native,xy)
    y,x=np.ogrid[:h,:w]
    radius=np.hypot(x+.5-xy[0],y+.5-xy[1])*(720/h)
    # 中心の7pxは別露光。光学像の外で滑らかに元の露光に戻す。
    factor=soft((f-632.)/6.)*soft((685.-f)/6.)
    alpha=(soft((16.-radius)/9.)*factor).astype('f')
    negative=np.rint(raw+(local.astype('f')-raw)*alpha[:,:,None]).astype('uint8')
    assert np.all(negative[alpha==0]==raw[alpha==0])
    assert np.all(negative[alpha==1]==local[alpha==1])
    return negative,dict(frame=f,raw=fn,receipt=sha(fn.with_suffix('.json')),sample=b['sha256'],
        native=measure(wide,native),center=native.tolist(),registration=registration,gain=factor,
        samples=b['samples'],radius=16,seconds=b['seconds'])

def scan(stage,index,kind):
    root=book(stage,index)
    assert kind in ('plates','decoded')
    results={}
    for f in VIEW:
        key=f'{number(5,f):04}'
        meta=read(root/f'log/{key}.json')
        xy=position(read((BASE/meta['input']).with_suffix('.json')))
        path=root/kind/(key+'.png')
        results[f]=dict(location=xy.tolist(),hash=sha(path),**measure(get(path),xy))
    dump(root/f'beacon_{kind}.json',results)
    print(stage,kind,[(f,round(results[f]['peak']),round(results[f]['unit_flux'])) for f in (642,643,644,645,646,656,657,658,674,675,676)])

def prepare(stage,index,tag,version):
    root=book(stage,index)
    out=root/version
    src=SITE/tag
    for s in ('before','after','pairs'):(out/s).mkdir(exist_ok=True,parents=True)
    with (src/'marker_pass.log').open() as stream:
        order=[int(l.split()[2]) for l in stream if l.startswith('SHOT frames ')]
        assert sorted(order)==list(LIGHT)
        stream.seek(0)
        device=collect(stream,order,'Apple M5 Pro')
    captures=[]
    observations=[]
    details={}
    for f in VIEW:
        key=f'{number(5,f):04}'
        file=root/f'plates/{key}.png'
        old=get(file)
        desc=read(root/f'log/{key}.json')
        assert desc['source']==sha(file) and desc['frame']==f and desc['scene']==5
        dest=out/f'before/{key}.png'
        if not dest.exists():os.link(file,dest)
        assert sha(dest)==sha(file)
        source=BASE/desc['input']
        a=read(source.with_suffix('.json'))
        assert a['sha256']==sha(source)==desc['input_hash']
        xy=position(a)
        raw=get(source)
        assert np.array_equal(stock.finish(raw,5,f),old)
        target=out/f'after/{key}.png'
        if f in LIGHT:
            better,record=closeup(f,src,a,raw,xy)
            captures.append(record)
            new=stock.finish(better,5,f)
            assert cv2.imwrite(str(target),new,[cv2.IMWRITE_PNG_COMPRESSION,2])
        else:
            new=old
            if not target.exists():os.link(file,target)
        changed=cv2.absdiff(old,new)
        yy,xx=np.nonzero(changed.max(axis=2))
        d=np.hypot(xx+.5-xy[0],yy+.5-xy[1])
        limit=float(d.max(initial=0))*720/old.shape[0]
        assert limit<48.,(f,limit)
        diff=cv2.absdiff(new,raw)
        metrics=dict(grade_mae=float(np.mean(diff)),grade_max=int(diff.max()),
                     grade_clipping=int(np.sum((new==255)&(raw!=255))),mean_rgb=list(cv2.mean(new)[:3][::-1]))
        details[f]=dict(center=xy.tolist(),old=measure(old,xy),new=measure(new,xy),count=len(yy),
            changed_radius=limit,delta_peak=int(changed.max()),metrics=metrics,
            introduced_clip=int(np.sum((new==255)&(old!=255))))
        pair=out/f'pairs/{f:04}.png'
        assert cv2.imwrite(str(pair),cv2.hconcat((old,new)),[cv2.IMWRITE_PNG_COMPRESSION,2])
        observations.append(dict(frame=f,pair=pair,sha=sha(pair),original=sha(file),source=sha(target),
                        compare=lensfilm.compare(old[:,:,::-1],new[:,:,::-1])))
    proof=out/'light.json'
    dump(proof,dict(stage=stage,tag=tag,program=sha(Path(__file__)),meter=sha(HERE/'spot.py'),
         aperture=sha(HERE/'photocell.py'),optics=sha(HERE/'lamp_filter.py'),
         lens=sha(HERE/'marker_pass.py'),log=sha(src/'marker_pass.log'),device=device,details=details,captures=captures))
    dump(out/'compare.json',dict(kit=nanokit.PIN,proof=sha(proof),observations=observations))
    print(stage,[(f,round(d['old']['peak']),round(d['new']['peak'])) for f,d in details.items() if 641<=f<=647 or 655<=f<=659])
    print('REGISTRATION',max(r['registration']for r in captures),'CLIP',sum(d['introduced_clip']for d in details.values()))

def use(stage,index,version):
    root=book(stage,index)
    out=root/version
    proof=out/'light.json'
    rec=read(proof)
    pairs=read(out/'compare.json')
    assert rec['aperture']==sha(HERE/'photocell.py') and rec['optics']==sha(HERE/'lamp_filter.py')
    assert rec['stage']==stage and rec['program']==sha(Path(__file__)) and sha(proof)==pairs['proof']
    assert not (root/'order.json').exists() and not (root/'encoded.json').exists()
    for obs in pairs['observations']:
        f=obs['frame']
        if f not in LIGHT:
            assert obs['source']==obs['original']
            continue
        key=f'{number(5,f):04}'
        plate=root/f'plates/{key}.png'
        log=root/f'log/{key}.json'
        meta=read(log)
        assert meta['source']in (obs['original'],obs['source']) and sha(plate)in (obs['original'],obs['source'])
        assert sha(out/f'before/{key}.png')==obs['original']
        target=out/f'after/{key}.png'
        assert sha(target)==obs['source']
        record=rec['captures'][f-LIGHT.start]
        assert record['frame']==f and sha(BASE/record['raw'])==record['sample']
        assert sha((BASE/record['raw']).with_suffix('.json'))==record['receipt']
        tmp=plate.with_suffix('.beacon.png')
        if not tmp.exists():os.link(target,tmp)
        assert sha(tmp)==obs['source']
        tmp.replace(plate)
        meta.update(rec['details'][str(f)]['metrics'],source=obs['source'],beacon_proof=sha(proof),
             beacon=record,first_exposure=obs['original'])
        dump(log,meta)
    scan(stage,index,'plates')

if __name__=='__main__':
    {'prepare':prepare,'scan':scan,'use':use}[sys.argv[1]](*sys.argv[2:])
