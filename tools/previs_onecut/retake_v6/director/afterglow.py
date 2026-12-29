"""光量が前後の範囲から飛び出すコマと、高輝度が一色になる面積。数値だけで可否を決めない。"""
from prepare import *
from hot_patch import hot_patch
import watch,cut
from pulse_stats import pulse_stats
import burn_readout

# 画素の座標は720pの基準面、時間は短縮後の章内。計測は復号時の原寸で行う。
FIELDS=[
    ('orbit',48,105,[(374,517,468,123),(70,349,252,271),(973,300,296,288)]),
    ('apron',106,269,[(403,568,32,32),(418,569,32,32),(398,579,32,32),(286,588,521,119)]),
    ('crest',271,382,[(830,270,450,135),(870,327,60,44),(979,426,52,34),(830,270,450,378)]),
    ('upper',449,495,[(255,268,186,224),(437,300,371,392),(859,368,200,225)]),
    ('veil',550,603,[(160,100,960,520),(840,300,290,260),(474,290,360,400)])]

def assess(frame,out,clock):
    cv2.setNumThreads(2)
    out.mkdir(exist_ok=True,parents=True)
    samples={}
    peak={}
    for rec in clock:
        s,f,g=rec['scene'],rec['frame'],rec['G']
        pix=frame(g)
        y,x=pix.shape[:2]
        measure=dict(g=g,f=f,scene=s,**hot_patch(pix))
        samples[g]=measure
        for field in ('white','largest','warm','core_px'):
            if field not in peak.setdefault(s,{})or measure[field]>peak[s][field][field]:
                peak[s][field]=measure
    def load(a):
        return frame(cut.frame(5,a))
    report={}
    for name,start,end,boxes in FIELDS:
        levels=[]
        for f in range(start,end+1):
            img=load(f)
            sy,sx=img.shape[:2]
            luma=img.astype('f')@np.array([.0722,.7152,.2126],'f')
            def mean(i,j,w,h):
                return float(luma[round(j*sy/720):round((j+h)*sy/720),round(i*sx/1280):round((i+w)*sx/1280)].mean())
            levels.append([mean(*q)for q in boxes])
        checks=pulse_stats(np.arange(start,end+1),np.asarray(levels))
        strips=[]
        for k,(i,j,w,h)in enumerate(boxes):
            pick=checks[k]['top'][0]
            f=pick['t']
            a=max(0,min(i+w//2-240,800))
            b=max(0,min(j+h//2-125,470))
            strip=[]
            for t in (f-1,f,f+1):
                # 値の表示にだけ拡大版を使う。
                raw=cv2.resize(load(t),(1280,720),interpolation=cv2.INTER_LINEAR)
                patch=raw[b:b+250,a:a+480].copy()
                cv2.rectangle(patch,(i-a,j-b),(i-a+w-1,j-b+h-1),(110,221,231),1)
                cv2.putText(patch,f'F{t}  {levels[t-start][k]:.2f}',(8,23),
                            cv2.FONT_HERSHEY_SIMPLEX,.56,(199,255,255),1,cv2.LINE_AA)
                strip.append(patch)
            strips.append(np.hstack(strip))
        write(out/(name+'.png'),np.vstack(strips))
        report[name]=dict(start=start,end=end,boxes=boxes,levels=levels,changes=checks)
        print(name,[(round(k['max'],2),k['top'][0]['t'])for k in checks],flush=True)
    for s,r in peak.items():
        print(s,'白',round(r['white']['white'],6),'芯',r['core_px']['core_px'],'F',r['core_px']['f'],flush=True)
    return dict(height=y,width=x,regions=report,stats=list(samples.values()),peak=peak,
                images={p.name:sha(p) for p in out.glob('*.png')},
                sources={p.name:sha(p) for p in (Path(__file__),SRC/'director/hot_patch.py',HERE/'pulse_stats.py')})

def examine(stage,idx):
    root=book(stage,idx)
    path=root/'show'
    rec=read(root/'encoded.json')
    rows=read(path/'frames.json')
    assert len(rows)==cut.N and sha(BASE/rec['file'])==rec['sha256']
    def decode(g):
        img=get(path/f'decoded/{g:04}.png')
        assert watch.digest(img.tobytes())==rows[g-1]['rgb']
        return img
    dest=path/'photometry'
    result=assess(decode,dest,cut.reel())
    result['flames']=burn_readout.assess(decode)
    result['artifacts']=burn_readout.inspect_spots(decode,3)
    dump(dest/'result.json',dict(source=sha(path/'frames.json'),film=rec['sha256'],**result))
if __name__=='__main__':examine(*sys.argv[1:])
