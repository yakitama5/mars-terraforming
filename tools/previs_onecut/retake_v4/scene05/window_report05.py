"""初回と補正窓全体を比較する。採否に依存せず両端の時間・輝度・高域を保存。"""
from edge05 import *
from window05 import FIRST,START,STOP
def examine(take,grain):
    qa=take/'qa'
    if not (take/'window.json').exists():return
    appearance=[];rows=[]
    previous={}
    for f in range(START-6,STOP+7):
        a=read(FIRST/f'frames/{f:04}.json');b=read(take/f'frames/{f:04}.json')
        different={k for k in a if a[k]!=b.get(k)}
        if START<=f<=STOP:
            assert different<={'samples','minimum','threshold','seconds','sha256'}
        else:assert a==b
        x=grain(f)
        assert x[1]==b['film']['grain']==a['film']['grain']
        signal=np.flipud(x[0])
        row=dict(f=f,time=b['camera']['global_time_s'],G=b['G'],samples=b['samples'],source=a['sha256'],new=b['sha256'],
                  field=a['film']['grain'],settings=sorted(different))
        views=[]
        for label,reader in [('source',lambda p:image(p,f)),('decoded',lambda p:image(p,f-1,'decoded'))]:
            images=[reader(p)for p in [FIRST,take]]
            Y=[y(p)for p in images]
            view={'difference':pair(*images)}
            for which,val in zip(('before','after'),Y):
                kernel=sum(np.roll(val,i,axis=j)for i in(-1,1)for j in(0,1))*.25
                high=val-kernel
                ok=(abs(high)<5)&(kernel>30)&(kernel<224)
                ok[0]=ok[-1]=False
                ok[:,0]=ok[:,-1]=False
                h=high[ok];stimulus=signal[ok]
                old=previous.get((label,which))
                view[which]=dict(mean=val.mean(),flat_rms=h.std(),flat_count=int(ok.sum()),
                    grain_y=np.mean(h*stimulus)/stimulus.std(),grain_corr=np.corrcoef(h,stimulus)[0,1],
                    signed=(val-old).mean()if old is not None else 0.,abs_change=abs(val-old).mean()if old is not None else 0.)
                previous[label,which]=val
            row[label]=view
            if label=='decoded'and (abs(f-START)<=2 or abs(f-STOP)<=2 or 142<=f<=147):
                appearance.extend([(f'initial f{f}',images[0]),(f'window f{f}',images[1]),('6x',delta(images[0],images[1],6))])
        rows.append(row)
    for j in range(0,len(appearance),12):
        sheet(qa/f'window_{j//12+1}.png','試写01と再撮区間　復号後の比較と絶対差',appearance[j:j+12],3,(520,293))
    q=np.array([r['f']for r in rows])
    series=lambda label,key:{name:[r[label][name][key]for r in rows]for name in ('before','after')}
    plot(qa/'window.png','試写01と32標本の再撮区間　縦線は切替と点火、離床',q,[
        ('samples',dict(cap=[r['samples']for r in rows])),
        ('Y',series('source','mean')),('Y diff',series('decoded','signed')),('Y abs',series('decoded','abs_change')),
        ('RMS',series('source','flat_rms')),('grain',series('source','grain_y')),('grain',series('decoded','grain_y')),
        ('error',dict(source=[r['source']['difference']['luma']['mae']for r in rows],movie=[r['decoded']['difference']['luma']['mae']for r in rows]))],
         [START-.5,144,151.5,STOP+.5])
    dump(qa/'window.json',dict(rows=rows,chosen=[START,STOP],initial=read(FIRST/'qa/optics.json'),new=read(qa/'optics.json'),
         times_equal=True,noise_field_equal=True,diagnostic='高域は隣接4画素との差が5未満、輝度30〜224。粒子成分は同じ種の場との回帰。'))

