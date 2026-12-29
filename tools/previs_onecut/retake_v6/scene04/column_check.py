"""投影後の安定性を三角面まで含めて確認。棚は背の高い本の一列が剛体になっている。"""
from seattools04 import mass,ROOT
from foot_margin import foot_margin
import numpy as np
import json,sys

def measure(name):
    room=json.loads((ROOT/name/'room.json').read_text())
    data=np.load(ROOT/name/'room.npz')
    shelves={}
    for k in sorted(data.files):
        if not ('Books' in k and k.endswith('_M0')):continue
        p,t=data[k].astype(float),data[k+'_t']
        center=mass(p,t)[0]
        near=p[t,2].min(1)<p[:,2].min()+1.1
        assert near.any()
        checks={}
        for eps in [.01,.1,.5,1.]:
            value,hull=foot_margin(p,t[near],center,eps)
            checks[str(eps)]=dict(margin_mm=float(value)if np.isfinite(value)else None,outline=hull.tolist())
        floor='WS_Shelf_Board_'+('0'if '_Lo_'in k else '2') if 'Left'in k else 'WS_RightShelf_Board_'+k[-4]
        clearance=p[:,2].min()-room['bounds'][floor][1][2]
        shelves[k]=dict(gap_mm=float(clearance),tests=checks,center=center.tolist(),base=floor)
    assert len(shelves)==10
    cross={k:v for k,v in room['cross'].items()if 'Books'in k}
    spaces={k:max(v)for k,v in room['book_gaps'].items()if k.count('Books')==2}
    return dict(shelves=shelves,cross=cross,spaces_mm=spaces)

def check(before,after):
    records={}
    for name in before,after:
        row=records[name]=measure(name)
        rows=list(row['shelves'].values())
        clear=[r['gap_mm']for r in rows]
        for eps in ['0.01','0.5']:
            margins=[r['tests'][eps]['margin_mm']for r in rows]
            print(name,eps,'positive',sum(m is not None and m>0 for m in margins),min([m for m in margins if m is not None],default=None))
            if name==after:assert all(m is not None and m>0 for m in margins)
        print('GAP',min(clear),max(clear),min(row['spaces_mm'].values()),len(row['cross']))
        if name==after:
            assert min(clear)>0 and max(clear)<.01 and min(row['spaces_mm'].values())>0 and not row['cross']
    (ROOT/after/'support_all.json').write_text(json.dumps(records,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':check(*sys.argv[1:])
