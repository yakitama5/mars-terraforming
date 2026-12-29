"""右手の最大屈曲と広い差分窓での減速量を追加で評価。"""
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
def acc(p,step):return norm(p[2*step:]+p[:-2*step]-2*p[step:-step])*(fps/step)**2
def add(x,report=False):
    s,e,w,l=solve(x)
    bend=flex(w-e)
    levels={k:acc(w,k)[zero-k:zero+65-k] for k in [1,8,16,32,64]}
    if report:
        return dict(**obj(x,True),wrist_rest_deg=max(bend),peak_s=max(acc(s,1)),
                    acceleration={k:max(v)for k,v in levels.items()})
    speed=length(e)
    return np.r_[obj(x),np.maximum(0,length(s)-5.16)*(ts> -1.9)*15,np.maximum(0,bend-75)*1.45,
                 np.minimum(0,np.diff(e[:,2])*fps-.08)*((ts>-2.3)&(ts< -1.45))*4,
                 np.maximum(0,np.diff(e[:,2])*fps+.12)*((ts>-.65)&(ts<.55))*6,
                 np.maximum(0,acc(s,1)-415)*.05,
                 np.maximum(0,levels[16]-737)*.11,np.maximum(0,levels[32]-489)*.14,
                 np.maximum(0,levels[64]-291)*.21,
                 np.maximum(0,speed-10.18)*((ts>-1.09)&(ts<-.5))*9,
                 np.minimum(0,speed-10.82)*((ts>-1.28)&(ts< -1.12))*4]
x=np.array(json.loads((ROOT/'extend06/fit.json').read_text())['coeff'])
print('initial',add(x,True))
result=least_squares(add,x,max_nfev=120,ftol=1e-6)
print(result.nfev,result.cost)
x=result.x
print('chosen',add(x,True))
d=dict(chosen=add(x,True),coeff=x.tolist(),clavicle=kt.tolist(),pole=kp.tolist(),wrist=kw.tolist())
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
