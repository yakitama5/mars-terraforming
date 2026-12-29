"""吸収層の全視野被覆、直接の背景成分と吸収層の独立積分を照合する。"""
from optical05 import *
def footprint(rows,reference):
    inv=np.linalg.inv(reference)
    hits=[]
    for r in rows:
        M=inv@r['camera_world']
        f=r['lens_mm']
        # 全画面に加えピクセルフィルタ2pxと開口の外接正方形までチェック。
        a=.0005*f/r['fstop']
        xx=.5*r['sensor_mm']*(1+4/512)/f
        yy=.5*r['sensor_height_mm']*(1+4/288)/f
        for x in (-xx,xx):
            for z in (-yy,yy):
                end=M@np.r_[np.array([x,z,-1])*r['focus_m'],1.]
                for u in (-a,a):
                    for v in (-a,a):
                        point=M@np.array([u,v,0,1])
                        ray=end-point
                        assert ray[2]<0
                        for depth in (-7.72,-9.76):
                            hit=point+ray*((depth-point[2])/ray[2])
                            hits.append(hit[:2])
    extent=np.max(np.abs(hits),axis=0)
    assert np.all(extent<[15.,11.]),extent
    return dict(extent=extent.tolist(),margin=([15.,11.]-extent).tolist(),rays=len(hits)//2,intersections=len(hits),poses=len(rows))
def ray(take,qa,level,t):
    f=263+t
    path=take/(level+'_beer')/f'{f:04}.npz'
    data=np.load(path);meta=read(path.with_suffix('.json'))
    state=meta['state']
    assert meta['linear']['npz']==sha(path)
    assert not state['analytic']['camera_visible']
    d=state['analytic']['depth']
    T=data['T']
    limit=np.exp(-2.04*d*(1-np.array(state['analytic']['color'])))
    cold=np.load(qa/level/f'{f:04}.npz')
    warm=np.load(qa/(level+'_direct')/f'{f:04}.npz')
    # 実撮影と同じ黒原板を使用。火の光や散乱光が二重にならないようにする。
    F=cold['F'];L=cold['L']
    product=T*L
    result=F+product
    dest=qa/(level+'_beer')
    dest.mkdir(exist_ok=True)
    output=dest/path.name
    np.savez(output,F=F,T=T,L=L,result=result)
    info=dict(t=t,n=f+97,f=f,G=f+G5,depth=d,slab_max=limit.tolist(),world=describe(T),channel_max=T.max(axis=(0,1)).tolist(),
        edge=describe(np.concatenate([T[:10].ravel(),T[-10:].ravel(),T[:,:10].ravel(),T[:,-10:].ravel()])),
        error=describe(T-warm['T']),max_error_px=np.unravel_index(np.argmax(abs(T-warm['T'])),T.shape),
        residual=describe(data['F'][:,:,:3]-(T+data['front'])),contribution=describe(product),stress=describe(16*T),
        exceeds=int((T>limit*1.00001+.00000001).sum()),source=sha(path),output=sha(output))
    print(level,t,'T',T.min(),T.max(),T.mean(),'L',product.max(),'limit',limit.max(),'over',info['exceeds'])
    return info
def collect_beam(take):
    qa=take/'qa'
    rows=read(take/'guard.json')['rows']
    ref=read(take/'primary_beer/0263.json')['state']['front']['reference']
    guard=footprint(rows,ref)
    primary=ray(take,qa,'primary',0)
    survey=[ray(take,qa,'survey',t)for t in range(-16,17)]
    blank=ray(take,qa,'survey',29)
    dump(qa/'integral.json',dict(coverage=guard,primary=primary,survey=survey,blank=blank))
    x=np.arange(-16,17)
    s=lambda k,v:[r[k][v]for r in survey]
    plot(qa/'integral.png','吸収の解析積分と同一レイの照合　透過率と月面寄与の上限',x,[
        ('T',dict(mean=s('world','mean'),peak=s('world','maximum'),edge=s('edge','maximum'))),
        ('log10 T',dict(peak=np.log10(np.maximum(1.e-16,s('world','maximum'))),bound=np.log10([max(r['slab_max'])for r in survey]))),
        ('linear',dict(peak=s('contribution','maximum'),mean=s('contribution','mean'))),
        ('MAE',dict(same_ray=s('error','abs_mean'),lighting=s('residual','abs_mean')))],[-3,0,4,6,12])
if __name__=='__main__':collect_beam(HERE/'layer01')

