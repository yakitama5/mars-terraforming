"""窓の上辺と側辺の鋲を追加する前に、座金と旧外板が離れていないことを調べる。"""
from timeline import *
import ast
import numpy as np
sys.path.insert(0,str(SRC/'scene07'))
from fasteners import unit
marks=np.array(ast.literal_eval(next(a.value.args[0]for a in ast.parse((SRC/'scene07/laminate07.py').read_text()).body if isinstance(a,ast.Assign)and a.targets[0].id=='STUDS')))[:,:3]
z=np.load(OUT/'scene07/chartPort06/tripo_node_01a28cea.npz')
p=z['xyz'];t=z['tri']
from outer07 import replace
from fasteners import machinist


def seat(q,t,part,n=64):
    from front_faces import front_faces
    axis=np.array(part['n'])
    right=unit(np.cross(axis,[0.,0.,1.]))
    up=unit(np.cross(right,axis))
    r=part['r']
    xyz=(q-part['centre'])@np.stack([right,up,axis]).T
    xyz[:,2]=1000.-xyz[:,2]
    m=np.max(np.linalg.norm(xyz[t,:2],axis=-1),axis=1)<.28
    a=np.arange(n)*2*np.pi/n
    xy=np.stack([np.cos(a),np.sin(a)],-1)[None]*r*np.array([.57,.8,.956,.998])[:,None,None]
    faces,bary,depth=front_faces(xyz,t[m],xy.reshape(-1,2),1000.,[0.,0.])
    assert min(faces)>=0
    heights=(1000.-depth).reshape(-1,n)
    return heights

def verify():
    shell,_,_,_=machinist(p,marks)
    q,w,screws,parts=replace(shell,marks)
    ids=(w[t].max(1)>0.)
    def area(vertices):
        a,b,c=vertices[t[ids]].transpose(1,0,2)
        return np.cross(b-a,c-a)
    a=area(shell)
    ratios=(a*area(q)).sum(1)/np.maximum(1.e-17,(a*a).sum(1))
    assert ratios.min()>.04
    print('SHELL',int(ids.sum()),round(float(ratios.min()),6))
    for k,(v,tri,j)in zip(parts,screws):
        height=seat(q,t,k,n=256)
        low=((v-k['centre'])@k['n']).min()
        high=.08*k['r']
        assert height.min()>low and height.max()<high
        k.update(support=height.size,back=float(low),min_z=float(height.min()),max_z=float(height.max()),
                 trough=float(high),clearance=float(min(height.min()-low,high-height.max())))
        print(k['i'],round(k['clearance']*1000.,3))
    target=OUT/'master_tests/port'
    target.mkdir(exist_ok=True,parents=True)
    dump(target/'outer.json',dict(parts=parts,faces=int(ids.sum()),area=float(ratios.min()),
         source=sha(SRC/'scene07/outer07.py'),profile=sha(SRC/'scene07/stud.py')))


if __name__=='__main__':verify()
