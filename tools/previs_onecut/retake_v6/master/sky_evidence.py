"""青空の狭い影の検査。実際に補った全領域を記録して周囲と照合する。"""
from timeline import *
import stock
import clear_sky
import numpy as np


def prove(name,takes):
    folder=OUT/'master_tests'/name
    folder.mkdir(exist_ok=True)
    records={}
    for take in takes:
        for p in sorted((OUT/'scene02'/take/'frames').glob('????.png')):
            f=int(p.stem)
            assert sha(p)==read(p.with_suffix('.json'))['sha256']
            src=get(p)
            restored,areas=clear_sky.recover(src,f)
            key=f'{take}-{f:04}'
            entry=dict(frame=f,source=p,sha=sha(p),areas=areas)
            records[key]=entry
            if not areas:
                assert np.array_equal(restored,src)
                continue
            a=stock.finish(src,2,f,clear=False)
            b=stock.finish(src,2,f,clear=True)
            assert np.array_equal(b,stock.finish(restored,2,f,clear=False))
            diff=cv2.absdiff(a,b)
            entry['changed']=int(np.any(diff,axis=2).sum())
            entry['maximum']=int(diff.max())
            for label,image in [('before',a),('after',b)]:
                q=folder/f'{key}-{label}.png'
                assert cv2.imwrite(str(q),image)
                entry[label]=sha(q)
            print(key,areas,entry['changed'],flush=True)
    dump(folder/'evidence.json',dict(records=records,processor=sha(HERE/'clear_sky.py'),stock=sha(HERE/'stock.py')))


if __name__=='__main__':
    cv2.setNumThreads(1)
    prove(sys.argv[1],sys.argv[2:])
