"""指先の押さえ量を実際の六角面へ戻し、接触までの摺動を少なくする。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stabilize04 import *
def pack(row):
    return np.r_[row['off'],row['q'],np.asarray(row['a']).flatten()]
def unpack(vec):
    return Quaternion(vec[3:7]).normalized(),vec[7:].reshape((5,3,3)).copy(),vec[:3].copy()
def barrier(tip):
    v=tip[:,:2]
    i=np.argmax((v@n2).min(axis=0)-r2)
    th=3*i+np.arange(-3,3.1,.25)
    ds=(v@tangents(th)).min(axis=0)-4.5*np.cos(np.radians((th+30)%60-30))
    return ds.max()
def support(p):
    take=p.pen
    start=take[take[:,2]<.08]
    ferrule=take[take[:,2]>.12]
    slope=0.
    for _ in range(9):
        low=start[:,1]+start[:,2]*slope
        hi=ferrule[:,1]+ferrule[:,2]*slope
        a=start[low.argmin()];b=ferrule[hi.argmin()]
        slope=-(b[1]-a[1])/(b[2]-a[2])
    y=-(a[1]+a[2]*slope)/math.hypot(1,slope)+.00009
    return float(math.degrees(math.atan(slope))),float(y),list(map(as_list,(a,b)))
def solve_grip(p,nn):
    scipy()
    from scipy.interpolate import CubicSpline
    from scipy.ndimage import gaussian_filter1d
    c=Contact(p)
    knots=read(HAND/'tripod.json')
    a=np.array([pack(r)for r in knots])
    # 四元数の符号を揃えた後に平滑化。端の指、親指の既存対立軸は保持する。
    for i in range(1,len(a)):
        if np.dot(a[i-1,3:7],a[i,3:7])<0:a[i,3:7]*=-1
    ga=gaussian_filter1d(a,.86,axis=0,mode='nearest')
    ga[0]=a[0]
    ga[-1]=a[-1]
    ref=CubicSpline(np.linspace(0,1,len(ga)),ga)
    tilt,height,anchors=support(p)
    print('pen',tilt,height,anchors)
    solved=[]
    for i in range(nn+1):
        t=i/nn
        q,a,off=unpack(ref(t))
        direct=c.pos(q,a,off)
        initial=np.array([barrier(tip)for tip in direct])
        aim=np.array([.21,max(.2,initial[1]),.22])
        if t>.69:aim[1]=.19
        for _ in range(4):
            P=c.pos(q,a,off)
            now=np.array([barrier(tip)for tip in P])
            residual=aim-now
            if abs(residual).max()<.006:break
            k=[(j,i,h)for j in (0,1,4) for i,h in ((0,0),(0,2),(1,0),(2,0))]
            A=[]
            for j,i0,h in k:
                g=a.copy();g[j,i0,h]+=.01
                index=(0,1,4).index(j)
                slope=(barrier(c.pos(q,g,off)[index])-now[index])/.01
                A.append(slope)
            J=np.asarray(A).reshape(3,4)
            for j,delta in zip(k,(J*residual[:,None]/(.001+np.sum(J**2,axis=1,keepdims=True))).flatten()):
                a[j]+=delta
        if i%4==0:
            print('T',round(t,3),end=' ')
            Solver.status(c,t,(q,a,off))
        solved.append(dict(t=t,q=list(q),a=a.tolist(),off=off.tolist()))
    dump(HAND/'seated.json',dict(angle=tilt,offset=height,contacts=anchors,rows=solved))
if __name__=='__main__':
    p=Pads(bpy.context.scene);prep(p)
    solve_grip(p,96)
