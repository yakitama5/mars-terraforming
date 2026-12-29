"""月の中央断面と水平線の暗転位置を出力原画上で追う。"""
from sheets03 import *
from lab import plot

def tangent(row):
    eye=row['camera']
    p=np.array(row['sky']['center'])-eye['position_m']
    x,y,z=p@np.array(eye['camera_world'])[:3,:3]
    radius=row['sky']['radius']
    beta=1280*eye['lens_mm']/36.
    # 投影軸に平行な接線の交点。被写体の実距離と中心のずれも入れる。
    def limits(x,center):
        d=z*z-radius*radius
        return center+beta*(-x*z+np.array([-1,1])*radius*np.sqrt(x*x+d))/d
    return limits(x,640),limits(-y,360)

def follows(take):
    rows=[]
    for f in range(285,301):
        sample=read(take/f'frames/{f:04}.json')
        im=np.asarray(photo(take,f),dtype=float)@np.array([.2126,.7152,.0722])
        horizontal,vertical=tangent(sample)
        y=round(vertical.mean())
        scan=im[y-7:y+7].mean(axis=0)
        limb=[]
        for q,sign in zip(horizontal,[1,-1]):
            i=round(q)-5
            a=np.diff(scan[i:i+10])
            d=np.maximum(sign*a-12,0.)
            assert d.sum()>0
            limb.append(float(np.average(i+1+np.arange(len(d)),weights=d)))
        y0=T[f]['horizon_y']
        top=math.floor(y0)
        region=im[top:top+9]
        line=np.column_stack((region[:,:320],region[:,-320:])).mean(axis=1)
        a=np.maximum(-np.diff(line)-.15,0)
        horizon=float(np.average(top+1+np.arange(len(a)),weights=a))
        rows.append(dict(f=f,Y_sides=line.tolist(),edge=limb,width=limb[1]-limb[0],horizon=horizon,
            tangent=horizontal.tolist(),expected=float(horizontal[1]-horizontal[0]),infinite=y0))
    c=lambda k:np.array([r[k]for r in rows])
    t=c('f')
    plot(take/'qa/retreat.png','終端の原画　月幅と左右の水平線を画像から計測',t,[
        ('px',{'lunar width':c('width'),'projected':c('expected')}),
        ('px',{'edge':c('horizon'),'infinite':c('infinite')}),
        ('px/s',{'width':30*np.gradient(c('width')),'sea':30*np.gradient(c('horizon'))})])
    stats={k:dict(delta=float(np.ptp(c(k))),slope_s=float(np.polyfit(t/30,c(k),1)[0]),
                     largest_step=float(np.diff(c(k)).max()),lowest_step=float(np.diff(c(k)).min())) for k in ['width','horizon']}
    dump(take/'qa/retreat.json',dict(rows=rows,stats=stats))
    print('MEASURED',stats)
    assert stats['horizon']['slope_s'] < -22 and stats['width']['slope_s'] < -13

if __name__=='__main__':follows(CACHE/sys.argv[1])
