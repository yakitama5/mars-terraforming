"""F655固定画角でメッシュを行ごとに切り、手首の左右の輪郭と指先の位置変化を追う。"""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np

base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/'press06'
cam=json.loads((base/'grip05/frames/0655.json').read_text())['camera']
matrix=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])
def scan(d,n):
    v=d[f'p{n}']
    uv=v@matrix[:,:3].T+matrix[:,3]
    pixels=uv[:,:2]/uv[:,3:]*[427,-240]+[427,240]
    tri=d['tri']
    ia,ib=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])).T
    a,b=pixels[ia],pixels[ib]
    lo,hi=np.minimum(a[:,1],b[:,1]),np.maximum(a[:,1],b[:,1])
    cast=[]
    wrist=matrix@np.r_[d[f'b{n}'][0],1]
    y0=round(240-240*wrist[1]/wrist[3])
    for y in range(y0-37,y0+52):
        mask=(lo<=y)&(y<hi)
        x=a[mask,0]+(y-a[mask,1])*(b[mask,0]-a[mask,0])/(b[mask,1]-a[mask,1])
        if len(x):cast.append([x.min(),x.max(),y])
    return np.array(cast)

prior,now=[np.load(out/f'wrist-{s}.npz')for s in ['before','after']]
sheet=Image.new('RGB',(2720,1640),'#f3f6f6')
draw=ImageDraw.Draw(sheet)
def text(x,y,s,size=17,col='#284051'):
    font=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W4.ttc'))),2*size)
    draw.text((x*2,y*2),s,font=font,fill=col,anchor='lt')
def line(pts,col,size=2):
    draw.line([(2*u,2*v)for u,v in pts],fill=col,width=size*2,joint='curve')
old,new='#b05536','#057471'
text(38,27,'手首の輪郭と指先の解放速度',28)
text(920,34,'grip05',20,old)
text(1034,34,'grip06',20,new)
text(38,82,'F655 のカメラを固定し、腕の評価メッシュを投影。手根を基準に表示位置をそろえた。上が掌、下が肘側。',17)
data={}
for j,n in enumerate((654,655,656)):
    x0=40+443*j
    text(x0,130,f'F{n}',20)
    data[n]={}
    for d,col,key in [(prior,old,'before'),(now,new,'after')]:
        rows=scan(d,n)
        if key=="before":pivot=(rows[:,0].min()+rows[:,1].max())*.5
        for k in (0,1):
            line([(x0+205+(q[k]-pivot)*3.5,165+(q[2]-rows[0,2])*3.5)for q in rows],col)
        data[n][key]=rows.tolist()
        if n==655:
            selected=rows[(rows[:,2]>=95)&(rows[:,2]<=128),0]
            print(key,'max reversal',max(np.maximum.accumulate(selected)-selected))
text(38,507,'柄に対する移動量（mm / 1⁄64 コマ）　太線は手の頂点の最大値、細線は同じ指先の頂点を追った値。',17)
colors=['#5168b0','#985281','#3296ac','#8f8035','#ba7541']
for name,col,j in zip(['示指','中指','薬指','小指','母指'],colors,range(5)):text(740+105*j,550,name,16,col)
for i in range(10):
    x=60+132*i
    line([(x,584),(x,762)],'#d1d9dc',1)
    text(x-28,780,f'{686.875+.125*i:.3f}',14)
for y in [0,2,4]:
    line([(60,762-32*y),(1248,762-32*y)],'#d1d9dc',1)
    text(32,754-32*y,str(y),14)
for ver,col in [('press05',old),('press06',new)]:
    rows=json.loads((base/ver/'release.json').read_text())[2:]
    rows=[r for r in rows if r['frame']<=688]
    def series(value,color,size):
        line([(60+(r['frame']-686.875)*1056,762-32*value(r))for r in rows],color,size)
    series(lambda r:r['max_step_mm'],col,3)
    if ver=='press06':
        for k,c in zip(['index','middle','ring','little','thumb'],colors):
            series(lambda r:r['tips'][k]['step_mm'],c,1)
(out/'trace.json').write_text(json.dumps(data))
sheet.resize((1360,820),Image.Resampling.LANCZOS).save(out/'trace.png')
