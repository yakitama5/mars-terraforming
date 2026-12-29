"""同一レイの黒白差をRGBのまま測り、灰色で独立照合。マスクの推定や負値の先行クリップはしない。"""
from proof05 import *
def describe(a):
    return dict(minimum=a.min(),maximum=a.max(),mean=a.mean(),abs_mean=np.abs(a).mean(),
        percentiles=np.percentile(a,[.01,1,10,50,90,99,99.99]).tolist(),
        negative=int((a<0).sum()),over=int((a>1).sum()),out_1e5=int(((a<-.00001)|(a>1.00001)).sum()))
def evidence(take,qa,level,t):
    f=t+END
    state=[]
    def readplate(letter):
        path=take/(level+'_'+letter)/f'{f:04}.npz'
        r=read(path.with_suffix('.json'))
        assert r['linear']['npz']==sha(path)
        state.append({k:v for k,v in r['state'].items() if k not in ('back','transparent')})
        assert state[-1]==state[0]
        return np.load(path)
    black=readplate('b')
    white=readplate('w')
    mid=readplate('g')
    F=black['F'][:,:,:3].copy()
    T=white['F'][:,:,:3]-F
    Y=y(T)
    check=mid['F'][:,:,:3]-(F+.5*T)
    assert np.isfinite(T).all()
    h,w=Y.shape
    trim=max(2,int(h*.03))
    edge=np.ones((h,w),bool)
    edge[trim:-trim,trim:-trim]=False
    lunar=np.load(take/'lunar/0000.npz')['combined'][:,:,:3]
    k=read(take/'lunar.json')['exposure_ratio']
    if lunar.shape!=F.shape:lunar=np.stack([np.asarray(Image.fromarray(lunar[:,:,j]).resize((w,h),Image.Resampling.BOX))for j in range(3)],axis=2)
    L=k*lunar
    result=F+T*L
    proof=dict(t=t,n=f+97,G=G5+f,level=level,shape=T.shape,front=describe(F),transmission=describe(T),edge=describe(T[edge]),
               channels=[describe(T[:,:,j])for j in range(3)],residual=describe(check),
               contribution=describe(result-F),lunar_max=L.max(),level_16_peak=16*np.abs(T).max(),parts=state[0]['components'])
    if (take/(level+'_a')/f'{f:04}.npz').exists():
        alpha=readplate('a')['F'][:,:,3]
        proof['vs_1_minus_alpha']=describe(T-(1-alpha)[:,:,None])
    dest=qa/level
    dest.mkdir(exist_ok=True)
    path=dest/f'{f:04}.npz'
    np.savez(path,F=F,T=T,L=L,result=result)
    proof['raw']=sha(path)
    def show(a):
        # 計測用の単純表示。原画のAgXとは分離。
        b=np.maximum(a,0.)
        return Image.fromarray(np.rint(255*np.power(b/(b+1),1/2.2)).astype('uint8'))
    images=[(f't{t:+}   F',show(F)),('T',Image.fromarray(np.clip(255*T,0,255).astype('uint8'))),
         ('L',show(L)),('F + T*L',show(result))]
    print(level,t,'T',np.round([T.min(),T.mean(),T.max()],8),'gray',abs(check).max(),'L',abs(result-F).max(),flush=True)
    return proof,images
def stack(take,level,times):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    entries=[];records=[]
    for t in times:
        info,items=evidence(take,qa,level,t)
        records.append(info);entries.extend(items)
    dump(qa/f'{level}.json',records)
    for j in range(0,len(entries),20):
        sheet(qa/f'{level}_{j//20+1}.png','煙の線形対照　Fと透過率 T、固定地表 L、合成　時刻はt　簡易表示',entries[j:j+20],4,(450,253))
    if len(times)>2:
        get=lambda k,v:np.array([r[k][v]for r in records])
        plot(qa/f'{level}_graph.png','背景応答と照明の分離　t=0 は f263、n360',times,[
            ('linear',dict(mean=get('front','mean'))),('T',dict(mean=get('transmission','mean'),edge=get('edge','mean'))),
            ('T',dict(maximum=get('transmission','maximum'),minimum=get('transmission','minimum'))),
            ('gray',dict(maximum=get('residual','maximum'),minimum=get('residual','minimum'))),
            ('linear',dict(mean=get('contribution','abs_mean')))],[-2,0,4,6,12])
if __name__=='__main__':
    take=HERE/sys.argv[1]
    stack(take,'survey',range(-16,17))
    stack(take,'primary',[0])
    rec,items=evidence(take,take/'qa','survey',29)
    dump(take/'qa/blank.json',rec)
    assert rec['transmission']['minimum']==rec['transmission']['maximum']==1. and rec['front']['maximum']==0.
    sheet(take/'qa/blank.png','消散後の空の検体　ガード外の光路試験のみ',items,2,(520,292))
