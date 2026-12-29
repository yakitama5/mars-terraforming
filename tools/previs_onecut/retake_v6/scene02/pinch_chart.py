"""評価済みの示指231面を同じ座標系、同じ縮尺に重ねる検査図。"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
im=Image.new('RGB',(2280,1240),'#f5f7f8')
d=ImageDraw.Draw(im)
font=str(next(Path('/System/Library/Fonts').glob('* W4.ttc')))
def label(x,y,text,size=40,color='#173450'):
    d.text((x,y),text,font=ImageFont.truetype(font,size),fill=color,anchor='lt')
label(56,38,'示指の爪甲中央　評価済みの135頂点・231面を同じ縮尺で比較')
label(56,104,'回転と平行移動のみで静止形に位置合わせ。表示は正面への投影、数値は三次元の表面積。',31)
for i,(root,name,col,bg) in enumerate([(base/'pinch05','cast07','#194566','#d9e8f2'),(out,out.name,'#0c6050','#cee7dd')]):
    g=np.load(root/'distal.npz')
    p=g['rest'];n=g['nail'];f=g['faces']
    plate=(n>.6)&(p[:,0]>32)&(p[:,2]<0)
    f=f[plate[f].all(1)]
    assert len(f)==231
    a=p[plate]-p[plate].mean(0)
    poses=g['positions']
    Y=460+492*i
    label(40,Y-22,name,36,col)
    for j,t in enumerate([687.125,687.5,687.875,688]):
        q=poses[np.flatnonzero(g['frames']==t)[0]].astype(float)
        b=q-q[plate].mean(0)
        u,s,v=np.linalg.svd(b[plate].T@a)
        xyz=b[f]@(u@v)
        area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1).sum()*.5
        X=492+492*j
        if not i:label(X-105,194,'F'+str(t),37)
        for tri in xyz:
            d.polygon([tuple(pt) for pt in tri[:,[0,2]]*[26,-26]+[X,Y]],fill=bg,outline=col,width=2)
        label(X-131,Y+204,f'{area:.4f} mm²',35,col)
im.resize((1140,620),resample=Image.Resampling.LANCZOS).save(out/'area.png')
