"""前作と二つの光路を同時刻で照合し、実際の画面で運動と透過の切替を測る。"""
from stream06 import *
from analysis06 import exposure,one_sided,series,xyz,norm
from grade06 import hp,diff
from gate06 import transmission
def charts(take):
    qa=take/'qa'
    w,h=dims(take)
    folder=HOME/('optics480'if h==480 else 'optics720')
    assert sha(folder/'track.json')==sha(take/'track.json')
    assert sha(folder/'shift.json')==sha(take/'shift.json')
    assert sha(folder/'handles.json')==sha(take/'handles.json')
    atm=HOME/read(take/'camera.json')['smoke']
    assert sha(folder/'drift.json')==sha(atm/'drift.json')
    previous=predecessor(take)
    results={}
    for key,center,src in [('entry',0,LAST5/'qa/handles.json'),('exit',N,take/'handles.json')]:
        data=read(folder/(key+'.json'))
        patch=read(src)
        if center==0:assert read(P5/'outgoing.json')['post']==patch['post']
        assert not any(patch['post']['delta'].values())
        derivatives=one_sided(patch,data)
        exposure(qa,patch,key,patch['terminal'])
        trace={r['frame']:r for r in data['samples']}
        if center==0:
            for t in range(-14,1):
                old=read(previous/f'frames/{263+t:04}.json')['camera']
                assert not max(camdiff(old,trace[t]).values()),t
            for t in range(30):
                actual=read(atm/f'front/{t:04}.json')['state']['camera']
                assert not max(camdiff(actual,trace[t]).values()),t
        else:
            for t in range(361):
                actual=read(take/f'frames/{t:04}.json')['camera']
                assert not max(camdiff(actual,trace[t]).values()),t
        times=np.arange(-120,121)/8
        reps=[trace[f+center]for f in times]
        gradient=lambda x:np.gradient(x,1/240,axis=0,edge_order=2)
        p=series(reps,'position_m');v=series(reps,'velocity_world_m_s')
        omega=series(reps,'angular_velocity_world_rad_s')
        reference=np.array(reps[120]['camera_world'])@np.array([.27,.07,-3.28 if not center else -42.,1.])
        q=series(reps,'projection')@np.linalg.inv(series(reps,'camera_world'))@reference
        point=np.array([w,h])*(.5+np.array([.5,-.5])*q[:,:2]/q[:,3:4])
        speed=gradient(point)
        assert (norm(v)>0).all()and (norm(omega)>0).all()and ((v[1:]*v[:-1]).sum(1)>0).all()
        plot(qa/(key+'.png'),('入口　煙の移動光路'if not center else '出口　月面からバイザーへ')+'　実FCurveと実寸投影　前後15コマ',times,[
             ('m',xyz(p)),('m/s',xyz(v)),('m/s2',xyz(gradient(v))),
             ('rad/s',xyz(omega)),('rad/s2',xyz(gradient(omega))),
             ('FOV rad',{k:series(reps,'fov_'+k+'_rad')for k in 'xy'}),
             ('rad/s',{k:series(reps,'fov_'+k+'_rad_s')for k in 'xy'}),
             ('px/s',dict(x=speed[:,0],y=speed[:,1],total=norm(speed))),
             ('EV',dict(exposure=series(reps,'exposure_ev')))],[-.25,0,.25])
        results[key]=dict(camera=filehash(folder/(key+'.json')),handle_sha256=sha(src),actual=patch['post'],rates=derivatives,
                          exposure=read(qa/(key+'_exposure.json')),origin=reference.tolist(),projected=point.tolist(),velocity=speed.tolist(),
                          count=len(times),minimum=norm(v).min(),spin_minimum=norm(omega).min(),acceleration=gradient(v).tolist())
    dump(qa/'boundaries.json',results)
    print('VERIFIED tangible camera',w,h)
def filehash(path):return dict(path=version(path),sha256=sha(path))
def inputcheck(atm):
    second=beam(atm,14,False)
    for d in (atm,second):
        if not (d/'qa/capture.json').exists():capture(d)
    details=[]
    for t in range(30):
        a,b=beams=[atm,beam(atm,t,False)]
        p=read(a/f'front/{t:04}.json')
        base=read(a/f'screen/{t:04}.json')
        active=read(b/f'screen/{t:04}.json')
        pre=read(a/f'probe/{t:04}.check')
        assert pre==p['state']==base['state']==active['state']
        same=read(HOME/f'atmosphere01/probe/{t:04}.check')
        assert pre['objects']==same['objects']and pre['front']==same['front']
        camdiff(pre['camera'],same['camera'])
        F,T,L,input_record=source(a,t)
        with np.load(a/f'screen/{t:04}.npz')as x,np.load(b/f'screen/{t:04}.npz')as y:
            raw=y['T'];old=x['T'];mis=dist(y['F'][:,:,:3]-raw-y['front'])
        depth=pre['front']['actual_depth']
        ceiling=np.exp(-2.04*depth*(1.-np.array([.095,.073,.067])))
        details.append(dict(t=t,identity=input_record,raw=ranges(raw),T=ranges(T),front=ranges(F),over=int((raw>1.).sum()),
            ulp=float(np.max(raw-1.,initial=0.)/np.spacing(np.float32(1.))),negative=int((raw<0).sum()),bounds=ceiling.tolist(),
            beyond=int((T>ceiling).sum()),residual=mis,base=ranges(old),hf=[float(hp(v).std())for v in [old,raw,T]],
            cost=p['seconds']+active['seconds'],clock=pre['G']))
        assert mis['maximum']<.0001 and not details[-1]['beyond']
    if atm.name.startswith('proxy'):dump(atm/'qa/layers.json',details)
    print('VERIFIED layers',atm.name,max(r['ulp']for r in details),max(r['residual']['maximum']for r in details))
    return details
def blend(take):
    qa=take/'qa'
    atm=HOME/read(take/'camera.json')['smoke']
    f=predecessor(take)
    w,h=dims(take)
    current=lambda t:image(take,t,'frames')
    video=lambda t:image(take,t-1,'decoded')
    shrink=lambda im:im.resize((w,h),Image.Resampling.LANCZOS)
    zero=current(0)
    entries=[('A   Preview 5 f263',shrink(image(P5,263,'frames'))),('B   Final 5 f263',shrink(image(LAST5,263,'frames'))),
             ('C   S5 Final foreground',shrink(image(LAST5,263,'clamp/isolated'))),('D   Approved S6 t0',shrink(image(STILL,0))),
             ('E   S6 t0 foreground',image(atm,0,'front')),('F   S6 t0',zero)]
    report={k:pair(zero,a)for k,a in entries}
    pages(qa,'seam','G2315　同時刻　比較のみ　境界の先頭はG2316',entries,3,2,(538,303))
    pages(qa,'seam_difference','同時刻　S6 t0に対する8倍絶対差',[(k,diff(zero,a,8))for k,a in entries],3,2,(538,303))
    report.update(temporal=pair(zero,current(1)),actual=pair(image(f,263,'frames'),current(1)),decoded=pair(image(f,262,'decoded'),video(1)))
    dump(qa/'same_time.json',report)
    details=inputcheck(atm)
    layers=[]
    for t,r in enumerate(details):
        with np.load(take/f'frames/{t:04}.npz')as data:
            lunar=data['F'][:,:,:3]
            den=data['combined'][:,:,:3]
        front,T,halo,ids=source(atm,t)
        with np.load(atm/f'front/{t:04}.npz')as data:F=data['F'][:,:,:3]
        with np.load(beam(atm,t,False)/f'screen/{t:04}.npz')as data:raw=data['T']
        x=F+T*(lunar*GAIN)
        y0=(front+halo)+T*(den*GAIN)
        assert np.isfinite(x).all()and np.isfinite(y0).all()
        if t==29:
            assert (T==1.).all()and not F.any()and not halo.any()and np.array_equal(y0,den*GAIN)
            main=read(take/'frames/0029.json')
            lone=read(take/'lunar/0029.json')
            assert main['camera']==lone['camera']and main['body']==lone['body']
            assert all(main['optics'][k]==lone['optics'][k]for k in ['F','T','film','gain'])
        r.update(linear=ranges(x),display=ranges(y0),map_error=dist(y0-((front+halo)+raw*(den*GAIN))),sensor=dist(x-(y0-halo)),
                 frame_hf=hp(current(t)).std(),decoded_hf=hp(video(t)).std()if t else 0,
                 source=current(t).size,delta=pair(current(t),current(t-1))if t else None,retake=sha(take/f'frames/{t:04}.npz'))
        layers.extend([(f't{t}  F',image(atm,t,'front')),(f"T  {T.mean():.7f}",intensity(T)),('composite',current(t)),('decode'if t else 'same time',video(t)if t else zero)])
    pages(qa,'transfer','同一時刻の黒前景、解析透過、原画、復号　0だけは検査用',layers,4,4,(461,260))
    dump(qa/'transmission.json',details)
    plot(qa/'transmission.png','移動する煙と固定月面　透過窓の粒状性と明るさ',np.arange(30),[
        ('T',{k:[r['T'][k]for r in details]for k in ['min','mean','max']}),
        ('ULP',dict(raw=[r['ulp']for r in details])),('linear',dict(F=[r['front']['mean']for r in details],total=[r['display']['mean']for r in details])),
        ('T HF',{k:[r['hf'][i]for r in details]for i,k in enumerate(['baseline','used'])}),
        ('image HF',{k:[r[k]for r in details]for k in ['frame_hf','decoded_hf']})],[10,20,29])
    print('STEP seam',report['actual']['luma'],report['decoded']['luma'])
if __name__=='__main__':
    folder=HOME/sys.argv[1]
    audit(folder)
    encode(folder)
    edge(folder)
    charts(folder)
    blend(folder)
