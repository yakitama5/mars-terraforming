"""鎖骨の振りと肘の面、離手後の解放弧を運動学だけで比較する。撮影にはSciPy不要。"""
import sys,json
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares


ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=ROOT/sys.argv[-1]
out.mkdir(exist_ok=True)
def cols(name):
    a=json.loads((ROOT/(name+'.json')).read_text())
    return {k:np.array([v[k]for v in a])for k in a[0]}
data=cols('whip04/after')
c=cols('extend00/clavicle')
M=np.array([[.9862856268882751,-.1650478094816208,0],[.1650478094816208,.9862856268882751,0],[0.,0.,1]])
S,E,W=[data[k]@M.T for k in ('shoulder','elbow','wrist')]
C=(c['R_Upperarm']-c['R_Clavicle'])@M.T
def norm(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/norm(a)[...,None]
def dot(a,b):return np.sum(a*b,axis=-1)
def length(p):return norm(np.diff(p,axis=0))*fps
def deg(a,b):return np.rad2deg(np.arccos(np.clip(dot(unit(a),unit(b)),-1,1)))
def basis(w):
    n=unit(w)
    u=unit(np.cross(n,[1,0,0]))
    h=np.cross(u,n)
    return n,u,h

step=64
fps=step*30
stride=64//step
t=data['frame'][::stride]-688
zero=np.argmin(abs(t))
S,E,W=[v[::stride]for v in (S,E,W)]
C=CubicSpline((c['t']-720),C)(t)
A,B=E-S,W-E
a,b=norm(A[zero]),norm(B[zero])
# 骨盤と上体の原板振動は変えない。新設した肩の振りによる変化だけを評価する。
n,u,h=basis(W-S)
theta=np.degrees(np.arctan2(dot(A,h),dot(A,u)))
base_elbow=length(E)
base_wrist=length(W)
target=base_elbow.copy()
ts=t[1:]-.5/step
target+=2.2*np.exp(-((ts+1.22)/.30)**2)-1.9*np.exp(-((ts+.49)/.30)**2)
target+=.75*np.exp(-((ts+.035)/.16)**2)
# 各端の傾きゼロ。最適化は位置そのものと元の軌道からの差で行う。
kt=np.array([-2.5,-1.4,-.85,-.50,-.25,-.105,.015,.16,.40,.77,1.32,2.25])
kp=np.array([-2.375,-1.65,-1.27,-.90,-.50,-.20,0.,.24,.52,.93,1.50,2.25])
kw=np.array([0.,.18,.42,.75,1.18,1.75])
def basis_matrix(k):
    return CubicSpline(k,np.eye(len(k)),bc_type='clamped')(np.clip(t,k[0],k[-1]))[:,1:-1]
L,P,H=[basis_matrix(k)for k in (kt,kp,kw)]
def base_curve(kt,values):
    # 端は補正区間の外から速度を引き継ぐ。
    i=((kt-t[0])*step).astype(int)
    v=np.gradient(values,axis=0)*step
    old=CubicSpline(t,values)(kt)
    spline=CubicSpline(kt,old,bc_type=((1,v[i[0]]),(1,v[i[-1]])))
    return np.where(((t>=kt[0])&(t<=kt[-1])).reshape((-1,)+(1,)*(values.ndim-1)),spline(t),values),spline
base_p,abs_p=base_curve(kp,theta)
base_w,abs_w=base_curve(kw,W)
# 槍の速度を離手後の曲線へ渡す。
v0=(3*(data['wrist'][192]@M.T)-4*(data['wrist'][191]@M.T)+(data['wrist'][190]@M.T))*32
abs_w=CubicSpline(kw,abs_w(kw),bc_type=((1,v0),(1,abs_w(kw[-1],1))))
base_w=np.where(((t>=0)&(t<=kw[-1]))[:,None],abs_w(t),W)
def controls(x):
    return (x[:10],x[10:20],x[20:30],x[30:].reshape(-1,3))
def solve(x):
    drop,turn,pole,hand=controls(x)
    r=np.deg2rad(L@drop)
    y=np.deg2rad(L@turn)
    p=np.deg2rad(base_p+P@pole)
    X,Y,Z=C.T
    px=X*np.cos(r)+Z*np.sin(r)
    d=np.stack([px*np.cos(y)-Y*np.sin(y),px*np.sin(y)+Y*np.cos(y),Z*np.cos(r)-X*np.sin(r)],axis=1)
    s=S+d-C
    w=base_w+(H@hand)*.001
    n,u,h=basis(w-s)
    l=norm(w-s)
    along=(a*a-b*b+l*l)/(2*l)
    gap=np.sqrt(np.maximum(a*a-along*along,1e-7))
    e=s+n*along[:,None]+gap[:,None]*(u*np.cos(p[:,None])+h*np.sin(p[:,None]))
    return s,e,w,l
def obj(x,report=False):
    s,e,w,l=solve(x)
    es,ss,ws=length(e),length(s),length(w)
    accw=np.diff(w,n=2,axis=0)*fps*fps
    acce=np.diff(e,n=2,axis=0)*fps*fps
    accs=np.diff(s-S,n=2,axis=0)*fps*fps
    angle=deg(e-s,w-e)
    if report:
        r=dict(velocity_max={k:[float(max(v)),float(ts[v.argmax()])]for k,v in [('elbow',es),('shoulder',ss),('wrist',ws)]},acc_max={k:float(max(norm(v)))for k,v in [('elbow',acce),('shoulder_change',accs),('wrist',accw)]},elbow_deg=float(angle[zero]),min_deg=float(min(angle)),max_mm={k:float(max(norm(v)*1000))for k,v in [('shoulder',s-S),('elbow',e-E),('hand',w-W)]},forearm_change_deg=float(max(deg(w-e,B))),length_max=float(max(l)))
        return r
    dz=np.diff(e[:,2])*fps
    forward=np.diff(e[:,1])*fps
    losses=[np.maximum(0,dz+.16)*((ts>-.67)&(ts<.7))*7,
            np.minimum(0,dz-.1)*((ts> -2.3)&(ts< -1.25))*2.,
            np.minimum(0,forward-4.)*((ts>-.5)&(ts<.5))*3,(es-target)*1.2,np.maximum(0,ss-5.19)*9,np.maximum(0,ws-18.1)*10,
            np.maximum(0,es-10.13)*((ts>-1.05)|(ts< -1.55))*5,
            np.minimum(0,es-10.55)*((ts>-1.26)&(ts< -1.12))*2,
            (angle[zero]-43.5)*5,np.minimum(0,angle-18)*2,np.maximum(0,l-.467)*1000,
            (s-S)*35,(e-E)*18,(w-W)*47,
            np.maximum(0,norm(accs)-235)*.01,accs*.005,acce*.0015,accw*.001,
            np.maximum(0,norm(accw)-1050)*.021,np.maximum(0,norm(acce)-530)*.015,
            np.maximum(0,np.diff(ws)+.002)*((t[1:-1]>0)&(t[1:-1]<1.6))*38,
            np.diff(acce,axis=0)*.003,np.diff(accw,axis=0)*.001,
            np.maximum(0,deg(w-e,B)-12)*.45, np.minimum(0,np.diff(angle))*((ts>.60)&(ts<1.68))*6,x[:20]*.08,x[20:30]*.045]
    return np.concatenate([np.ravel(v)for v in losses])
if __name__=='__main__':
    x=np.zeros(42)
    print('base',obj(x,True),flush=True)
    x[:10]=[1,3,7,11,14,11,5,1,0,0]
    old=json.loads((ROOT/'extend05/fit.json').read_text())
    x=np.array(old['coeff'])
    for j in (0,10):
        x[j:j+10]=CubicSpline(old['clavicle'],np.r_[0,x[j:j+10],0],bc_type='clamped')(kt[1:-1])
    print('initial',obj(x,True),flush=True)
    result=least_squares(obj,x,max_nfev=130,ftol=1.e-6)
    print(result.nfev,result.cost,result.message,flush=True)
    x=result.x
    print('chosen',obj(x,True),flush=True)
    print(np.round(x,3),flush=True)
    d=dict(guess=obj(np.zeros_like(x),True),chosen=obj(x,True),coeff=x.tolist(),clavicle=kt.tolist(),pole=kp.tolist(),wrist=kw.tolist())
    (out/'fit.json').write_text(json.dumps(d,indent=2)+'\n')
    for k,v in zip(('clavicle','yaw','pole','wrist'),controls(x)):
        knots=kt if k in ('clavicle','yaw')else kp if k=='pole'else kw
        values=np.r_[np.zeros_like(v[:1]),v,np.zeros_like(v[:1])]
        slopes=CubicSpline(knots,values,bc_type='clamped')(knots,1)
        if k=='pole':
            values+=abs_p(knots)
            slopes+=abs_p(knots,1)
        if k=='wrist':
            values+=1000*(abs_w(knots)-W[zero])
            slopes+=1000*abs_w(knots,1)
        d[k]=np.c_[knots,values,slopes].round(7).tolist()
    (out/'controls.json').write_text(json.dumps(d,indent=2)+'\n')
    s,e,w,l=solve(x)
    print('F    肩変位mm    肘速度    手首速度   肘角度    肘加速度   手首加速度')
    for i in range(zero-32,zero+24,2):
        print(t[i]+688,np.round((s-S)[i]*1000,1),round(length(e)[i],2),round(length(w)[i],2),round(deg(e-s,w-e)[i],2),
              *(round(norm(np.diff(p,n=2,axis=0))[i-1]*fps**2,1)for p in(e,w)))
