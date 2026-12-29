"""原画と旧通し版の対照、等倍の2倍拡大と画面座標。"""
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw
import numpy as np

from timing import source

ROOT = Path(__file__).resolve().parents[2]/'assets'
V4 = ROOT/'v4_retake_assets'
V5 = ROOT/'v5_retake_assets/scene02'


def read(path):
    return json.loads(path.read_text())


def project(cam, point):
    q=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])@np.r_[point,1.]
    return [float(640+640*q[0]/q[3]),float(360-360*q[1]/q[3]),float(q[3])]


def mark(im, title):
    draw=ImageDraw.Draw(im)
    draw.rectangle((0,0,230,21),fill='#111111')
    draw.text((4,2),title,fill='white',font_size=15)
    return im


def boards(folder):
    frames=sorted(int(p.stem) for p in (folder/'frames').glob('*.json'))
    references=V4/'scene02/final02'
    cam={r['frame']:r for r in read(references/'camera.json')['rows']}
    cast=read(V4/'scene02/motion01/cast.json')['rows']
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    points=[]
    for i,n in enumerate(frames):
        f=source(n)
        if i%5==0:
            h=360*min(len(frames)-i,5)
            panel=Image.new('RGB',(1280,h))
            zoom=Image.new('RGB',(1280,h))
        row=read(folder/f'frames/{n:04}.json')
        old=cam[round(f)]
        camera=row.get('camera',old)
        if 575<=f<=737:
            actor=cam[round(f*8)/8]
            spear=min(cast,key=lambda x:abs(f-x['f']))
            pos={k:actor[k]['points']['Head'] for k in 'ABC'}
            pos.update(hip=actor['B']['points']['Pelvis'],mammoth=actor['animal']['tripo::Spine_0']['p'])
            pos.update({k:spear[k] for k in ['shoulder','wrist','tip','butt']})
            uv={k:project(camera,p) for k,p in pos.items()}
            origin=np.array(camera['position_m'])
            shaft=np.subtract(pos['tip'],pos['butt'])
            t=np.clip((origin-pos['butt'])@shaft/(shaft@shaft),0,1)
            points.append(dict(frame=n,source=f,cast=spear['f'],points=uv,
                               shaft_distance_m=float(np.linalg.norm(origin-pos['butt']-t*shaft))))
        source_frame=V5/f'reference/{round(f):04}.png'
        if not source_frame.exists():source_frame=references/f'frames/{round(f):04}.png'
        for j,(path,c,caption) in enumerate([
                (source_frame,old,f'v4 F{round(f)} G{round(f)+360}'),
                (folder/f'frames/{n:04}.png',camera,f'v5 F{n} (v4 {f:.3f})')]):
            im=Image.open(path).convert('RGB')
            x,y=640,340 if n<521 else 545
            if 575<=f<=737:
                x,y,_=project(c,pos['wrist'])
            x,y=int(np.clip(x,160,1120)),int(np.clip(y,90,630))
            z=im.crop((x-160,y-90,x+160,y+90)).resize((640,360),Image.Resampling.LANCZOS)
            where=(j*640,i%5*360)
            panel.paste(mark(im.resize((640,360)),caption),where)
            zoom.paste(mark(z,caption),where)
        if i%5==4 or i==len(frames)-1:
            panel.save(qa/f'compare_{i//5:02}.jpg',quality=96)
            zoom.save(qa/f'zoom_{i//5:02}.png')
    (qa/'composition.json').write_text(json.dumps(points,indent=2))
    print('QA',len(frames),len(points))


if __name__=='__main__':boards(V5/sys.argv[1])
