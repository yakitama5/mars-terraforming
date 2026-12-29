"""金面の開口を同じ座標で比較。IDRや標本の切替と、金面への映り込みを分ける。"""
from screen07 import *
from stock07 import signal,score
def compare_aperture(folder):
    qa=folder/'qa';shot={p['frame']:p for p in read(MOTION/'optical.json')['rows']}
    points=[];gallery=[]
    for f in range(153,162):
        r=shot[f]
        u,v=np.mgrid[-1:1:149j,-1:1:149j];sel=u*u+v*v<=1.
        methods=[('native',STILL,'main'),('raw',folder,'frames'),('decoded',folder,'decoded')]
        if dims(folder)[1]==480 and f in (159,160):methods.append(('other',BALANCE,'pick'))
        data={}
        for name,src,g in methods:
            a=get(src,f,g);w,h=a.size
            cx,cy=np.array(r['center'])*[w,h]
            center=np.array([cx,cy]);radius=r['lens']*w/(36*r['sight_m'])
            xy=center+np.c_[v[sel]*.090,u[sel]*.075]*radius
            z=patch(y(a),xy)
            rect=tuple(map(round,[cx-.139*radius,cy-.115*radius,cx+.139*radius,cy+.115*radius]))
            samples=read(src/f'{g}/{f:04}.json')['samples']if name!='decoded'else None
            q=dict(samples=samples,center=center.tolist(),mean=z.mean(),trimmed=z[z<90].mean(),maximum=z.max(),active=int((z>=90).sum()),
                   quantile=np.percentile(z,[10,50,90,95,99]).tolist(),window=rect)
            # 同じ正規化格子で、固定環と計器の反射・移動する点光を分離する。
            masks={'left':v[sel]<-.3,'upper':(abs(v[sel])<=.3)&(u[sel]<0),'lower':(abs(v[sel])<=.3)&(u[sel]>=0),'right':v[sel]>.3}
            q['sectors']={k:dict(mean=z[m].mean(),weight=m.mean(),sum_over_all=z[m].sum()/len(z))for k,m in masks.items()}
            data[name]=q
            if f in [159,160]:
                gallery.append((f'f{f}    {name}    {samples or "H264"}   Y {q["mean"]:.3f}',a.crop(rect)))
        points.append(dict(f=f,methods=data))
    dump(qa/'aperture.json',points)
    sheet(qa/'aperture.png','金面の頂点重心を追う｜静止、試写原画、復号、反対側の標本数',gallery,len(gallery)//2,(444,367))
def measure_idr(folder):
    qa=folder/'qa';n=read(qa/'keys.json')['key']
    samples=[];gallery=[];rec=read(qa/'decoded.json')
    for f in sorted({i for j in n for i in range(max(1,j-6),min(560,j+6)+1)}):
        a=get(folder,f,'frames');b=get(folder,f,'decoded')
        j,_=signal(a,360+f);x=j(a);z=j(b);score(x,z)
        row=dict(f=f,kind=rec[f-1]['kind'],raw=x,decoded=z,loss=z['hf']-x['hf'])
        samples.append(row)
        if f in (449,450,451,452,453):
            rect=scaled((285,89,729,341),a.size)
            d=Image.fromarray(np.minimum(255,abs(np.asarray(a.crop(rect),'f')-np.asarray(b.crop(rect),'f'))*16).astype('uint8'))
            gallery.extend([(f'f{f}  source',a.crop(rect)),(row['kind'],b.crop(rect)),('16x',d)])
    if gallery:sheet(qa/'key_change.png','圧縮の切替、火星の縁と星｜原画、復号、絶対差16倍',gallery,3,(484,275))
    dump(qa/'key_change.json',samples)
    changes=read(qa/'screen.json')
    windows=[]
    for f in [116,121,144,159,160,203]:
        r=changes[f-1]
        if 'native'not in r: continue
        cell=r['native']['error']['tile']
        x0,y0=scaled_center([cell['x'],cell['row']],dims(folder))
        box=(x0,y0,x0+320,y0+184)
        a=zoom(get(STILL,f),dims(folder)).crop(box)
        b=get(folder,f,'frames').crop(box)
        d=Image.fromarray(np.minimum(255,abs(np.asarray(a,'f')-np.asarray(b,'f'))*8).astype('uint8'))
        windows.extend([(f'native f{f} {x0},{y0}',a),(f'raw f{f}',b),('difference 8x',d)])
    sheet(qa/'resolution.png','原寸縮小との差が大きい領域｜同一時刻',windows,3,(522,300))
    peak=read(qa/'results.json')['decoded']['stars']['peak']
    x,j=peak['max_pixel']['xy']
    a=peak['a']
    strip=[]
    for f in range(max(1,a-2),min(560,a+3)+1):
        for k in ['frames','decoded']:
            test=get(folder,f,k).crop((int(x)-57,int(j)-34,int(x)+57,int(j)+34))
            strip.append((f'f{f} {k}',test.resize((456,272),Image.Resampling.NEAREST)))
    sheet(qa/'point.png','最大の星の輝度変化｜画素数を保った4倍',strip,4,(456,272))
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    compare_aperture(folder)
    measure_idr(folder)
