"""実寸での局所的な収束。密度場と機体の継ぎ目を同じ指標に集約しない。"""
from match import *
from finder import contact

CROPS={
    355:dict(engine=(506,264,789,536),wash=(20,449,411,624),truss=(21,20,307,319),steam=(962,50,1251,336)),
    478:dict(engine=(417,263,826,525),plume=(438,473,826,712),truss=(7,196,331,486),sky=(877,68,1219,281)),
}

def analyze(take):
    folder=OUT/'scene05'/take
    cfg=read(folder/'profiles.json')
    qa=folder/'charts'
    qa.mkdir(exist_ok=True)
    tests=[]
    pairs=[]
    for f,crops in CROPS.items():
        files=[folder/k/f'{f:04}.png'for k in ['dense','frames','test20']]
        meta=list(map(signed,files))
        for r in meta:
            assert r['source']==sha(folder/'negative.json')
            assert r['size']==[1280,720]and r['camera']==meta[0]['camera']
            assert r['seed']==meta[0]['seed'] and r['shutter']==.5 and r['gpu_oidn']
            assert r['volume']==meta[0]['volume']and not r['animated'] and r['adaptive']
            assert r['samples']==cfg['settings'][r['group']][0]
        pictures=list(map(get,files))
        for k,p in enumerate(pictures[1:],1):
            pairs.append((f'{f}, ref32 - {meta[k]["samples"]} spp',files[0],files[k]))
        for name,(x0,y0,x1,y1) in crops.items():
            cropset=[img[y0:y1,x0:x1]for img in pictures]
            a=cropset[0]
            delta=[]
            for i,b in enumerate(cropset[1:],1):
                d=cv2.absdiff(a,b)
                delta.append(cv2.convertScaleAbs(d,alpha=4))
                rec=dict(frame=f,region=name,reference=files[0],sample=files[i],
                    ceiling=meta[i]['samples'],time_s=meta[i]['seconds'],reference_seconds=meta[0]['seconds'],
                    mae=d.mean(),psnr=cv2.PSNR(a,b),p99=np.quantile(d,.99),
                    toolkit=lensfilm.compare(a[:,:,::-1],b[:,:,::-1]))
                print(f,rec['ceiling'],name,round(rec['mae'],2),round(rec['psnr'],2),rec['p99'],flush=True)
                tests.append(rec)
            tiles=np.hstack([*cropset,*delta])
            assert cv2.imwrite(str(qa/f'{f}-{name}.png'),tiles)
    card(folder,pairs)
    dump(qa/'sampling.json',dict(order=[32,24,20,'diff24x4','diff20x4'],settings=cfg,areas=CROPS,results=tests))

if __name__=='__main__':analyze(sys.argv[1])
