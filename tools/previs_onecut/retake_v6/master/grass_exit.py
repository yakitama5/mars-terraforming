"""マンモスから遠ざかる区間。同じ3Dカメラ・原板時刻の照明だけを受け渡す。"""
from timeline import *
import numpy as np
import stock

START,STOP=706,722

def factor(f):
    t=min(1.,max(0.,(f-START)/(STOP-START)))
    return t**3*(10.+t*(-15.+6.*t))

def comply(f,path):
    assert START<=f<STOP
    source=prior()[number(2,f)-1]
    pre=BASE/source['input']
    meta=pre.with_suffix('.json')
    orig,now=read(meta),read(path.with_suffix('.json'))
    c,d=orig['camera'],now['camera']
    assert c['shutter_frames']==d['shutter_frames']==.5 and c['shutter_position']==d['shutter_position']
    assert c['frame']==d['frame']==orig['frame']==now['actual_frame']==f+32 and now['frame']==f
    assert source['input_hash']==sha(pre)==orig['sha256']
    disc={k:float(np.abs(np.subtract(c[k],d[k])).max())for k in ['camera_world','lens_mm','focus_m','shift']}
    assert max(disc.values())<.00005,(f,disc)
    return dict(delta=disc,t=f+32,prior_meta=sha(meta),prior_plate=source['source'],weight=factor(f))

def take(f,path,bgr):
    info=comply(f,path)
    a=get(old(2,f))
    h,w=bgr.shape[:2]
    if w==854:a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)
    assert bgr.shape==a.shape and w in (854,1280)
    blend=info['weight']
    # 元のBGR符号値を逆変換してから合成。異なる時刻を重ねない。
    linear=stock.LIGHT[bgr]*(1.-blend)+stock.LIGHT[a]*blend
    enc=np.where(linear<=.0031308,linear*12.92,1.055*np.power(linear,1/2.4)-.055)
    merged=np.clip(np.rint(enc*255.),0,255).astype(np.uint8)
    if f==START:assert np.array_equal(bgr,merged)
    return merged,info

def test(folder,lead):
    src=OUT/'scene02'/folder/'frames'
    out=src.parent/'cut'
    out.mkdir(exist_ok=True)
    from flow_residual import residual
    sets={}
    seq={}
    for f in range(703,725):
        newer=OUT/f'scene02/{lead}/frames/{f:04}.png'
        if not newer.is_file():newer=OUT/f'scene02/lens03/frames/{f:04}.png'
        p=newer if f<START else old(2,f)
        prior_im=get(p)
        im=prior_im
        row=dict(before=p,before_sha=sha(p),weight=factor(f))
        if START<=f<STOP:
            render=src/f'{f:04}.png'
            assert sha(render)==read(render.with_suffix('.json'))['sha256']
            im,join=take(f,render,get(render))
            row.update(join,render=render,render_sha=sha(render))
        for prefix,raw in (('early',prior_im),('long',im)):
            plate=stock.finish(raw,2,f)
            dst=out/f'{prefix}-{f:04}.png'
            assert cv2.imwrite(str(dst),plate)
            row[prefix]=sha(dst)
            region=plate[128:625,335:1195]
            if prefix in seq:
                delta=residual(seq[prefix],region)
                row[prefix+'_movement']=delta['summary']
            seq[prefix]=region
        sets[f]=row
        if f in (706,710,714,718,722):
            print(f,factor(f),*[round(row[k+'_movement']['color_top5_mean'],3)for k in ('early','long')])
    dump(out/'exit.json',dict(program=sha(Path(__file__)),frames=sets))

if __name__=='__main__':
    cv2.setNumThreads(1)
    test(*sys.argv[1:])
