"""補助光の実直径221mm。光軸直交平面上で笠との交線を測る。"""
from after10 import *
def planes():
    result={}
    for name,center in [('fit47',[-572.,635.,1074.]),('fit49',[-517.,626.,1075.])]:
        data=np.load(ROOT/name/'assembly.npz')
        p=data['0p']
        t=data['0t'][data['0m']!=0]
        s,c=np.sin(np.deg2rad(38)),np.cos(np.deg2rad(38))
        room=p@np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])+[-718.,620.,1057.]
        axis=[342.,490.,1088.]-np.array(center)
        axis/=np.linalg.norm(axis)
        u=np.cross([0.,0.,1.],axis)
        u/=np.linalg.norm(u)
        v=np.cross(axis,u)
        q=(room-center)@np.stack([u,v,axis],1)
        rays=slice_mesh(q,t,2,0.)
        hit=np.linalg.norm(rays[:,:,:2],axis=2).min(1)<110.5 if len(rays) else []
        result[name]=dict(center=center,crossed=int(np.sum(hit)),max_plane_mm=float(q[t,2].max()))
    print(result)
    assert result['fit47']['crossed'] and result['fit49']['max_plane_mm']<0.
    (ROOT/'fit49/plane.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':planes()
