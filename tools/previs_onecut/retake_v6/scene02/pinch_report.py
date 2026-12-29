"""F688の末節と加速を同じ時間軸で比較し、接線と柄座標の変化量を測る。"""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
def read(d,k):return json.loads((d/(k+'.json')).read_text())
names=['index','middle','ring','little','thumb']
rate=1920.
def report(d):
    rows=read(d,'release')
    rec={}
    for k in ['index','thumb','palm']:
        t=next(r['frame']for r in rows if r['frame']>687. and (r[k] is None or r[k]>=.5))
        rec[k+'_release']=t
        rec[k+'_returns']=sum(r['frame']>t and r[k] is not None and r[k]<.5 for r in rows)
    rec['samples']=len(rows)
    rec['self']=sum(r['self_hits']for r in rows)
    rec['shaft']=sum(r['shaft_hits']for r in rows)
    t=np.array([r['frame']for r in rows[1:]])
    pts=np.array([[r['tips'][k]['point_mm']for k in names]for r in rows[1:]])
    speed=np.linalg.norm(np.diff(pts,axis=0),axis=2)*1.92
    jump=np.linalg.norm(np.diff(pts,2,axis=0),axis=2)*1.92
    tangent=np.linalg.norm(np.diff(pts,4,axis=0),axis=2)*.96
    for f in [687.875,688.,688.125,688.25,688.5]:
        i=int(np.where(t==f)[0][0])
        rec[f'F{f}']=dict(jump=jump[i-1].tolist(),tangent=tangent[i-2].tolist())
    for low,high in [(687.,687.984375),(688.,689.),(689.,690.)]:
        section=(t>=low)&(t<=high)
        ids=np.where(section)[0]
        peak=jump[ids-1].argmax(0)
        top=speed[ids-1].argmax(0)
        rec[f'{low}-{high}']=dict(max_jump=jump[ids-1].max(0).tolist(),max_at=t[ids[peak]].tolist(),
            max_speed=speed[ids-1].max(0).tolist(),speed_at=t[ids[top]].tolist(),max_tangent=tangent[ids-2].max(0).tolist())
    return rec
old=report(base/'press10')
extended=report(base/'extend15')
new=report(out)
data=read(out,'release')
grip=read(out,'grip')
new.update(hold_mm=max(r['slip_mm']for r in grip if r['frame']<=688),
         total_hits=sum(r['hits']for r in grip),tip_hits=sum(r['opposed']['tip_hits']for r in grip))
rows=[]
for r in data[2:-1]:
    item=dict(frame=r['frame'],speed=float(np.linalg.norm(r['grip_motion']['out_mps'])))
    for k in ('index','thumb','palm'):
        item[k]=r[k+'_area']
        if k+'_center' in r:item[k+'_center']=r[k+'_center']
    if item['index'] and item['thumb']:
        a,b=[np.array(item[k+'_center'][1:]) for k in ['index','thumb']]
        item['opposition_deg']=float(np.degrees(np.arccos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1))))
    rows.append(item)
new['min_opposition_deg']=min(r['opposition_deg']for r in rows if r['frame']<=688 and 'opposition_deg' in r)
(out/'measure.json').write_text(json.dumps(dict(digits=names,grip07=old,extend15=extended,current=new),indent=2))
(out/'support.json').write_text(json.dumps(rows,indent=2))
for s in [old,extended,new]:
    print(s['index_release'],s['thumb_release'],s['palm_release'],s['self'],s['shaft'])
    for k in ('F688.0','F688.125'):print(k,np.round(s[k]['jump'],3),np.round(s[k]['tangent'],3))
for r in rows:
    if r['frame'] in [687.375,687.875,688.,688.015625,688.03125]:
        print(r['frame'],np.round([r['speed'],r['index'],r['thumb'],r['palm'],r.get('opposition_deg',0)],3))

sheet=Image.new('RGB',(2540,1590),'#f6f9f8')
draw=ImageDraw.Draw(sheet)
ink='#16314a'
def label(x,y,s,size=16,col=ink):
    font=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W4.ttc'))),size*2)
    draw.text((2*x,2*y),s,font=font,fill=col,anchor='lt')
def line(pts,col,w=2):
    draw.line([(x*2,y*2) for x,y in pts],fill=col,width=2*w,joint='curve')
def chart(y,title,curves,top):
    label(40,y,title,18)
    X=lambda f:105+(f-687)*860
    Y=lambda v:y+165-122*v/top
    for f in np.arange(687,688.26,.125):
        line([(X(f),Y(0)),(X(f),Y(top))],'#d6e1e2' if f!=688 else '#635985')
        label(X(f)-27,Y(0)+9,f'{f:.3f}',14)
    for v in (0,top/2,top):
        line([(X(687),Y(v)),(X(688.25),Y(v))],'#d6e1e2',1)
        label(48,Y(v)-5,f'{v:g}',14)
    for c,d,width in curves:
        line([(X(f),Y(v)) for f,v in d if 687<=f<=688.25],c,width)
label(40,25,'最後の加速と指腹の位置',25)
label(40,74,'柄まで0.5mm未満の三角形の面積。上2段の旧版は1/8コマ、新版は1/64コマ。線は標本をつないだもの。',16)
label(815,25,'旧版',16,'#8796a1')
label(895,25,'示指',16,'#007965')
label(975,25,'母指',16,'#af593a')
label(1055,25,'握り中心',16,'#155e99')
prior=read(base/'grip07','pads')
for i,(k,col)in enumerate([('index','#007965'),('thumb','#af593a')]):
    chart(124+217*i,['示指の近接面積（mm²）','母指の近接面積（mm²）'][i],
          [('#a7b6c0',[(r['frame'],r[k]['under_half_mm2'])for r in prior],3),
           (col,[(r['frame'],r[k])for r in rows],2)],[500,100][i])
chart(558,'柄の握り中心の速さ（m/s）',[('#155e99',[(r['frame'],r['speed'])for r in rows],2)],20)
sheet.resize((1270,795),Image.Resampling.LANCZOS).save(out/'support.png')
