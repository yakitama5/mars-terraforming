"""旧版の細分ステンシルと面距離ルーチンを使った、顎を支える左手の採寸。"""
import ctypes as ct
from sections import OLD,ROOT,np,json
D,I,P=ct.c_double,ct.c_int,ct.c_void_p
lib=ct.CDLL(str(OLD/'surfaces.dylib'))
for func,result,types in [('init',P,[I]),('release',None,[P]),('refit',None,[P,P,P]),('pair_distance',I,[P,P,I,D,P])]:
    f=getattr(lib,func)
    f.argtypes=types
    f.restype=result
class Patches:
    def __init__(self,tri,idx):
        self.tri=np.ascontiguousarray(tri[idx],'i')
        self.buf=lib.init(len(self.tri))
    def update(self,points):
        assert points.flags.c_contiguous and points.dtype==np.float64
        lib.refit(self.buf,points.ctypes.data,self.tri.ctypes.data)
    def gap(self,other,same=False):
        data=np.zeros(15)
        hits=lib.pair_distance(self.buf,other.buf,int(same),.03,data.ctypes.data)
        return -hits if hits else data[0]*1000
    def __del__(self):
        lib.release(self.buf)
def rotation(q):
    w,x,y,z=np.array(q)/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def euler(a):
    x,y,z=np.moveaxis(np.deg2rad(a),-1,0)
    u,v,w=np.cos([x,y,z])
    i,j,k=np.sin([x,y,z])
    r=np.array([[v*w,i*j*w-u*k,u*j*w+i*k],[v*k,i*j*k+u*w,u*j*k-i*w],[-j,i*v,u*v]])
    return np.moveaxis(r,[0,1],[-2,-1])
class Jaw:
    def __init__(self,f=121):
        self.f=f
        src=np.load(OLD/'stencil.npz')
        self.digits=[str(n) for n in src['Lkeys'][1:]]
        self.offset=np.array([src[n]for n in self.digits]).reshape(5,4,4,4)
        self.scales=np.array([src[n+'_size']for n in self.digits]).reshape(5,4,3)
        self.idx=src['Lidx']
        self.basis=src['Lmatrix'].astype(float)
        data=np.load(OLD/f'mesh/{f*32:07}.npz')
        self.points=data['xyz'].astype(float)
        tri=data['tri']
        tags=np.load(OLD/'topology.npz')['labels']
        self.face=Patches(tri,np.isin(tags,('Head','Neck'))[tri].any(1))
        self.face.update(self.points)
        self.pads={s:Patches(tri,np.char.startswith(tags,'L_'+s)[tri].any(1)) for s in ('Index','Mid','Thumb','Pinky','Ring')}
        self.hand=Patches(tri,np.isin(np.arange(len(tags)),self.idx)[tri].any(1))
        with (OLD/'complete.jsonl').open()as log:
            row=next(r for r in map(json.loads,log)if r['f']==f)
        meta=json.loads((OLD/'animated.json').read_text())
        self.angles=np.array([row['angles'][n]for n in self.digits if not n.endswith('4')]).reshape(5,3,3)
        self.wrist=np.array(row['angles']['L_PalmControl'])
        self.origin=np.array(row['arms']['L_Hand'][0])
        self.guide=rotation(row['arms']['L_Forearm'][1])@rotation(meta['neutral']['L'])
        self.frame=rotation(meta['palm']['L']).T
        self.base=self.place(self.wrist,self.angles)
        self.original=self.points[self.idx].copy()
    def place(self,w,a):
        spin=self.guide@euler(w)@self.frame
        m=np.broadcast_to(np.eye(4),(5,4,4,4)).copy()
        m[:,:3,:3,:3]=euler(a)
        m[:,:,:3,:3]*=self.scales[:,:,None,:]
        m=self.offset@m
        for j in range(1,4):m[:,j]=m[:,j-1]@m[:,j]
        matrices=np.concatenate((np.eye(4)[None],m.reshape(-1,4,4)))
        return self.basis@matrices[:,:3].transpose(0,2,1).reshape(-1,3)@spin.T+self.origin
    def sample(self,w,a):
        self.points[self.idx]=self.original+self.place(w,a)-self.base
        self.hand.update(self.points)
        out=[]
        for part in self.pads.values():
            part.update(self.points)
            out.append(round(part.gap(self.face),3))
        return out+[self.hand.gap(self.hand,True)]
if __name__=='__main__':
    case=Jaw()
    for t in range(9):
        w=case.wrist.copy()
        w[0]+=t
        print(t,case.sample(w,case.angles))

def check_jaw():
    from rehearsal import corrections
    out=[]
    for f in [87,100,111,115,121,127,130,131,132,133,134,135,136,137]:
        obj=Jaw(f)
        w=obj.wrist.copy()
        a=obj.angles.copy()
        delta=corrections(f)
        w[0]+=delta['L_PalmControl']
        for i,key in enumerate(obj.digits):
            if key in delta:
                a[i//4,i%4,0]+=delta[key]
        ix,mid,thumb,pinky,ring,self_gap=obj.sample(w,a)
        out.append(dict(f=f,index=float(ix),middle=float(mid),thumb=float(thumb),pinky=float(pinky),ring=float(ring),self_gap=float(self_gap),wrist=w.tolist()))
        print(f,round(w[0],1),ix,mid,thumb,round(self_gap,3))
    (ROOT/'survey'/'jaw-fit.json').write_text(json.dumps(out,indent=2))

def fitting_report():
    from rehearsal import corrections,pivot
    labels=np.load(OLD/'topology.npz')['labels']
    topo=np.load(OLD/'topology.npz')
    fore=np.char.startswith(labels,'R_')&~np.isin(labels,['R_Upperarm','R_Clavicle','R_Toe','R_Calf','R_Thigh','R_Foot','R_Forearm'])
    frames=(190,205,230,254,269,270,275,281,287,290,296,302,307,311,320,326,350)
    rows=[]
    for line in (OLD/'complete.jsonl').open():
        row=json.loads(line)
        f=int(row['f'])
        if f!=row['f'] or f not in frames:continue
        s,e,w=np.array([row['arms']['R_'+k][0]for k in ['Upperarm','Forearm','Hand']])
        tip=np.array(row['tip'])
        axis=tip-s
        axis/=np.linalg.norm(axis)
        data=np.load(OLD/f'mesh/{f*32:07}.npz')
        rule=data['rule'].astype(float)
        surface=Patches(topo['ruler'],np.arange(len(topo['ruler'])))
        surface.update(rule)
        pen=Patches(topo['pencil'],np.arange(len(topo['pencil'])))
        def turn(points):
            v=points-tip
            a=np.deg2rad(pivot(f))
            return np.ascontiguousarray(tip+v*np.cos(a)+np.cross(axis,v)*np.sin(a)+(axis@v.T)[:,None]*axis*(1-np.cos(a)))
        moved=turn(data['pen'])
        pen.update(moved)
        q=turn(data['xyz'][fore])
        left=Jaw(f)
        left.face=surface
        a=left.angles.copy()
        a[1,0,0]+=corrections(f)['L_Mid1']
        before=left.sample(left.wrist,left.angles)
        after=left.sample(left.wrist,a)
        h=turn(e[None])[0]
        rows.append(dict(f=f,shoulder_rotation_deg=pivot(f),pen_to_rule_mm=pen.gap(surface),
            fingertips_min_z_mm=1000*q[:,2].min()-782.5,tip_min_z_mm=1000*moved[:,2].min()-782.5,
            elbow_before=e.tolist(),elbow_after=h.tolist(),
            left_index_mm=after[0],left_middle_before_mm=before[1],left_middle_after_mm=after[1]))
        print(f,round(pivot(f),2),round(h[2]*1000.,1),round(rows[-1]['fingertips_min_z_mm'],1),after[:2])
    (ROOT/'survey'/'press-fit.json').write_text(json.dumps(rows,indent=2))
