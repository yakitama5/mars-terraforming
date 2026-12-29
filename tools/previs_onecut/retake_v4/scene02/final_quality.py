"""本番解像度に合わせた光学、色、草に重なる細い柄と露光移動。"""
from preview_checks import *
from score import speed
from comparison import overlap,motion,decoded_sheets,triple,frame_focus,thrown
from verify_preview import verify_match


def bilinear(y,p):
    xx,yy=(p-.5).T
    x=np.floor(xx).astype(int)
    r=np.floor(yy).astype(int)
    assert (x>=0).all() and (x<y.shape[1]-1).all() and (r>=0).all() and (r<y.shape[0]-1).all()
    a,b=xx-x,yy-r
    return (1-a)*(1-b)*y[r,x]+a*(1-b)*y[r,x+1]+(1-a)*b*y[r+1,x]+a*b*y[r+1,x+1]


def shaft_profile(im,left,right,offset_scale=1):
    # 柄と同じ角度・サンプリング点で周囲の草のコントラストも測る。
    y=luma(im)
    d=right-left
    normal=np.array([-d[1],d[0]])/norm(d)*offset_scale
    line=left+d*np.linspace(0,1,101)[:,None]
    def sample(h):
        p=line+h*normal
        return bilinear(y,p)-(bilinear(y,p+normal*2.5)+bilinear(y,p-normal*2.5))*.5
    center=sample(0)
    control=np.stack([sample(x)for x in (-8,-5,5,8)])
    return dict(shaft=np.median(abs(center[10:77])),tip=np.median(center[78:97]),
                control=np.median(abs(control[:,10:77])),signed=center.tolist())


def shaft(take,poses):
    qa=take/'qa'
    preview=OUT/'preview02'
    logs=read(preview/'qa/decoded.json')
    report=[]
    for f in range(705,757):
        a,c,b=[poses[f+x]['B']['px']for x in (-.25,0,.25)]
        point=lambda row,key:np.array(row[key][:2])
        left,right=point(c,'butt'),point(c,'tip')
        travel={n:float(norm(point(a,n)-point(b,n)))for n in ('R_Hand','butt','grip','tip')}
        row=dict(f=f,blur_px=travel,span=norm(right-left))
        for label,src in [('source',captured(take,f,False)),('decoded',captured(take,f)),('preview',captured(preview,f))]:
            if label=='preview':assert hashlib.sha256(src.tobytes()).hexdigest()==logs[f-1]['rgb_sha256']
            k=np.array(src.size)/[1280,720]
            row[label]=shaft_profile(src,k*left,k*right)
            if label!='preview':row[label]['matched']=shaft_profile(src,left,right,1.5)
        report.append(row)
    save(qa/'shaft.json',dict(units='1280×720。露光両端間の移動。石突から穂先まで101点を輝度の双線形補間で採り、法線方向±2.5pxと比較。柄10〜76の絶対値中央値、先端78〜96の符号付中央値、±5/8pxに平行移動した対照線。matchedは幅1.5倍。草を含む。',samples=report))
    groups=lambda key:{tag:[r[tag][key]for r in report]for tag in ['source','decoded','preview']}
    plot(qa/'shaft.png','露光中の投影移動と柄・先端・周囲の輝度差。原画と復号は720p、試写は480pの画素幅。',[r['f']for r in report],[
         ('travel px',{k:[r['blur_px'][k]for r in report] for k in ('R_Hand','butt','grip','tip')}),
         ('length px',dict(span=[r['span']for r in report])),('shaft',groups('shaft')),('tip +',groups('tip')),('control',groups('control'))],
         [707.5,718.5,720,722,731,738.375,741.125,744.5,752,754,756])
    for start in range(705,757,8):
        for tag in ['hand','shaft']:
            if tag=='hand' and start>735:continue
            items=[]
            for f in range(start,min(start+8,757)):
                px=poses[f]['B']['px']
                center=px['R_Hand'][:2] if tag=='hand' else np.mean([px[n][:2]for n in ['tip','butt']],axis=0)
                w=356 if tag=='hand' else (652 if start<=721 else 396)
                items.append((f'F{f}  {tag}  2x',cut(captured(take,f),center,w,186)))
            montage(qa/f'follow_{tag}_{start}.png','離手と飛翔の連続復号画 ／ 時刻補間なし',items,w*2,372,2)
    for start in [731,747,752]:
        items=[]
        for f in range(start,start+5):
            px=poses[f]['B']['px']
            center=np.mean([px[n][:2]for n in ['tip','butt']],axis=0)
            for label,img in [('480p',captured(preview,f)),('720p PNG',captured(take,f,False)),('720p decoded',captured(take,f))]:
                k=np.array(img.size)/[1280,720]
                area=cut(img,k*center,round(252*k[0]),round(111*k[1]))
                score=report[f-705][{'480p':'preview','720p PNG':'source','720p decoded':'decoded'}[label]]
                items.append((f"F{f} {label}  shaft {score['shaft']:.1f}  tip {score['tip']:+.1f}",area))
        montage(qa/f'needle_{start}.png','草・岩に重なる槍 ／ 画面上の同じ範囲で、試写復号・本番原画・本番復号。',items,630,278,3)
    print('SHAFT',[(r['f'],r['decoded']['shaft'],r['decoded']['control'],r['decoded']['tip'])for r in report[-5:]],flush=True)


def picture(take):
    qa=take/'qa'
    preview=OUT/'preview02'
    check=read(preview/'qa/decoded.json')
    stream=read(qa/'decoded.json')
    prev=None
    steps=[]
    for f in range(1,757):
        p=captured(preview,f)
        assert hashlib.sha256(p.tobytes()).hexdigest()==check[f-1]['rgb_sha256']
        im=captured(take,f)
        assert hashlib.sha256(im.tobytes()).hexdigest()==stream[f-1]['rgb_sha256']
        y=luma(im.resize(p.size,Image.Resampling.LANCZOS))
        q=luma(p)
        err=y-q
        data=dict(f=f,mae=float(abs(err).mean()),signed=float(err.mean()),
            residual=None if prev is None else float(abs(err-prev).mean()))
        if f in (341,694):
            data['patches']={}
            for key,img in [('preview',p.resize(im.size,Image.Resampling.LANCZOS)),('source',captured(take,f,False)),('decoded',im)]:
                image_y=luma(img)
                data['patches'][key]={tag:float(image_y[mask].mean())for tag,mask in masks(f).items()}
        if f in range(211,221) or f in range(246,261) or f in range(337,355):
            original=luma(image(OLD,f))
            source=luma(captured(take,f,False))
            data.update(previous_mae=float(abs(source-original).mean()),bottom70=float(abs(source-original)[-70:].mean()),
                previous_decoded_mae=float(abs(luma(im)-original).mean()))
        steps.append(data)
        prev=err
    save(qa/'image_review.json',dict(units='試写・本番の復号比較は854×480に揃え、パッチとv3原画の差は1280×720。',frames=steps))
    for start,end in [(211,220),(246,260),(337,354)]:
        for f0 in range(start,end+1,6):
            data=[]
            for f in range(f0,min(end+1,f0+6)):
                data.extend([(f'v3   F{f}',image(OLD,f)),(f'PNG   F{f}',captured(take,f,False)),(f'decoded   F{f}',captured(take,f))])
            montage(qa/f'horizon_{f0}.png','山の初出と草原への降下 ／ v3原画・本番原画・本番復号。',data,512,288,3)
    dark=[]
    for start in range(549,565,4):
        panels=[]
        for f in range(start,start+4):
            samples=dict(f=f)
            for label,img in [('preview',captured(preview,f).resize((1280,720),Image.Resampling.LANCZOS)),
                              ('source',captured(take,f,False)),('decoded',captured(take,f))]:
                crop=img.crop((350,160,930,560))
                y=luma(crop)
                samples[label]=dict(mean=float(y.mean()),std=float(y.std()),black_pct=float((y<1).mean()*100),p5=float(np.quantile(y,.05)))
                panels.append((f'F{f}   {label}   Y {y.mean():.2f}',crop))
            dark.append(samples)
        montage(qa/f'dark_{start}.png','腹毛の暗部 ／ 試写拡大・本番原画・本番復号。輝度の補正なし。',panels,580,400,3)
    save(qa/'dark.json',dict(crop=[350,160,930,560],rows=dark))
    print('PICTURE',max(steps,key=lambda x:x['mae'])['f'],flush=True)


if __name__=='__main__':
    take=OUT/'final01'
    qa=take/'qa'
    poses=read(take/'camera.json')['rows']
    save(qa/'motion_eval.json',dict(rail=track(take,poses),cast=launch(take,poses),reference=digest(take/'camera.json')))
    by_frame={r['frame']:r for r in poses}
    verify_match(take,OUT/'shared06')
    actors(take,by_frame)
    shaft(take,by_frame)
    picture(take)
    overview(take)
    timed(take)
