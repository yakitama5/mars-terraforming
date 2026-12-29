"""1/8コマ刻みで肘・槍・胸・膝を比較。カメラは cast05 で固定。"""
from pathlib import Path
import sys,json
import numpy as np
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/sys.argv[-1]
read=lambda f:json.loads(f.read_text())
camera={r['frame']:r for r in read(base/'cast05/trajectory.json')['rows']}
def screen(f,p):
    c=camera[f]
    w,x,y,z=np.array(c['quaternion'])/np.linalg.norm(c['quaternion'])
    rot=np.array(((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)),
                  (2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)),
                  (2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))))
    local=(p-c['position'])@rot
    return np.array([427,240])+local[:,:2]/(-local[:,2:])*854*c['lens']/36*np.array([1,-1])
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def angle(a,b):return np.degrees(np.arccos(np.clip((unit(a)*unit(b)).sum(-1),-1,1)))
def compare(rows):
    col=lambda k:np.asarray([r[k] for r in rows])
    f=col('frame')
    shoulder,elbow,hand,tip=[col(k) for k in ('R_Upperarm','R_Forearm','R_Hand','tip')]
    s,e,h,t=np.array([screen(n,np.array([a,b,c,d]))for n,a,b,c,d in zip(f,shoulder,elbow,hand,tip)]).transpose(1,0,2)
    data=dict(frame=f,upper_px=np.linalg.norm(e-s,axis=1),elbow_px=((e-s)*unit((h-s)[:,::-1])*[1,-1]).sum(-1),
              shoulder_z=shoulder[:,2],tip_z=tip[:,2],elbow_z=elbow[:,2],wrist_z=hand[:,2],
              elbow_deg=angle(shoulder-elbow,hand-elbow),shoulder_px=s,elbow_xy=e,hand_px=h,
              upper_mm=np.linalg.norm(elbow-shoulder,axis=1)*1000,fore_mm=np.linalg.norm(hand-elbow,axis=1)*1000)
    for part in ('R_Upperarm','R_Forearm','Spine02','Waist','L_Calf','R_Calf'):
        q=unit(col(part+'_q'))
        data[part+'_degrees_per_frame']=np.r_[0,16*np.degrees(np.arccos(np.clip(np.abs((q[1:]*q[:-1]).sum(-1)),0,1)))]
    for side in ('L','R'):
        knee=col(side+'_Calf')
        data[side+'_knee']=angle(col(side+'_Thigh')-knee,col(side+'_Foot')-knee)
    t=(f>=672)&(f<=678)
    print('arm',data['upper_px'][t].min(),abs(data['elbow_px'][t]).min(),data['upper_mm'].ptp() if hasattr(f,'ptp') else np.ptp(data['upper_mm']))
    for name in ('shoulder_z','tip_z'):
        print(name,[float(f[np.argmax(np.where((f>=a)&(f<=b),sign*data[name],-100))]) for a,b,sign in ((670,675,1),(675,680,-1),(680,685,1))])
    for name in ('R_Upperarm_degrees_per_frame','L_knee','R_knee','Spine02_degrees_per_frame'):
        print(name,np.round([data[name][t].min(),data[name][t].max()],3))
    return {k:v.tolist() for k,v in data.items()}
old,new=[read(out/(n+'.json')) for n in ('before','after')]
stats={n:compare(r)for n,r in [('before',old),('after',new)]}
for k in ('R_Upperarm','R_Forearm','R_Hand','tip','L_Calf','R_Calf','Spine02'):
    d=np.array([np.linalg.norm(np.subtract(a[k],b[k]))for a,b in zip(old,new)])*1000
    print(k,'max mm',d.max(),'from 687',d[-33:].max())
(out/'metrics.json').write_text(json.dumps(stats))
from PIL import Image,ImageDraw,ImageFont
sheet=Image.new('RGB',(2800,1880),'#f5f7f7')
draw=ImageDraw.Draw(sheet)
ink='#203740'
rust='#b04c31'
blue='#1e749e'
green='#03776b'
def title(x,y,s,size=16,col=ink):
    font=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W4.ttc'))),2*size)
    draw.text((2*x,2*y),s,font=font,fill=col,anchor='lt')
def line(points,color,width=2):
    draw.line([(2*x,2*y)for x,y in points],fill=color,width=width*2,joint='curve')
def dot(x,y,col,r=4):
    draw.ellipse(((x-r)*2,(y-r)*2,(x+r)*2,(y+r)*2),fill=col)
title(42,32,'投げ腕の輪郭と穂先の遅れ',27)
title(930,38,'修正前',19,rust)
title(1030,38,'修正後',19,green)
title(1130,38,'右肩',19,blue)
title(42,85,'cast05 の本編カメラで肩・肘・手首を投影。各時点で右肩を原点にそろえた。',17)
for j,f in enumerate([672,675,677,678,680,684]):
    x=54+220*j
    i=stats['before']['frame'].index(f)
    title(x,132,'F'+str(f),19)
    for k,col in [('before',rust),('after',green)]:
        d=stats[k]
        p=np.array([d[name][i]for name in ('shoulder_px','elbow_xy','hand_px')])
        pts=(p-p[0])*2.15+[x+137,330]
        line(pts,col,3)
        for q in pts:dot(*q,col)
        dot(*pts[0],blue,6)
        title(x,353 if k=='before' else 376,'上腕 %.1f px'%d['upper_px'][i],16,col)
f=np.array(stats['before']['frame'])
def chart(y,label,low,high,series):
    title(42,y,label,18)
    x=95+62*(f-668)
    use=(f>=668)&(f<=688)
    for a in range(668,689,2):
        pos=95+62*(a-668)
        line([(pos,y+36),(pos,y+193)],'#d4dedf',1)
        title(pos-14,y+202,str(a),14)
    for v in (high,low,(high+low)/2):
        pos=y+193-(v-low)*157/(high-low)
        title(38,pos-7,'%g'%v,14)
        line([(95,pos),(1335,pos)],'#d4dedf',1)
    for values,col in series:
        vals=np.asarray(values)
        yy=y+193-(vals-low)*157/(high-low)
        line(zip(x[use],yy[use]),col,3)
        if y>600:
            for j in range(1,len(vals)-1):
                if use[j] and 671<f[j]<684 and (vals[j]-vals[j-1])*(vals[j]-vals[j+1])>0:dot(x[j],yy[j],col,5)
def rise(k,name):
    v=np.array(stats[k][name])
    return (v-v[f==672][0])*1000
chart(425,'世界座標での槍の仰角（度）',14,20,[(np.rad2deg(np.arcsin([r['axis'][2]for r in rows])),col)for rows,col in [(old,rust),(new,green)]])
chart(673,'F672 を基準にした右肩と穂先の高さ（mm）　丸印は引きの間に上下が切り替わった時点',-220,40,
      [(rise('before','tip_z'),rust),(rise('after','tip_z'),green),(rise('after','shoulder_z'),blue)])
sheet.resize((1400,940),Image.Resampling.LANCZOS).save(out/'coil.png')

grip=read(out/'grip.json')
ref={r['frame']:r for r in read(base/'cast05/grip.json')}
held=[r for r in grip if r['frame']<=685]
assert all(abs(np.linalg.norm(np.subtract(r['tip'],r['grip']))-.89541)<.0001 for r in old+new)
def delta(k,start,end):
    return max(float(np.linalg.norm(np.subtract(a[k],b[k]))*1000)for a,b in zip(old,new)if start<=a['frame']<=end)
def peaks(rows,key):
    values=[r[key][2]for r in rows]
    return [r['frame']for i,r in enumerate(rows) if 671<r['frame']<684 and
            (values[i]-values[i-1])*(values[i]-values[i+1])>0]
report=dict(samples=len(grip),hold_slip_mm=max(r['slip_mm']for r in grip if r['frame']<=688),
    shaft_hits=sum(r['hits']for r in grip),finger_hits=sum(r['opposed']['tip_hits']for r in grip),
    thumb_mm=max(r['opposed']['thumb']['distance_mm']for r in held),
    index_mm=max(r['opposed']['opposed_index']['distance_mm']for r in held),
    center_change_mm=delta('grip',664,691),wrist_change_mm=delta('R_Hand',664,691),
    elbow_change_mm=delta('R_Forearm',664,691),tip_change_mm=delta('tip',664,691),
    tip_release_change_mm=delta('tip',687.875,688.25),
    arm_peak_frames={tag:max((r[tag+'_mps'],r['frame'])for r in grip if 683<=r['frame']<=688)[1]for tag in ('shoulder','elbow','hand')},
    shoulder_peaks=peaks(new,'R_Upperarm'),tip_peaks=peaks(new,'tip'),prior_tip_peaks=peaks(old,'tip'),
    mid_speed=[(r['frame'],ref[r['frame']]['shaft_mid_mps'],r['shaft_mid_mps'])for r in grip if 687.875<=r['frame']<=688.125])
if (out/'separation.json').exists():
    separation=read(out/'separation.json')
    report.update(arm_frames=len(separation),head_hits=sum(r['head_hits']for r in separation),self_hits=sum(r['self_hits']for r in separation))
(out/'summary.json').write_text(json.dumps(report,indent=2))
