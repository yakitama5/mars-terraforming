"""手前を横切る煤の濃度と網のような干渉。輝度の変化と空間高周波を別々に記録。"""
from match import *
from itertools import pairwise

TRACK=(500,100,680,340)
DETAIL=(570,200,610,240)

def crop(image,box):
    h,w=image.shape[:2]
    x,y,x2,y2=box
    return image[round(y*h/480):round(y2*h/480),round(x*w/854):round(x2*w/854)]

def mode(p):
    meta=signed(p)
    a=get(p)
    y=(a[:,:,::-1]@np.array([.2126,.7152,.0722],dtype=np.float32))
    roi=crop(y,TRACK)
    patch=crop(y,DETAIL)
    # 角度のある濃度場、微細な網と点状の高周波を分ける。
    gy=(patch-cv2.GaussianBlur(patch,(0,0),.83*a.shape[1]/854))
    ymid=(patch-cv2.GaussianBlur(patch,(0,0),2.4*a.shape[1]/854))
    power=np.abs(np.fft.fftshift(np.fft.fft2(gy)))**2
    return dict(f=int(p.stem),preset=p.parent.name,file=p,sha=meta['sha256'],
        samples=meta['samples'],settings=meta['volume'],denoise=meta.get('oidn_enabled',True),
        step=meta['vfx']['front'].get('step'),
        seed=meta['seed'],shutter=meta['shutter'],coverage_below80=float(np.mean(roi<80.)),
        coverage_below50=float(np.mean(roi<50.)),mean_wall=float(roi.mean()),
        detail_mean=float(patch.mean()),detail_std=float(patch.std()),detail_high=float(gy.std()),
        detail_mid=float(ymid.std()),topmode=float(power.max()/max(1.e-6,power.sum())))

def check(take,compare):
    folder=OUT/'scene05'/take
    qa=folder/'qa'
    qa.mkdir(exist_ok=True)
    previous=OUT/'scene05'/compare
    def wall(d):
        data=[mode(p)for p in sorted((d/'frames').glob('*.png')) if 710<=int(p.stem)<=747]
        diffs=[]
        for a,b in pairwise(data):
            if a['f']+1!=b['f']:continue
            diffs.append(dict(f=b['f'],increase=b['coverage_below80']-a['coverage_below80'],
                shade=b['mean_wall']-a['mean_wall'],gain=b['detail_mean']-a['detail_mean']))
        for r in data:
            if 721<=r['f']<=730:
                print(d.name,r['f'],*[round(r[k],3)for k in ('coverage_below80','mean_wall','detail_std','detail_high')])
        return dict(values=data,difference=diffs)
    before,after=wall(previous),wall(folder)
    display=[]
    for v in after['values']:
        f=v['f']
        if not 718<=f<=736:continue
        x=previous/'frames'/f'{f:04}.png'
        if x.exists():display.append((f'F{f} A',crop(get(x),TRACK)))
        else:display.append((f'F{f} unavailable',np.zeros((240,180,3),np.uint8)))
        display.append((f"F{f} B  {v['coverage_below80']*100:.1f}%",crop(get(v['file']),TRACK)))
    for i in range(0,len(display),16):
        chunk=display[i:i+16]
        tiles=[]
        for title,img in chunk:
            image=cv2.resize(img,(270,360),interpolation=cv2.INTER_LANCZOS4)
            image=cv2.copyMakeBorder(image,26,0,1,1,cv2.BORDER_CONSTANT,value=(13,14,18))
            cv2.putText(image,title,(8,19),cv2.FONT_HERSHEY_SIMPLEX,.53,(215,224,235),1,cv2.LINE_AA)
            tiles.append(image)
        while len(tiles)%4:tiles.append(np.zeros_like(tiles[0]))
        cv2.imwrite(str(qa/f'wall_{1+i//16}.png'),np.vstack([np.hstack(tiles[j:j+4])for j in range(0,len(tiles),4)]))
    choices=[folder/g/'0725.png' for g in ('frames','low','coarse','rawgrain','noheat')]
    comparisons=[]
    if all(p.is_file()for p in choices):
        charts=[]
        ref=signed(choices[0])
        for p in choices:
            m=signed(p)
            for prop in ['camera','frame','seed','assembly','sea','size','shutter','mode','G']:
                assert m[prop]==ref[prop],prop
            z=mode(p)
            comparisons.append(z)
            print(p.parent.name,[z[q] for q in ['samples','settings','step','denoise']],*[round(z[q],3)for q in ['detail_std','detail_high','detail_mid','topmode']])
            body=cv2.resize(crop(get(p),TRACK),(270,360),interpolation=cv2.INTER_LANCZOS4)
            detail=cv2.resize(crop(get(p),DETAIL),(270,270),interpolation=cv2.INTER_NEAREST)
            local=cv2.convertScaleAbs(cv2.absdiff(detail,cv2.GaussianBlur(detail,(0,0),9)),alpha=8.)
            img=np.vstack((body,detail,local))
            img=cv2.copyMakeBorder(img,28,0,1,1,cv2.BORDER_CONSTANT,value=(12,13,18))
            cv2.putText(img,f"{p.parent.name}  {m['samples']}spp",(8,20),cv2.FONT_HERSHEY_SIMPLEX,.56,(220,228,238),1,cv2.LINE_AA)
            charts.append(img)
        assert not comparisons[3]['denoise']
        assert comparisons[1]['samples']<comparisons[0]['samples']
        assert comparisons[2]['step']>comparisons[0]['step']
        for item in comparisons[1:]:
            assert item['settings']==comparisons[0]['settings']
            for name,key in [('coarse','step'),('low','samples'),('rawgrain','denoise')]:
                assert (item[key]!=comparisons[0][key])==(name==item['preset'])
        cv2.imwrite(str(qa/'trials.png'),np.hstack(charts))
    dump(qa/'passage.json',dict(track480=TRACK,detail480=DETAIL,before=before,after=after,trials=comparisons))

if __name__=='__main__':
    check(*sys.argv[1:])
