"""原画、復号、承認済み静止の視覚指標。20px級の領域を実投影と分けて記録。"""
from connection07 import *
from stock07 import scaled,hp
from detail07 import patch,visibility
from jet07 import position,axial
from sky07 import run as stars
from elements07 import compare,region
def tile(a):
    # 720pでは一辺20px。480pでは同じ画面分割を13または14pxごとに丸める。
    x=np.arange(65)*a.shape[1]//64
    j=np.arange(37)*a.shape[0]//36
    return np.add.reduceat(np.add.reduceat(a,j[:-1],axis=0),x[:-1],axis=1)/(np.diff(j)[:,None]*np.diff(x))
def peak(a):
    j,i=np.unravel_index(np.argmax(abs(a)),a.shape)
    return dict(x=int(i),row=int(j),signed=a[j,i],maximum=abs(a[j,i]))
def area(image):
    light=y(image);mask=light>=250;j,i=np.where(mask)
    bounds=[int(i.min()),int(j.min()),int(i.max()),int(j.max())]if len(i)else None
    return dict(white=mask.mean(),bounds=bounds,mean=light.mean(),hf=hp(image).std(),p995=np.percentile(light,99.5),peak=light.max(),rgb_max=int(np.asarray(image).max()))
def jets(image,f,opt,tr,centers):
    w,h=image.size
    axis=centers[:,None,:]-np.array([0,1,0])[None,None,:]*np.arange(0,17,.125)[None,:,None]
    projected=position(f,axis,tr,opt)*[w/1280,h/720]
    a=np.asarray(image,'f')
    axes=[]
    for i,points in enumerate(projected):
        valid=((points>=1.5)&(points<np.array([w,h])-1.5)).all(1)
        if not valid.any():axes.append(None);continue
        b=np.stack([patch(a[:,:,c],points[valid])for c in range(3)],axis=1)
        u=y(b)
        z=np.arange(len(u))/8.
        blue=b[:,2]-b[:,0]
        axes.append(dict(xy=points[0].tolist(),axis_end=z[-1],peak=u.max(),mouth=u[0],hot=np.max(u[z<=1]),bluish=blue.max(),
                 body=u[z<1.5].mean(),tail=u[z>=3].mean()if z[-1]>=3 else None,
                 plume=b[z>=3].mean(0).tolist()if z[-1]>=3 else None,
                 tip=float(z[(blue>=15)&(u>25)].max())if ((blue>=15)&(u>25)).any()else None))
    return axes
def extract_title(a,b):
    size=a.size
    rect=scaled((348,236,931,437),size);u,v,r,t=rect
    d=y(a.crop(rect))-y(b.crop(rect))
    j,i=np.where(d>max(8.,d.max()*.28))
    out=dict(count=len(j),high=d.max(),low=d.min())
    if len(j):out.update(width=int(i.max()-i.min()+1),center=[u+(i.max()+i.min()+1)*.5,v+(j.max()+j.min()+1)*.5],
                       baseline=v+np.percentile(j,96),bounds=[int(i.min()+u),int(j.min()+v),int(i.max()+1+u),int(j.max()+1+v)])
    return out
def template(folder):
    # 星と船を含まない固定窓で、文字を消した計算との差をテンプレートにする。
    size=dims(folder);rect=scaled((366,272,913,403),size)
    ref=y(get(folder,503,'frames').crop(rect))-y(get(folder,503,'blank').crop(rect))
    def gradient(a):return (4*a-np.roll(a,1,0)-np.roll(a,-1,0)-np.roll(a,1,1)-np.roll(a,-1,1))[5:-5,5:-5]
    edge=gradient(ref)
    def score(im):
        now=gradient(y(im.crop(rect)))
        stats=[((np.roll(now,(j,i),(0,1))*edge).mean(),i,j)for i in range(-2,3)for j in range(-2,3)]
        s,x,z=max(stats)
        return dict(x=x,y=z,strength=s/(edge**2).mean(),corr=s/max(1.e-6,edge.std()*now.std()))
    return score
def full(folder):
    qa=folder/'qa';w,h=dims(folder)
    motion=read(MOTION/'optical.json');opt={r['frame']:r for r in motion['rows']}
    tr={r['frame']:r for r in read(MOTION/'trace.json')['samples']}
    centers=np.array(read(CACHE/'contact02/flame.json')['rows'][0]['drive']['jets']['axis'])
    shot=read(qa/'actual.json');data=[];history={};base={};mask=template(folder)
    for f in range(1,561):
        pics={k:get(folder,f,k)for k in ['frames','decoded']}
        if (STILL/f'main/{f:04}.png').exists():pics['native']=zoom(get(STILL,f),(w,h))
        entry=dict(f=f,G=F0+f,phase=f+40)
        for kind,image in pics.items():
            a=y(image);z=tile(a)
            out=area(image);entry[kind]=out
            if f>=275:out['exhaust']=jets(image,f,opt,tr,centers)
            if 453<=f<=560:
                out['title']=mask(image)
                if (folder/f'blank/{f:04}.png').exists():out['box']=extract_title(image,get(folder,f,'blank'))
            if 203<=f<=214:
                out['watts']=max(v for k,v in shot[f]['lamps'].items()if 'strobe'in k)
                out['bulb_max']=a[:round(255*h/720),:round(635*w/1280)].max()
                white=a>=250
                white[:round(255*h/720),:round(635*w/1280)]=False
                out['extra_white']=int(white.sum())
                if white.any():
                    jj,ii=np.where(white)
                    out['extra_pixels']=list(zip(ii.tolist(),jj.tolist()))
                    # 同じ座標の原寸で白い場合は縮小時のリンギングで説明できない。
                    if kind=='native':
                        native=y(get(STILL,f))
                        out['native_peak']=float(native.max())
                        assert out['native_peak']<250.
                    else:raise AssertionError((f,kind,out['extra_pixels'][:8]))

            if kind=='frames':original=a
            else:
                diff=a-original
                out['error']=dict(mae=abs(diff).mean(),bias=diff.mean(),tile=peak(tile(diff)))
            if kind in history and history[kind][0]==f-1:
                _,last,previous,last_vel=history[kind]
                vel=z-previous
                out['step']=dict(delta=abs(last-a).mean(),mean=(a-last).mean(),peak=peak(vel))
                if last_vel is not None:out['second']=peak(vel-last_vel)
            else:vel=None
            history[kind]=(f,a,z,vel)
        data.append(entry)
    dump(qa/'screen.json',data)
    for key in ('frames','decoded'):
        print('image',key,max((p[key]['white'],p['f'])for p in data),'F560',data[-1][key]['peak'],'title shifts',[p['f']for p in data[473:545]if p[key]['title']['x']or p[key]['title']['y']],flush=True)
    def window(name,title,lo,hi,spec,marks):
        records=data[lo-1:hi]
        tracks=[]
        for label,func in spec:
            traces={key:[func(p[key])for p in records]for key in ['frames','decoded']}
            if all('native'in p for p in records):traces['native']= [func(p['native'])for p in records]
            tracks.append((label,traces))
        plot(qa/f'{name}.png',title,np.arange(lo,hi+1),tracks,marks)
    series=[('mean',lambda q:q['mean']),('HF',lambda q:q['hf']),('white %',lambda q:100*q['white']),
        ('abs step',lambda q:q['step']['delta']if 'step'in q else 0.),('peak tile',lambda q:q['step']['peak']['maximum']if 'step'in q else 0.)]
    window('screen','S7 全560枚｜実画の変化、隣接差と高域',1,560,series,[16,69,97,116,136,154,160,206,290,432,459,503,533])
    window('join_light','首と傷、両光路と窓｜灯順・標本切替',13,170,series,[16,17,60,69,97,116,121,136,154,160])
    window('beacon','銘板から離れる白色灯｜原画と480/720の光量',203,214,series+[('W',lambda q:q['watts']),('peak',lambda q:q['bulb_max'])],[204,206,208,212])
    window('propel','開口からの発光の軌跡｜3軸投影の中心近傍と青い尾',301,540,
        [(f'axis {i+1}',lambda q,i=i:q['exhaust'][i]['body'])for i in range(3)]+
        [(f'blue {i+1}',lambda q,i=i:q['exhaust'][i]['bluish'])for i in range(3)],[301,321,351,380,389,432,459,503,533])
    window('word','題字の立上がりと漂い｜高域テンプレートと黒',453,560,
        [('match',lambda q:q['title']['corr']),('strength',lambda q:q['title']['strength']),
        ('x px',lambda q:q['title']['x']),('y px',lambda q:q['title']['y']),*series[:2]],[459,480,503,533,545,559,560])
    a=[r for r in data if 'native'in r]
    stats={k:dict(n=len(a),mean=np.mean([p[k]['error']['mae']for p in a]),max_bias=max([abs(p[k]['error']['bias']),p['f']]for p in a),
         max_window=max([p[k]['error']['tile']['maximum'],p['f']]for p in a))for k in ['native','decoded']}
    print(stats)
    dump(qa/'resolution.json',stats)
def panels(folder):
    trace={'reflections':[dict(r,frame=r['frame']+40)for r in read(MOTION/'optical.json')['rays']]}
    results={};pairs=[]
    for mode in ['panel','lining']:
        for p in sorted((folder/mode).glob('*.png')):
            f=int(p.stem)
            a=get(folder,f,'frames');b=get(folder,f,mode);z=get(folder,f,'decoded')
            crop=scaled(region(mode,f+40,trace),a.size)
            key=f'{mode}{f}'
            results[key]=dict(box=crop,source=compare(np.asarray(a),np.asarray(b),crop),decoded=compare(np.asarray(z),np.asarray(b),crop))
            pairs.extend([(f'f{f} {label}',x.crop(crop))for label,x in [('raw',a),('decoded',z),(mode,b)]])
    sheet(folder/'qa/proof_lights.png','実測域｜試写原画、復号、消灯または内布なし',pairs,3,(404,280))
    dump(folder/'qa/proof_lights.json',results)
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    for group in ['frames','decoded']:
        visibility(folder,group,range(1,561))
        stars(folder,group)
    axial(folder,'frames')
    panels(folder)
    full(folder)
