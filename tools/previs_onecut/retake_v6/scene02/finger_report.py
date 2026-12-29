"""柄を基準にした五指と手首の相対速度を同一時刻で比較する。"""
from pathlib import Path
import json,sys,numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
data=json.loads((out/'release.json').read_text())
window=[r for r in data if 688<=r['frame']<=689]
summary={}
for name in ('index','middle','ring','little','thumb','wrist'):
    def jump(t):return next(r['tips'][name]['jump_mps']for r in window if r['frame']==t)
    mag=np.array([r['tips'][name]['jump_mps']for r in window])
    summary[name]=dict(at_688=jump(688),at_688_125=jump(688.125),
        peak_mps=mag.max(),peak_frame=window[int(mag.argmax())]['frame'],max_accel_mps2=mag.max()*1920)
    print(name,np.round(list(summary[name].values()),4))
for k in ('index','thumb','palm'):
    summary[k+'_leaves']=next(r['frame']for r in data if r['frame']>687 and (r[k] is None or r[k]>=.5))
summary.update(samples=len(data),self_hits=sum(v['self_hits']for v in data),shaft_hits=sum(v['shaft_hits'] for v in data))
sequence=json.loads((out/'grip.json').read_text())
summary.update(hold_mm=max(r['slip_mm']for r in sequence if r['frame']<=688),
               body_hits=sum(r['hits']for r in sequence),tips_hits=sum(r['opposed']['tip_hits']for r in sequence))

# 速度の大きさとベクトル差を分ける。比較元 press06 は 688.25 まで。
from PIL import Image,ImageDraw,ImageFont
sheet=Image.new('RGB',(2700,1740),'#f6f8f8')
draw=ImageDraw.Draw(sheet)
ink='#17354c'
def label(x,y,s,size=16,col=ink):
    font=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W4.ttc'))),size*2)
    draw.text((2*x,2*y),s,font=font,fill=col,anchor='lt')
def line(pts,col,w=2):
    draw.line([(x*2,y*2) for x,y in pts],fill=col,width=2*w,joint='curve')
old=json.loads((base/'press06/release.json').read_text())
colors=['#007867','#1474a5','#9764b5','#b0952f','#bb5941','#182835']
names=['index','middle','ring','little','thumb','wrist']
label(44,24,'離手前後の指先と手首',26)
label(44,72,'1/64 コマごとに同じ頂点を追跡。上段は槍の座標系での速さ、下段は前後の速度ベクトルの差。',16)
for j,k in enumerate(['示指','中指','薬指','小指','母指','手首']):
    label(428+j*108,113,k,17,colors[j])
def graph(y,title,lo,hi,curves,limit=None):
    label(44,y,title,18)
    peak=max(max(d)for _,d,_ in curves)
    top=limit or 1.05*peak
    X=lambda t:110+1180*(t-lo)/(hi-lo)
    Y=lambda v:y+272-220*v/top
    for t in np.arange(lo,hi+.0001,.125 if hi-lo<1.6 else .25):
        line([(X(t),Y(0)),(X(t),Y(top))],'#d0dddf',1)
        label(X(t)-27,Y(0)+13,f'{t:.3f}',14)
    for val in np.linspace(0,top,5):
        line([(110,Y(val)),(1290,Y(val))],'#c4d4da',1)
        label(45,Y(val)-5,f'{val:.2f}',14)
    for f,d,col in curves:
        line([(X(t),Y(v))for t,v in zip(f,d)if lo<=t<=hi],col,2)
rows=data[2:-1]
f=[r['frame'] for r in rows]
graph(155,'速さ（m/s）',687.5,690.,[(f,[np.linalg.norm(r['tips'][n]['out_mps'])for r in rows],col)for n,col in zip(names,colors)])
old_step=np.array([[row['tips'][name]['point_mm']for name in names[:-1]]for row in old[1:]])
old_jump=np.linalg.norm(np.diff(old_step,2,axis=0)*1.92,axis=2).max(axis=1)
compare=[([r['frame']for r in old[2:-1]],old_jump,'#a3a7af')]
curves=[(f,[r['tips'][n]['jump_mps']for r in rows],col)for n,col in zip(names,colors)]
graph(510,'速度差（m/s）　灰色は grip06 の五指のうち最大値、F688.234375 まで',687.75,690.,compare+curves)
sheet.resize((1350,870),Image.Resampling.LANCZOS).save(out/'release.png')

# 柄と一緒に回転する座標系の見かけの加速と、世界座標での相対加速を分ける。
sheet=Image.new('RGB',(2700,1740),'#f6f8f8')
draw=ImageDraw.Draw(sheet)
label(44,24,'手首と柄の世界座標での速度',26)
label(44,72,'上段は次の1/64コマまでの平均速度の大きさ。下段はその時刻の前後の速度差から求めた加速度の大きさ。',16)
keys=['hand_motion','grip_motion','relative']
for j,k in enumerate(['手首','柄の握り中心','手首と柄の相対運動']):
    label(380+j*215,113,k,17,colors[j])
graph(155,'速さ（m/s）',687.5,690.,[(f,[np.linalg.norm(r[k]['out_mps'])for r in rows],col)for k,col in zip(keys,colors)])
graph(510,'加速度（m/s²）',687.5,690.,[(f,[r[k]['acceleration_mps2']for r in rows],col)for k,col in zip(keys,colors)])
sheet.resize((1350,870),Image.Resampling.LANCZOS).save(out/'world.png')
for k in keys:
    mag=np.array([r[k]['jump_mps']for r in window])
    summary[k]=dict(at_688=mag[0],at_688_125=mag[8],peak_mps=mag.max(),peak_frame=window[int(mag.argmax())]['frame'],
                    max_accel_mps2=mag.max()*1920,peak_after_quarter_mps=mag[16:].max())
for name in names:
    summary[name]['peak_after_quarter_mps']=max(r['tips'][name]['jump_mps']for r in window[16:])
for t in (688,688.125):
    i=next(i for i,r in enumerate(old)if r['frame']==t)
    diff=np.linalg.norm(np.diff(old_step[i-2:i+1],2,axis=0)*1.92,axis=2)
    summary[f'grip06_{t}']=[diff.min(),diff.max()]
summary['max_tip_origin_difference_mm']=max(float(np.linalg.norm(np.subtract(
    old[0]['tips'][name]['point_mm'],data[0]['tips'][name]['point_mm'])))for name in names[:-1])
summary['max_jump_689_690_mps']=max(r['tips'][n]['jump_mps']for r in rows if 689<=r['frame']<=690 for n in names)
summary['max_hold_before_release_mm']=max(r['nearest_vertex_mm']for r in rows if r['frame']<688)
for part in ['index','thumb','palm']:
    summary[part+'_return_count']=sum(1 for r in data if r['frame']>summary[part+'_leaves'] and r[part] is not None and r[part]<.5)
(out/'summary.json').write_text(json.dumps(summary,indent=2))
