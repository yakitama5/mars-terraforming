"""星図の継ぎ目と、星野が消える薄明中の同時刻原画の比率と差を追跡する。"""
from continuity import *


def measure(a):
    Y=a.astype('f')@np.array([.0722,.7152,.2126],'f')
    portion=round(Y.shape[1]*(248/1280))
    X=Y[:,:portion]
    return dict(laplacian_left=float(cv2.Laplacian(X,cv2.CV_32F).std()),
        laplacian_right=float(cv2.Laplacian(Y[:,-portion:],cv2.CV_32F).std()),
        sky_mean=float(X.mean()),sky_sd=float(X.std()),above80=int((X>=80).sum()))


def delta(x,y):
    d=cv2.absdiff(x,y)
    return dict(mae=float(d.mean()),max=int(d.max()),p999=float(np.percentile(d,99.9)))


def write(stage,index):
    folder=book(stage,index)
    stills=stage=='A'
    home=folder/'01'if stills else folder/'12'
    data=list(records())if stills else read(folder/'frames.json')
    frames=([*range(356,377),382,395,405,415,430,442,456,468,485,500,510,520,530,538,542,544,545,546,
             547,549,552,553,554,555,556,558,562,566,570,574,575,576,577,578,579,580]if stills else list(range(344,581)))
    items=[]
    transition=[]
    sky=[]
    for g in frames:
        row=data[g-1]
        s,f=row['scene'],row['frame']
        old=picture(previous(s,f))
        if stills:
            path=ingest(row,False)
            primary(path,s,f)
            im=same_camera(picture(path),s,f)
        else:
            path=folder/f'decoded/{g:04}.png'
            im=picture(path)
            if stage=='B':old=reduce_preview(old)
        meta=dict(G=g,frame=f,sha256=sha(path),old_weight=starlight(s,f),vs_v4=delta(im,old),**measure(im))
        if items and items[-1]['G']==g-1:
            meta.update(adjacent=delta(im,prior),adjacent_v4=delta(old,prior_old))
        if g in (359,360,361,362,372,373,374,375):
            sky.append((f'G{g}    σ {meta["laplacian_left"]:.4f}',im[:,:round(im.shape[1]*.26)]))
        if g in (545,554,570,576,577,578):
            transition.extend([(f'v4   G{g}',old),(f'v5   G{g}',im),(f'差分 ×12   G{g}   平均 {meta["vs_v4"]["mae"]:.4f}',
                             cv2.convertScaleAbs(cv2.absdiff(old,im),alpha=12))])
        items.append(meta)
        prior,prior_old=im,old
    grid(home/'milky.png','01 → 02   天の川   左端の原寸と輝度のラプラシアン',sky,4,sky[0][1].shape[1],
         'σ は画面左から幅19.375%の領域で計測。G361 から草原側の原板。G373 から元のカメラ。')
    grid(home/'twilight.png','02   夜明けの星野   原寸撮影から旧露光への移行',transition,3,510,
         '隣の時刻は混ぜず、元のカメラで撮った同時刻の2枚を使用。G578 以降は旧原画のまま。')
    rows={r['G']:r for r in items}
    tests=dict(steps={g:rows[g] for g in (360,361,362,372,373,554,555,576,577,578)})
    if stills:
        earlier=VAULT/'scene01/in01'
        source=picture(VAULT/'scene01/out03/frames/0360.png')
        base=picture(earlier/'frames/0000.png')
        new=picture(VAULT/'scene01'/SKY[2]/'frames/0000.png')
        tests.update(same_time=dict(frame=360,out=measure(source),before=measure(base),after=measure(new),
                       before_delta=delta(source,base),after_delta=delta(source,new)))
        # 星野のみを含む左右の帯を測る。中央の独立した火星の球面や消失点の面積積分は別途記録。
        for edge,region in [('left',slice(0,248)),('right',slice(-248,None))]:
            a=source[:,region]
            b=new[:,region]
            y=lambda image:film.luminance(image.astype('f'))
            tests['same_time'][edge]=dict(before=delta(a,base[:,region]),after=delta(a,b),
                y_before=float(abs(y(a)-y(base[:,region])).mean()),y_after=float(abs(y(a)-y(b)).mean()))
            assert tests['same_time'][edge]['y_after']<.025 and tests['same_time'][edge]['after']['max']<=1
        assert tests['same_time']['after_delta']['mae']<tests['same_time']['before_delta']['mae']
        assert abs(rows[361]['laplacian_left']/rows[360]['laplacian_left']-1)<.005
        assert rows[578]['vs_v4']['max']==0
        assert read(earlier/'rail.json')==read(VAULT/'scene01'/SKY[2]/'rail.json')
    t=[r['G']for r in items]
    curves(home/'skyline.png','01 → 02    星空から薄明への変化',np.asarray(t),
        [('輝度ラプラシアン   σ',{'左':[r['laplacian_left']for r in items],'右':[r['laplacian_right']for r in items]}),
         ('画面左の輝度',{'平均':[r['sky_mean']for r in items]}),
         ('旧露光との画素差  RGB',{'平均':[r['vs_v4']['mae']for r in items]})],
        [360,373,407,442,485,510,530,545,560,578],
        'G360→361 が境界。G373 は両方のアクションが元の時刻に復帰した最初のコマ。')
    save(home/'stars.json',dict(stage=stage,measurements=tests,rows=items))
    print('STARS',stage,len(items),[r['laplacian_left'] for r in items if 359<=r['G']<=362],rows[578]['adjacent'])


if __name__=='__main__':write(*sys.argv[1:])
