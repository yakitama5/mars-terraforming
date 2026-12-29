"""第2章。原板切替の時刻で草の陰影差を測る。新原画のテクスチャ・形状と露光時刻を保つ。"""
from timeline import *
from gates import book
import numpy as np
import stock
import sys
import os
from gain_field import gain_field

START, END=371,389

def ease(x):
    t=np.clip(x,0.,1.)
    return t**3*(10.+t*(-15.+6.*t))

def estimate(current,sigma=11.):
    ref=get(old(2,START))
    h,w=current.shape[:2]
    if w==854:ref=cv2.resize(ref,(w,h),interpolation=cv2.INTER_AREA)
    r=stock.LIGHT[ref[:,:,::-1]]
    a=stock.LIGHT[current[:,:,::-1]]
    field=gain_field(r,a,sigma*h/480)
    # 遠景の空と稜線は素通し。地平の下だけでなじませる。
    ramp=ease((np.arange(h)/h-.335)/.13)
    return (field[:,:,::-1]*ramp[:,None,None]).astype('f')

def apply(bgr,f,field):
    if not START<=f<END:return bgr
    weight=1.-ease((f-START)/(END-START))
    light=stock.LIGHT[bgr]*np.exp2(field*np.float32(weight))
    enc=np.where(light<=.0031308,light*12.92,1.055*np.power(light,1./2.4)-.055)
    return np.clip(np.rint(enc*255.),0,255).astype(np.uint8)

def transport(previous,current,field):
    # 逆向きにたどるのは露光差だけ。被写体の画素は動かさない。
    h,w=field.shape[:2]
    def guide(img):
        a=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
        return cv2.resize(a,(640,360),interpolation=cv2.INTER_AREA)
    flow=cv2.calcOpticalFlowFarneback(guide(current),guide(previous),None,
                                      .5,4,29,4,7,1.5,cv2.OPTFLOW_FARNEBACK_GAUSSIAN)
    motion=cv2.resize(cv2.GaussianBlur(flow,(0,0),6.),(w,h))
    motion*=np.array([w/640,h/360],np.float32)
    grid=np.indices((h,w),dtype=np.float32)[::-1].transpose(1,2,0)
    return cv2.remap(field,grid+motion,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)

def witness(path):
    r=prior()[number(2,START)-1]
    v5=read((BASE/r['input']).with_suffix('.json'))['camera']
    v6=read(path.with_suffix('.json'))['camera']
    assert v5['frame']==v6['frame']==START
    assert v5['shutter_frames']==v6['shutter_frames']==.5
    d={k:float(np.abs(np.subtract(v5[k],v6[k])).max()) for k in ('camera_world','lens_mm','focus_m')}
    assert max(d.values())<.001
    return dict(previous=old(2,START),sha=sha(old(2,START)),delta=d)

def commit_image(path,img):
    tmp=path.with_suffix('.assembling.png')
    assert cv2.imwrite(str(tmp),img,[cv2.IMWRITE_PNG_COMPRESSION,2])
    if path.exists():assert sha(path)==sha(tmp)
    tmp.replace(path)
    return sha(path)

def stats(img):
    return list(cv2.mean(img[round(img.shape[0]*230/480):])[:3][::-1])

def prepare(stage,index,version):
    cv2.setNumThreads(1)
    root=book(stage,index)
    target=root/version
    for k in ('before','after','record'):(target/k).mkdir(parents=True,exist_ok=True)
    evidence={'program':sha(Path(__file__)),'gain':sha(HERE/'gain_field.py'),'rows':[]}
    leaf=None
    if version!='grass01':
        dependencies=['leaf_entry.py','carry_map.py']
        if version=='grass02':
            from leaf_entry import Leaf
        else:
            from leaf_dof import Leaf
            dependencies.append('leaf_dof.py')
        leaf=Leaf()
        evidence['extra']={name:sha(HERE/name) for name in dependencies}
    for f in range(START-3,END+3):
        n=f'{number(2,f):04}'
        original=root/f'plates/{n}.png'
        log=root/f'log/{n}.json'
        record=read(log)
        a=get(original)
        assert record['frame']==f and sha(original)==record['source']
        assert 'grass_light' not in record
        raw=BASE/record['input']
        assert sha(raw)==record['input_hash']
        before=target/f'before/{n}.png'
        if not before.exists():os.link(original,before)
        assert sha(before)==record['source']
        if f==START:
            field=estimate(get(raw))
            evidence['anchor']=witness(raw)
        if START<=f<END:
            base=get(raw)
            if f>START:field=transport(last,base,field)
            if leaf:result,match=leaf.one(base,f,field)
            else:result=apply(base,f,field)
            last=base
            assert np.array_equal(stock.finish(base,2,f),a)
            corrected=stock.finish(result,2,f)
        else:corrected=a
        peak=int(round(.25*a.shape[0]))
        if not leaf:assert np.array_equal(corrected[:peak],a[:peak]),f
        digest=commit_image(target/f'after/{n}.png',corrected)
        dump(target/f'record/{n}.json',record)
        summary=dict(frame=f,G=int(n),original=sha(before),source=digest,before_rgb=stats(a),
            after_rgb=stats(corrected),record=sha(log),
            newly_clipped=int(np.sum((corrected==255)&(a!=255))))
        if START<=f<END:
            diff=cv2.absdiff(corrected,base)
            if leaf:summary['leaf']=match
            summary['lift']=float(1.-ease((f-START)/(END-START)))
            summary['metrics']=dict(grade_mae=float(np.mean(diff)),grade_max=int(diff.max()),
                grade_clipping=int(np.sum((corrected==255)&(base!=255))),
                mean_rgb=list(cv2.mean(corrected)[:3][::-1]))
        evidence['rows'].append(summary)
    rows=evidence['rows']
    for key in ('before_rgb','after_rgb'):
        y=np.array([r[key] for r in rows])
        d=np.diff(y,axis=0)
        print(key,d[2].round(2),float(np.max(np.abs(d))))
    print('SAT',sum(i['newly_clipped'] for i in rows))
    dump(target/'light.json',evidence)

def use(stage,index,version):
    root=book(stage,index)
    target=root/version
    proof=target/'light.json'
    evidence=read(proof)
    assert evidence['program']==sha(Path(__file__)) and evidence['gain']==sha(HERE/'gain_field.py')
    for name,text_hash in evidence.get('extra',{}).items():assert sha(HERE/name)==text_hash
    assert not any((root/(k+'.json')).exists()for k in ('order','print','encoded'))
    assert [r['frame'] for r in evidence['rows']]==list(range(START-3,END+3))
    assert sum(i['newly_clipped'] for i in evidence['rows'])==0
    changed=0
    for r in evidence['rows']:
        n=f"{r['G']:04}"
        source=target/f'after/{n}.png'
        path=root/f'plates/{n}.png'
        log=root/f'log/{n}.json'
        before=target/f'record/{n}.json'
        assert sha(source)==r['source'] and sha(target/f'before/{n}.png')==r['original']
        rec=read(before)
        assert rec==read(log)or read(log).get('grass_light')==sha(proof)
        assert rec['source']==r['original'] and sha(path)in (r['source'],r['original'])
        if 'metrics'not in r:continue
        rec.update(r['metrics'],source=r['source'],grass_light=sha(proof),raw_print=r['original'])
        if sha(path)!=r['source']:
            tmp=path.with_suffix('.corrected.png')
            if not tmp.exists():os.link(source,tmp)
            assert sha(tmp)==r['source']
            tmp.replace(path)
            changed+=1
        dump(log,rec)
    print('VERIFIED',stage,version,changed)

if __name__=='__main__':
    {'prepare':prepare,'use':use}[sys.argv[1]](*sys.argv[2:])
