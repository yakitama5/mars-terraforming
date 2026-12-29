from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import explore as e
import numpy as np
import overhead as ref
from explore import orbit as o, camera06 as c
import cv2
import json
out=e.BLOCKS.parent/'research'
m=e.scene()
base=e.PREVIOUS
import ledge, passing
tracks={'overhead':ref.design(base),'passing':passing.design(base),'ledge':ledge.design(base)}
o.TRACK=tracks['ledge']
out.mkdir(exist_ok=True,parents=True)
EARTH=np.array([24.,300.,48.5])

def proj(a,q):
    return c.project(a[:3],a[3:5],a[5],q)


def actor(name,t):
    frame=int(t)-103
    samples=m[name]
    return samples[frame] if int(t)==t else .5*(samples[frame]+samples[frame+1])


def test(t,stride=1):
    a=o.track(t)
    cam=a[:3]
    proj0=lambda q:proj(a,q)
    x,y=cam[:2]-o.PIVOT
    azi=np.degrees(np.arctan2(x,-y))
    r=np.hypot(x,y)
    E=proj0(EARTH)
    er=a[5]*1280/36*7.01/np.linalg.norm(EARTH-cam)*(1.+((E[0]-640)/(a[5]*1280/36))**2+((E[1]-360)/(a[5]*1280/36))**2)
    P={k:actor(k,t)[::stride] for k in m if k!='lm'}
    P['lm']=m['lm'][::stride]
    Q={k:proj0(v)for k,v in P.items()}
    Q['post']=Q['flag'][(np.hypot(P['flag'][:,0],P['flag'][:,1])<.034)&(P['flag'][:,2]>1.23)]
    gap=Q['post'][:,0].min()-max(Q[k][:,0].max()for k in ['helmet','visor'])
    bx=proj0(np.array([0.,0.,0.]))
    edges={k:np.min((q[:,0]-E[0])**2+(q[:,1]-E[1])**2)**.5-er for k,q in Q.items() if k in ('helmet','flag','suit')}
    S=Q['suit']
    L=Q['lm']
    return dict(t=t,az=azi,r=r,z=cam[2],lens=a[5],earthx=E[0],earthy=E[1],er=er,top=E[1]-er,ex=E[0]-er,
      anten=L[:,1].min(),feet=720-S[:,1].max(),flag_top=Q['flag'][:,1].min(),
      helmet_globe=min(-cv2.pointPolygonTest(cv2.convexHull(Q[k].astype('f')),tuple(E),True) for k in ('helmet','visor'))-er,
      lm_left=Q['left'][:,0].min()-L[:,0].max(),lm_right=Q['right'][:,0].min()-L[:,0].max(),
      hand_x=Q['left'][:,0].mean()-Q['right'][:,0].mean(),
      es=edges['suit'],eh=edges['helmet'],ef=edges['flag'],lm_l=L[:,0].min(),lm_r=L[:,0].max(),
      lm_s=S[:,0].min()-L[:,0].max(),postedge=gap,ground=bx[1],lh=Q['left'][:,1].min(),rh=Q['right'][:,1].min())


def sheet(name):
    o.TRACK=tracks[name]
    ts=[116,123,130,137,143,149,153,161,165,169,172,175,180,185,190,192,193,194,195,196,198,200,205,210,218]
    cells=[]
    for t in ts:
        a,d=e.view(m,t,2)
        cells.append((f"F{t}    左 {d['left_read']:.0%}   右 {d['right_read']:.0%}   地球 {d['earth_read']:.0%}",a))
    e.grid(out/f'{name}.png',f'実座標の点群投影    {name}    手の割合は概算',cells,5,363)


def compare():
    cells=[]
    grid=[]
    for name,take in tracks.items():
        o.TRACK=take
        for t in (193,194,195):
            a,d=e.view(m,t,2)
            l,r=float(d['left_read']),float(d['right_read'])
            cells.append((f"{name}   F{t}    左 {l:.0%}   右 {r:.0%}",a[240:654,502:990]))
            grid.append(dict(name=name,t=t,left=l,right=r))
    (out/'hands.json').write_text(json.dumps(grid,indent=2))
    e.grid(out/'hands.png','両手のすれ違い    画面の中央を同じ倍率で切り出し',cells,3,384)


if __name__=='__main__':
    for name in tracks:
        sheet(name)
    compare()
