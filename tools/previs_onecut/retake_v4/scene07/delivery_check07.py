"""本番と試写を実投影ごとに照合。標本切替、IDR、全光路コスト、旧題字の残留を別記する。"""
from screen07 import *
from native07 import PRE
from collections import Counter

def compare_proxy(folder):
    prev=read(PRE/'qa/decoded.json')
    cur=read(folder/'qa/decoded.json')
    rows=[]
    for f in range(1,561):
        data={};errs=[];states=[]
        for src,ledger in [(folder,cur),(PRE,prev)]:
            r=read(src/f'frames/{f:04}.json')
            assert r['G']==2675+f and ledger[f-1]['frame']==f and ledger[f-1]['source']==r['sha256']
            assert ledger[f-1]['png']==sha(src/f'decoded/{f-1:04}.png')
            states.append(r['state'])
        assert canonical(states[0])==canonical(states[1]),f
        errors=camdiff(*[s['view']['camera']for s in states])
        for group in ['frames','decoded']:
            current=zoom(get(folder,f,group),(854,480));test=get(PRE,f,group)
            diff=y(current)-y(test)
            data[group]=dict(bias=diff.mean(),mae=abs(diff).mean(),patch=peak(tile(diff)))
        rows.append(dict(f=f,states_match=True,errors=errors,**data))
    qa=folder/'qa'
    dump(qa/'proxy_vs_native.json',rows)
    plot(qa/'proxy_vs_native.png','本番を試写の画素数にLanczos縮小｜本番と試写の差、撮影状態は個別に照合',np.arange(1,561),
       [(name,{group:[r[group][name]for r in rows]for group in ('frames','decoded')})for name in ('bias','mae')]+[
         ('tile',{group:[r[group]['patch']['maximum']for r in rows]for group in ('frames','decoded')})],[16,69,116,160,206,250,301,451,533])
    return {g:dict(mean=np.mean([r[g]['mae']for r in rows]),maximum=max([p[g]['mae'],p['f']]for p in rows),
              bias=max([abs(p[g]['bias']),p['f']]for p in rows),tile=max([p[g]['patch']['maximum'],p['f']]for p in rows))for g in ('frames','decoded')}

def comparisons(folder):
    qa=folder/'qa';data={};panels=[];visor=[]
    centers={r['frame']:r for r in read(MOTION/'optical.json')['rows']}
    verified=read(STILL/'qa/capture.json')['frames']
    for f,group in [(16,'high'),(17,'low'),(159,'low'),(160,'high'),(250,'low')]:
        other=verified[f'{group}/{f:04}.png']
        control=read(STILL/f'{group}/{f:04}.json')
        current=read(folder/f'frames/{f:04}.json')
        assert other['sha256']==sha(STILL/f'{group}/{f:04}.png') and other['json']==sha(STILL/f'{group}/{f:04}.json')
        assert canonical(control['state'])==canonical(current['state'])
        original=get(folder,f,'frames');alt=get(STILL,f,group);actual=get(folder,f,'decoded')
        src=y(original);diff=src-y(alt)
        p=peak(tile(diff));x0,j0=scaled_center((p['x'],p['row']),original.size)
        rect=(x0,j0,x0+320,j0+184)
        label=f'{f}  {current["samples"]} vs {control["samples"]}'
        panels.extend([(f'{label}  {name}',img.crop(rect))for name,img in [('main',original),('check',alt),('decoded',actual)]])
        record=dict(main=current['samples'],control=control['samples'],delta=p,bias=diff.mean(),mae=abs(diff).mean(),source=other['sha256'])
        if f in (159,160):
            opt=centers[f];r=opt['lens']*1280/(36*opt['sight_m']);u,v=np.mgrid[-1:1:149j,-1:1:149j]
            keep=u*u+v*v<=1;center=np.asarray(opt['center'])*[1280,720]
            xy=center+np.c_[v[keep]*.09,u[keep]*.075]*r;cx,cy=center
            crop=tuple(map(round,(cx-.22*r,cy-.18*r,cx+.22*r,cy+.18*r)))
            record['visor']={}
            for key,img in [('36',original if f==160 else alt),('72',original if f==159 else alt),('decoded',actual)]:
                m=patch(y(img),xy).mean()
                record['visor'][key]=m
                visor.append((f'f{f}   {key}   Y {m:.3f}',img.crop(crop)))
        data[f]=record
    sheet(qa/'sample_control.png','別標本で差が最大の区画｜本番原画、対照、本番復号',panels,3,(480,276))
    sheet(qa/'visor_native.png','同じ金面の移動領域｜36標本、72標本、本番復号',visor,3,(480,392))
    return data

def run(folder):
    qa=folder/'qa'
    check=read(qa/'cache.json');summary={}
    for p in check['samples']:
        f=p['f']
        v=read(folder/f'frames/{f:04}.json')['state']['setting']
        assert v['samples']==p['samples']==(36 if f<=16 else 72 if f<160 else 36 if f<250 else 40)
        assert p['passes']==(2 if 70<=f<=115 else 1)
        start=next(i for i in [250,160,116,70,17,1]if f>=i)
        row=summary.setdefault(start,dict(setting=v,passes=0,seconds=0.,n=0,origins=Counter()))
        assert row['setting']==v
        row['passes']+=p['passes'];row['seconds']+=p['seconds'];row['n']+=1;row['origins'][p['origin']]+=1
    assert check['passes']==606
    for r in summary.values():r['mean']=r['seconds']/r['n']
    checks=comparisons(folder)
    proxy=compare_proxy(folder)
    signals=read(qa/'sensitivity.json')
    measurements=[]
    for row in read(qa/'key_change.json'):
        f=row['f'];s=signals[15+f];assert s['f']==f
        measurements.append(dict(f=f,kind=row['kind'],r1=s['fixed'],r2=s['dynamic'],hf=s['decoded']['hf'],loss=row['loss'],
                 source=s['frames']['fixed']['component'],decoded=s['decoded']['fixed']['component']))
    assert read(qa/'keys.json')['key']==[1,451]
    screen=read(qa/'screen.json');idrs={p['f']:p for p in measurements}
    for f in (1,451):
        assert idrs[f]['kind']=='I'
    boundary=read(qa/'edge.json')
    for r in boundary['rows']:
        source=folder if r['scene']==7 else PRIOR
        original=read(source/'qa/decoded.json')[r['frame']-1]
        assert r['input_yuv']==original['md5']and r['rgb_sha256']==original['rgb_sha256']
    tail=[(r['f'],r['decoded']['mean'],r['decoded']['rgb_max'])for r in screen[-28:]]
    assert all(a[1]>b[1]for a,b in zip(tail,tail[1:]))
    dump(qa/'delivery_check.json',dict(cuts=summary,comparison=checks,previous=proxy,IDR=measurements,tail=tail,
          alignment=signature(PRE/'movie.json',PRE/'qa/decoded.json',PRE/'qa/validation.json',STILL/'qa/capture.json',qa/'proxy_vs_native.json')))
    print('VERIFIED native',proxy,tail[-2:])
if __name__=='__main__':run(CACHE/sys.argv[1])
