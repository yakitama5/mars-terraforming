"""月明かりの経路だけを海の左右から分離し、境界と隣接する原画の変動幅を照合する。"""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np
from encode import OUT,command,digest


def measure(frames):
    h,w=frames.shape[-2:]
    x=(np.arange(w)+.5)/w
    y=(np.arange(h)+.5)/h
    sea=frames[:,(y>.642)&(y<.917),:].astype('f')
    glitter=sea[:,:,abs(x-.5)<.108]
    flanks=sea[:,:,(abs(x-.5)>.17)&(abs(x-.5)<.365)]
    weight=np.maximum(sea-100.,0.)*(abs(x-.5)<.245)
    total=weight.sum(axis=(1,2))
    if np.any(total<=0.) or not np.all(np.isfinite(frames)):
        raise ValueError('反射の帯を追えない')
    return dict(path_Y=glitter.mean(axis=(1,2)),flanks_Y=flanks.mean(axis=(1,2)),
          path_highlight=(glitter>120.).mean(axis=(1,2)),path_moment=total/(w*h),
          peak_x=(weight*x).sum(axis=(1,2))/total,clip=(glitter>=250.).mean(axis=(1,2)))


def change(values,index):
    deltas=np.diff(values)
    if len(values)<5 or index<1 or index>=len(deltas)-1:
        raise ValueError('比較用の前後コマが不足')
    other=np.abs(np.delete(deltas,index))
    return dict(before=float(values[index]),after=float(values[index+1]),delta=float(deltas[index]),
                abs_p90=float(np.quantile(other,.90)),abs_peak=float(np.max(other)))


def segment(name,last):
    folder=OUT/name
    meta=json.loads((folder/'motion_metrics.json').read_text())
    path=folder.with_suffix('.mp4')
    if digest(path)!=meta['sha256']:
        raise ValueError('動画が変わった')
    count=min(12,round(.35*meta['fps']))
    first=meta['frames']-count if last else 0
    w,h=meta['size']
    buf=subprocess.check_output(command('-i',path,'-vf',f'trim=start_frame={first}:end_frame={first+count}',
                     '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'))
    return np.frombuffer(buf,'u1').reshape(count,h,w),meta


def report(left,right=None):
    a,short=segment(left,True)
    if right:
        b,second=segment(right,False)
        if a.shape!=b.shape or short['fps']!=second['fps']:
            raise ValueError('測定条件が違う')
        values=measure(np.concatenate((a,b)))
        seam={key:change(v,len(a)-1) for key,v in values.items()}
        tags=[short['sha256'],second['sha256']]
        dest=OUT/(left+'_'+right+'.reflection.json')
    else:
        values=measure(a)
        seam={key:dict(last=float(r[-1]),min=float(np.min(r)),max=float(np.max(r)),
                    max_step=float(np.max(abs(np.diff(r))))) for key,r in values.items()}
        tags=[short['sha256']]
        dest=OUT/left/'reflection.json'
    result=dict(hashes=tags,fps=short['fps'],size=short['size'],before=len(a),summary=seam,
                fields={k:v.tolist() for k,v in values.items()})
    dest.write_text(json.dumps(result,allow_nan=False,indent=2))
    print(json.dumps(seam,default=float))


if __name__=='__main__':
    report(*sys.argv[1:])
