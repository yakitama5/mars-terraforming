"""月の接線から符号付き距離を求め、同じカメラの晴天空と比較。"""
from source03 import *
import sys,math
sys.path[:0]=[str(PRIOR),str(LOCAL.parent)]
from lab import plot
from PIL import Image
import numpy as np

def rgb(path):return np.asarray(Image.open(path).convert('RGB'),dtype=float)

def polar(row):
    c=row['camera']
    sky=row['sky']
    p=np.asarray(c['position_m'])
    d=(np.asarray(sky['center'])-p)@np.asarray(c['camera_world'])[:3,:3]
    length=np.linalg.norm(d)
    scale=1280*c['lens_mm']/36
    radius=math.asin(sky['radius']/length)
    x,y=-d[:2]/d[2]*scale
    center=np.array((640+x,360-y))
    # 球のシルエットは斜めの画面端で楕円に写る。接線円錐と各極角の交点を二次式から得る。
    iy,ix=np.ogrid[:720,:1280]
    px=ix+.5-center[0]
    py=iy+.5-center[1]
    theta=np.arctan2(py,px)
    axis=d/length
    direction=np.stack((np.cos(theta),-np.sin(theta)),axis=-1)
    dot=direction@axis[:2]
    k=math.cos(radius)**2
    ray_length=-scale/axis[2]
    a=k-dot*dot
    b=(k-1)*ray_length*dot
    c0=(k-1)*ray_length**2
    rr=(-b+np.sqrt(b*b-a*c0))/a
    gap=np.hypot(px,py)-rr
    return center,gap,rr,theta

def swept(row,gap):
    from sheets03 import T
    f=row['frame']
    centers={r['frame']:np.asarray(r['moon'])for r in read(BANK/'clouds.json')['rows']}
    distance=gap.copy()
    for q in (-.25,-.125,.125,.25):
        xyz=centers[f]+abs(q)*(centers[f+np.sign(q)]-centers[f])
        other=dict(camera=T[f+q],sky=dict(center=xyz,radius=row['sky']['radius']))
        distance=np.minimum(distance,polar(other)[1])
    return distance

def stats(path,f):
    row=read(path/f'frames/{f:04}.json')
    center,gap,r,theta=polar(row)
    y=np.array([.2126,.7152,.0722])
    main=rgb(path/f'frames/{f:04}.png')
    raw=rgb(path/f'clear_moon/{f:04}.png')
    sky=rgb(path/f'clear_sky/{f:04}.png')
    luma,clear,base=[a@y for a in (main,raw,sky)]
    inner=gap<-2
    sector=np.floor((theta+np.pi)*12/(2*np.pi)).astype(int)%12
    outside=swept(row,gap)
    if f==98:
        from sheets03 import crop,tile
        delta=abs(clear-base)
        def show(a):return crop(Image.fromarray(np.uint8(np.clip(a*4,0.,255.))).convert('RGB'),center,300,300)
        guide=raw.copy()
        guide[abs(gap)<.6]=[253,171,60]
        guide[abs(outside-2)<.6]=[68,247,201]
        tile(path/'qa/mb98.png','F98　橙は中央時刻の輪郭、緑は露光内の輪郭から外2px。月を除いた対照との差を4倍で表示。',[
            ('F98 x2',crop(Image.fromarray(raw.astype('uint8')),center,300,300)),
            ('central / swept + 2px',crop(Image.fromarray(guide.astype('uint8')),center,300,300)),
            ('delta outside center + 2px',show(delta*(gap>=2))),
            ('delta outside shutter + 2px',show(delta*(outside>=2)))],2,600,600)
    rings={}
    for a,b in [(-9,-5),(-5,-2),(2,5),(8,13),(19,26),(34,46)]:
        central=(gap>=a)&(gap<=b)
        dist=outside if a>0 else gap
        q=(dist>=a)&(dist<=b)
        samples=[]
        for i in range(12):
            mask=q&(sector==i)
            if not mask.any():continue
            delta=clear[mask]-base[mask]
            fixed=central&(sector==i)
            samples.append(dict(sector=i,pixels=int(mask.sum()),central_delta=float(np.median(clear[fixed]-base[fixed])),main=float(np.median(luma[mask])),
                clear=float(np.median(clear[mask])),sky=float(np.median(base[mask])),delta=float(np.median(delta)),
                p95=float(np.quantile(abs(delta),.95))))
        rings[str(a)]=dict(lo=a,hi=b,values=samples,max_sector_delta=float(max(abs(z['delta'])for z in samples)),
                           clear=float(np.median(clear[q])),main=float(np.median(luma[q])),sky=float(np.median(base[q])))
    return dict(f=f,center=center.tolist(),diameter=[float(r.min()*2),float(r.max()*2)],
        clipped=float(np.mean((main[inner]>=250).all(axis=1))),contrast=float(luma[inner].std()),
        tone=np.quantile(luma[inner],[0,.01,.5,.99,1]).tolist(),glare=row['glare'],rings=rings,
        largest_sweep=float(np.max(gap-outside)),fixed_center_max=max(abs(v['central_delta'])for z in rings.values()if z['lo']>0 for v in z['values']),
        max_outer=max(z['max_sector_delta']for z in rings.values()if z['lo']>0),
        cloud=row['sky']['transmission'])

def rim(path):
    values=[stats(path,int(p.stem))for p in sorted((path/'clear_sky').glob('*.png'))]
    dump(path/'qa/rim.json',values)
    t=[q['f']for q in values]
    plot(path/'qa/rim.png','同じ視線で月を隠した空と比較　外側は露光内の球接線包絡・12方位',t,[
        ('Y 0-255',{k+'px':[r['rings'][k]['clear']for r in values]for k in ['-5','2','8','19','34']}),
        ('Y delta',{k+'px':[r['rings'][k]['max_sector_delta']for r in values]for k in ['2','8','19','34']}),
        ('fraction',{n:[r['cloud']['by_height'][i]for r in values]for i,n in enumerate(['lower','middle','upper'])})])
    print('LIMB',[(v['f'],v['max_outer'],v['clipped'])for v in values])
    assert all(r['max_outer']<=2 and r['clipped']<.01 and r['glare']==0 for r in values)
if __name__=='__main__':rim(CACHE/sys.argv[1])
