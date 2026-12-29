"""ロケの現像。原板、撮影票、時刻、光学系を検証し、前後のカットと同じ方法で現像する。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import argparse
import hashlib
import json

import cv2
import numpy as np

import edit
from edit import BASE, OLD, OUT, tl, stock

HERE = Path(__file__).resolve().parent
SCENES = {
    'Terrace': (578, 730, 'basin'),
    'Tension': (731, 916, 'basin'),
    'Jetty': (1872, 2014, 'cape'),
    'Flash': (2054, 2063, 'pad'),
    'Slide': (2286, 2367, 'lunar/scene06'),
    'Retreat': (2377, 2458, 'lunar/scene06'),
    'Traverse': (2460, 2623, 'lunar/scene06'),
    'Shield': (2657, 2750, 'helmet/scene07'),
}


def series(take):
    assert take.isidentifier()
    kind, = [k for k in SCENES if take.startswith(k)]
    return kind


def ease(x,a,b):
    t = min(1., max(0., (x-a)/(b-a)))
    return t**3 * (10.-15.*t+6.*t*t)


def weight(kind,g):
    if kind=='Terrace':
        return ease(g,577,600)
    if kind=='Jetty':
        return ease(g,1871,1887)*(1.-ease(g,1997,2015))
    return 1.


def path_for(take,item):
    kind=series(take)
    a,b,sub=SCENES[kind]
    if not a<=item['G']<=b:
        raise ValueError((take,item))
    home=OUT/sub/take
    if kind=='Flash':
        return home/'prints'/edit.file_code(item['F'])
    if kind=='Jetty':
        home=home/f"S{item['scene']}"
    return home/'frames'/edit.file_code(item['F'])


@lru_cache
def setup(home,kind):
    if kind in ('Slide','Retreat','Traverse'):
        return {}
    if kind=='Flash':
        stamp=home/'negative.json'
        program=HERE.parent/'pad/first_light.py'
        assert tl.read(stamp)['pickup']==tl.sha(program)
        return dict(negative=tl.sha(stamp),light=tl.sha(program))
    if kind=='Shield':
        current=tl.read(home/'source.json')
        previous=OLD/'scene07/suit54B'
        assert current['hardware'] and 'GPU' in current['hardware'][0]
        assert tl.read(home/'guard/transfer.json')['samples']==257
        assert max(abs(v) for v in tl.read(home/'entry.json')['delta'].values())==0
        for name in ('surface','plss','scree'):
            assert tl.read(home/(name+'.json'))==tl.read(previous/(name+'.json'))
        changed=('helmet/port.py','helmet/coating.py','lunar/lunar_detail.py')
        for script in changed:
            p=HERE.parent/script
            assert current['source'][str(p.relative_to(BASE))]==tl.sha(p)
        return dict(source=tl.sha(home/'source.json'),shader=tl.sha(home/'shell.json'))
    p=home/'settings.json'
    if kind=='Jetty':
        p=home.parent/'settings.json'
        scripts=tl.read(p)
        source=HERE.parent/'cape'
        data=tl.read(home/'marine.json')
        report={'quay':hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()}
    else:
        source=HERE.parent/'basin'
        if kind=='Terrace':
            specs=tl.read(p)
            scripts=specs['programs']
            assert specs['metal']=='GPU' and specs['gpu'] and specs['samples']==40
            report={'setup':tl.sha(p)}
        else:
            assert kind=='Tension'
            specs=tl.read(p)
            assert specs['device']=='GPU' and specs['oidn_gpu'] and not specs['preview']
            stamp=home/'press.json'
            press=tl.read(stamp)
            assert press['mode']=='final' and press['breeze']==tl.sha(BASE/'retake_v6/breeze22/breeze.py')
            scripts=press['code']
            report={'settings':tl.sha(p),'press':tl.sha(stamp)}
    assert all(tl.sha(source/script)==v for script,v in scripts.items())
    return report


@lru_cache
def trajectory(home):
    from basin import tilt
    from breeze22.breeze import shake

    plain=tl.read(home/'tripod.json')['rows']
    track=tl.read(home/'trajectory.json')['rows']
    assert len(track)==len(plain)
    preset=tilt.replay(plain)
    actual=tl.read(home/'travel.json')['tilt']
    assert np.max(np.abs(np.subtract(preset['curve'],actual['curve'])))<1.e-6
    phases=tl.read(home/'footfall.json')
    assert phases['events']==[397,437,470,498,522,541] and phases['count']==714
    path={t:(q,mm) for t,*q,mm in preset['curve']}
    planned={}
    for r,s in zip(plain,track,strict=True):
        t=r['source']
        if not 371<=t<=556.5:
            continue
        for key in ('position','focus','frame','source'):
            assert r[key]==s[key]
        if tilt.START<t<tilt.STOP:
            q,lens=path[t]
        else:
            q=r['quaternion']
            lens=r['lens']*(tilt.press(t) if t<=tilt.START else 1.)
        # 三脚が揺れた後のレンズと姿勢を各1/8コマで組み直す。
        offset=shake(t,phases['events'])
        ang=np.arctan(offset*36./(1280*lens))
        c,v=np.cos(ang*.5),np.sin(ang*.5)
        w,x,y,z=q
        pose=np.array([c*w-v*x,c*x+v*w,c*y+v*z,c*z-v*y])
        assert abs(s['lens']-lens)<1.e-5 and np.max(abs(pose-s['quaternion']))<2.e-6, t
        if t==int(t):
            w,x,y,z=pose/np.linalg.norm(pose)
            rotation=np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
                               [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
                               [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
            planned[t]=(lens,rotation)
    assert len(planned)==186
    return planned


def camera_delta(old,new,moving=False):
    # 比較時刻をそろえる。G1933/1934の前後では旧時計と新時計でGだけが異なる。
    for key in ('frame','fps','shutter_frames','shutter_position'):
        assert old[key]==new[key],(key,old[key],new[key])
    assert new['shutter_frames']==.5 and new['shutter_position']=='CENTER'
    delta={}
    for key in ('position_m','camera_world','projection','focus_m','lens_mm','fstop','exposure_ev'):
        delta[key]=float(np.max(np.abs(np.subtract(old[key],new[key]))))
        if not moving or key not in ('camera_world','projection','lens_mm'):
            assert delta[key]<.0005,(key,delta[key])
    return delta


def receive(take,item):
    s,f,g=item['scene'],item['F'],item['G']
    src=path_for(take,item)
    receipt=src.with_suffix('.json')
    row=tl.read(receipt)
    digest=tl.sha(src)
    assert digest==row['sha256'],src
    kind=series(take)
    report=setup(src.parents[1],kind)
    details=dict(raw=src,input_sha=digest,record=tl.sha(receipt),take=take,setup=report)
    if kind in ('Slide','Retreat','Traverse'):
        assert row['frame']==f and row['G']==g and row['variant']=='main'
        return tl.get(src),details
    if kind=='Shield':
        ref=OLD/f'scene07/suit54B/frames/{f:04}.json'
        previous=tl.read(ref)
        assert row['frame']==f and row['G']==3040+f and s==7 and row['samples']==72
        assert row['source']==report['source'] and row['mode']=='main'
        assert row['after']==row['state']['view'] and row['after']==previous['after']
        assert row['exposure']==[f-.25,f+.25] and row['state']==previous['state']
        details.update(reference=tl.sha(ref),cabin=row['state']['weight'])
        return tl.get(src),details
    if kind=='Flash':
        # 中央灯の反射だけを変えた10コマ。現像済みなので二重に仕上げフィルターを通さない。
        assert row['F']==f and row['G']==g and s==5
        raw=BASE/row['raw']
        assert raw==OUT/'pad'/take/'frames'/edit.file_code(row['p'])
        assert tl.sha(raw)==row['input_sha'] and tl.sha(raw.with_suffix('.json'))==row['record']
        assert row['recipe']==tl.sha(HERE.parent/'pad/expose.py')
        original=tl.read(OUT/'pad'/edit.FLIGHT/'prints'/receipt.name)
        for key in ('p','a','sim','camera','image_weight','thrust','ice','subframes','scatter'):
            assert row[key]==original[key],(key,f)
        current=tl.read(raw.with_suffix('.json'))
        previous=tl.read((BASE/original['raw']).with_suffix('.json'))
        for key in ('camera','sim','shutter','seed','size','samples','device'):
            assert current[key]==previous[key],(key,f)
        burn=current['screening']['pressure']
        assert burn['reflected']>0
        assert all(burn[key]==previous['screening']['pressure'][key] for key in ('pressure','gas','quench'))
        details.update(negative=raw,emission=burn['reflected'],sha_negative=row['input_sha'])
        return tl.get(src),details
    loc=tl.read(OLD/f'C/01/log/{g:04}.json')
    other=BASE/loc.get('original',loc['input'])
    if kind=='Tension' and f>=397:
        other=OLD/'scene02/breeze01/frames'/edit.file_code(f)
    ref=other.with_suffix('.json')
    original=tl.read(ref)
    assert loc['frame']==f and loc['scene']==s
    if kind=='Terrace':
        assert (row['F'],row['G'])==(f,g)
        assert row['setup']==report['setup'] and row['reference']==tl.sha(ref)
    elif kind=='Tension':
        assert row['settings']==report['settings']
        assert row['frame']==f and row['source']==original['source']
        assert abs(row['actual_frame']-original['actual_frame'])<.0001
        ratio=row['camera']['lens_mm']/original['camera']['lens_mm']
        lens,rotation=trajectory(src.parent.parent)[row['source']]
        actual=np.array(row['camera']['camera_world'])[:3,:3]
        assert abs(row['camera']['lens_mm']-lens)<.00001,(f,lens)
        angle_error=float(np.max(abs(actual-rotation)))
        assert angle_error<.00001,(f,angle_error)
        details.update(lens_ratio=ratio,rotation_error=angle_error)
    else:
        assert kind=='Jetty'
        assert row['output_frame' if s==4 else 'frame']==f
        assert row['quay']['reference']==report['quay']
        assert row['quay']['K']==636+g-1933
        assert abs(row['quay']['wind']-(g-1933)/30.)<.00001
        details.update(quay=row['quay'])
    delta=camera_delta(original['camera'],row['camera'],kind=='Tension' and 391<=f<=556)
    details.update(camera_delta=delta,reference=tl.sha(ref))
    return tl.get(src),details


def pasture(take,last):
    # 2台カメラの同時露光をV6と同じ手順で接続。撮り直した草について利得とボケの差を再計算する。
    import grass_entry
    from leaf_dof import Leaf
    lens=Leaf()
    previous=None
    data={}
    for f in range(grass_entry.START,min(grass_entry.END,last+1)):
        item=edit.ORDER[360+f-1]
        raw,info=receive(take,item)
        if previous is None:
            field=grass_entry.estimate(raw)
        else:
            field=grass_entry.transport(previous,raw,field)
        result,match=lens.one(raw,f,field)
        info.update(grass=match)
        data[360+f]=(result,info)
        previous=raw
    return data


def develop(take,item,grass):
    g,s,f=item['G'],item['scene'],item['F']
    kind=series(take)
    raw,details=grass[g] if g in grass else receive(take,item)
    if kind in ('Slide','Retreat','Traverse'):
        image,q=edit.lunar(raw,f)
        details.update(archive=q)
    elif kind=='Flash':
        image=raw
    elif kind=='Shield':
        t=tl.emulsion(s,f)
        assert t==360+f
        archive=edit.film.opacity(t)
        image=stock.finish(edit.film.develop(raw,t) if archive>0. else raw,s,f)
        details.update(archive=archive)
    else:
        image=stock.finish(raw,s,f)
    before,upstream=edit.source(item)
    base=tl.get(before)
    mix=weight(kind,g)
    if mix<1.:
        # 時刻も投影も一致する両端だけで散乱光の変化を緩める。
        assert max(details['camera_delta'].values())<.0005
        image=cv2.addWeighted(base,1.-mix,image,mix,0.)
    folder=OUT/'changed'/take
    dst=folder/'plates'/edit.file_code(g)
    assert image.dtype==np.uint8 and image.shape==(720,1280,3)
    part=dst.with_suffix('.part.png')
    if not cv2.imwrite(str(part),image,[cv2.IMWRITE_PNG_COMPRESSION,2]):
        raise IOError(dst)
    if dst.exists() and tl.sha(dst)!=tl.sha(part):
        raise ValueError(f'現像が一致しません {dst}')
    part.replace(dst)
    row=dict(item,**details,weight=mix,upstream=upstream,before=tl.sha(before),
             mae=float(cv2.absdiff(base,image).mean()),sha256=tl.sha(dst),recipe=tl.sha(__file__))
    tl.dump(folder/f'log/{g:04}.json',row)
    return row


def build(take,spec=None,workers=3):
    kind=series(take)
    a,b,_=SCENES[kind]
    seq=list(edit.parts(spec)) if spec else list(range(a,b+1))
    assert seq and min(seq)>=a and max(seq)<=b
    home=OUT/'changed'/take
    (home/'plates').mkdir(exist_ok=True,parents=True)
    grass_seq=[g-360 for g in seq if 731<=g<=748]
    grass=pasture(take,max(grass_seq)) if grass_seq else {}
    with ThreadPoolExecutor(workers) as pool:
        rows=[]
        for i,row in enumerate(pool.map(lambda g:develop(take,edit.ORDER[g-1],grass),seq)):
            rows.append(row)
            if spec or i%24==0:
                print(take,row['G'],round(row['mae'],3),round(row['weight'],3),flush=True)
    if not spec:
        assert len({r['sha256'] for r in rows})==len(seq)==b-a+1
        tl.dump(home/'index.json',rows)
    print(take,len(rows),'枚',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--spec',help='通し番号 G')
    p.add_argument('--workers',type=int,default=3)
    build(**vars(p.parse_args()))
