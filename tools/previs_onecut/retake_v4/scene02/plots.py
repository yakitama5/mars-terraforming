"""軌道の空間図、素材入力を止めた対照、および手の離しの近接検査。"""
from score import *


def routes(take,rows):
    events=[535.75,541,554,578,590,642,694,720,735,756]
    im=Image.new('RGB',(1640,1610),BG)
    dr=ImageDraw.Draw(im)
    dr.text((24,15),'狩りの軌跡 ／ 世界平面、進行方向の断面、B骨盤に対する相対位置 ／ メートル、縦横同縮尺',fill=WHITE,font=JP)
    hues=dict(zip(('eye','A','B','C','mammoth','spear'),AX))
    for i,(key,color) in enumerate(hues.items()):
        dr.text((22+i*170,53),key,font=FONT,fill=color)
    for pane,(title,lo,hi) in enumerate([('世界 XY',515,756),('側面 D Z+24',515,756),('追走 B + R D',590,724),('横俯瞰 B + R D',720,756)]):
        path=[a for a in rows if lo<=a['frame']<=hi]
        loc={}
        for r in path:
            f=r['frame']
            group={'eye':r['position_m'],'mammoth':r['animal']['tripo::Spine_0']['p']}
            if f>=560:group.update({i:r[i]['points']['Pelvis']for i in 'ABC'})
            if f>=720:group['spear']=r['B']['points']['tip']
            for key,p in group.items():
                p=np.array(p)
                if pane==0:q=p[:2]
                if pane==1:q=[p@D,p[2]+24]
                if pane>1:
                    a=p-group['B']
                    q=[a@RIGHT,a@D]
                loc.setdefault(key,{})[f]=q
        values=np.array([p for v in loc.values()for p in v.values()])
        center=(values.max(axis=0)+values.min(axis=0))*.5
        unit=567/np.ptp(values,axis=0).max()
        x0,y0=12+(pane%2)*815,88+755*(pane//2)
        dr.text((x0+7,y0),f'{title}　 F{lo}–{hi}',font=JP,fill=WHITE)
        dr.rectangle((x0+70,y0+38,x0+788,y0+703),fill=INK)
        def uv(p):return tuple((np.array(p)-center)*np.array([unit,-unit])+[x0+426,y0+369])
        spacing=1 if unit>30 else 5 if unit>7 else 10
        for k in range(-120,121,spacing):
            x,y=uv((k,k))
            if x0+70<x<x0+788:
                dr.line((x,y0+38,x,y0+703),fill='#354657')
                dr.text((x-8,y0+710),str(k),font=SMALL,fill=WHITE)
            if y0+38<y<y0+703:
                dr.line((x0+70,y,x0+788,y),fill='#354657')
                dr.text((x0+22,y-8),str(k),font=SMALL,fill=WHITE)
        for key,lookup in loc.items():
            color=hues[key]
            dr.line([uv(q) for q in lookup.values()],fill=color,width=3)
            last=None
            for f in events:
                if f not in lookup:continue
                x,y=uv(lookup[f])
                dr.ellipse((x-4,y-4,x+4,y+4),fill=color)
                if key=='eye' and (last is None or math.dist(last,(x,y))>25):
                    dr.text((x+8,y-12),f'F{f:g}',font=SMALL,fill=WHITE,stroke_width=2,stroke_fill=BG)
                    last=x,y
    im.save(take/'qa/routes.png')


def fixed_test(take):
    donor=Donor()
    from copy import deepcopy
    hold=deepcopy(donor)
    # 走行の時間、ステップ長、接地補正を固定し、素材の全標本をF541の姿勢に差し替える。
    anchor=round(phase(541))
    hold.pos[:]=hold.pos[anchor].copy()
    for v in hold.angles:v[:]=v[anchor]
    for fields in hold.foot.values():
        for k in ['sole_center_m','min_y_m']:
            fields[k]=[fields[k][anchor]]*len(fields[k])
    def section(name):
        return [a for a in read(MOTION/name)if 541<=a['frame']<=563]
    rows=section('footprints.json')
    target=section('target.json')
    t=np.array([a['frame'] for a in rows])
    effects={}
    panels=[]
    for i,leg in enumerate(ORDER):
        chain=np.array([[a['limbs'][i][k]for k in ['shoulder','knee','ankle','foot']] for a in rows])
        lengths=norm(np.diff(chain,axis=1))
        A,B,C=lengths.mean(axis=0)
        def alternative(model):
            results=[]
            for f in t:
                u,k,reach,lift,toe,raw=model.limb(i,f)
                glide=model.offset(('humerus' if i%2 else 'femur')+'.'+leg[-1],k)[2]*(.57 if i%2 else .26)
                load=np.sin(np.pi*min(1,u/DUTY[i]))**2
                height=A+B+C-(.201 if i%2 else .163)+(.070 if i%2 else -.087)*load-lift
                c=((reach-glide-C*np.sin(toe))**2+(height-C*np.cos(toe))**2-A*A-B*B)/(2*A*B)
                bend=np.arccos(min(c,np.cos(np.deg2rad(8))))
                results.append([reach,lift,np.degrees(raw),np.degrees((1 if i%2 else -1)*(.78*bend+.22*abs(raw)))])
            return np.array(results)
        base,frozen=map(alternative,(donor,hold))
        observed=np.degrees([a['limbs'][i]['knee_rad']for a in rows])
        residual=np.max(np.abs(base[:,3]-observed))
        assert residual<.01,(leg,residual)
        effects[leg]=dict(max_reach_m=np.max(abs(base[:,0]-frozen[:,0])),max_lift_m=np.max(abs(base[:,1]-frozen[:,1])),
                          max_joint_deg=np.max(abs(base[:,3]-frozen[:,3])),audit_residual_deg=residual)
        panels.extend([(leg+' deg',{'raw':base[:,2],'baked':observed,'fixed k20':frozen[:,3]}),
                       ('m',{'reach':base[:,0],'fixed reach':frozen[:,0],'lift':base[:,1],'fixed lift':frozen[:,1]})])
    def body(key):
        return np.array([a['body'][key]for a in target])
    panels.append(('rad',{k:body(k)for k in ['tail','ear','roll']}))
    # 長毛は hunt.pelt が実際に使う torso 信号の3f遅れを取り、試算のみの hair 列とは区別。
    history={a['frame']:a['body']for a in read(MOTION/'target.json')}
    panels.append(('fur lag m',{k:[history[f-3][k]-history[f][k]for f in t] for k in ['hip','chest']}))
    fixed={'hip':[],'chest':[]}
    for a in target:
        loads=[g['load']for g in a['limbs']]
        fixed['hip'].append(-.158+1.68*hold.offset('pelvis',20)[1]-.042*(loads[0]+loads[2]))
        fixed['chest'].append(-.210+.65*hold.offset('scapula.L',20)[1]+.058*(loads[1]+loads[3]))
    panels.append(('offset m',{'hip':body('hip'),'fixed hip':fixed['hip'],'chest':body('chest'),'fixed chest':fixed['chest']}))
    for k,v in fixed.items():effects[k]=dict(max_input_offset_m=np.max(abs(body(k)-v)))
    plot(take/'qa/stop_input.png','素材を k20 で静止させた対照 ／ 同じ接地時間、地形、スケール、荷重補正。遊脚の前出と高さ、膝角、胴体の駆動差。',t,panels,[541,552,563])
    save(take/'qa/stop_input.json',effects)
    print(effects)


def release(take):
    records=[a[1]for a in read(take/'hands.json') if 717.75<=a[1]['f']<=723.875]
    g=[r['grip']['R']for r in records]
    t=np.array([r['f']for r in records])
    assert all((r['bands']['count']>0)==(f<720)for f,r in zip(t,g))
    plots=[('skin count',{'within band':[r['bands']['count']for r in g]}),
           ('error mm',{'hand goal':[r['mm']for r in g]}),
           ('overlap',{'shaft':[r['hits']for r in records],'other':[r['other_hunter']for r in records]})]
    plot(take/'qa/release.png','B 右掌の拘束点と柄の近接 ／ 露光区間 F719.75〜720.25、F720 で開放。',t,plots,[719.75,720,720.25])
    save(take/'qa/release.json',records)


def secondary(take):
    data=read(take/'clearance.json')
    t,*signals=np.array(data['fur']).T
    names=data['fur_names']
    panels=[]
    for i,j in [(0,2),(2,6)]:
        panels.append(('weight',{names[k]:np.clip(signals[k],-1,1)for k in range(i,j)}))
    plot(take/'qa/fur.png','長毛の駆動値 ／ 胸と腰の慣性、左右の前脚と後脚の変形キー。',t,panels,[541,552,563,718.5,720,756])
    t,m,index=np.array(data['samples']).T
    plot(take/'qa/ground.png','飛翔する槍の全頂点と地表の最小間隔 ／ F756.25 までが本編。以降は初接触を調べる外挿。',t,
        [('gap m',{'nearest':m,'terrain':np.zeros_like(m)})],[720,756.25,data['crossing']])
    assert min(m[t<=756.25])>0 and len(t)==313


if __name__=='__main__':
    take=OUT/sys.argv[1]
    routes(take,read(take/'camera.json')['rows'])
    fixed_test(take)
    release(take)
    secondary(take)
