"""船の新原画に大気を合成。船内の小照明と火星の上端・昼夜境界を同一条件で記録。"""
from timeline import *
import stock
import numpy as np

def resolve(name,target):
    folder=OUT/'scene07'/name
    dest=OUT/'master_tests'/target
    dest.mkdir(exist_ok=True)
    rows={}
    for source in sorted((folder/'frames').glob('*.png')):
        f=int(source.stem)
        if f<1:continue
        t=read(source.with_suffix('.json'))
        assert sha(source)==t['sha256']
        extra=stock.skyplate.match_mars(f,t['state']['view']) if f>313 else None
        original=get(source)
        d={}
        after=stock.finish(original,7,f,d)
        file=dest/source.name
        if file.exists():assert np.array_equal(get(file),after)
        else:assert cv2.imwrite(str(file),after)
        def cuts(pic):
            return dict(north=pic[15:35,640,::-1].tolist(),day=pic[360,969:990,::-1].tolist(),night=pic[360,290:311,::-1].tolist())
        rows[f]=dict(frame=f,source=sha(source),file=sha(file),measure=d,registration=extra,
            edges=[cuts(p)for p in (original,after)] if extra else None)
    dump(dest/'composite.json',dict(recipe={k:sha(HERE/k)for k in ('port_exposure.py','stock.py','skyplate.py')},frames=rows))
    print(len(rows),[f for f,r in rows.items()if r['registration']])
if __name__=='__main__':resolve(*sys.argv[1:])
