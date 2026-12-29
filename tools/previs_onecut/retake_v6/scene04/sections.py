"""袖と肌を別々の連結成分に分け、左右の肘を軸に直交断面を調べる。"""
import numpy as np
from pathlib import Path
import json
BASE=Path(__file__).resolve().parents[2]
OLD=BASE/'assets/v4_retake_assets/scene04/hand02'
ROOT=BASE/'assets/v6_retake_assets/scene04'
def regions(labels,tri,side='R'):
    ix=np.arange(len(labels))
    a,b=tri.ravel(),np.roll(tri,1,axis=1).ravel()
    while True:
        p=ix.copy()
        np.minimum.at(ix,a,p[b])
        np.minimum.at(ix,b,p[a])
        ix=ix[ix]
        if np.array_equal(p,ix):break
    skin=ix==ix[labels==side+'_Index2'][0]
    cloth=(~skin)&np.isin(labels,[side+'_Upperarm',side+'_Forearm'])
    return skin,cloth

def section(pts,elbow,wrist,shoulder):
    axis=wrist-elbow
    axis=axis/np.linalg.norm(axis)
    up=np.cross(axis,shoulder-elbow)
    up/=np.linalg.norm(up)
    lateral=np.cross(up,axis)
    z,u,v=((pts-elbow)@np.stack([axis,lateral,up]).T*1000).T
    return z,u,v

def survey():
    labels=np.load(OLD/'topology.npz')['labels']
    times={120,190,230,270,293,307,320,326,335,350}
    regions0=None
    with (ROOT/'survey'/'sections.txt').open('w') as report:
        for line in (OLD/'complete.jsonl').open():
            r=json.loads(line)
            t=r['f']
            if t not in times:continue
            filename=OLD/f'mesh/{int(t*32):07}.npz'
            if not filename.exists():continue
            mesh=np.load(filename)
            if regions0 is None:regions0=regions(labels,mesh['tri'])
            e,w,s=np.array([r['arms'][k][0]for k in ['R_Forearm','R_Hand','R_Upperarm']])
            print(t,e,w,s,file=report)
            for name,mask in zip(['skin','sleeve'],regions0):
                z,u,v=section(mesh['xyz'][mask],e,w,s)
                print(name,z.min(),z.max(),len(z),file=report)
                for a in range(-10,181,10):
                    ix=np.abs(z-a)<5
                    if not ix.any():continue
                    print(a,ix.sum(),*(np.round(np.percentile(x[ix],[1,99]),1)for x in [u,v]),file=report)

if __name__=='__main__':survey()

def cloth_lines(points,tri,labels,e,w,s):
    """前腕と上腕に対する有符号半径、袖の自己交差を調べる位置を決める。"""
    skin,cloth=regions(labels,tri)
    central=np.linalg.norm(points-e,axis=1)<.123
    bands={}
    for key,mask in [('skin',skin),('cloth',cloth)]:
        idx=np.flatnonzero(central&mask)
        z,u,v=section(points[idx],e,w,s)
        bands[key]=(z,u,v)
    return bands

def plot(mesh,record,dest):
    from PIL import Image,ImageDraw
    labels=np.load(OLD/'topology.npz')['labels']
    e,w,s=np.array([record['arms'][k][0]for k in ['R_Forearm','R_Hand','R_Upperarm']])
    bands=cloth_lines(mesh['xyz'],mesh['tri'],labels,e,w,s)
    im=Image.new('RGB',(1180,615),(21,27,36))
    draw=ImageDraw.Draw(im)
    for pane,title in enumerate(['ELBOW - shoulder plane','ELBOW - cross plane']):
        x0,y0=218+pane*590,333
        for i in range(-60,121,20):
            x=x0+3*i
            draw.line((x,65,x,567),fill='#3d4854')
            draw.text((x-8,572),str(i),fill='#a0aab5')
        for i in range(-80,81,20):
            y=y0+3*i
            draw.line((x0-180,y,x0+360,y),fill='#3d4854')
        draw.text((x0-172,20),title+'    F'+str(record['f']),font_size=18)
        for name,color in [('skin','#ecaa73'),('cloth','#85d3e7')]:
            z,u,v=bands[name]
            for a,b,c in zip(z,u,v):
                if a< -60 or abs(b if not pane else c)>80:continue
                x=x0+3*a
                y=y0-3*(b if not pane else c)
                draw.ellipse((x-1,y-1,x+1,y+1),fill=color)
        draw.text((x0+283,590),'mm',font_size=14)
    im.save(dest)

def oldplot():
    selected={190,230,270,290,307,326,350}
    for line in (OLD/'complete.jsonl').open():
        row=json.loads(line)
        if row['f'] not in selected:continue
        mesh=np.load(OLD/f"mesh/{int(32*row['f']):07}.npz")
        plot(mesh,row,ROOT/'survey'/f"bands{int(row['f']):04}.png")
