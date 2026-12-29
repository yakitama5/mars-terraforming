"""採用した差し替えの全露光を再照合し、試写版と納品用で同一フレームを使う。"""
from prepare import *
from edit_check import verify_edits
from pathlib import Path
import cut, gates, encode, watch, serialcheck
import subprocess
from collections import Counter
from fractions import Fraction

COMMIT=HOME/'selection.json'
SAFE=('breeze','inside','moon','drawing','bench','silver','walk','visor','aurora','plume','launch','sward','dusk')

def source_number(row):
    # 上昇の物理時計と原板ファイル名を対応させる。ステージ5の旋回は新規撮影。
    return row['G']+(cut.SHIFT if row['G']>cut.frame(5,50) else 0)

def stages(items):
    layers={}
    evidence={}
    names=[]
    for version in items:
        assert version.isidentifier() and version.startswith(SAFE)
        root=HOME/version
        stamp=sha(root/'light.json')
        compare=read(root/'compare.json')
        assert stamp==compare['proof'] and compare['kit']==nanokit.PIN
        report=SRC/'reviews'/f'{version}.md'
        assert f'CUT {version}: PASS |'in report.read_text()
        assert 'VERDICT: PASS 1 / 1'in report.read_text()
        record=read(root/'light.json')
        s=record['scene']
        evidence[version]=dict(s=s,take=record['take'],manifest=stamp,exam=sha(root/'compare.json'),review=sha(report))
        names.append(record['take'])
        series=record['captures']
        assert series and [r['G']for r in series]==list(range(series[0]['G'],series[-1]['G']+1))
        for r in series:
            g=r['G']
            assert g==number(s,r['frame']) and g not in layers,(g,version)
            layers[g]=(version,r)
    return layers,evidence

def freeze(items):
    assert not COMMIT.exists()
    layers,evidence=stages(items)
    seen={r['scene'] for v,r in layers.values()}
    assert seen.issuperset({2,3,4,5})
    assert all(g in layers for g in [number(2,481),number(2,675),number(3,177),number(4,277)])
    from director.launch import FIRST_NEW,LIMIT
    assert all(number(5,f)in layers for f in range(FIRST_NEW+cut.SHIFT,LIMIT+1+cut.SHIFT))
    wind=evidence[layers[number(2,481)][0]]['take']
    dump(COMMIT,dict(versions=items,first=sha(FIRST/'order.json'),amended=evidence,wind=wind,
           implementation=sha(Path(__file__)),times=sha(HOME/'times.json')))
    print('選定',len(layers),wind)

def selection():
    data=read(COMMIT)
    assert data['times']==sha(HOME/'times.json')
    assert sha(FIRST/'order.json')==data['first']
    layers,evidence=stages(data['versions'])
    assert evidence==data['amended']
    return layers

def exposure(clock,initial,layers):
    g=source_number(clock)
    p=initial[g-1]
    s,f=clock['scene'],clock['frame']
    assert p['G']==g and p['scene']==s and p['frame']==(f+cut.SHIFT if s==5 and f>50 else f)
    src=FIRST/f'plates/{g:04}.png'
    assert p['source']==sha(src)
    if g not in layers:
        info=dict(origin='C/01',source=p['source'],native=src,entry=g)
        assert sha(BASE/p['input'])==p['input_hash']
    else:
        take,r=layers[g]
        frame=HOME/take/f'after/{g:04}.png'
        assert r['source']==sha(frame) and r['scene']==s
        if 'exposure'in r:
            file=BASE/r['negative']
            assert r['exposure']['input_hash']==sha(file)
            assert r['exposure']['receipt']==sha(file.with_suffix('.json'))
            if take.startswith(('sward','dusk')):
                from director.valley import restore
                if r['exposure'].get('physical_frame'):
                    extra=r['exposure']
                else:
                    extra=r.get('overlap')
                if extra:
                    past=BASE/extra['input']
                    reference,record=restore(past.parent.parent,s,f)
                    assert past==reference
                    for key in ('receipt','recipe','input_hash','settings','physical_frame','shared'):
                        assert extra[key]==record[key]
        else:
            assert s==3 and p['source']==r['original']and sha(BASE/r['negative'])==r['source']
        if s==5: assert r['screen_G']==clock['G'] and r['screen_frame']==f
        info=dict(origin=take,source=r['source'],native=frame,entry=r['frame'])
    return dict(**clock,**info,original_G=g,original=p['source'],source_frame=p['frame'])

def validate(rows):
    q=verify_edits(rows,list(cut.LENGTHS),5,50,cut.SHIFT)
    assert tuple(q['transitions'])==cut.BOUNDARIES[1:-1]
    assert q['count']==cut.N and q['samples']==cut.N*1600 and q['ticks']==cut.N*512
    return q

def cast(root,proxy):
    layers=selection()
    initial=read(FIRST/'order.json')
    assert len(initial)==N
    plates=root/'plates'
    plates.mkdir(exist_ok=True,parents=True)
    def single(r):
        row=exposure(r,initial,layers)
        src=row['native']
        dest=plates/f"{r['G']:04}.png"
        row['native_hash']=row['source']
        if proxy:
            a=get(src)
            assert a.shape==(720,1280,3)
            write(dest,cv2.resize(a,(854,480),interpolation=cv2.INTER_AREA))
            row['source']=sha(dest)
        else:link(src,dest)
        return row
    with ThreadPoolExecutor(4)as pool:rows=list(pool.map(single,cut.reel()))
    q=validate(rows)
    dump(root/'order.json',rows)
    return dict(order=sha(root/'order.json'),stats=q,uses=dict(Counter(r['origin']for r in rows)),
                selection=sha(COMMIT),time=sha(HOME/'times.json'),source=sha(Path(__file__)),
                checks=sha(SRC/'director/edit_check.py'),encoder=sha(HERE/'encode.py'))

def expose(stage,idx):
    assert stage in ('B','C')
    before=gates.approvals(stage)
    dest=book(stage,idx)
    root=dest/'show'
    proxy=stage=='B'
    x=cast(root,proxy)
    receipt=root/'print.json'
    dump(receipt,dict(approvals=before,**x))
    if not proxy:
        latest=book('B',len(gates.history('B')))/'show'
        old=read(latest/'order.json')
        assert len(old)==cut.N
        for r,s in zip(old,read(root/'order.json'),strict=True):
            assert r['native_hash']==s['source'] and r['G']==s['G']and r['origin']==s['origin']
            assert r['native']==s['native']
    target=dest/(SHORT if proxy else SILENT.name)
    info=encode.render(root/'plates',1,cut.N,proxy,target)
    dump(dest/'encoded.json',dict(print=sha(receipt),file=target,**info))
    print('認証',target,info['sha256'],info['peak_mbit'],flush=True)

def watch_reel(stage,idx,mode='decode'):
    dest=book(stage,idx)
    root=dest/'show'
    info=read(dest/'encoded.json')
    movie=BASE/info['file']
    assert sha(movie)==info['sha256'] and sha(root/'print.json')==info['print']
    proof=read(root/'print.json')
    assert proof['approvals']==gates.approvals(stage)
    if mode=='timed':
        dump(root/'realtime.json',watch.timed(movie,cut.N))
        print('等速',stage,read(root/'realtime.json')['seconds'])
        return
    assert mode=='decode'
    rows=read(root/'order.json')
    assert validate(rows)==proof['stats']
    w,h=(854,480)if stage=='B'else (1280,720)
    watch.HEAD=cut.BOUNDARIES
    watch.AFTER=cut.LENGTHS
    watch.N=cut.N
    cv2.setNumThreads(2)
    excerpts=watch.yuv(root,movie,rows,w,h)
    watch.rgb(root,movie,rows,w,h)
    results=watch.diagnostics(root,rows)
    dump(root/'frames.json',rows)
    dump(root/'readout.json',dict(sha=sha(movie),report=sha(root/'frames.json'),source=sha(HERE/'watch.py'),
            unique=len(set(r['yuv']for r in rows)),excerpts=excerpts,**results))
    print('復号',stage,results['details']['psnr'],len(results['alerts']),flush=True)

def clocktest():
    rows=[dict(r,original_G=source_number(r),source=hashlib.sha256(str(r).encode()).hexdigest())for r in cut.reel()]
    print(validate(rows))
    for k in ['B','C']:print(k,cut.LENGTHS,cut.BOUNDARIES)

if __name__=='__main__':
    mode,*args=sys.argv[1:]
    if mode=='clock':clocktest()
    elif mode=='freeze':freeze(args)
    elif mode=='expose':expose(*args)
    elif mode=='watch':watch_reel(*args)
    else:raise ValueError(mode)
