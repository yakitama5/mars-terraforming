"""各鋲に追従して座面、周縁と中央柱の研磨むらを計測。輝度は現像済みRGBの見かけの値。"""
from glass import view,signed
from timeline import *
from ring_metrics import ring_metrics
import numpy as np


def basis(marks,i):
    tail,head=(5,3) if i in (3,4,5) else (22,12)
    dx=np.asarray(marks[head]['centre'])-marks[tail]['centre']
    n=np.asarray(marks[i]['n'])
    u=np.cross(dx,n)
    u/=np.linalg.norm(u)
    return np.asarray(marks[i]['centre']),u,np.cross(n,u),n


def sample(src,X,points):
    shp=points.shape[:-1]
    uv=X(dict(points=points.reshape(-1,3),local=np.eye(4))).reshape(*shp,2)
    # 元画像は画素中心が0.5,0.5。双線形補間可能な範囲に限る。
    if (uv<.5).any()or(uv>np.asarray(src.shape[::-1])-0.5).any():return None
    return cv2.remap(src,(uv-.5).astype('f'),None,cv2.INTER_LINEAR)


def measure(name,frames):
    folder=OUT/'scene07'/name
    data=read(folder/'aurora.json')
    marks={k['i']:k for k in data['rail']['press']['components']}
    result=[]
    for f in frames:
        path=folder/f'frames/{f:04}.png'
        if not path.exists():continue
        X=view(signed(path)['state']['view'])
        img=get(path)@np.array([.0722,.7152,.2126])
        row=dict(frame=f,sha=sha(path),rings={},columns={})
        for i in marks:
            base,u,v,n=basis(marks,i)
            radius=marks[i]['r']
            r=np.linspace(0.,1.60,161)
            theta=np.arange(128)*2*np.pi/128
            radial=np.outer(np.cos(theta),u)+np.outer(np.sin(theta),v)
            # 解析領域は座金面とその外の金属。座金の上には厚さ分だけ投影補正を入れる。
            q=base+radius*(r[:,None,None]*radial[None,:,:]+.11*(r<=1)[:,None,None]*n)
            sample_ring=sample(img,X,q)
            if sample_ring is not None:row['rings'][i]=ring_metrics(sample_ring,r)
            if i in (4,23):
                pts=base+np.linspace(-.026,.026,35)[None,:,None]*u+np.linspace(.052,.202,90)[:,None,None]*v
                band=sample(img,X,pts)
                if band is None:continue
                def span(a):return float(np.ptp(np.percentile(a,[5,95])))
                row['columns'][i]=[span(band.mean(0)),span(band.mean(1))]
        result.append(row)
    folder_out=OUT/'master_tests/washer'
    folder_out.mkdir(exist_ok=True)
    dump(folder_out/(name+'.json'),dict(take=name,values=result))
    return result


if __name__=='__main__':
    for name in sys.argv[1:]:
        records=measure(name,[156,176,179,180,181,182,183,184,185,190,197])
        for r in records:
            if r['frame']in (156,179,184,197):
                print(name,r['frame'],[round(k,2)for k in r['rings'][5].values()],
                      np.round(r['columns'][23],2).tolist())
