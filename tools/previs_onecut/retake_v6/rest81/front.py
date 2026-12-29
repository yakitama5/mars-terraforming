"""斜光の方向を揃え、手首と指の輪郭をCPUの画素検査で比べる。完成画には使わない。"""
import ctypes as ct
import sys
from pathlib import Path
import cv2,numpy as np

root=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/rest81'
def surfaces(xyz,abc,w,h):
    p=np.require(xyz,'f',requirements=['C'])
    q=np.require(abc,'i',requirements=['C'])
    assert p.ndim==q.ndim==2 and p.shape[1]==q.shape[1]==3
    assert np.isfinite(p).all() and np.max(np.abs(p))<1.e6
    f=ct.CDLL(str(root/'surface.dylib')).surfaces
    f.argtypes=[ct.c_int]*4+[ct.c_void_p]*5
    f.restype=ct.c_int
    out=(np.empty((h,w),'f'),np.empty((h,w),'i'),np.empty((h,w,3),'f'))
    if f(w,h,len(p),len(q),*[t.ctypes.data for t in (p,q,*out)])!=0:
        raise ValueError('三角網の面番号または大きさ')
    return out

def check():
    p=np.array([[0,0,1],[2,0,2],[0,2,4],[2,2,4]],'f')
    a=np.array([[0,1,2],[3,2,1]],'i')
    z,q,b=surfaces(p,a,3,3)
    assert q.tolist()==[[0,0,-1],[0,1,-1],[-1,-1,-1]]
    assert np.allclose(b[0,0],np.array([8,2,1])/11)
    assert abs(z[0,0]-16/11)<1.e-6
    assert np.isposinf(z[2,2])
    for sign in (1,-1):
        near=p.copy()
        near[:,2]*=.5
        z,t,b=surfaces(np.vstack((p,near)),np.vstack((a,a+4))[:,::sign],2,2)
        assert np.allclose(z[0,0],8/11) and (t>=2).all()
        near[1,2]=-1.
        assert (surfaces(near,a,2,2)[1]==-1).all()
    try:surfaces(p,a+1,2,2)
    except ValueError:pass
    else:raise AssertionError

def view(p,tri,focal,scale=3,box=(847,298,147,149)):
    w,h=box[2]*scale,box[3]*scale
    u,v,d=p.T
    pix=np.stack(((640-box[0]-u*focal/d)*scale,(360-box[1]+v*focal/d)*scale,-d),axis=1)
    z,t,b=surfaces(pix,tri,w,h)
    x,y,k=p[tri].transpose(1,0,2)
    g=np.cross(y-x,k-x)
    ng=sum(np.stack([np.bincount(ia,c,minlength=len(p))for c in g.T],axis=-1)for ia in tri.T)
    normal=ng/np.maximum(np.linalg.norm(ng,axis=1)[:,None],1.e-8)
    use=t>=0
    shading=np.zeros((h,w,3))
    shading[use]=np.einsum('ijk,ij->ik',normal[tri[t[use]]],b[use])
    dt=z.copy()
    dt[~use]=1.e6
    ao=np.zeros_like(z)
    for length in [2,5,11]:
        for a in np.arange(10)*np.pi/5:
            dx,dy=np.rint(np.array([np.cos(a),np.sin(a)])*length*scale).astype(int)
            gap=dt-np.roll(dt,(dx,dy),axis=(0,1))
            ao+=np.clip((gap-length*.45)/(2.*length),0.,1.)*np.clip((50.-gap)/17.,0.,1.)
    cone=np.clip(1.-ao/27.,.2,1.)
    front=np.maximum(0.,shading@np.array([-.74,.48,.47]))
    back=np.maximum(0.,shading@np.array([.74,.65,-.15]))
    field=cone*(46.+175.*front+80.*back)
    field[~use]=10.
    return np.uint8(np.clip(field,0,255))

def sheet(name,indices,cols=3):
    table=np.load(root/(name+'.npz'))
    stack,tri,f=table['frames'],table['face'],table['focal']
    ims=[]
    for i in indices:
        p=view(stack[i],tri,float(f),2)
        cv2.putText(p,str(i),(4,24),cv2.FONT_HERSHEY_SIMPLEX,.64,243,1,cv2.LINE_AA)
        ims.append(p)
    while len(ims)%cols:ims.append(0*ims[0])
    cv2.imwrite(str(root/(name+'-study.png')),np.vstack([np.hstack(ims[i:i+cols])for i in range(0,len(ims),cols)]))

if __name__=='__main__':
    check()
    sheet(sys.argv[1],[int(x)for x in sys.argv[2:]])
