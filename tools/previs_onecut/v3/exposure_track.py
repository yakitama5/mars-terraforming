"""追走区間の露光開始〜終了におけるスクリーン上の運動量。ブラーの実測は別途原画で行う。"""
import json
import sys
import numpy as np
from run import OUT


def markers(row,index):
    p=row['hunters'][index]
    view=np.linalg.inv(row['camera_world'])
    b=p['bones']
    d=dict(head=b['Head'],pelvis=b['Pelvis'],tip=p['spear_tip'],butt=p['spear_butt'])
    d.update({'grip_'+g['side']:g['center'] for g in p['grips']})
    result={}
    for k,point in d.items():
        x,y,z=view[:3,:3]@point+view[:3,3]
        if z>=0:
            raise ValueError((row['frame'],index,k,'カメラ後方'))
        scale=-1280*row['lens_mm']/row['sensor_mm']/z
        result[k]=np.array([640+x*scale,360-y*scale])
    return result


def analyze(folder):
    rows=json.loads((folder/'camera.json').read_text())['rows']
    poses={r['frame']:r for r in rows+json.loads((folder/'subframes.json').read_text())}
    data=[]
    for i,name in enumerate('ABC'):
        frames=[]
        for f in range(658,719):
            a,b,c=[markers(poses[t],i) for t in (f-.25,f,f+.25)]
            distances={k:float(np.linalg.norm(c[k]-a[k])) for k in a}
            sides={k:float(np.min(np.minimum(b[k],[1280,720]-b[k]))) for k in a}
            frames.append(dict(frame=f,travel_px=distances,edge_px=sides))
        data.append(dict(actor=name,frames=frames))
        for low,high in ((658,664),(665,718),(680,718)):
            sub=[r for r in frames if low<=r['frame']<=high]
            d={k:[r['travel_px'][k] for r in sub] for k in frames[0]['travel_px']}
            print(name,low,high,{k:round(max(d[k]),2) for k in d},'頭部中央値',round(float(np.median(d['head'])),2))
    (folder/'exposure_track.json').write_text(json.dumps(dict(normalized_px=[1280,720],
        shutter=.5,method='露光両端の3D点の投影間距離。画像のボケ幅は原画で確認。',actors=data),
        ensure_ascii=False,indent=2))


if __name__=='__main__':
    analyze(OUT/sys.argv[1])
