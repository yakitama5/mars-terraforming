"""実写2本の欠測を保ち、同周期候補の連続コマと移植前後の側面図を比較する。"""
from donor import *
from PIL import Image,ImageDraw,ImageFont

MOTION=OUT/'motion01'
STUDY=REF/'study_only'
COLORS=['#8fbdff','#b2f7d2','#358eef','#02b29d']
AX=['#61c8ec','#f5bb51','#ff7283','#a5e892','#a994fe','#fa9655']
INK='#182535'
BG='#0c1721'
WHITE='#eaf0ef'
FONT=ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf',16)
SMALL=ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf',13)
JP=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('*角*W4.ttc'))),19)
D=np.array([.165,.986,0]);D/=np.linalg.norm(D)
RIGHT=np.cross(D,[0,0,1])


def read(p):
    return json.loads(p.read_text())


def plot(path,title,t,panels,events=None,width=1520):
    t=np.asarray(t)
    x=102+(t-t.min())/(t.max()-t.min())*(width-147)
    im=Image.new('RGB',(width,60+len(panels)*199),BG)
    dr=ImageDraw.Draw(im)
    dr.text((19,12),title,font=JP,fill=WHITE)
    for j,(unit,groups) in enumerate(panels):
        values=np.array(list(groups.values()))
        lo,hi=np.nanmin(values),np.nanmax(values)
        span=max(hi-lo,.0001)
        yy=85+199*j
        dr.rectangle((100,yy,width-45,yy+132),fill=INK)
        for f in events or []:
            if t.min()<=f<=t.max():
                xx=np.interp(f,t,x)
                dr.line((xx,yy,xx,yy+132),fill='#827253')
        dr.text((12,yy-24),unit,font=FONT,fill=WHITE)
        for y,v in enumerate((hi,(hi+lo)*.5,lo)):
            dr.text((12,yy+66*y-7),f'{v:8.3f}',font=FONT,fill=WHITE)
            dr.line((100,yy+66*y,width-45,yy+66*y),fill='#36475b')
        for n,(name,a) in enumerate(groups.items()):
            dr.text((165+n*200,yy-26),name,font=FONT,fill=AX[n])
            pts=np.stack((x,yy+132*(hi-np.asarray(a))/span),axis=1)
            if not np.isfinite(pts).all():raise ValueError(unit)
            dr.line(list(map(tuple,pts)),fill=AX[n],width=2)
        for i in np.linspace(0,len(t)-1,10).astype(int):
            dr.text((x[i]-22,yy+136),f'{t[i]:.2f}',font=SMALL,fill=WHITE)
    im.save(path)


def profile(out,raw,rows):
    src=Donor()
    traces=[]
    models=[]
    for file in [STUDY/'profile_donor.npz',MOTION/'profile_ret.npz']:
        payload=np.load(file)
        models.append((payload['points'],payload['tri']))
    for phase_index in range(21):
        k=24+phase_index
        r=raw[k]
        phase=phase_index/20
        source=(7+26*phase)%26
        requested=STRIKE+PERIOD*(phase+.5)
        a=rows[round((requested-FIRST)*8)]
        donor=sample(src.pos,source)
        def p(n):
            w=donor[src.index[n]]
            return [float(w[2]),float(w[1])]
        donor_pose=dict(body=[p(n)for n in ('pelvis','spine_04','head','trunk_16')],legs=[])
        for i,name in enumerate(ORDER):
            limb=['humerus','forearm','manus','pad_fore'] if i%2 else ['femur','tibia','pes','pad_hind']
            v=[p(n+'.'+name[-1])for n in limb]
            v[-1][1]=float(sample(np.array(src.foot[name]['min_y_m']),source))
            donor_pose['legs'].append(v)
        def flatten(x):
            return [float(np.array(x)@D),x[2]+24.]
        target_pose=dict(body=[flatten(a[n])for n in ('hip','chest','head','tip')],legs=[])
        for limb in a['limbs']:
            target_pose['legs'].append([flatten(limb[n])for n in ('shoulder','knee','ankle','foot')])
        traces.append(dict(k=k,movie=1,phase=phase,donor_k=source,target_f=a['frame'],source=donor_pose,target=target_pose))
    # 体表で肩の高さを取る。走行中の上下を消さないよう全周期の中央値で倍率を固定する。
    heights=[]
    for i,(points,indices) in enumerate(models):
        key=['source','target'][i]
        for a,v in zip(traces,points):
            shoulder=a[key]['body'][1][0]
            region=v[np.abs(v[:,0]-shoulder)<.085,1]
            assert len(region)
            a[key]['shoulder_surface_m']=float(region.max())
        heights.append(np.median([a[key]['shoulder_surface_m'] for a in traces]))
    save(out/'phase.json',traces)
    save(out/'scale.json',dict(raw_shoulder_px_estimate=56,source_m=heights[0],target_m=heights[1],
           comparison_px=140,reference='実写は接地点 y155、肩付近の輪郭を y99 近傍と概算。モデルは胸骨位置±85mmの最高点の周期中央値。'))

    for j in range(3):
        group=traces[j*7:(j+1)*7]
        sheet=Image.new('RGB',(1480,len(group)*192+112),BG)
        dr=ImageDraw.Draw(sheet)
        dr.text((15,10),'M1 同側候補 24→44 ／ 実写の左右は不明、前脚候補を便宜上左前の支持開始に合わせた比較。実写の肩高は輪郭から概算。',fill=WHITE,font=JP)
        for x,text in [(16,'Hutchinson et al. (2003) M1'),(508,'AnimalAnimator.com 03_Run'),(996,'Woolly mammoth / transferred')]:
            dr.text((x,50),text,font=FONT,fill=WHITE)
        for row,r in enumerate(group):
            y=81+192*row
            k=r['k']
            im=Image.open(STUDY/f'movie1/{k:04}.png')
            x=int(np.interp(k,[24,34,44],[26,72,121]))
            im=im.crop((x-49,84,x+145,158)).resize((485,185))
            sheet.paste(im,(12,y))
            dr.text((20,y+5),f"k{k}   {r['phase']:.2f}",font=FONT,fill=WHITE,stroke_width=2,stroke_fill=BG)
            for lo,hi in raw[k]['candidates']:
                if x-49<lo<x+145:dr.line((12+(lo-x+49)*2.5,y+178,12+(min(x+145,hi)-x+49)*2.5,y+178),fill='#ffc568',width=4)
            for pos,field in enumerate(('source','target')):
                a=r[field]
                origin=506+pos*488
                dr.rectangle((origin,y,origin+480,y+185),fill=INK)
                dr.text((origin+12,y+5),f"k {r['donor_k']:.2f}"if not pos else f"F {r['target_f']:.3f}",font=FONT,fill=WHITE)
                scale=140/heights[pos]
                def xy(v):
                    return origin+142+(v[0]-a['body'][0][0])*scale,y+175-v[1]*scale
                points,indices=models[pos]
                # 同位相におけるスキニング後の実座標を平行投影して輪郭を計測。
                points=points[k-24]
                projected=np.rint(np.stack((142+(points[:,0]-a['body'][0][0])*scale,175-points[:,1]*scale),axis=1)*2).astype('i')
                triangles=projected[indices]
                sides=triangles[:,1:]-triangles[:,:1]
                keep=(sides[:,0,0]*sides[:,1,1])!=(sides[:,0,1]*sides[:,1,0])
                silhouette=Image.new('L',(960,370))
                mark=ImageDraw.Draw(silhouette)
                for triangle in triangles[keep].reshape(-1,6).tolist():
                    mark.polygon(triangle,fill=255)
                sheet.paste('#435566',(origin,y,origin+480,y+185),silhouette.resize((480,185),Image.Resampling.LANCZOS))
                dr.line((origin,y+175,origin+480,y+175),fill='#9d9e93')
                dr.line(list(map(xy,a['body'])),fill='#ffcc84',width=7)
                for i,b in enumerate(a['legs']):
                    pts=list(map(xy,b))
                    dr.line(pts,fill=COLORS[i],width=5)
                    for x1,y1 in pts:dr.ellipse((x1-4,y1-4,x1+4,y1+4),fill=COLORS[i])
        sheet.save(out/f'phase_{j+1}.png')


def main():
    out=STUDY/'comparison'
    out.mkdir(exist_ok=True)
    raw=read(STUDY/'observations.json')['rows']
    rows=read(MOTION/'footprints.json')
    profile(out,raw,rows)
    results={}
    for start,end,name in [(532,568,'impact'),(670,756,'chase'),(405,780,'all')]:
        take=rows[(start-FIRST)*8:(end-FIRST)*8+1]
        t=np.array([a['frame']for a in take])
        def series(fn):
            return {name:[fn(a['limbs'][i]) for a in take]for i,name in enumerate(ORDER)}
        def z(names):
            return {name:[a[name][2]+24 for a in take]for name in names}
        sets=[('support',{'feet':[a['support']for a in take]}),('sole mm',series(lambda p:p['clearance_m']*1000)),
              ('slip mm',series(lambda p:p['slip_mm'])),('knee deg',series(lambda p:np.degrees(p['knee_rad']))),
              ('toe m/s',series(lambda p:np.linalg.norm(p['velocity_m_s']))),('m above -24',z(['hip','chest','estimated_com'])),
              ('m above -24',z(['head','tip']))]
        plot(out/f'legs_{name}.png','支持数・足底・関節・重心推定・頭鼻 ／ 脚の順は左後・左前・右後・右前',t,sets,[541,552,563,718.5,720,756])
    src=Donor()
    for i,n in enumerate(ORDER):
        f=STRIKE+((STARTS[i]-20)%26)/26*PERIOD
        stance=[a for a in rows if f<=a['frame']<f+DUTY[i]*PERIOD]
        active='hip'if i%2==0 else 'chest'
        extreme=min if i%2==0 else max
        pivot=extreme(stance,key=lambda a:a[active][2])
        values=[a[active][2]+24 for a in (stance[0],pivot,stance[-1])]
        cycle=rows[(STRIKE-FIRST)*8:(STRIKE-FIRST+int(PERIOD))*8]
        results[n]=dict(start=f,landmark=active,stance_z_m=values,extreme=pivot['frame'],
            fraction=(pivot['frame']-f)/(PERIOD*DUTY[i]),donor_duty=.5,retarget_duty=DUTY[i],
            swing_deg_source=np.degrees(np.ptp(src.angles[i])),swing_deg_result=np.degrees(np.ptp([v['limbs'][i]['knee_rad']for v in cycle])))
    results['real']=dict(candidate_period=20,individual_duty=None,head_delay=None,leg_side=None,ankle_angle=None,
                        caveat='脚同士と背景が重なり、位置の候補から関節屈曲・位相差を確定できない。')
    results['run']=dict(period=26,speed_estimate_mps=[3.932,3.961],world_min_support=2)
    results['transfer']=dict(period=22,speed_mps=SPEED,head_drive_delay_f=1.8,trunk_drive_delay_f=[1.2,1.58,1.96,2.34],
                              audit=read(MOTION/'load.json'))
    save(out/'comparison.json',results)
    print(json.dumps(results,ensure_ascii=False))

if __name__=='__main__':main()
