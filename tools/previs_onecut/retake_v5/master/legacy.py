"""同じ原画を保ったコマについて、v4・v5それぞれの配布ファイルの圧縮誤差を調べる。"""
from readout import *
from plates import intervals

AREA=1280*720
CHANNELS=('Y','Cb','Cr')


def errors(src,pic,area=AREA):
    """原画の4:2:0変換後を基準に各面の誤差の二乗平均平方根を返す。"""
    assert area%4==0 and len(src)==len(pic)==3*area//2
    bounds=(0,area,5*area//4,3*area//2)
    ref,cur=(np.frombuffer(im,dtype=np.uint8)for im in (src,pic))
    return {name:cv2.norm(ref[a:b],cur[a:b],cv2.NORM_L2)/((b-a)**.5)
            for name,a,b in zip(CHANNELS,bounds,bounds[1:])}


def converted_frames(command,n):
    with subprocess.Popen(command,stdout=subprocess.PIPE)as proc:
        try:
            for _ in range(n):
                buf=proc.stdout.read(3*AREA//2)
                assert len(buf)==3*AREA//2
                yield buf
            assert not proc.stdout.read(1) and proc.wait()==0
        finally:
            if proc.poll() is None:proc.kill()


def stats(seq):
    out={}
    for key in (*CHANNELS,'luma_mae'):
        x,y=np.array([(r['v4'][key],r['v5'][key])for r in seq]).T
        out[key]=dict(v4=float(x.mean()),v5=float(y.mean()),
            max_increase=float((y-x).max()),higher=[r['G']for r in seq if r['v5'][key]>r['v4'][key]])
    return out


def chart(wd,seq):
    a,b=seq[0]['G'],seq[-1]['G']
    frames=[r['G']for r in seq]
    assert frames==list(range(a,b+1))
    curves(wd/f'preserved/{a:04}-{b:04}.png',f"Scene {seq[0]['scene']}　 原画に対する復号誤差    G{a}〜{b}",frames,
           [(title,{name:[r[name][key]for r in seq]for name in ['v4','v5']})
            for title,key in zip(['輝度  Y','青色差  Cb','赤色差  Cr','表示時の輝度  MAE'],[*CHANNELS,'luma_mae'])],
           range(a,b+1,max(1,len(seq)//10)),
           '上3段は4:2:0原信号に対する成分ごとのRMSE。下段は復号RGBから求めた輝度と原画の平均絶対差。単位は8 bit。')


def emulsion(wd,frames):
    active=[r for r in frames if r['emulsion']>0]
    first,last=active[0]['k'],active[-1]['k']
    roll=frames[first-1:last+2]
    assert [r['G'] for r in active]==list(range(first+1,last+2))
    for r in roll:assert r['emulsion']==film.opacity(film.clock(r['scene'],r['frame']))
    alpha=[r['emulsion']for r in roll]
    assert alpha[0]==alpha[-1]==0. and max(alpha)==1.
    pivot=alpha.index(1.)
    assert min(np.diff(alpha[:pivot+1]))>=0 and max(np.diff(alpha[pivot:]))<=0
    for r in (roll[0],roll[-1]):
        assert r['input_hash']==r['source']==reference()[int(r['old_G'])-1]['source']
    selected=[r for r in roll if 'grain'in r]
    x=[r['G'] for r in selected]
    sd=[r['grain']['sd'] for r in selected]
    echo=[r['grain']['sd']*r['grain']['retention'] for r in selected]
    peak=[r for r in selected if r['emulsion']==1]
    assert len(peak)>0
    vals=[r['grain']['retention'] for r in peak]
    ticks=[global_frame(5,260),global_frame(6,24),global_frame(6,94),global_frame(6,143),
           global_frame(6,212),global_frame(6,275),global_frame(6,318),global_frame(7,1),global_frame(7,27)]
    curves(wd/'preserved/meter.png','月面のフィルム粒子　　煙幕から金面への寄りまで',x,
        [('適用の割合',{'フィルター強度':[r['emulsion']for r in selected]}),
         ('粒状の強さ　8 bit',{'原画の標準偏差':sd,'復号像に残った同じ成分':echo}),
         ('復号後の残差　8 bit',{'標準偏差':[r['grain']['residual']for r in selected]})],ticks,
        '元のシーンの明暗と光学効果を差し引いた、中間調の平坦部。強度19%以上かつ測定できる面積があるコマを抽出。')
    result=dict(first=first+1,last=last+1,amount=alpha,from_G=roll[0]['G'],scores=x,amplitude=sd,
                correlated=echo,full=dict(n=len(vals),minimum=min(vals),mean=float(np.mean(vals)),maximum=max(vals)))
    save(wd/'preserved/film.json',result)
    print('粒状の強さ',result['full'])


def check(stage,index):
    assert stage=='C'
    before(stage)
    wd=book(stage,index)
    info=read(wd/'readout.json')
    movie=wd/SILENT.name
    assert sha(movie)==info['movie'] and sha(ORIGINAL)==ORIGINAL_SHA
    assert sha(wd/'frames.json')==info['frames']
    frames=read(wd/'frames.json')
    n=sum(LENGTHS)
    assert len(frames)==n
    cmd=[*VIDEO,*converted(wd,0,n,False),'-an','-threads:v','2','-f','rawvideo','-']
    # 左は従来のマスターそのもの。複写区間の原画・H.264スライス・復号値は全て一致させる。
    old=iter(zip(reference(),blocks(ORIGINAL,'yuv420p',1280,720,sum(BEFORE)),strict=True))
    current=blocks(movie,'yuv420p',1280,720,n)
    same=[]
    measured=[]
    runs=[]
    for row,raw,plate in zip(frames,current,converted_frames(cmd,n),strict=True):
        assert digest(raw)==row['yuv_sha256']
        if row['shoot'] or row['emulsion']:continue
        g=row['G']
        k=row['old_G']
        assert k==int(k)
        while True:
            ref,was=next(old)
            assert digest(was)==ref['yuv_sha256']
            if ref['G']>=k:break
        assert ref['G']==k and ref['source']==row['source']==sha(wd/f'plates/{g:04}.png')
        if row.get('copied'):
            assert was==raw and row['rgb_sha256']==ref['rgb_sha256']
            same.append(g)
            continue
        item=dict(scene=row['scene'],G=g,old_G=k,source=row['source'],signal=digest(plate),
                  v4=dict(**errors(plate,was),luma_mae=ref['mae']),v5=dict(**errors(plate,raw),luma_mae=row['mae']))
        if not runs or g!=runs[-1][-1]['G']+1 or row['scene']!=runs[-1][-1]['scene']:runs.append([])
        runs[-1].append(item)
        measured.append(item)
    assert next(old,None) is None
    assert len(same)==read(wd/'stream.json')['copied']
    assert len(same)+len(measured)==sum(not r['shoot'] and not r['emulsion'] for r in records())
    for run in runs:chart(wd,run)
    emulsion(wd,frames)
    result=stats(measured)
    save(wd/'preserved.json',dict(script=sha(Path(__file__)),base=ORIGINAL_SHA,movie=info['movie'],command=cmd,
         copied=len(same),identical=intervals(same),reencoded=len(measured),summary=result,frames=measured,
         ranges={intervals([r['G']for r in run]):stats(run)for run in runs}))
    for key,r in result.items():
        print('旧原画',key,len(measured),r['v4'],r['v5'],'誤差増',len(r['higher']),r['higher'][:5])


if __name__=='__main__':check(*sys.argv[1:])
