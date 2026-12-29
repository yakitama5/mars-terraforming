"""Gate B/C 追加検査。草の受光の変化を前後24枚と動きに沿った明度差で確認する。"""
from timeline import *
from gates import book
from rounds import lensfilm,nanokit
from flow_residual import residual
import numpy as np
import sys

def measure(stage,index,version):
    cv2.setNumThreads(1)
    root=book(stage,index)/version
    observations=[]
    prev={}
    folder=root/'pairs'
    folder.mkdir(exist_ok=True)
    for item in read(root/'light.json')['rows']:
        f=item['frame']
        files=[root/t/f"{item['G']:04}.png" for t in ('before','after')]
        assert [sha(k) for k in files]==[item['original'],item['source']]
        a,b=map(get,files)
        pair=folder/f'{f:04}.png'
        if pair.exists():assert np.array_equal(get(pair),cv2.hconcat([a,b]))
        else:assert cv2.imwrite(str(pair),cv2.hconcat([a,b]))
        row=dict(frame=f,pair=pair,sha=sha(pair),compare=lensfilm.compare(a[:,:,::-1],b[:,:,::-1]))
        for t,x in [('before',a),('after',b)]:
            ground=x[round(x.shape[0]*230/480):]
            if t in prev:
                z=residual(prev[t],ground)
                row[t]=z['summary']
                row[t]['luma_movement_mean']=float(np.mean(z['signed'][z['visible']]))
            prev[t]=ground
        observations.append(row)
        if f in (370,371,372):
            print(f,*[round(row[t]['luma_movement_mean'],3) for t in ('before','after')],flush=True)
    assert len(observations)==24
    dump(root/'compare.json',dict(kit=nanokit.PIN,comparison=sha(Path(lensfilm.__file__)),
         proof=sha(root/'light.json'),observations=observations))

if __name__=='__main__':measure(*sys.argv[1:])
