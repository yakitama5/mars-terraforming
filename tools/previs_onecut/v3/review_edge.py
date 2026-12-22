"""前作は必ず承認済み本編を縮小。旧試写や途中のテイクには依存しない。"""
import sys
import json
import shutil
import subprocess
import numpy as np
from pathlib import Path
from run import HERE,OUT
from handoff import read
from encode import decode,command,digest
from boundary import check


def proxy(i):
    state,_=read(i)
    accepted=json.loads((HERE/('scene%02d'%i)/'review.json').read_text())
    source=OUT/(accepted['master']+'.mp4')
    n=accepted['render']['frames']
    if n%2:
        raise ValueError('奇数長シーンは境界の片側を1コマずらす')
    target=OUT/f's{i:02d}_approved15'
    target.mkdir(exist_ok=True)
    mp4=target.with_suffix('.mp4')
    path=target/'motion_metrics.json'
    poses=source.with_suffix('')/'camera.json'
    if path.exists():
        old=json.loads(path.read_text())
        if (old['from_sha256']==state['mp4_sha256'] and digest(mp4)==old['sha256']
                and digest(poses)==digest(target/'camera.json')==old['camera_sha256']):
            return target.name
        raise ValueError('古い試写プロキシと不一致')
    subprocess.run(command('-i',source,'-vf',
         "select='not(mod(n,2))',scale=854:480:flags=lanczos,setsar=1,setpts=N/(15*TB)",'-r','15',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-crf','9','-pix_fmt','yuv420p','-movflags','+faststart',mp4),check=True)
    count,rows=decode(mp4,854,480,15,n//2,target)
    if count!=n//2 or rows[-1]['source']!=n-1:
        raise ValueError('本編から間引いた復号コマが異なる')
    shutil.copyfile(poses,target/'camera.json')
    rep=dict(size=[854,480],fps=15,frames=count,unique=count,mp4=mp4.name,sha256=digest(mp4),
             source=source.name,from_sha256=state['mp4_sha256'],camera_sha256=digest(poses),
             luma=rows,pts_contiguous=True)
    path.write_text(json.dumps(rep))
    return target.name


def far_view(image,before,after,depth):
    """次のカメラで見た画素に初期位置の画像を再投影する。奥行は山麓のZパスから。"""
    h,w=image.shape
    old,new=[np.array(p['camera_world']) for p in (before,after)]
    f0,f1=[w*p['lens_mm']/p['sensor_mm'] for p in (before,after)]
    u,v=np.meshgrid(np.arange(w)+.5-w*.5,h*.5-np.arange(h)-.5)
    ray=np.stack([u/f1,v/f1,-np.ones_like(u)],axis=-1)
    view=(ray@new[:3,:3].T*depth+new[:3,3]-old[:3,3])@old[:3,:3]
    x=np.clip(w*.5-.5-f0*view[:,:,0]/view[:,:,2],0,w-1.001)
    y=np.clip(h*.5-.5+f0*view[:,:,1]/view[:,:,2],0,h-1.001)
    a=x.astype(int)
    b=y.astype(int)
    r=x-a
    s=y-b
    return ((1.-s)*((1.-r)*image[b,a]+r*image[b,a+1])
                  +s*((1.-r)*image[b+1,a]+r*image[b+1,a+1]))


def ridge_check(tag,take):
    path=OUT/f'{tag}_{take}.mp4'
    seq="select='between(n,13,16)'"
    b=subprocess.check_output(command('-i',path,'-vf',seq,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'))
    y=np.frombuffer(b,'u1').reshape(4,480,854).astype('f')
    # 未補正値も併記。固定枠には左の谷の濃淡や、手前を通る毛先も入る。
    crops=(y[:,75:132,98:278],y[:,114:145,:93])
    delta=np.concatenate([np.diff(z,axis=0).reshape(3,-1) for z in crops],axis=1)
    def camera(folder):
        return json.loads((OUT/folder/'camera.json').read_text())['rows']
    previous,next_=camera(tag)[-2],camera(take)[0]
    warped=far_view(y[1],previous,next_,530.)
    change=abs(y[2]-warped)
    massif=change[75:130,98:278]
    valley=change[114:145,:93]
    return dict(over_30=(abs(delta)>30).sum(axis=1).tolist(),
                mean_abs=np.mean(abs(delta),axis=1).tolist(),max_abs=np.max(abs(delta),axis=1).tolist(),
                reprojected_over_30=int((massif>30).sum()+(valley>30).sum()),
                massif_30=int((massif>30).sum()),valley_30=int((valley>30).sum()),
                massif_max=float(massif.max()),valley_max=float(valley.max()))


def join(index,take):
    left=proxy(index)
    src=OUT/take
    report=json.loads((src/'motion_metrics.json').read_text())
    if digest(src.with_suffix('.mp4'))!=report['sha256'] or report['fps']!=15:
        raise ValueError('試写の記録が不一致')
    r=check(left,take)
    path=OUT/f'{left}_{take}.mp4'
    print(path.name,r['exposure_jump'],r['relative'],r['exact_hold'])
    if index==2:
        stats={tag:ridge_check(tag,take) for tag in ('s02p05',left)
               if (OUT/f'{tag}_{take}.mp4').exists()}
        print(stats)
        path.with_suffix('.ridge.json').write_text(json.dumps(stats,indent=2))
        if stats[left]['reprojected_over_30']>15:
            raise ValueError('山に明暗の飛びがある')


if __name__=='__main__':
    join(int(sys.argv[1]),sys.argv[2])
