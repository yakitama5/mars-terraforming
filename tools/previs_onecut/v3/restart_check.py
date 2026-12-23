"""点火時を含む3時刻で、撮影順を反転した別プロセスの照明と照合する。"""
import json
import sys
import numpy as np
from compare_entry import frame,luma,summarize
from encode import OUT,digest
from release import read
from launch_motion import light_counts
from pickup import logs


def measure(take):
    config=read(take/'settings.json')
    order=[90,220,244]
    paths=[take/('%04d.png'%i) for i in order]
    logs(take,paths)
    with take.with_suffix('.log').open() as f:
        records=light_counts(f)
    for i,p,n in zip(order,paths,[6,8,16]):
        if records[i]!=(n,digest(p)):
            raise ValueError('光源数または原画が不一致')
    return config,[i for i in records if i in order],paths


def verify(take,reverse):
    s,t,source=measure(take)
    r,u,control=measure(reverse)
    if (s['size']!=[1280,720] or r['mode']!='inspect' or
            any(s[k]!=r[k] for k in ('fps','shutter','size','source','dependencies','scripts')) or
            u!=[244,220,90] or take==reverse):
        raise ValueError('再開テストの版または逆順撮影を確認')
    pairs=[]
    for i,a,b in zip((90,220,244),source,control):
        x,y=frame(a),frame(b)
        delta=luma(y)-luma(x)
        coarse=delta.reshape(9,80,16,80).mean((1,3))
        q=summarize(x,y)
        q.update(frame=i,panel=float(delta[200:220,740:760].mean()),
                 maximum_80=float(abs(coarse).max()),sha256=[digest(a),digest(b)])
        pairs.append(q)
    ok=all(abs(q['mean'])<.5 and q['maximum_80']<4. and abs(q['panel'])<6. for q in pairs)
    record=dict(verdict='PASS' if ok else 'FAIL',source=take.name,order=t,reverse=reverse.name,check=u,pairs=pairs)
    (take/'restart.json').write_text(json.dumps(record,indent=2))
    print(t,[(p['frame'],p['mean'],p['panel'],p['maximum_80']) for p in pairs])
    if not ok:
        raise ValueError('逆順撮影時の外板・照明差')


if __name__=='__main__':
    verify(OUT/sys.argv[1],OUT/sys.argv[2])
