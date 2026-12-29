"""同一露光で積分を変えた対照。前後の軽い差分と局所的な光量差を区別する。"""
from match import *
from texture_compare import analyze,_self_test
from converge import CROPS

def compare(ref,take):
    _self_test()
    a,b=(OUT/'scene05'/n for n in (ref,take))
    report={}
    pairs=[]
    for q in sorted((b/'frames').glob('*.png')):
        f=int(q.stem)
        p=a/'frames'/q.name
        if not p.is_file():continue
        x,y=map(signed,(p,q))
        assert x['source']==sha(a/'negative.json') and y['source']==sha(b/'negative.json')
        changed=[k for k in x if x[k]!=y[k]]
        for k in ('frame','G','camera','lights','seed','animated','shutter','size','samples','minimum','adaptive','threshold','denoise','device','gpu_oidn','clamp','bounces'):
            assert x[k]==y[k],(f,k)
        assert x['volume'][0]==y['volume'][0]==8 and x['shutter']==.5
        im,jn=(get(s)[:,:,::-1].copy()for s in (p,q))
        rects=CROPS.get(f,dict(left=(4,6,466,703),right=(811,16,1276,704),rocket=(448,56,852,683)))
        if f==478:rects=dict(rects,cloud=(869,240,1278,711),base=(12,487,430,719))
        metrics={'full':analyze(im,jn)}
        for k,(x0,y0,x1,y1)in rects.items():
            metrics[k]=analyze(im,jn,(x0,y0,x1-x0,y1-y0))
        report[f]=dict(inputs=[p,q],changed=changed,volumes=[x['volume'],y['volume']],seconds=[x['seconds'],y['seconds']],measurements=metrics,rects=rects)
        pairs.append((f'{f}, same frame / volume integration',p,q))
        r=metrics['full']
        print(f,round(x['seconds'],1),round(y['seconds'],1),round(r['mae'],3),round(r['ssim_mean'],4),round(r['lowpass_sigma2_mae'],3),flush=True)
    assert report
    d=b/'integration'
    d.mkdir(exist_ok=True)
    dump(d/'compare.json',report)
    card(d,pairs)

if __name__=='__main__':compare(*sys.argv[1:])
