"""離手点に対する走者の位置、放す前の押しと振り抜きを同時に求める。"""
from extension_fit import *
from scipy.spatial.transform import Rotation
# 既存の手関節の回転差から、前腕に対する手のレスト姿勢を推定する。
get=lambda k:Rotation.from_quat(data[k],scalar_first=True)
v=(get('elbow_q').inv()*get('wrist_q')).as_quat(scalar_first=True)
by={r['frame']:r['wrist_from_rest_deg']for r in json.loads((ROOT/'press10/grip.json').read_text())}
idx=np.array([i for i in range(len(v)) if data['frame'][i] in by])
q_rest=unit(np.linalg.lstsq(v[idx]*np.sign(v[idx,:1]),np.cos(np.radians([by[data['frame'][i]]for i in idx])/2),rcond=None)[0])
target_q=(get('wrist_q')*(get('elbow_q')*Rotation.from_quat(q_rest,scalar_first=True)).inv()).as_quat(scalar_first=True)
def flex(fore):
    old,new=unit(B),unit(fore)
    q=unit(np.c_[1+dot(old,new),np.cross(old,new)@M])
    return 2*np.degrees(np.arccos(np.clip(abs(dot(q,target_q)),0.,1.)))
DURATION=2.5
delta=np.array([-75.,152.,-2.5])
pre=np.array([-2.5,-1.9,-1.3,-.85,-.5,-.25,-.10,0.])
post=np.array([0.,.065,.15,.30,.55,.88,1.27,1.75])
def mat(k):return CubicSpline(k,np.eye(len(k)),bc_type='clamped')(np.clip(t,*k[[0,-1]]))
I,J=mat(pre),mat(post)
reference=json.loads((ROOT/'extend15/extension.json').read_text())
def build(k,d):
    a=np.array(reference[d])
    return CubicSpline(a[:,0],a[:,1],bc_type='clamped')(k)
base_pre=W+I[:,-1,None]*delta*.001
base_post=base_w+J[:,0,None]*delta*.001
base=np.where((t<=0)[:,None],base_pre,base_post)
def ctrl(x):
    return x[:10],x[10:20],x[20:30],x[30:48].reshape(-1,3),x[48:].reshape(-1,3)
def trial(x):
    drop,turn,pole,aa,bb=ctrl(x)
    r=np.deg2rad(L@drop)
    y=np.deg2rad(L@turn)
    p=np.deg2rad(base_p+P@pole)
    X,Y,Z=C.T
    px=X*np.cos(r)+Z*np.sin(r)
    d=np.stack([px*np.cos(y)-Y*np.sin(y),px*np.sin(y)+Y*np.cos(y),Z*np.cos(r)-X*np.sin(r)],axis=1)
    s=S+d-C
    w=base+.001*(I[:,1:-1]@aa+J[:,1:-1]@bb)
    n,u,h=basis(w-s)
    l=norm(w-s)
    along=(a*a-b*b+l*l)/(2*l)
    gap=np.sqrt(np.maximum(a*a-along*along,1e-7))
    e=s+n*along[:,None]+gap[:,None]*(u*np.cos(p[:,None])+h*np.sin(p[:,None]))
    return s,e,w,l
def cost(x,report=False):
    s,e,w,l=trial(x)
    ss,es,ws=map(length,(s,e,w))
    bend=flex(w-e)
    angle=deg(e-s,w-e)
    sa,ea,wa=[np.diff(z,n=2,axis=0)*fps**2 for z in (s-S,e,w)]
    forward=(w-e)[:,1]*1000
    projected=.88*forward+.48*(w-e)[:,0]*1000
    if report:
        return dict(elbow=angle[zero],reach=l.max(),min_deg=angle.min(),forward=forward[zero],lead=forward[zero-8],wrist=bend.max(),peak={k:[v.max(),ts[v.argmax()]]for k,v in zip('sew',(ss,es,ws))},acc=[norm(z).max()for z in (sa,ea,wa)])
    # 解放後に指が巻革を追い越さないよう、接触がなかった先行案の通過側を守る。
    ref=np.array(json.loads((ROOT/'extend23/result.json').read_text())['wrist'])
    target=CubicSpline(ref[:,0],ref[:,1:4],bc_type=((1,ref[0,4:]),(1,ref[-1,4:])))(t)-ref[0,1:4]
    diff=1000*(w-w[zero])-target
    loss=[np.maximum(0,diff[:,0]+.7)*((t>0)&(t<.81))*1.3,np.maximum(0,diff[:,2])*((t>0)&(t<.83))*.78,(l[zero]-.4558)*7200,np.maximum(0,l-.467)*24000,np.maximum(0,l-.465)*2100,
          np.minimum(0,projected[zero]-100)*.55,np.minimum(0,forward[zero]-60)*1.05,np.minimum(0,projected[zero-8]-55)*.43,
          np.maximum(0,bend-76)*2,np.maximum(0,ss-6.)*23*((ts> -1.92)|(ts< -2.2)),np.minimum(0,ss-6.94)*((ts>-2.1)&(ts< -2.0))*30,
          np.maximum(0,ws-17.86)*35,np.maximum(0,es-11)*7,
          np.maximum(0,es-10.45)*((ts>-.8)|(ts< -1.7))*16,
          np.minimum(0,es-10.9)*((ts>-1.22)&(ts< -1.03))*3,
          np.maximum(0,np.diff(ws))*(t[1:-1]>.04)*(t[1:-1]<1.25)*12,
          np.minimum(0,np.diff(ws))*(t[1:-1]>-1.7)*(t[1:-1]<-.02)*9,
          np.maximum(0,norm(sa)-285)*.06,np.maximum(0,norm(ea)-700)*.022,
          np.maximum(0,norm(wa)-1500)*.027,
          sa*.005,ea*.0015,wa*.001,
          np.diff(ea,axis=0)*.002,np.diff(wa,axis=0)*.001,
          x[:20]*.12,x[20:30]*.035,(w-W)*14,(s-S)*32,(e-E)*18,
          np.maximum(0,deg(w-e,B)-35)*.33,
          np.minimum(0,np.diff(e[:,1])*fps-3)*((ts>-1.25)&(ts<.6))*3]
    return np.concatenate([np.ravel(z)for z in loss])
x=np.zeros(66)
x[20:30]=np.array([48,20,-5,-24,-43,-52,-68,-44,45,82])-abs_p(kp[1:-1])
x[30:48]=np.outer([.14,.32,.54,.77,.93,.99],delta).ravel()
for i,d in enumerate(post[1:-1]):
    start=W[zero]*1000+delta
    q=1-np.exp(-d/.51)
    w=start+np.array([-26*q,295*q,6*(1-np.exp(-d/.035))-330*(d/1.75)**1.2])
    x[48+i*3:51+i*3]=w-1000*base[zero+round(64*d)]
if len(sys.argv)>2:x=np.array(json.loads((ROOT/sys.argv[1]/'result.json').read_text())['x'])
print(cost(x,True),flush=True)
result=least_squares(cost,x,max_nfev=205,ftol=.000003,verbose=1)
x=result.x
d=dict(x=x.tolist(),metrics=cost(x,True),delta=delta.tolist())
for k,v,knots in zip(('clavicle','yaw','pole','push','wrist'),ctrl(x),(kt,kt,kp,pre,post)):
    values=np.r_[np.zeros_like(v[:1]),v,np.zeros_like(v[:1])]
    if k=='push':values[-1]=delta
    if k=='wrist':values[0]=delta
    slopes=CubicSpline(knots,values,bc_type='clamped')(knots,1)
    if k=='pole':
        values+=abs_p(knots)
        slopes+=abs_p(knots,1)
    if k=='wrist':
        values+=1000*(abs_w(knots)-W[zero])
        slopes+=1000*abs_w(knots,1)
    d[k]=np.c_[knots,values,slopes].round(7).tolist()
(out/'result.json').write_text(json.dumps(d,indent=2))
print(d['metrics'],flush=True)
s,e,w,l=trial(x)
for i in range(zero-96,zero+96,4):
 print(t[i],np.round((e-s)[i]*1000),np.round((w-s)[i]*1000),*(round(length(v)[i],2)for v in(s,e,w)),round(deg(e-s,w-e)[i],1),round(flex(w-e)[i],1))
