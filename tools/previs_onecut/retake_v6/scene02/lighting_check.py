"""前後1枚との露出差と細部の変化を分ける。連続番号がある場合だけ判定する。"""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image
from board import DEST


def report(name):
    folder=DEST/name
    out=folder/'qa'
    out.mkdir(exist_ok=True)
    rows={}
    for path in sorted((folder/'frames').glob('*.png')):
        if not path.with_suffix('.json').exists():continue
        image=np.asarray(Image.open(path).convert('RGB'))
        h,w=image.shape[:2]
        y=image.astype(float)@np.array([.2126,.7152,.0722])
        sharp=abs(y[:-2,1:-1]+y[2:,1:-1]+y[1:-1,:-2]+y[1:-1,2:]-4*y[1:-1,1:-1])
        def cells(a):return [float(tile.mean()) for group in np.array_split(a,3) for tile in np.array_split(group,4,axis=1)]
        rows[int(path.stem)]=dict(mean=float(y.mean()),below8=float(np.mean(y<8)),detail=float(sharp.mean()),
                                  range=np.percentile(y,[1,50,99]).tolist(),tiles=cells(y),edges=cells(sharp))
    for n,row in rows.items():
        if n-1 not in rows or n+1 not in rows:continue
        prior,after=rows[n-1],rows[n+1]
        row['offset_luma']=row['mean']-(prior['mean']+after['mean'])/2
        row['offset_detail']=row['detail']-(prior['detail']+after['detail'])/2
        row['stable_tiles']=sum(abs(a-b)<3 and abs(a-c)<3 for a,b,c in zip(row['tiles'],prior['tiles'],after['tiles']))
    (out/'exposure.json').write_text(json.dumps(rows,indent=2))
    for n,d in rows.items():
        if n in (526,532,535,536,541,547,552,553,655,692) or abs(d.get('offset_luma',0))>13:
            print(n,'mean',round(d['mean'],2),'low',round(d['below8'],3),'edge',round(d['detail'],3),
                  'offset',round(d.get('offset_luma',-1),2),d.get('stable_tiles'))


if __name__=='__main__':report(sys.argv[1])
