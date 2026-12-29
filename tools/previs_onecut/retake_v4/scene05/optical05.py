"""透過の独立検算。発射台の空と遮光板を区別し、ディゾルブや誤差の切り捨てを使わない。"""
from transmission05 import *
def one(take,qa,level,t):
    f=END+t
    def raw(name):
        path=take/(level+'_'+name)/f'{f:04}.npz'
        meta=read(path.with_suffix('.json'))
        assert meta['linear']['npz']==sha(path)
        return meta,np.load(path)
    ref,isolated=raw('direct')
    w,white=raw('w')
    for k in ('front','film','camera','components','exposure','world_sampling','quality','G','n','anchor'):
        assert ref['state'][k]==w['state'][k],(k,level,t)
    T=isolated['T']
    volume=isolated['front']
    raw_w=isolated['F'][:,:,:3]
    closing=raw_w-(volume+T)
    # 散乱・発光のうち光群に入らない項も前景に残す。照明を暗転しない。
    front=raw_w-T
    base=np.load(qa/level/f'{f:04}.npz')
    lunar=base['L']
    out=front+lunar*T
    h,wid=T.shape[:2]
    margin=round(h*.03)
    edge=np.ones((h,wid),bool)
    edge[margin:-margin,margin:-margin]=False
    test=dict(t=t,f=f,n=f+97,G=f+G5,sky_is_launch=t<-3,foreground=describe(front),world=describe(T),
          absent=describe(closing),channels=[describe(T[:,:,i])for i in range(3)],edge=describe(T[edge]),
          white_repeat=describe(raw_w-white['F'][:,:,:3]),black_repeat=describe(front-base['F']),
          black_white=describe(base['T']-T),contribution=describe(out-front),x16=16*np.abs(T).max(),
          actual_depth=ref['state']['front']['actual_depth'],optical_path_m=2.04)
    # Far extinctionの最短厚みでのみ計算した保守的なRGB上限。手前にある蒸気はさらに減衰する。
    test['slab_bound']=np.exp(-2.04*test['actual_depth']*(1-np.array([.095,.073,.067]))).tolist()
    test['bound_16']=16*max(test['slab_bound'])
    if level=='primary':
        _,film=raw('a')
        test['alpha']=describe((1-film['F'][:,:,3])[:,:,None]-T)
    dest=qa/(level+'_direct')
    dest.mkdir(exist_ok=True)
    path=dest/f'{f:04}.npz'
    np.savez(path,F=front,T=T,L=lunar,result=out)
    test['output']=sha(path)
    def show(x,gain=1):return Image.fromarray(np.clip(np.power(np.maximum(gain*x,0),.5)*255,0,255).astype('uint8'))
    entries=[(f't{t:+}  World',show(T)),('World x1000',show(T,1000)),
            ('separate - same ray  x10',show(abs(base['T']-T),10)),('contribution',show(out-front))]
    print(level,t,round(test['world']['maximum'],9),round(test['contribution']['maximum'],9),test['absent']['abs_mean'])
    return test,entries
def score(take):
    qa=take/'qa'
    timeline=[];entries=[]
    for t in range(-16,17):
        rec,items=one(take,qa,'survey',t)
        timeline.append(rec);entries.extend(items)
    full,_=one(take,qa,'primary',0)
    empty,_=one(take,qa,'survey',29)
    dump(qa/'flux.json',dict(survey=timeline,primary=full,blank=empty))
    for j in range(0,len(entries),20):
        sheet(qa/f'flux_{j//20+1}.png','単一レイの背景成分　平方根表示　背景透過、増感、別露光の誤差、地表の寄与',entries[j:j+20],4,(420,236))
    get=lambda k,v:np.array([r[k][v]for r in timeline])
    series=np.arange(-16,17)
    plot(qa/'flux.png','同じレイで測る背景寄与　t−3までは射場が奥に残る　時刻0が最終露光',series,[
        ('density',dict(depth=[r['actual_depth']for r in timeline])),
        ('T',dict(mean=get('world','mean'),pmax=get('world','maximum'),edge=get('edge','mean'))),
        ('error',dict(MAE=get('black_white','abs_mean'),repeat=get('white_repeat','abs_mean'))),
        ('linear',dict(maximum=get('contribution','maximum'),mean=get('contribution','mean'))),
        ('T',dict(through_min_depth=[max(r['slab_bound'])for r in timeline]))],[-3,0,4,6,12])
if __name__=='__main__':score(HERE/sys.argv[1])

