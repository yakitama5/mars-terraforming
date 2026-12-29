"""実評価三角形で組み付け間隔、かしめの保持、振り角、光学系の不変を検査。"""
from pullK import *
from fitting import Patches,ROOT,lib,json
from instrument_faces import facets
from islands04 import components
from shellJ import angle
from seattools04 import mass,support
import sys

def surface(q,t):
    face=Patches(t,np.arange(len(t)))
    face.update(np.ascontiguousarray(q*.001,'d'))
    return face

def split(p,t):
    out=[]
    for v,f in components(p,t):
        mapping=np.cumsum(v)-1
        out.append((p[v],mapping[t[f]].astype('i')))
    return sorted(out,key=lambda z:z[0][:,2].mean())

def chain(mesh):
    p,t=mesh['5p'],mesh['5t'].astype('i')
    parts=split(p,t)
    assert len(parts)==83
    return parts,p,t

def pairs(parts):
    trees=[surface(*piece)for piece in parts]
    data=[]
    for i,j in [(i,i+d)for d in (1,2)for i in range(len(parts)-d)]:
        d=np.zeros(15)
        hits=lib.pair_distance(trees[i].buf,trees[j].buf,0,.03,d.ctypes.data)
        data.append(dict(i=i,j=j,hits=int(hits),gap_mm=d[0]*1000.,point=(d[3:6]*1000.).tolist()))
    for parity,jump in [(0,1),(1,1),(0,2),(1,2)]:
        sub=[a for a in data if a['i']%2==parity and a['j']-a['i']==jump]
        print(parity,jump,len(sub),sum(r['hits']for r in sub),span(r['gap_mm']for r in sub),sub[0],flush=True)
    return data

def span(arr):
    q=list(arr)
    return [float(min(q)),float(max(q))]
def articulate(parts):
    # 傾斜は連結軸の頭の中心を回転中心として扱う。端の受けにも同じ角度を与える。
    data=[]
    for bead in range(1,83,2):
        q,t=parts[bead]
        core=surface(q,t)
        for s in [-1,1]:
            z=LOW+PITCH*(bead*.5)+s*HALF
            anchor=q.mean(0)+[0.,0.,s*HALF]
            a,b=parts[bead+s]
            active=surface(a,b)
            other=surface(*parts[bead-s])
            for degree in [-12,-6,6,12]:
                for az in [0.,90.]:
                    u,v=np.deg2rad([az,degree])
                    x=np.array([cos(u),sin(u),0.])
                    zaxis=np.array([0.,0.,1.])
                    r=np.eye(3)+(cos(v)-1.)*(np.outer(x,x)+np.outer(zaxis,zaxis))+sin(v)*(np.outer(x,zaxis)-np.outer(zaxis,x))
                    rotated=(a-anchor)@r.T+anchor
                    active.update(rotated*.001)
                    dist=core.gap(active)
                    d=other.gap(active)
                    data.append([bead,s,degree,az,dist,d])
    print('rotation',len(data),span(i[-2]for i in data),span(i[-1]for i in data),flush=True)
    return data

def sizes(parts):
    size=[]
    for i in range(1,83,2):
        h=LOW+PITCH*(i*.5)
        p,t=parts[i]
        q=p-p.mean(0)
        r=np.linalg.norm(q[:,:2],axis=1)
        side=np.linalg.norm(q,axis=1)
        # 受けの巻き込みを除く、外球と内壁それぞれの実面で肉厚を測る。
        o=t[(side[t]>2.17).all(1)]
        w=t[(np.abs(side[t]-INNER)<.012).all(1)]
        wall=surface(p,o).gap(surface(p,w))
        a=parts[i-1][0]-p.mean(0)
        shaft=np.linalg.norm(a[(a[:,2]<-1.756)&(a[:,2]>-2.65),:2],axis=1)
        eq=np.linalg.norm(a[abs(a[:,2]+HALF)<.065,:2],axis=1)
        head_r=eq.min()
        through=r[(np.abs(q[:,2])>1.50)&(np.abs(q[:,2])<1.92)&(r<.7)]
        assert len(through)>=4*N

        # 多角形の辺中央における投影半径を保持の下限とする。
        size.append(dict(id=i,outer=2*r.max(),hole=2*r.min(),wall=wall,shaft=2*np.median(shaft),
                         head=2*np.median(eq),retention=head_r*cos(pi/N)-through.max(),free_radius=r.min()*cos(pi/N)-shaft.max()))
    print('dimensions',{k:span(row[k]for row in size)for k in size[0]},flush=True)
    return size

def inspect(name):
    assert name.startswith('fitChain')
    folder=ROOT/name
    raw=np.load(ROOT/'fit56/assembly.npz')
    mesh=np.load(folder/'assembly.npz')
    parts,p,t=chain(mesh)
    base=facets(p[:,[1,0,2]],t,mesh['5m'])
    base['angles']=angle(p,t)
    report=dict(parts=len(parts),topology=base,static=pairs(parts),dimensions=sizes(parts))
    wire=surface(p,t)
    other={}
    for i in range(10):
        if i==5:continue
        pos=mesh[f'{i}p']
        assert np.array_equal(pos,raw[f'{i}p'])
        tri=mesh[f'{i}t']
        assert np.array_equal(tri,raw[f'{i}t'])
        d=np.zeros(15)
        shape=surface(pos,tri)
        hits=lib.pair_distance(wire.buf,shape.buf,0,1.,d.ctypes.data)
        other[i]=dict(hits=int(hits),gap_mm=1000*d[0],nearest=(d[3:9]*1000.).tolist())
    report['other']=other
    print('other',[(i,a['hits'],round(a['gap_mm'],5))for i,a in other.items()],flush=True)
    report['z_range_mm']=span(p[:,2])
    report['prior_z_mm']=span(raw['5p'][:,2])
    report['rotation']=articulate(parts)
    (folder/'test.json').write_text(json.dumps(report,indent=2))
    assert base['self_mm']>0 and all(r[-1]>0 and r[-2]>0 for r in report['rotation'])
    assert not any(a['hits']for a in other.values())
if __name__=='__main__':inspect(sys.argv[1])
