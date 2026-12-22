"""光学系での見かけの接触と、世界座標での接触を分ける。"""
import json
import sys
import numpy as np
from run import OUT


def separation(p,a,b):
    axis=b-a
    d=np.dot(axis,axis)
    if d<=0:
        raise ValueError('槍の軸退化')
    return float(np.linalg.norm(p-(a+axis*np.clip(np.dot(p-a,axis)/d,0.,1.))))


def measure(folder,bank):
    def read(path,name):
        return json.loads((path/(name+'.json')).read_text())
    view=[read(folder,'camera_entry')['samples'][0],*read(folder,'camera')['rows']]
    rows=read(bank,'camera')['rows']+read(bank,'subframes')
    poses={p['frame']:p['hunters'] for p in rows}
    samples=[]
    for item in read(bank,'limbs'):
        f=item['frame']
        if not 718<=f<=843:
            continue
        n=f-718
        i=int(n)
        def at(k):
            a=np.array(view[i][k])
            b=np.array(view[i+1][k])
            return a+(b-a)*(n-i)
        camera=at('camera_world')
        lens=at('lens_mm')
        def project(p):
            x,y,z=camera[:3,:3].T@(p-camera[:3,3])
            if z>=0:
                raise ValueError('被写体がカメラより後方')
            return np.array([640-lens*1280*x/(36*z),360+lens*720*y/(20.25*z)])
        lead=poses[f][0]
        tail=np.asarray(item['action']['skin']['tail']['xyz'])
        tip=np.asarray(lead['spear_tip'])
        butt=np.asarray(lead['spear_butt'])
        a,b,c=map(project,(tail,tip,butt))
        if 0<a[0]<1280 and 0<a[1]<720:
            samples.append(dict(frame=n,tail=a.tolist(),tip=b.tolist(),
                       gap_px=separation(a,b,c),gap_m=separation(tail,tip,butt)))
    if not samples:
        raise ValueError('尾の先が可視でない')
    closest=min(samples,key=lambda r:r['gap_px'])
    low=min(samples,key=lambda r:r['gap_m'])
    report=dict(closest=closest,minimum_world=low,below_eight_px=sum(r['gap_px']<8 for r in samples),
                samples=samples)
    (folder/'tail_clearance.json').write_text(json.dumps(report,ensure_ascii=False))
    print('TAIL',closest,low['gap_m'],report['below_eight_px'])
    return report


if __name__=='__main__':
    measure(OUT/sys.argv[1],OUT/sys.argv[2])
