"""支持腕の一瞬の反射、翼端の左右と、蒸気の密度むらを同じ原画座標で見る。"""
from match import *


def audit(name):
    root=OUT/'scene05'/name
    result=[]
    for f in [345,346,347,348,349,350,355,358,405,478,505]:
        path=root/f'frames/{f:04}.png'
        if not path.is_file():continue
        signed(path)
        rgb=get(path)[:,:,::-1].astype('f')
        h,w=rgb.shape[:2]
        assert (w,h)in ((1280,720),(854,480))
        # ROIのみを解像度に応じて換算し、元画像の画素で計算。
        boxes={'right_arm':(517,247,547,264)}
        if f in (478,505):
            boxes={'left_fin':(341,155,351,166) if f==478 else (348,148,356,157),
                   'right_fin':(502,199,523,210),'cloud':(596,316,789,450)}
        values={}
        for key,(x,y,u,v)in boxes.items():
            crop=rgb[round(y*h/480):round(v*h/480),round(x*w/854):round(u*w/854)]
            tone=crop@[.2126,.7152,.0722]
            blur=[cv2.GaussianBlur(tone,(0,0),k*w/854) for k in [1.,3.,11.]]
            bands=[np.std(a-b)for a,b in zip([tone,*blur],blur)]
            values[key]=dict(box=[x,y,u,v],linear_size=[w,h],y=float(tone.mean()),
                 spread=float(tone.std()),rgb=crop.mean((0,1)).tolist(),
                 levels=np.percentile(tone,[5,50,95]).tolist(),contrast=list(map(float,bands)))
        result.append(dict(f=f,file=path,sha=sha(path),measure=values))
        if f in (347,348,349,478,505):
            print(name,f,{k:round(v['y'],2)for k,v in values.items()})
    assert len(result)>=2
    dest=OUT/'master_tests/reflectance'
    dest.mkdir(exist_ok=True,parents=True)
    dump(dest/(name+'.json'),result)


if __name__=='__main__':
    for name in sys.argv[1:]:audit(name)
