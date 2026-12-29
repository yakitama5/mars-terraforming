"""試写と本番の実撮影を、承認した投影・光路・月面と機体の時計に照合する。"""
from accept07 import *
from inspect07 import *
from gate06 import film
from stream06 import camdiff
from copy import deepcopy
BALANCE=CACHE/'balance01'
def dims(folder):return (854,480)if folder.name.startswith('preview')else (1280,720)
def previous(folder):return SIX if dims(folder)[1]==480 else PRIOR
def plane_hash(w,h,data):
    out=np.ones((h,w,4),'f');out[:,:,:3]=data
    return hashlib.sha256(out.tobytes()).hexdigest()
def canonical(state):
    s=deepcopy(state)
    for k in ['samples','minimum','threshold','sensor']:s['setting'].pop(k)
    for k in ['projection','pixel_aspect','sensor_height_mm','fov_y_rad','projection_error_rad']:s['view']['camera'].pop(k)
    for k in ['F','T']:s['sensor'].pop(k)
    for k in ['hash','std','horizontal','vertical']:s['sensor']['film'].pop(k)
    return s
def audit(folder):
    qa=folder/'qa'
    proxy=dims(folder)[1]==480
    w,h=dims(folder)
    approval=read(folder/'approval.json')
    assert approval['accept']['scene07_stills']==read(SRC7/'review.json')['stills'][-1]
    for key,digest in approval['inputs'].items():assert sha(BASE/key)==digest,key
    for key,digest in approval['reviews'].items():assert sha(BASE/key)==digest,key
    for name in ('guard/channels.json','entry.json','membership.json','breathing.json'):
        assert sha(folder/name)==sha(STILL/name)==sha(MOTION/name)
    src=read(folder/'source.json')
    approved=read(STILL/'source.json')
    assert src==dict(approved,profile='proxy'if proxy else 'native')
    if proxy:captures=check(folder)
    else:captures=read(qa/'capture.json')['frames']
    baseline=read(STILL/'qa/capture.json')['frames']
    axis={r['frame']:r for r in read(MOTION/'trace.json')['samples']}
    jets={q['f']:q for q in read(CACHE/'contact02/flame.json')['rows']}
    aspect=[1.,float(np.float32(9*w/(16*h)))]
    blank=plane_hash(w,h,0.);clear=plane_hash(w,h,1.)
    rows=[]
    fixed={};lights={};totals=[];matched=[]
    for f in range(561):
        key=f'frames/{f:04}.png'
        r=read((folder/key).with_suffix('.json')); c=captures[key]
        assert c['repeat_eval'] and c['mode']=='main'and r['frame']==f and c['frame']==f
        assert r['sha256']==sha(folder/key)==c['sha256']and r['state_sha']==c['state']
        assert r['phase']==40+f and r['G']==2675+f and r['exposure']==[f-.25,f+.25]
        q=r['state'];s=q['setting'];cam=q['view']['camera']
        assert s['sensor']==[w,h,100,*aspect]and cam['pixel_aspect']==aspect
        assert s['seed']==0 and not s['animated']and s['clamp']==[13,6]and s['compositor']=='GPU'
        assert s['rays']==([10,3,4,4,8,0]if f<=16 else [12,3,6,6,12,0])
        assert abs(s['step'][0]-.422)<1.e-6 and s['step'][1]==1144
        if proxy:
            sam,low,eps=(20,8,.042)if 17<=f<160 else(16,6,.044)
            assert s['samples']==sam and s['minimum']==low and abs(s['threshold']-eps)<1e-7
        errs=camdiff(cam,axis[f])
        assert cam['frame']==f and cam['global_time_s']==(2674+f)/30
        z=q['sensor'];assert z['F']==blank and z['T']==clear and z['identity']=={} and z['gain']==2**.29
        field,meta=film(360+f,w,h)
        assert z['film']==dict(meta,hash=plane_hash(w,h,field[:,:,None]))
        if f>=60:assert meta['mix']==0 and meta['coefficient']==0 and meta['sigma']==.016
        if f>=70:
            vehicle=q['vehicle']
            assert vehicle['excluded']==vehicle['secondary']==0 and vehicle['jets']['lit']and vehicle['jets']['lights']==3
            assert q['space']['planet']and q['space']['planet_reflection']and q['mask']==[True,True]
            assert all(not hidden and enabled for hidden,enabled in q['body'].values())
            assert q['title'][2]==(f<=458)and q['advection']==jets[f]['plumes']
            assert jets[f]['lights']==[q['sources'][f'Nozzle glow {j+1}'][0]for j in range(3)]
            fade=.5+.5*math.cos(math.pi*min(1,max(0,(f-533)/27.)))
            assert q['fade']==fade
            u=f+40;t=np.clip(abs((u%45)-23.)*.25,0.,1.)
            watts=22.*(1.-t**3*(10.-15.*t+6.*t*t))
            assert all(abs(v-(watts if 'strobe'in k else 2.47))<.00001 for k,v in q['navigation'].items())
        if f<=69:assert q['weight']==0.
        if f>=116:assert q['weight']==1.
        if f'main/{f:04}.png'in baseline:
            other=read(STILL/f'main/{f:04}.json')['state']
            a,b=canonical(q),canonical(other)
            assert a==b,(f,[k for k in a if a[k]!=b[k]])
            matched.append(f)
        name=str(c['sent']);lights[name]=lights.get(name,0)+1
        if f:totals.append(c['seconds'])
        rows.append(dict(f=f,G=r['G'],phase=r['phase'],camera=cam,errors=errs,weight=q['weight'],sun=q['sun'],fade=q['fade'],
                      film=meta,lamps=q.get('navigation'),jets=q.get('advection'),sources=q.get('sources'),level=s['samples'],sha=r['sha256'],state=c['state']))
    assert len(matched)==382 and len(set(row['sha']for row in rows))==561
    assert np.all(np.diff([r['weight']for r in rows[69:117]])>0.)
    for k,c in captures.items():
        f=c['frame']
        assert c['repeat_eval']
        if c['mode']=='main'and c['group']!='frames':
            assert c['state']==rows[f]['state']
            fixed[f]=pair20(get(folder,f,'frames'),get(folder,f,c['group']))
    if proxy:
        assert len(fixed)==28
        resume=[int(p.split()[-1])for p in (folder/'shoot07_local.log').read_text().splitlines()if p.startswith('VERIFIED RESUME frames ')]
        assert set(range(18))<=set(resume)
    else:resume=read(qa/'cache.json')['resume']
    dump(qa/'actual.json',rows)
    stat=dict(size=[w,h],capture=sha(qa/'capture.json'),actual=sha(qa/'actual.json'),matches=matched,known=sha(STILL/'qa/validation.json'),
              total=sum(totals),mean=np.mean(totals),median=np.median(totals),maximum=max(totals),lights=lights,resume=resume,repeated=fixed,
              errors={k:max(r['errors'][k]for r in rows)for k in rows[0]['errors']})
    dump(qa/'ledger.json',stat)
    print('VERIFIED',len(captures),len(matched),len(fixed),stat['errors'],stat['total'],stat['mean'],lights,flush=True)
if __name__=='__main__':audit(CACHE/sys.argv[1])
