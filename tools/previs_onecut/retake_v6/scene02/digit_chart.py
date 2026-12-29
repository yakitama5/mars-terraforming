"""断面の比較と三角形重心の位置図。各面は保持時の座標に戻して識別する。"""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/press05'
read=lambda f:json.loads((root/f).read_text())
scale=2
sheet=Image.new('RGB',(1440*scale,1010*scale),'#f6f7f6')
draw=ImageDraw.Draw(sheet)
ink='#193345'
soft='#475d6b'
old='#a65642'
new='#00776a'
palm='#17699d'
finger='#d57c16'
thumb='#984978'
font_dir=Path('/System/Library/Fonts')
def label(x,y,s,size=17,color=ink,bold=False):
    file=next(font_dir.glob('* W6.ttc' if bold else '* W3.ttc'))
    font=ImageFont.truetype(str(file),size*scale)
    draw.text((scale*x,scale*y),s,font=font,fill=color,anchor='lt')
def box(x,y,w,h):
    draw.rounded_rectangle([v*scale for v in [x,y,x+w,y+h]],radius=12*scale,fill='white')
def dot(x,y,r,color):
    draw.ellipse([v*scale for v in (x-r,y-r,x+r,y+r)],fill=color)
label(40,24,'末節の丸みと離手時の支持部位',30,bold=True)
label(857,36,'握り座標で測定　寸法は mm、近接面積は mm²',18,soft)
before,after=[read(f'section0{i}.json') for i in [4,5]]
for j,(name,title) in enumerate([('index','示指'),('middle','中指')]):
    x=40+j*690
    box(x,85,670,260)
    label(x+23,106,title,23,bold=True)
    label(x+86,112,'末節の中央断面',16,soft)
    for data,col in [(before,old),(after,new)]:
        pts=np.array(data[name]['sections'][2]['points_mm'])
        line=[((x+65+(u-17)*10)*scale,(150+(v+16)*10)*scale) for u,v in pts]
        draw.line(line,fill=col,width=3*scale,joint='curve')
    label(x+280,119,'5断面の接線の回転量',18,bold=True)
    for row,(data,col,version) in enumerate([(before,old,'grip04'),(after,new,'grip05')]):
        d=data[name]
        label(x+280,164+row*36,f"{version}    {d['min_turn']:+.1f}°  〜  {d['max_turn']:+.1f}°",19,col)
    label(x+280,250,'5°ごとに外形を測定。負の回転は',16,soft)
    label(x+280,278,'爪側から指先へたどった際の凹み。',16,soft)
label(40,369,'柄から0.5 mm未満の三角形重心',22,bold=True)
for x,c,name in [(556,palm,'掌'),(649,thumb,'母指'),(760,finger,'四指・その他')]:
    dot(x,383,6,c)
    label(x+14,374,name,17)
label(954,374,'断面の上は四指側、下は掌側',17,soft)
rows=read('pads.json')
for j,t in enumerate((685,687.125,687.25,687.375,687.5,687.875,688,688.125)):
    row=next(v for v in rows if v['frame']==t)
    x,y=40+345*(j%4),413+264*(j//4)
    box(x,y,325,247)
    label(x+17,y+16,f'F{t:.3f}',19,bold=True)
    cx,cy=x+79,y+117
    dot(cx,cy,54,'#e7dfd1')
    label(cx-9,cy-8,'柄',15,soft)
    for a,b,c in row['support']['centers_mm']:
        col=thumb if abs(a-47)<10 and c>3 and b>6 else palm if c>=3 else finger
        dot(cx+4.95*b,cy+4.95*c,2.6,col)
        if col==palm:dot(x+219+a*1.36,y+148+2.3*b,1.5,col)
    label(x+154,y+68,'掌の近接面積',15,soft)
    label(x+154,y+92,f"{row['palm']['under_half_mm2']:.1f} mm²",18,palm,True)
    label(x+154,y+185,'小指側 → 示指側',14,soft)
    label(x+18,y+212,f"全域で {row['support']['count']:,} 面",15,soft)
label(40,955,'同じ面を追うため、点の位置は F639 に固定。色はその時点で近接した部位を示す。実際の圧力や荷重は未測定。',17,soft)
sheet.resize((1440,1010),Image.Resampling.LANCZOS).save(root/'sections.png')
