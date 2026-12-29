"""晴天空と雲底の階調および月に重なる位置を並べる。"""
from sheets03 import *
from lab import plot
from rim03 import rgb,polar

def changes(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    samples=[]
    records=[]
    for f in [116,124,132,144,156,175,300]:
        observed=read(take/f'frames/{f:04}.json')
        raw=rgb(take/f'frames/{f:04}.png')
        alone=rgb(take/f'no_orb/{f:04}.png')
        center,gap,r,angle=polar(observed)
        p=center+r.mean()*np.array([.692,.676]) if f<300 else center
        group=[]
        for key in ['frames','no_orb','clear_moon','clear_sky']:
            a=take/key/f'{f:04}.png'
            if not a.exists():continue
            im=photo(take,f,key)
            group.append((f'F{f}  {key}',crop(im,p,300,208)))
        samples+=group[:2]
        mask=(gap<-3)&(angle>math.radians(22))&(angle<math.radians(65))&(gap>-r*.32)
        y=np.array([.2126,.7152,.0722])
        q=[.01,.05,.25,.5,.75,.95]
        chest=dict(frame=f,center=center.tolist(),moon_quarter=np.quantile(raw[mask]@y,q).tolist(),
           cloud_quarter=np.quantile(alone[mask]@y,q).tolist(),transmission=observed['sky']['transmission'])
        if len(group)==4:
            tile(qa/f'cloud_{f:03}.png',f'F{f}　2倍　雲と月・雲のみ・月のみ・両方なし',group,2,600,416)
        if f==300:
            chest['cumulus_left']=np.quantile(alone[130:225,70:350]@y,q).tolist()
            west=[(f'F300  {key}',photo(take,f,key).crop((0,70,500,320)))for key in ['frames','no_orb','clear_moon','clear_sky']]
            tile(qa/'cloud_left.png','終端の積雲　左の雲底と上の銀色　1.5倍',west,2,750,375)
        records.append(chest)
    tile(qa/'passage.png','月面右下と同じ位置の雲　左が本画、右が月を消した同時刻　2倍',samples,2,600,416)
    dump(qa/'passage.json',dict(percentiles=q,rows=records))

def light(take):
    data=read(BANK/'veil.json')['rows']
    c=lambda k:np.array([r[k]for r in data])
    t=c('frame')
    for row in data:
        f=int(row['frame'])
        p=take/f'frames/{f:04}.json'
        if p.is_file():
            ref=read(p)['sky']['transmission']['average']
            assert abs(ref-row['mean'])<.0002,(f,ref,row['mean'])
    plot(take/'qa/veil.png','月に重なる雲　2,212光線の透過率・暗部の重心（月中心が原点、右上が正）',t,[
           ('T',{'mean':c('mean'),'min':c('minimum')}),
           ('T',{name:row for name,row in zip(('lower','middle','upper'),c('height').T)}),
           ('area',{'T < 0.89':c('coverage'),'T < 0.22':c('opaque')}),
           ('radius',{'x':c('centroid')[:,0],'y':c('centroid')[:,1]}),
           ('tau',{str(k):row for k,row in enumerate(c('layers').T)})],[70,124,156,192,240,300])
    print('VEIL',min(c('mean')),min(c('minimum')),max(c('opaque')),np.min(c('height'),axis=0))
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    changes(take)
    if (BANK/'veil.json').exists():light(take)
