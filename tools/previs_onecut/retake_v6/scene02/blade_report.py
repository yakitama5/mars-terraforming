"""I01lの前後のCPU検査、撮影した原画があれば同じ窓の色と輝度を比較。"""
from blade_select import out,views
import pathlib,sys,json
import numpy as np
from collections import Counter

def read(file):return json.loads(file.read_text())

def window(take,f):
    from PIL import Image
    img=Image.open(out.parent/take/'frames'/f'{f:04}.png')
    assert img.size==(854,480)
    box=(540,90,736,151)if f==536 else(714,249,851,463)
    rgb=np.asarray(img.convert('RGB').crop(box),float).reshape(-1,3)
    r,g,b=rgb.T
    luma=rgb@[.213,.715,.072]
    ang=np.degrees(np.arctan2(np.sqrt(3)*(g-b),2*r-g-b))
    keep=(luma>50)&(np.ptp(rgb,axis=1)>20)
    return dict(frame=f,selected=int(keep.sum()),hue_deg=np.percentile(ang[keep],[10,50,90]).tolist(),luma=np.percentile(luma,[10,50,90,99,100]).tolist(),above200=int((luma>200).sum()))

def verify():
    data={}
    audit=read(out/'audit.json')
    field=read(out/'foot-new.json')
    assert field==read(out/'foot.json')
    assert not any(s['outside']for r in field['rows']for s in r['layers'])
    assert not any(s['fallen']for r in field['rows']if r['frame']<=541 for s in r['layers'])
    rows=read(out/'wind.json')['samples']
    assert len(rows)==81 and not any(r['after']['upper']for r in rows)
    data['pressure']=sum(s['fallen']for s in field['rows'][-1]['layers'])
    data['wind']=max(r['stretch_mm']for r in rows)
    for view in (*views,'view536'):
        pre,post=[read(out/(view+k+'.json'))for k in ('','-new')]
        def tally(hits):
            count=Counter(r[2]for r in hits)
            return dict(hits=len(hits),steppe=count['Steppe 0']+count['Steppe 1'],tall=sum(n for name,n in count.items() if name.startswith('Tall oat')),bank05=sum(1 for i,j,name,k,d in hits if 543<=i<=557 and name.endswith('bend 05')))
        data[view]=[tally(x)for x in (pre,post)]
        if view!='view536':assert [x[:4]for x in pre]==[x[:4]for x in post]
    data['geometry']={k:audit[k]['summary']for k in ('before','after')}
    data['materials']=audit['materials']
    print(data['pressure'],data['wind'])
    for v in (*views,'view536'):print(v,data[v])
    assert data['geometry']['after']['all']['separate']==0
    return data

if __name__=='__main__':
    data=verify()
    for take in ['oat14',*sys.argv[1:]]:
        frames=[window(take,t) for t in (451,536,541,544)]
        print(take,frames)
        data[take]=frames
    stem='report'+('' if len(sys.argv)<2 else '-'+sys.argv[1])
    (out/(stem+'.json')).write_text(json.dumps(data,indent=1))
