"""I06j。旧シェル断面と改修断面の比較と、最終評価メッシュの机上物当たり。"""
from pathlib import Path
import sys,json
import numpy as np
from fitting import Patches,lib,ROOT
from PIL import Image,ImageDraw,ImageFont
from tailoring_review import slice_mesh
from itertools import combinations
s,c=np.sin(np.deg2rad(38)),np.cos(np.deg2rad(38))
Q=np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])
origin=np.array([-718.,620.,1057.])

def desk(name):
    path=ROOT/name
    source=np.load(path/'assembly.npz')
    raw=np.load(path/'layout.npz')
    all_points=[]
    triangles=[]
    index=0
    for i in range(10):
        p=source[str(i)+'p']
        all_points.append((p@Q+origin)*.001)
        triangles.append(source[str(i)+'t']+index)
        index+=len(p)
    q=np.vstack(all_points)
    tri=np.vstack(triangles)
    l=Patches(tri,np.arange(len(tri)))
    l.update(q)
    other={}
    for k in raw.files:
        if k.endswith('_tri') or k=='lamp':continue
        t=raw[k+'_tri']
        g=Patches(t,np.arange(len(t)))
        g.update(raw[k].astype(float))
        d=np.zeros(15)
        n=lib.pair_distance(l.buf,g.buf,0,2.5,d.ctypes.data)
        other[k]=dict(hits=n,mm=d[0]*1000.)
    print(other)
    print('floor',q[:,2].min()*1000.-780.)
    (path/'deskJ.json').write_text(json.dumps(dict(min_room_mm=(q.min(0)*1000).tolist(),max_room_mm=(1000*q.max(0)).tolist(),pairs=other),indent=2))

def panels(name):
    papers=[('fit49','#ff8877'),(name,'#76e2c9')]
    data=[]
    for key,tint in papers:
        raw=np.load(ROOT/key/'assembly.npz')
        data.append((raw['0p'],raw['0t'][raw['0m']!=0],raw['0t'][raw['0m']==0],raw,tint))
    img=Image.new('RGB',(1500,1180),'#101b27')
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19)
    draw.text((40,20),'S04     /     I06j     /     Section through evaluated triangles     /     millimetres',font=font)
    draw.text((1030,20),'A   fit49',font=font,fill=papers[0][1])
    draw.text((1230,20),'B   '+name,font=font,fill=papers[1][1])
    frames=[(1,26.,4.5,(755,615),-1,'A     /     v = 26    (socket)'),
            (0,-81.,2.65,(380,1065),-1,'B     /     u = -81    (arrow)'),
            (0,17.,2.65,(1115,1065),-1,'C     /     u = 17    (rolled rim)')]
    for k,(axis,off,scale,(x,y),_,label) in enumerate(frames):
        region=(30,65,1470,698)if not k else ((30,710,740,1150)if k==1 else(750,710,1470,1150))
        canvas=Image.new('RGB',(region[2]-region[0],region[3]-region[1]),'#10202d')
        lines=ImageDraw.Draw(canvas)
        x-=region[0]
        y-=region[1]
        for h in range(-180,190,20):
            lines.line((0,y-h*scale,canvas.width,y-h*scale),fill='#203546')
            lines.line((x+h*scale,0,x+h*scale,canvas.height),fill='#203546')
        for j,(p,t,b,raw,tint) in enumerate(data):
            for idx,(q,f) in enumerate([(p,t),(p,b)]+[(raw[str(i)+'p'],raw[str(i)+'t'])for i in (2,1,3)]):
                seg=slice_mesh(q,f,axis,off)
                if len(seg)==0:continue
                if seg.shape[2]==3:seg=np.delete(seg,axis,axis=2)
                points=seg*[scale,-scale]+[x,y]
                color=tint if idx==0 else ('#bf766d' if j==0 else '#e4c188')
                for a,c in points:
                    lines.line([tuple(a),tuple(c)],fill=color,width=2 if not idx else 1)
        lines.text((15,14),label,font=font,fill='#e9f0ec')
        img.paste(canvas,region[:2])
    img.save(ROOT/name/'sectionJ.png')
if __name__=='__main__':
    name=sys.argv[1]
    assert name in [f'fit{i}'for i in range(53,60)]
    desk(name)
    panels(name)
