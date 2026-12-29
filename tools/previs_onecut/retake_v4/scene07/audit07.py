"""審査用原画、全差分、再現に使う証跡を最後に通して確認する。"""
from inspect07 import *
from plan07 import SETS
from gate06 import film
import shutil
def lineage(folder):
    runs={}
    for file,key in [('survey/modules.json',None),('rig01/scripts.json',None),('waist01/inputs.json',None),('mirror01/inputs.json',None),('motion04/optical.json','code'),('contact02/flame.json','code'),('rim01/scripts.json',None)]:
        data=read(CACHE/file)
        src=data[key] if key else data
        remap={}
        for k,v in src.items():
            if sha(BASE/k)==v:continue
            old=CACHE/'motion03/original'/Path(k).name
            assert sha(old)==v
            remap[k]=version(old)
        runs[file]=dict(sha=sha(CACHE/file),sources=len(src),historic=remap)
    src=read(CACHE/'input.json')
    for k,v in {**src['source'],**src['code']}.items():assert sha(BASE/k)==v,k
    return runs
def validate(folder):
    h,d=verify()
    hist=lineage(folder)
    qa=folder/'qa'
    capture=read(qa/'capture.json')
    main={p['frame']:read((folder/k).with_suffix('.json'))for k,p in capture['frames'].items()if p['group']=='main'}
    expected={(g,n)for k,y in SETS.items()for g,frames in y for n in frames}
    actual={(p['group'],p['frame'])for p in capture['frames'].values()}
    assert expected==actual,(expected-actual,actual-expected)
    assert all(p['repeat_eval']for p in capture['frames'].values())
    trajectory=read(MOTION/'optical.json')['rows']
    traces={p['frame']:p for p in read(MOTION/'trace.json')['samples']}
    assert all(sha(folder/f)==sha(MOTION/f)for f in ['entry.json','membership.json','breathing.json','guard/channels.json'])
    proof=read(folder/'source.json')
    joint=read(CACHE/'rim01/loaded.json')
    assert joint['count']['camera']==257 and joint['count']['sensor']==33 and joint['rates']==h['actual_one_sided']
    assert proof['tracking']==h['lunar']['channels_sha256']
    crew=read(folder/'membership.json')
    assert len(crew['common'])==7 and not set(crew['common'])&set(crew['receiver'])and not {'Mars','Mars_atmosphere'}&set(crew['receiver'])
    jets={r['f']:r for r in read(CACHE/'contact02/flame.json')['rows']}
    for f in range(69,561):
        line=jets[f];n=f+40
        values=[1.+.036*math.sin(.546*n+j*2.12)+.027*math.sin(.293*n+j*2.791) for j in range(3)]
        assert max(abs(np.array(line['lights'])-19.*S**2*np.array(values)))<.0003
        assert max(abs(np.array(line['plumes'])[:,0]-.134*n-4.179*np.arange(3)))<.00001
    seen=[];lights={};law=[]
    for f,r in sorted(main.items()):
        q=r['state'];s=q['setting'];t=q['view']['camera']
        assert all(t[k]==traces[f][k]for k in t),f
        assert s['sensor']==[1280,720,100,1.,1.]and s['clamp']==[13,6]and s['seed']==0 and s['compositor']=='GPU'
        assert r['phase']==40+f and r['exposure']==[f-.25,f+.25]and q['sensor']['gain']==2**.29
        info=q['sensor']['film'];assert info['clock']==2675+f and (f<60 or info['mix']==0 and info['sigma']==.016)
        if f<=16:assert q['sensor']==read(PRIOR/'relocated/phase.json')['discrete'][str(360+f)]
        if f>=70:
            ship=q['vehicle'];assert ship['excluded']==0 and ship['secondary']==0 and ship['jets']['lit']and ship['jets']['lights']==3
            assert q['space']['planet']and q['space']['planet_reflection']and q['mask']==[True,True]
            assert q['title'][2]==(f<=458)
            assert s['rays'][:5]==[12,3,6,6,12]and abs(s['step'][0]-.422)<1.e-6 and s['step'][1]==1144
            assert all(not hidden and camera for hidden,camera in q['body'].values())
            levels=q['sources'];assert len(levels)==12
            assert q['advection']==jets[f]['plumes'] and jets[f]['lights']==[levels[f'Nozzle glow {j+1}'][0]for j in range(3)]
            # 外装灯の自然な点滅。発光入力にカメラ専用時計を掛けない。
            u=f+40;v=np.clip(abs((u%45)-23.)*.25,0,1)
            watts=22.*(1.-v**3*(10.-15.*v+6.*v*v))
            assert all(abs(level-(watts if 'strobe'in k else 2.47))<.00001 for k,level in q['navigation'].items())
            for j,(v,flux)in enumerate(q['advection']):assert abs(v-.134*u-4.179*j)<.00001
            lamp=str(capture['frames'][f'main/{f:04}.png']['sent'])
            lights[lamp]=lights.get(lamp,0)+1
        else:lights['[1]']=lights.get('[1]',0)+1
        if 203<=f<=214:
            a=y(get(folder,f));b=y(get(folder,f,'v3'));j,i=np.where(a>=250)
            mask=np.s_[:280,:700]
            region=([int(i.min()),int(j.min()),int(i.max()),int(j.max())]if len(i)else None)
            if region:assert i.max()<635 and j.max()<255
            law.append(dict(f=f,mean=a.mean(),current_white=float((a>=250).mean()),previous_white=float((b>=250).mean()),box=region,
                input=watts,roi_peak=a[mask].max(),prior_peak=b[mask].max()))
        seen.append([f,r['state_sha'],r['sha256']])
    assert np.all(np.diff([p['mean']for p in law])<0)
    sheet(qa/'strobe.png','銘板上の白灯｜左は本画、右は同じ機体時刻の旧作',[(f'{g}  {p["f"]}  {p["input"]:.3f}',get(folder,p['f'],g).crop((260,32,695,236)))for p in law for g in ['main','v3']],4,(412,194))
    results=read(qa/'source_comparison.json')
    whole={}
    for g in ['reverse','jump','full']:
        a=results['groups'][g]
        assert all(v['same_state']for v in a.values())
        whole[g]=dict(n=len(a),tile=max([r['tile20']['maximum'],int(k)]for k,r in a.items()),
                         mae=max([r['luma']['mae'],int(k)]for k,r in a.items()))
    c=read(qa/'image_main.json');assert len(c)==len(main)
    assert all(x['rgb_sha256']==hashlib.sha256(get(folder,x['f']).tobytes()).hexdigest()for x in c)
    assert len(set(r['sha256']for r in main.values()))==len(main)
    resumes=[p for p in (folder/'shoot07_local.log').read_text().splitlines()if p.startswith('VERIFIED RESUME')]
    inputs=signature(*[x for x in SRC7.iterdir()if x.suffix=='.py'],SRC7/'design.md',CACHE/'input.json')
    values=signature(*[x for x in qa.rglob('*')if x.is_file() and x.name!='validation.json'],CACHE/'alone01/qa/capture.json',CACHE/'contact02/qa/fabric.json',
              CACHE/'rim01/rim.json',CACHE/'rim01/loaded.json',MOTION/'limits.json',MOTION/'trace.json',MOTION/'optical.json',*sorted((MOTION/'qa').glob('*')))
    dump(qa/'validation.json',dict(verified_frames=len(actual),main=len(main),cases=len(actual)-len(main),clock=[F0,F0+560],
        raw=seen,jet_clock=len(jets),lights=lights,resumed=len(resumes),control=whole,source=inputs,evidence=values,older=hist,strobe=law,
        next_gate='Highの静止・動作審査。試写、本番、通し連結、監督採否は未実施。'))
    print(len(actual),len(main),len(resumes),lights,whole)
if __name__=='__main__':validate(CACHE/sys.argv[1])

