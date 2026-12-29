"""中央ピラー。窓を傷めないよう実際の外周から座面を取り、低頭の鋲と座金を削り出す。"""
import numpy as np
from stud import stud

def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)

def rails(marks):
    right,top=marks[23,:3]-marks[4,:3],marks[3,:3]-marks[5,:3]
    front=unit(np.cross(right,top))
    if front[0]<0:front=-front
    return np.array([unit(np.cross(top,front)),unit(top),front]),(marks[5,:3]+marks[22,:3])*.5

def machinist(p,marks):
    basis,mid=rails(marks)
    x,y,z=basis
    normal=unit(z-.042*x+.007*y)
    new=p.copy()
    positions=[]
    heads=[]
    weights=np.zeros(len(p))
    for j in (3,4,5,12,22,23):
        mark=marks[j,:3]
        d=p-mark
        h=d@normal
        u,v=d@x,d@y
        r=np.hypot(u,v)
        crown=(h>-.0075)&(h<.004)&(r<.033)
        assert crown.sum()>=5,(j,crown.sum())
        uv=np.stack([u[crown],v[crown]],axis=1)
        centre=np.linalg.lstsq(np.c_[2*uv,np.ones(len(uv))],(uv*uv).sum(1),rcond=None)[0][:2]
        q=mark+centre@basis[:2]
        h=(p-q)@normal
        radial=np.linalg.norm((p-q)-h[:,None]*normal,axis=1)
        ring=(radial<.037)&(radial>.016)&(h<-.0075)&(h>-.02)
        assert ring.sum()>=3,(j,ring.sum())
        recess=float(np.median(h[ring]))
        # 高い旧頭は平面に戻し、裏側やゴムには変位を与えない。接触パッチの外で減衰。
        blend=np.clip((.040-radial)/.010,0.,1.)*np.clip((h+.021)/.004,0.,1.)
        blend[h>.006]=0.
        # 旧頭の壁をつぶし切ると幅ゼロの三角面になる。座金の厚みの中に逃がす。
        new+=((recess-h)*blend*.946)[:,None]*normal
        weights=np.maximum(weights,blend)
        centre=q+recess*normal
        radius=.0265
        s=stud(centre,normal,radius,36)
        heads.append(s)
        positions.append(dict(i=j,centre=centre.tolist(),n=normal.tolist(),r=radius,
                      moved=int((blend>0.).sum()),old_top=int(crown.sum()),seat_depth=float(recess)))
    return new,weights,heads,positions

def highlight(p,tri,marks):
    # 平板・断面・面取りに分け、平板の法線が狭い面取りを越えないようコーナーに保存する。
    basis,mid=rails(marks)
    a,b,c=p[tri].transpose(1,0,2)
    n=unit(np.cross(b-a,c-a))
    q=((a+b+c)/3-mid)@basis.T
    x,y,z=q.T
    X,Y,Z=(n@basis.T).T
    edge=np.clip((.148-abs(x))/.014,0.,1.)*np.clip((abs(x)-.081)/.012,0.,1.)
    side=edge*np.clip((y+.033)/.061,0.,1.)*np.clip((.603-y)/.061,0.,1.)
    side*=np.clip((z+.146)/.033,0.,1.)*np.clip((.012-z)/.025,0.,1.)
    seat=np.clip((.104-abs(x))/.017,0.,1.)*np.clip((y+.058)/.019,0.,1.)*np.clip((.61-y)/.045,0.,1.)
    seat*=np.clip((z+.039)/.021,0.,1.)*np.clip((Z-.83)/.11,0.,1.)
    plate=np.clip((.034-abs(x))/.026,0.,1.)*np.clip((y+.15)/.046,0.,1.)*np.clip((-.022-y)/.043,0.,1.)
    plate*=np.clip((Z-.863)/.097,0.,1.)*np.clip((z+.118)/.043,0.,1.)
    angle=np.arctan2(X,Z)
    straight=np.where(abs(angle)<.465,-.044,np.where(abs(abs(angle)-np.pi/2)<.45,np.sign(angle)*1.553,angle))
    across=unit(np.cos(straight)[:,None]*basis[2]+np.sin(straight)[:,None]*basis[0])
    outer=unit(basis[2]-.044*basis[0]+.003*basis[1])
    face=np.where((seat+plate>side)[:,None],outer,across)
    follow=np.clip((.395-abs(Y))/.199,0.,1.)
    blend=np.maximum(.96*side,.97*seat)*follow
    return unit(.046*n+.954*face),np.maximum(blend,plate),seat,plate
