"""I01m 草原の材質への切替と露光後の表示色を、別々に検査する。"""
import sys,json
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/meadow01'
areas={'full':(0,240,853,479),'strip':(0,305,853,462),'centre':(440,305,619,462),
       'left':(440,305,529,462),'middle':(530,305,619,462),'right':(714,305,803,462)}

def q(a):return np.percentile(a,[10,50,90]).tolist()
def hue(rgb):
    r,g,b=rgb.T
    return np.degrees(np.arctan2(3**.5*(g-b),2*r-g-b))

def info(data,mask):
    x,y,blade,layer,clump,old,back,depth,r,g,b,u,h,dry,fade,curl,rib=data[mask].T
    pigment=np.column_stack((r,g,b))
    translucency=(.67-.43*h+.09*abs(u)**3+.055*back)
    # 着色と透過はシェーダに入る主光線用の量。高さの勾配は横断面 u について解析微分する。
    relief=(-1.44*u*abs(u)-1.68*np.sign(u)*(abs(u)<1/7))*rib+curl*(2*u+.6)
    return dict(hits=len(x),before=int(old.sum()),after_full=int(np.count_nonzero(fade>=.999999)),
        old_percent=100.*old.mean(),new_percent=100.*fade.mean(),depth_m=q(depth),
        layers=[int((layer==i).sum()) for i in range(2)],active_clumps=len(np.unique(clump+layer*10000)),
        active_blades=len(np.unique(blade+layer*100000)),hue_input=q(hue(pigment)),transmittance=q(translucency),
        thickness=q(h),dry=q(dry),relief_gradient=q(relief),fold=q(curl),Roughness=q(.55+.27*dry))

def camera(frame):
    file=np.load(out/f'front{frame}.npz')
    data=file['data']
    x,y=data[:,:2].T
    regions={}
    for key,(l,a,r,b) in areas.items():
        mask=(x>=l)&(x<=r)&(y>=a)&(y<=b)
        regions[key]=info(data,mask)
    depth=data[:,7]
    sharp=np.abs(depth-file['focus'])<.1
    if sharp.any():regions['focus_10cm']=info(data,sharp)
    return regions

def grades(f,take):
    from PIL import Image
    pre,curr=[np.asarray(Image.open(out.parent/k/f'frames/{f:04}.png').convert('RGB'),float) for k in ('oat15',take)]
    rows={}
    for key,(l,a,r,b) in areas.items():
        v=curr[a:b+1,l:r+1]
        old=pre[a:b+1,l:r+1]
        def compute(p):
            rgb=p.reshape(-1,3)
            y=rgb@[.2126,.7152,.0722]
            select=(y>50)&(np.ptp(rgb,axis=1)>20)
            return dict(selected=int(select.sum()),hue=q(hue(rgb[select])),Y=q(y))
        rows[key]=dict(before=compute(old),after=compute(v),avg_rgb_delta=float(abs(old-v).mean()))
    return rows

def report():
    result={}
    for f in [451,498,421,522]:
        row=camera(f)
        result[f]=row
        print(f,[(k,d['hits'],d['before'],d['after_full'],round(d['new_percent'],2)) for k,d in row.items()])
        print('centre',row['centre'])
    assert (out/'foot.json').read_bytes()==(out.parent/'oat15/foot.json').read_bytes()
    (out/'study.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    for take in sys.argv[1:]:
        rows={f:grades(f,take) for f in result if (out.parent/take/f'frames/{f:04}.png').exists()}
        (out/f'grades-{take}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=='__main__':report()
