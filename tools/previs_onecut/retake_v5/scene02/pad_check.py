"""撮影のBVHと独立に二次元の向き判定で全対象を検査する。"""
import sys
import json
import numpy as np
from PIL import Image,ImageDraw
from boards import V5,read


def inside(xy,tri):
    # y方向に根をソートし、三辺の外積の符号が等しい三角形を探す。
    index=np.argsort(xy[:,1])
    y=xy[index,1]
    hits=np.zeros(len(xy),bool)
    low=np.searchsorted(y,tri[:,:,1].min(1))
    high=np.searchsorted(y,tri[:,:,1].max(1),side='right')
    edges=np.roll(tri,-1,axis=1)-tri
    for i,(a,b) in enumerate(zip(low,high)):
        if a==b:continue
        j=index[a:b]
        v=xy[j,None,:]-tri[i]
        cross=v[:,:,0]*edges[i,:,1]-v[:,:,1]*edges[i,:,0]
        hits[j[(cross.min(1)>=0)|(cross.max(1)<=0)]]=True
    return hits


def check(folder):
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    foot=read(folder/'foot.json')
    d=foot['projected']
    xy=np.array(d['points'])[:,:2]
    triangles=xy[np.array(d['faces'])]
    c=np.array(foot['sole']['center'])[:2]
    span=1400
    def screen(v):
        return (v-c)*[1500,-1500]+span/2
    view=Image.new('RGB',(span,span),'#1d2931')
    draw=ImageDraw.Draw(view)
    for p in screen(triangles):
        draw.polygon([tuple(q) for q in p],fill='#426378')
    r=(foot['sole']['radius']+.003)*1500
    draw.ellipse((span/2-r,span/2-r,span/2+r,span/2+r),outline='#cc9b42',width=2)
    roots=np.concatenate([np.array(v['roots']).reshape(-1,2) for v in d['samples']])
    checked=inside(roots,triangles)
    rows=[]
    n=0
    for sample in d['samples']:
        label=sample['name']
        ids=np.array(sample['indices'],dtype=int)
        pts=roots[n:n+len(ids)]
        truth=checked[n:n+len(ids)]
        n+=len(ids)
        earlier=np.linalg.norm(pts-c,axis=1)<=foot['sole']['radius']+.003
        if label.startswith('Steppe '):
            final=next(x for x in foot['rows'][-1]['layers'] if x['name']==label)
            actual=final['evaluated_ids']
        else:actual=sample['on']
        hits=set(ids[truth].tolist())
        rows.append(dict(layer=label,roots_total=sample['count'],near=len(ids),old_circle=int(earlier.sum()),
            triangles=int(truth.sum()),excluded=int((earlier&~truth).sum()),
            outliers=sorted(set(actual)-hits),missed=sorted(hits-set(actual))))
        for (x,y),on,old in zip(screen(pts),truth,earlier):
            color='#f4d178' if on else '#f56d5a' if old else '#6c7880'
            draw.ellipse((x-2,y-2,x+2,y+2),fill=color)
    view.save(qa/'footprint.png')
    report=dict(triangles=len(triangles),roots=len(roots),layers=rows)
    (qa/'footprint.json').write_text(json.dumps(report,indent=2))
    print(rows)
    assert all(not row['outliers'] and not row['missed'] for row in rows)


if __name__=='__main__':check(V5/sys.argv[1])
