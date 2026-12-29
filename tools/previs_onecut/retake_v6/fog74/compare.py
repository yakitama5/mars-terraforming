"""検査用の範囲は現像コードに渡さない。表示RGBから輝度を計算。"""
from probe import l,np,cv2,out

def luma(p):
    return p.astype('f')@np.array([.0722,.7152,.2126],'f')

def gap(y):
    return cv2.medianBlur(y,5)-y

def save(name,p,scale=1):
    if scale>1:p=cv2.resize(p,None,fx=scale,fy=scale,interpolation=cv2.INTER_NEAREST)
    assert cv2.imwrite(str(out/f'{name}.png'),p)

def inspect(f):
    before,old=[l.get(l.HOME/f'plume05/{folder}/{l.number(5,f):04}.png') for folder in ('before','after')]
    new=l.get(out/f'final{f}.png')
    y0,y1,y2=map(luma,(before,old,new))
    d=cv2.absdiff(new,old)
    print(f,'MAE',round(float(d.mean()),5),'peak',d.max(),'changed pixels',int((d.max(2)>0).sum()))
    # 平坦な原板で合成後に生じる暗点を拾う。水の輪郭と火花も含み得る。
    mask=(abs(gap(y0))<5)&(d.max(2)>0)
    counts=[int(((gap(y)>10)&mask).sum())for y in (y1,y2)]
    print('changed on flat plate',counts)
    # 合成前・比較相手とも谷が浅いのに、一方に深い点が現れる場合を抽出。
    g1,g2=gap(y1),gap(y2)
    for version,a,b in [('old',g1,g2),('new',g2,g1)]:
        spots=(a>10)&(b<5)&mask
        print(version,'isolated',int(spots.sum()))
    if f==381:
        patch=np.s_[425:458,865:925]
        dry=l.get(out/'dry381.png')
        cols=[before,old,dry,new]
        for p in cols:
            y=luma(p)
            g=gap(y)[patch]
            print('ROI dark',int((g>10).sum()),'peak',round(float(g.max()),3),'at 878,437',round(float(y[437,878]),3))
        save('right',np.hstack([p[382:496,790:962] for p in cols]),2)
        save('detail',np.hstack([p[417:466,852:938] for p in cols]),4)
    for k,x,y,n in [(442,724,607,4),(503,209,434,2),(527,269,637,3),(265,797,516,1)]:
        if k==f:print('edge',[np.rint(p[y,x:x+n]).astype(int).tolist()for p in (y1,y2)])
    for k,x,y,w,h in [(527,684,412,26,25),(503,457,426,70,50),(442,1135,325,91,31)]:
        if k==f:print('steam peak',[round(float(gap(p)[y:y+h,x:x+w].max()),3)for p in (y1,y2)])
    if f in (265,345,364,381,400,419,442):
        y,x=np.unravel_index(d.max(2).argmax(),d.shape[:2])
        print('peak at',x,y)
        x,y=int(np.clip(x,160,1120)),int(np.clip(y,72,648))
        details.append(np.hstack([p[y-72:y+72,x-160:x+160]for p in (before,old,new)]))
    small.append(np.hstack([cv2.resize(p,(240,135),interpolation=cv2.INTER_AREA)for p in (old,new)]))

small,details=[],[]
for path in sorted(out.glob('final*.png')):
    inspect(int(path.stem[5:]))
save('look',np.vstack(small))
save('largest',np.vstack(details))
