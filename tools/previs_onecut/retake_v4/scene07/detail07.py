"""古い露光の値を合否の代用にせず、登録位置を同じ物差しで再採寸する。"""
from inspect07 import *
def patch(a,xy):
    x,z=xy.T-.5
    i,j=x.astype(int),z.astype(int)
    u,v=x-i,z-j
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def line(a,cx,cy,r):
    x=np.arange(round(cx-r),round(cx+r))
    z=np.arange(round(cy-r),round(cy+r))
    xx,zz=np.meshgrid(x,z)
    ok=(xx>=0)&(zz>=0)&(xx<a.shape[1])&(zz<a.shape[0])
    return a[zz[ok],xx[ok]]
def visibility(folder,group,frames):
    obs={x['frame']:x for x in read(MOTION/'optical.json')['rows']}
    previous=None;stats=[];prior=[]
    for f in frames:
        raw=get(folder,f,group)
        w,h=raw.size;img=np.asarray(raw);lum=y(raw)
        row=dict(f=f,mean=lum.mean(),white=float((lum>=250).mean()),black=float((lum<=3).mean()),peak=int(img.max()),
            rgb_sha256=hashlib.sha256(raw.tobytes()).hexdigest())
        if previous is not None and f==previous[0]+1:
            delta=lum-previous[1]
            low=np.array([[c.mean()for c in np.array_split(z,64,axis=1)]for z in np.array_split(delta,36)])
            i,j=np.unravel_index(np.argmax(abs(low)),low.shape)
            row.update(mean_shift=delta.mean(),mad=abs(delta).mean(),tile=[int(j),int(i),low[i,j]])
        previous=(f,lum)
        if 0<=f<=161:
            r=obs[f];x,z=np.multiply(r['visor_xy'],[w,h])
            scale=r['lens']*w/(36*r['center_hit_m'])
            hs,ws=np.ogrid[:h,:w]
            area=((ws+.5-x)/scale)**2+((hs+.5-z)/scale)**2<=.063**2
            sel=area&(lum>213)&(img[:,:,0]>img[:,:,2])
            data=lum[sel];n=len(data)
            row['highlight']=dict(px=int(n),peak=lum[area].max(),mean=lum[area].mean(),
                weighted=[np.average(a+.5,weights=data-212)for a in np.nonzero(sel)[::-1]]if n else None)
            if f>=135:
                old=get(folder,f,'v3')
                u,v=np.mgrid[-1:1:149j,-1:1:149j]
                ids=u*u+v*v<=1.
                for label,radius in [('central',.052),('inside',.074)]:
                    xy=np.c_[x+v[ids]*scale*radius,z+u[ids]*scale*radius]
                    # 前作と同じ投影へ中央を揃えた後で接写の明るさだけ比較。
                    ref=patch(y(old),xy*[1280/w,720/h]);cur=patch(lum,xy)
                    row[label]=dict(current=cur.mean(),old=ref.mean(),p99=np.quantile(cur,.99),positions=len(cur),radius=radius*scale)
                # 開口中心を頂点列の重心へ戻し、反射の主点と縁を含める。狭い2窓と併記。
                center=np.array(r['center'])*[w,h]
                lens=r['lens']*w/(36*r['sight_m'])
                xy=center+np.c_[v[ids]*.090,u[ids]*.075]*lens
                ref=patch(y(old),xy*[1280/w,720/h]);cur=patch(lum,xy)
                row['aperture']=dict(current=cur.mean(),old=ref.mean(),p99=np.quantile(cur,.99),positions=len(cur),
                    radii=[.09*lens,.075*lens],current_trim=cur[cur<90].mean(),old_trim=ref[ref<90].mean())
        stats.append(row)
    assert len({r['rgb_sha256']for r in stats})==len(stats)
    dump(folder/f'qa/image_{group}.json',stats)
    print(group,'peak white',max((r['white'],r['f'])for r in stats),'fade',[(r['f'],round(float(r['mean']),5),r['peak'])for r in stats if r['f']>=558])
    tail=[r['mean']for r in stats if r['f']>=533]
    assert np.all(np.diff(tail)<0)
    close=[r for r in stats if 135<=r['f']<=161]
    if len(close)==27:
        series=[]
        for label in ['aperture','central','inside']:
            vals={k:np.array([p[label][k]for p in close])for k in ['current','old']}
            for k,x in vals.items():
                j=np.argmax(np.abs(np.diff(x)))
                print('tracking',label,k,float(np.diff(x)[j]),int(136+j))
            series.extend([(label,vals),(label+' delta',{k:np.r_[0,np.diff(x)]for k,x in vals.items()})])
        plot(folder/f'qa/visor_{group}.png','金面重心の楕円とGOLD照準点を追跡｜重心90×75、照準半径52・74mm',np.arange(135,162),series,[136,140,148,154,160])
    early=[r for r in stats if r['f']<=161]
    hits=[p for p in early if p['highlight']['weighted']]
    if len(hits)>3:
        plot(folder/f'qa/peak_{group}.png','暖点の輝度重心｜Y>213、R>Bの有効標本だけを表示',np.array([p['f']for p in hits]),
            [('x px',dict(x=[p['highlight']['weighted'][0]for p in hits])),('y px',dict(y=[p['highlight']['weighted'][1]for p in hits])),
            ('active',dict(px=[p['highlight']['px']for p in hits])),('Y',dict(mean=[p['highlight']['mean']for p in hits]))],[16,35,45,69,97,116,135,160])
    return stats
def title(folder,group):
    coords=[];ref=None
    for path in sorted((folder/'blank').glob('*.png')):
        f=int(path.stem)
        d=y(get(folder,f,group))-y(get(folder,f,'blank'))
        mask=np.zeros(d.shape,bool);mask[236:437,348:931]=True
        region=mask & (d>max(float(d[mask].max())*.28,8.))
        r=dict(f=f,changed=int(region.sum()),positive=d[mask].max(),negative=d[mask].min())
        if region.any():
            j,i=np.where(region)
            r.update(box=[int(i.min()),int(j.min()),int(i.max())+1,int(j.max())+1],width=int(np.ptp(i))+1,
                center=[(int(i.max())+int(i.min())+1)*.5,(int(j.max())+int(j.min())+1)*.5],
                baseline=int(np.quantile(j,.96)),outside_mad=abs(d[~mask]).mean())
        coords.append(r)
    if not coords:return
    print('title',[(r['f'],r.get('width'),r.get('baseline'),r.get('center'))for r in coords])
    dump(folder/'qa/title.json',coords)
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    group=sys.argv[2]if len(sys.argv)>2 else 'main'
    frames=sorted(int(p.stem) for p in (folder/group).glob('*.png'))
    visibility(folder,group,frames)
    title(folder,group)

