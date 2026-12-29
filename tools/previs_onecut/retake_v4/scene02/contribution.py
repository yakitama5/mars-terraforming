"""非デノイズの照明寄与、残差、同一露光における各群を差し引いた場合の変化量。"""
from illumination import *

def integrate(path):
    f=int(path.stem)
    ex=layers(path)
    def rgb(key):
        return np.stack([ex['ViewLayer.'+key+'.'+c]for c in 'RGB'],-1)
    raw=rgb('Noisy Image')
    groups=sorted(set(k.split('.')[1] for k in ex if k.startswith('ViewLayer.Combined_')))
    assert groups, list(ex)
    remainder=raw.copy()
    for key in groups:remainder-=rgb(key)
    regions=masks(f)
    def box(key,x,y,u,v):
        r=np.zeros((720,1280),bool);r[y:v,x:u]=True
        regions[key]=r
    if f==341:
        box('cloudline',465,340,975,403)
        box('land',0,560,1280,718)
    if f==541:
        box('toe',528,417,977,569)
        box('ankle',585,83,954,379)
        box('field',0,320,268,686)
    if f==694:
        box('ground',700,591,1162,708)
        box('grass',58,395,153,446)
        box('ridge_far',735,218,912,301)
    lit={}
    base=luma(raw)
    for k in ['Noisy Image',*groups,'Remainder']:
        values=remainder if k=='Remainder' else rgb(k)
        y=luma(values)
        lit[k]={}
        for label,m in regions.items():
            q=y[m]
            lit[k][label]=dict(rgb=np.mean(values[m],axis=0,dtype=np.float64).tolist(),p95=float(np.quantile(q,.95)),
                delta_linear_y=float(q.mean()),without_linear_y=float((base[m]-q).mean()))
    return dict(frame=f,path=str(path.relative_to(OUT)),sha256=digest(path),
                residual_mean=float(abs(remainder).mean()),residual_max=float(abs(remainder).max()),groups=lit)


if __name__=='__main__':
    name=sys.argv[1]
    folder=BASE/name
    data=[]
    for file in sorted(folder.glob('take*/*.exr')):
        r=integrate(file)
        data.append(r)
        groups=r['groups']
        print(r['frame'],r['residual_mean'],r['residual_max'],list(groups))
        for label in groups['Noisy Image']:
            print(label,*[round(k[label]['delta_linear_y'],4) for k in groups.values()])
    save(folder/'contributions.json',data)


def fit(file):
    """小区画の露出比を初期値にする。最終判定は再レンダーした原画で行う。"""
    f=int(file.stem)
    prior=(OLD if f<=372 else OUT/'still04/keys')/file.with_suffix('.png').name
    if not prior.exists():return
    def blocks(y):
        return y.reshape(36,20,64,20).mean((1,3),dtype=np.float64).ravel()
    want=blocks(luma(load(prior)))
    got=blocks(luma(load(file.with_suffix('.png'))))
    layers0=layers(file)
    def y(name):return blocks(luma(np.stack([layers0['ViewLayer.'+name+'.'+c]for c in 'RGB'],-1)))
    names=['Common','Cliffs','Clouds','Grass','Soil','People','Fur','Dust']
    measured=np.stack([y('Combined_'+n)for n in names],axis=1)
    base=y('Noisy Image').clip(.002)
    factor=measured/base[:,None]
    target=np.exp(np.clip((want-got)/48,-2,1))-1
    out=np.zeros(len(names))
    for i in range(30):
        for j in range(len(names)):
            delta=factor@out-target
            w=1/(1+abs(delta)*5)
            x=factor[:,j]
            out[j]=np.clip((w*x)@(x*out[j]-delta)/(.28+(x*w)@x),-.97,.8)
    print(f,np.round(got.mean()-want.mean(),3),{n:round(float(s+1),3)for n,s in zip(names,out)},'residual',
        round(float(abs((1+factor@out).clip(.001)**1-np.exp((want-got)/48)).mean()),4),flush=True)
