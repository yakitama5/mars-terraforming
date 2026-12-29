"""章の途中で撮り直した原画へ移る瞬間を、復号した画の前後で照合する。"""
from readout import *
from plates import ranges


def contacts():
    """境は必ず受け側のコマ。前後の章をまたぐ接続は continuity.py で別に測る。"""
    rows=list(records())
    for a,b in zip(rows,rows[1:]):
        if a['scene']!=b['scene']:continue
        if a['shoot']!=b['shoot']:
            yield b['G'],'撮り直し開始' if b['shoot'] else '旧原画へ復帰'
        elif a['scene']==2 and b['frame']in (crosswind.START,crosswind.END+1):
            yield b['G'],'走路の横風'
        elif a['scene']==2 and a['frame']==sun.END:
            yield b['G'],'接続用のカメラから旧軌道へ'
        elif a['scene']==2 and starlight(2,a['frame'])==0 and starlight(2,b['frame'])>0:
            yield b['G'],'同時刻の星野二枚の露光配分を変更'
        elif a['scene']==6 and ranges(S6):
            start,end=ranges(S6)[-1][2:4]
            if b['frame'] in (start,end+1):yield b['G'],'月面カメラの原板切替'
        elif (a['emulsion']>0)!=(b['emulsion']>0):
            yield b['G'],'月面フィルムの開始' if b['emulsion'] else '月面フィルムの終了'


def residual(a,b):
    """現在の画素から一つ前の画素を探す。視野外は除き、隠れや飛砂は誤差に残す。"""
    h,w=b.shape
    f=cv2.calcOpticalFlowFarneback(b.astype('uint8'),a.astype('uint8'),None,.5,4,19,4,5,1.15,0)
    y,x=np.mgrid[0:h,0:w].astype('f')
    x+=f[:,:,0]
    y+=f[:,:,1]
    inside=(x>=0)&(x<w-1)&(y>=0)&(y<h-1)
    difference=b-cv2.remap(a,x,y,cv2.INTER_LINEAR)
    d=difference[inside]
    return dict(remaining=float(abs(d).mean()),bias=float(d.mean()),p95=float(np.percentile(abs(d),95)),
                coverage=float(inside.mean()))


def examine(folder,rows,g,title):
    line=rows[g-1]
    s,f=line['scene'],line['frame']
    dst=folder/'joins'/f's{s:02}-{f:03}'
    group=rows[g-10:g+8]
    assert len(group)==18 and group[9]['G']==g
    cells=[]
    data=[]
    prev=None
    for r in group:
        assert r['scene']==s
        G=r['G']
        bgr=picture(folder/f'decoded/{G:04}.png')
        assert digest(bgr[:,:,::-1].tobytes())==r['rgb_sha256']
        if g-6<=G<g+6:
            label=('受け   ' if G==g else '')+f"F{r['frame']:03}   G{G:04}   {timecode(G)}"
            cells.append((label,bgr))
        lum=y(bgr)
        patch=cv2.resize(lum,(480,270),interpolation=cv2.INTER_AREA)
        if prev is not None:
            data.append(dict(G=G,frame=r['frame'],mean=r['mean'],delta=r['delta'],
                             fine=float(cv2.Laplacian(lum,-1).std()),**residual(prev,patch)))
        prev=patch
    heading=f"0{s}   {title}    F{f-1} → {f}    G{g-1} → {g}"
    grid(dst/'view.png',heading,cells,3,625,'上2段が送り側の6コマ、下2段が受け側の6コマ。復号後の同じ映像を連続で抜粋。')
    col=lambda key:[r[key] for r in data]
    curves(dst/'light.png',heading,col('frame'),[
         ('平均輝度',{'復号':col('mean')}),
         ('高周波成分',{'輝度ラプラシアンの標準偏差':col('fine')}),
         ('前コマからの変化',{'平均絶対差':col('delta'),'動きの補償後':col('remaining')}),
         ('補償後の明暗',{'符号つき平均':col('bias')})],[f-8,f,f+8],
         '縦線の中央が受け側の最初のコマ。動きの補償は480×270で推定し、画面外を除く。遮蔽や粒子も変化量に含む。')
    others=[r['remaining'] for r in data if r['G']!=g]
    center=data[8]
    assert center['G']==g
    return dict(G=g,scene=s,frame=f,group=title,local_median=float(np.median(others)),
                transition=center['remaining'],reference_max=max(others),samples=data)


def approach(folder,rows,stage):
    """最終の復号列を、撮影時の足裏と草の測定コマに直接合わせて抜粋する。"""
    root=VAULT/'scene02'
    places=[root/S2,root/(PROXY[2]if stage=='B'else FULL2)]
    sources={}
    for name in ('foot.json','trajectory.json','mapping.json'):
        files=[house/name for house in places]
        values={str(file.relative_to(BASE)):sha(file)for file in files}
        assert len(set(values.values()))==1,values
        sources.update(values)
    measurement=read(places[-1]/'foot.json')
    assert measurement['sole']['frame']==grass.STRIKE and measurement['margin_m']==0
    frames=[]
    cells=[]
    for record in measurement['rows']:
        if record['frame']%1:continue
        f=int(record['frame'])
        g=global_frame(2,f)
        r=rows[g-1]
        assert r['G']==g and r['frame']==r['old_frame']==f
        image=picture(folder/f'decoded/{g:04}.png')
        assert digest(image[:,:,::-1].tobytes())==r['rgb_sha256']
        plants=record['layers']
        stems=sum(p['stems']for p in plants)
        fallen=sum(p['fallen']for p in plants)
        extra=sum(node['affected'] for node in record['nodes'] if node['pressure']>0.)
        assert not any(p['outside']for p in plants)
        if f<=grass.STRIKE:
            assert fallen==0 and extra==0 and all(p['weight']==p['peak_mm']==0 for p in plants)
            assert all(node['pressure']==0. for node in record['nodes'])
        frames.append(dict(G=g,F=f,stems=stems,fallen=fallen,outside=0,extra=extra,rgb=r['rgb_sha256'],
                           percentage=100.*fallen/stems))
        cells.append((f'F{f}   G{g}    {fallen:,} / {stems:,} 株    追加層 {extra} 株',image))
    assert [r['F']for r in frames]==list(range(grass.STRIKE-15,grass.STRIKE+2))
    assert frames[-1]['fallen']>0 and frames[-1]['extra']>0
    grid(folder/'approach.png','右前脚の接地直前    連続15コマ',cells[:15],3,660,
         '本編の復号像を原画の実測に照合。踏圧による倒伏を示す。風によるしなりや影の変化とは区別する。')
    grid(folder/'pressure.png','右前脚の初接地と圧入',cells[-6:],2,790,'最終段が接地のコマと1コマ後。追加の草5種も同じ測定時刻で確認。')
    save(folder/'approach.json',dict(sole=measurement['sole'],sources=sources,frames=frames))


def skyline(pictures):
    """槍の上、x=330〜853、y=0〜109の範囲。前後両方と違う画素の割合を求める。"""
    trial=np.asarray([fit(p,854)[:110,330:] for p in pictures],dtype='f')
    delta=abs(np.diff(trial,axis=0)).mean(-1)
    return (np.minimum(delta[:-1],delta[1:])>12).mean((1,2)).tolist()


def crosswind_check(folder,rows,stage):
    source=VAULT/'scene02'
    window=range(crosswind.START-1,crosswind.END+2)
    base=source/PROXY[2]
    trial=source/crosswind.TAKES[True]
    bookends=[]
    old,now,screen=[],[],[]
    for f in window:
        r=rows[global_frame(2,f)-1]
        fn=f'frames/{f:04}.png'
        before=read((base/fn).with_suffix('.json'))
        retaken=read((trial/fn).with_suffix('.json'))
        assert before['camera']==retaken['camera'] and before['actual_frame']==retaken['actual_frame']
        assert before['sha256']==sha(base/fn) and retaken['sha256']==sha(trial/fn)
        a,b=picture(base/fn),picture(trial/fn)
        img=picture(folder/f"decoded/{r['G']:04}.png")
        assert r['rgb_sha256']==digest(img[:,:,::-1].tobytes())
        old.append(a)
        now.append(b)
        screen.append(img)
        if f in (window[0],window[-1]):
            diff=cv2.absdiff(a,b)
            bookends.append(dict(F=f,mean=float(diff.mean()),maximum=int(diff.max())))
        elif stage=='B':
            assert retaken['sha256']==r['input_hash']
    scores=dict(initial=skyline(old),wind=skyline(now),display=skyline(screen))
    p=613-crosswind.START
    assert scores['wind'][p]<scores['initial'][p]*.1
    cells=[]
    for f in range(610,616):
        j=f-window[0]
        cells.append((f'変更前   F{f}',old[j]))
        cells.append((f"本編復号   F{f}  G{global_frame(2,f)}",screen[j]))
    # 854×480 と 1280×720 の両方を縦432pxに丸められる比較幅を選ぶ。
    width=768 if stage=='C' else 753
    grid(folder/'crosswind.png','投げ手の右肩から見た空と手前の草    連続6コマ',cells,2,width,
         '左は風を追加する前の試写。右は今回の本編、縦に時刻が進む。カメラと演技、被写界深度、シャッターは共通。')
    save(folder/'crosswind.json',dict(first=crosswind.START,last=crosswind.END,initial_size=[854,480],
         comparison='空と雲を含む上部で前後画との両方でRGB平均絶対差が12/255超の割合。範囲は854幅換算。',
         controls=bookends,scores=scores,measurement=sha(VAULT/'qa/daily/clean-chase/nearfield.json')))


def collect(stage,index):
    before(stage)
    assert stage in ('B','C')
    folder=book(stage,index)
    rows=read(folder/'frames.json')
    digest_frames=sha(folder/'frames.json')
    assert digest_frames==read(folder/'readout.json')['frames']
    approach(folder,rows,stage)
    crosswind_check(folder,rows,stage)
    report=[examine(folder,rows,g,title)for g,title in contacts()]
    save(folder/'joins.json',dict(source=digest_frames,script=sha(Path(__file__)),items=report))
    print('章内の原板切替',len(report),'周辺の最大値より動き補償後の差が大きい箇所',
          [r['G']for r in report if r['transition']>r['reference_max']],flush=True)


if __name__=='__main__':collect(*sys.argv[1:])
