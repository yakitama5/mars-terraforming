"""ポールの投影と打撃の身体運動の分離。両境界の実微分と露光内も別々に測る。"""
from proof06 import *
from stunt06 import *
from eject06 import Cloud,Ground,DST
from travel05 import marker,series,norm,xyz
from precision04 import one_sided
from exposure04 import check as exposure
import math
ATM=HOME/'atmosphere01'
def boundaries(qa,motion):
    output={}
    for label,center,src,info in [('entry',0,LAST5/'qa/handles.json',read(ATM/'drift.json')['edge']),('exit',360,motion/'handles.json',read(motion/'edge.json'))]:
        patch=read(src)
        assert not any(patch['post']['delta'].values())
        rates=one_sided(patch,info)
        exposure(qa,patch,label,patch['terminal'])
        data={r['frame']:r for r in info['samples']}
        rows=[data[i/8+center]for i in range(-120,121)]
        t=series(rows,'frame')-center
        x=series(rows,'position_m')
        v=series(rows,'velocity_world_m_s')
        w=series(rows,'angular_velocity_world_rad_s')
        gradient=lambda q:np.gradient(q,1/240,axis=0,edge_order=2)
        a=gradient(v);alpha=gradient(w)
        camera=np.array(data[center]['camera_world'])
        point=(camera@np.array([.27,.07,-3.28 if not center else -42.,1]))[:3]
        screen=marker(rows,point)
        speed=norm(gradient(screen))
        product=(v[1:]*v[:-1]).sum(axis=1)
        assert norm(v).min()>0 and norm(w).min()>0 and product.min()>0
        plot(qa/(label+'.png'),('入口　前作から動く煙と消光層'if not center else '出口　地球と旗から金面への寄り')+'　中心前後15f　実カメラ・画角・投影速度',t,[
            ('m',xyz(x)),('m/s',xyz(v)),('m/s2',xyz(a)),('rad/s',xyz(w)),('rad/s2',xyz(alpha)),
            ('rad',dict(horizontal=series(rows,'fov_x_rad'),vertical=series(rows,'fov_y_rad'))),
            ('rad/s',dict(horizontal=series(rows,'fov_x_rad_s'),vertical=series(rows,'fov_y_rad_s'))),
            ('px/s',dict(witness=speed)),('EV',dict(exposure=series(rows,'exposure_ev')))],[-.25,0,.25])
        output[label]=dict(derivatives=rates,exposure=read(qa/(label+'_exposure.json')),screen=screen.tolist(),point=point.tolist(),
            velocity=v.tolist(),acceleration=a.tolist(),spin=w.tolist(),angular_acceleration=alpha.tolist(),
            speed_min=norm(v).min(),spin_min=norm(w).min(),dot_min=product.min(),samples=len(rows),input=sha(src))
    dump(qa/'boundaries.json',output)
def timeline(folder):
    data=read(folder/'data.json')
    return data,{r['t']:r for r in data},{r['frame']:r for r in read(folder/'camera.json')}
def hull(p):
    def half(p):
        a=[]
        for m in p:
            while len(a)>1:
                b,c=a[-1]-a[-2],m-a[-1]
                if b[0]*c[1]-b[1]*c[0]>0:break
                a.pop()
            a.append(m)
        return a[:-1]
    q=p[np.argsort(p[:,0])]
    return np.array(half(q)+half(q[::-1]))
def support(folder,data):
    raw=np.load(folder/'body.npz')
    p=np.load(folder/'143.npy')
    outline=hull(p[p[:,2]<.01,:2])
    weights={'Hips':.29,'Spine':.07,'Spine2':.145,'Head':.085}
    for s in SIDES:
        for k,v in [('Arm',.027),('ForeArm',.019),('Hand',.012),('UpLeg',.047),('Leg',.034),('Foot',.026)]:weights[s+k]=v
    # 追加の生命維持装置を胸と反対側に置く。足の外形に対して静的重心を照合する近似。
    total=sum(weights.values())+.095
    series=[]
    for r in data:
        p=r['joints'];c=sum(np.asarray(p[k])*v for k,v in weights.items())
        pack=np.array(p['Spine2'])-.27*rz(body(r['t'])[4])[:,0]
        c=(c+.095*pack)/total
        a=outline;u=np.roll(a,-1,axis=0)-a;w=c[:2]-a
        margin=(u[:,0]*w[:,1]-u[:,1]*w[:,0])/norm(u)
        series.append([r['t'],*c,margin.min()])
    return dict(outline=outline.tolist(),rows=series,weights=weights,pack=.095)
def report(folder,qa):
    qa.mkdir(exist_ok=True)
    data,d,cam=timeline(folder)
    x=np.array([r['t']for r in data],float)
    def extent(y):
        y=np.array(y);return dict(min=float(y.min()),max=float(y.max()),when_min=float(x[y.argmin()]),when_max=float(x[y.argmax()]))
    summary={'checks':len(data),'camera':len(cam),'overlap':{k:extent([r['overlap'][k]for r in data])for k in data[0]['overlap']}}
    for s in SIDES:
        m=[r[s]for r in data]
        summary[s]=info={k:extent([a[k]for a in m])for k in ('hit','inside','boot_mm','sole_count')}
        info['angles']={k:extent([a['angles'][i]for a in m])for i,k in enumerate(('elbow','knee','wrist'))}
        info['length_mm']={k:extent([1000*a['length'][i]for a in m])for i,k in enumerate(('humerus','forearm','thigh','calf'))}
        mask=x<=release[s][0]
        wrists=np.array([a['wrist']for a in m])
        info['slip_mm']=norm(wrists[mask]-wrists[0]).max()*1000
        info['near']={k:ranges(np.array([a['support'][k]['gap_mm']for a in m])[mask])for k in m[0]['support']}
        info['floor_count']={k:extent([r['margin'][s+k]for r in data])for k in ('Elbow','Knee')}
        info['foot_motion_mm']=1000*norm(np.subtract([r['boot_center']for r in m],m[0]['boot_center'])).max()
        print(s,'contact',info['hit']['max'],info['inside']['max'],round(info['slip_mm'],5),{k:round(v['max'],3)for k,v in info['near'].items()},'boot',info['boot_mm'])
    summary['radio']={k:ranges(np.array([r['radio'][k]['gap_mm']for r in data if 208<=r['t']<=219]))for k in d[208]['radio']}
    summary['pad_gap_mm']=ranges(np.array([r['seat']['gap_mm']for r in data if 208<=r['t']<=219]))
    print('STEP dial actual',summary['pad_gap_mm'])
    summary['radio_hit']=sum(r.get('control_hit',0)for r in data)
    print('STEP radio',summary['radio']['Index'],summary['radio_hit'],{k:v['max']for k,v in summary['overlap'].items()if v['max']})
    dump(qa/'core.json',summary)
    return summary
def diagrams(folder,qa):
    data,d,cam=timeline(folder)
    t=np.arange(87,158.01,.125)
    reps=[d[f]for f in t];c=[cam[f]for f in t]
    frames={k:np.array([r['joints'][k]for r in reps])for k in reps[0]['joints']}
    summary={}
    for s in SIDES:
        a=frames[s+'Hand'];peak=np.where(t==124)[0][0]
        points=marker(c,a[peak]*S)
        actual=np.array([r['pixel'][s+'Hand']for r in reps])
        travel=actual-points
        summary[s]=dict(start=124,end=143,isolated=travel[t==143].ravel().tolist(),camera_only=(points[t==143]-points[peak]).ravel().tolist(),
               total=(actual[t==143]-actual[peak]).ravel().tolist(),correction=travel.tolist(),all=actual.tolist())
    sumz=lambda *args:{k:frames[k][:,2]for k in args}
    events=[94,98,124,140,143,149,153]
    plot(qa/'weight.png','押し込みの二段階　骨盤・肩・両手・膝と地表　94fから143f',t,[
        ('m',sumz('LeftHand','RightHand','Hips','Spine2')),('m',sumz('LeftArm','RightArm','LeftLeg','RightLeg')),
        ('mm',dict(tip=[r['shaft'][2]*1000 for r in reps])),
        ('deg',{s+k:[r[s]['angles'][i]for r in reps]for s in SIDES for i,k in enumerate(('elbow','knee','wrist'))})],events)
    mask=t>=120
    plot(qa/'press.png','同じ画面での圧入　124f姿勢を保持してカメラのみ動いた場合との差',t[mask],[
         ('px y',{k:[r['pixel'][k][1]for r in reps if r['t']>=120]for k in ('LeftHand','RightHand','root','Head','LeftLeg','RightLeg')}),
         ('delta px',{s:np.asarray(summary[s]['correction'])[mask,1]for s in SIDES}),
         ('mm',{s:1000*(frames[s+'Hand'][mask,2]-d[124]['joints'][s+'Hand'][2])for s in SIDES}),
         ('deg',{s:[r[s]['angles'][0]for r in reps if r['t']>=120]for s in SIDES})],events)
    dump(qa/'press.json',dict(t=t.tolist(),**summary))
    held=support(folder,data)
    dump(qa/'support.json',held)
    t,x,y,z,g=np.array(held['rows']).T
    print('VERIFIED support',g.min(),summary[L]['isolated'],summary[R]['isolated'])
    plot(qa/'support.png','両足接地と支持多角形の余裕　背嚢込みの重心概算　竿反力は鉛直上向き',t,[
       ('m',dict(com_x=x,com_y=y,com_z=z)),('mm',dict(margin=g*1000)),
       ('mm',{s:[r[s]['boot_mm']for r in data]for s in SIDES}),
       ('deg',{s:[r[s]['angles'][2]for r in data]for s in SIDES}),
       ('mm',{s+k:[1000*r['margin'][s+k]for r in data]for s in SIDES for k in ['Elbow','Knee']})],[94,124,143,153,169,208,219,266,360])
    groups=['Thumb','Index','Middle','Ring','Pinky','Palm']
    t=np.arange(151,186.01,.125)
    plot(qa/'open.png','右手の指先と親指、次に上手を離す　全辺の最近候補から竿実メッシュまで',t,[
         (s+' mm',{k:[d[f][s]['support'][k]['gap_mm']for f in t]for k in groups})for s in (R,L)],[153,164,169,181])
    t=np.arange(194,230.01,.125)
    plot(qa/'radio.png','胸部への指腹の接近・保持と撤収　原メッシュの操作部までの表面距離',t,[
         ('mm',{k:[d[f]['radio'][k]['gap_mm']for f in t]for k in groups}),
         ('mm',{k:[min(3.,d[f]['radio'][k]['gap_mm'])for f in t]for k in ['Index','Thumb','Palm']}),
         ('px',{a:[d[f]['radio']['Index']['pixel'][i]for f in t]for i,a in enumerate(('x','y'))}),
         ('deg',{'wrist':[d[f][R]['angles'][2]for f in t],'elbow':[d[f][R]['angles'][0]for f in t]})],[204,208,219,221])
    t=np.arange(0,376.01,.125)
    c=[cam[f]for f in t]
    plot(qa/'travel.png','月面の固定から引きと再接近　拡大座標を14.5で割った局所m',t,[
       ('m',xyz(series(c,'position_m')/S)),('m/s',xyz(series(c,'velocity_world_m_s')/S)),
       ('rad/s',xyz(series(c,'angular_velocity_world_rad_s'))),('mm',dict(lens=series(c,'lens_mm'))),
       ('local',dict(fstop=series(c,'fstop')*S,focus=series(c,'focus_m')/S))],[94.25,121,143,208,266,288,360])
    boundaries(qa,folder)
if __name__=='__main__':
    root=HOME/sys.argv[1];qa=root/'qa'
    report(root,qa)
    if 'full'in sys.argv:diagrams(root,qa)
