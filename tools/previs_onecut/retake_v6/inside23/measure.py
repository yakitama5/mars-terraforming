import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
import reverse_hold as r
args=sys.argv[sys.argv.index('--')+1:]
label=args[0]
if label.startswith("e"):import candidate as r
if label.startswith("f"):import recoil as r
directory=out/label
directory.mkdir(exist_ok=True)
r.ROLL,r.SHIFT,r.GAP,r.TURN=map(float,args[1:5])
frame(639)
g=c.bpy.context.evaluated_depsgraph_get()
base=millimeters(grip.xyz(b.evaluated_get(g),s),s['holds']['R'])
if r.TURN!=0: print(r.fit(arm,s,b,w),flush=True)
frame(640)
wood=millimeters(grip.xyz(w,s),s['holds']['R'])
shaft=contact_check.tree(wood,grip.faces(w))
tri=grip.faces(b)
active=np.isin(np.load(out/'rest.npz')['g'],[56,60])
faces=tri[active[tri].all(1)]
ids,remap=np.unique(faces,return_inverse=True)
tris=remap.reshape(-1,3).tolist()
u,v,t=base[faces].mean(1).T
index=(abs(u-48)<12)&(v>-12)&(t<-.8)
thumb=(abs(u-47)<10)&(t>3)&(v>6)&(np.hypot(v,t)<16)
palm=(t>=3)&~thumb
def check(n):
    frame(n)
    obj=b.evaluated_get(g)
    q=millimeters(grip.xyz(obj,s),s['holds']['R'])
    if n.is_integer() and 371<=n<=721:
        camera=c.read(BASE/f"masterV6_01/frames/{int(n):04d}.json")["camera"]
        pv=np.array(camera["projection"])@np.linalg.inv(camera["camera_world"])@np.array(s.matrix_world)
        selected=grip.xyz(obj,s)[ids]
        proj=selected@pv[:,:3].T+pv[:,3]
        screen=proj[:,:2]/proj[:,3:]
        inside=(proj[:,3]>0)&np.all(abs(screen)<1,axis=1)
        with open(directory/"frames.txt","a")as fp: print(n,inside.sum(),*screen.min(0),*screen.max(0),file=fp)
    if n in (600,620,639,655,675,685,687,688,688.125,688.5,689,690):
        np.savez(directory/f'{n:g}.npz',q=q)
    hand=BVHTree.FromPolygons(q[ids].tolist(),tris,all_triangles=True)
    overlap=np.asarray(hand.overlap(hand),dtype=int).reshape(-1,2)
    i,j=overlap[overlap[:,0]<overlap[:,1]].T
    i=i[~(faces[i,:,None]==faces[j,None,:]).any(axis=(1,2))]
    shaft_id=[a for a,b in hand.overlap(shaft)]
    centers=q[faces].mean(1)
    near=np.hypot(centers[:,1],centers[:,2])<15
    dist=np.array([shaft.find_nearest(Vector(c))[3] for c in centers[near]])
    areas=[]
    for region in (index,thumb,palm):
        f=q[faces[near][region[near]&(dist<.5)]]
        area=.5*np.linalg.norm(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]),axis=1)
        areas.append(float(area.sum()))
    def bounds(k):
        if not len(k):return []
        a=base[faces[k]].mean(1)
        return [a.min(0).round(1).tolist(),a.max(0).round(1).tolist()]
    print(n,len(i),len(shaft_id),np.round(areas,2),bounds(i),bounds(shaft_id),flush=True)
    return dict(f=n,self_hits=len(i),hits=len(shaft_id),areas=areas,self_bounds=bounds(i),hits_bounds=bounds(shaft_id))
if args[5:]==["exit"]:
    args[5:]=np.unique(np.r_[np.arange(685.75,690.03126,1/64),np.arange(687.95703125,688.06251,1/256),np.arange(690.,706.252,.125),[579,600,620,639,655,675,676,685,721]]).tolist()
if args[5:]==["audit"]:
    args[5:]=np.unique(np.r_[np.arange(578.,722.),np.arange(685.75,690.03126,1/64),np.arange(687.95703125,688.06251,1/256),np.arange(673.,679.,1/8)]).tolist()
if args[5:]==["wide"]:
    args[5:]=[371,400,425,450,475,500,525,540,*range(545,722)]
if args[5:]==["fine"]:
    args[5:]=[600,620,639,655,675,685,687,687.5,687.8125,*np.arange(687.9375,688.06251,1/256),*np.arange(688.078125,689.02,1/64),690,696,705,721]
if len(args)>5: frames=list(map(float,args[5:]))
else:frames=[600,620,639,655,675,685,687,687.75,688,688.015625,688.03125,688.0625,688.125,688.25,688.375,688.5,688.625,688.75,688.875,689,690,695,702,710,721]
c.write(directory/'check.json',[check(n)for n in frames])
