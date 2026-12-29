"""原板に適用して、床、株、マンモスとの交差を調べる。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from bedding import *
from footing import FUR,get_xyz,world
from mathutils.bvhtree import BVHTree
from grip import faces
import tremor,lens,afterstep

sc=c.bpy.context.scene
body=sc.objects[FUR].parent
tremor.calibrate(c.read(BASE/'oat05/rail.json')['chosen'])
afterstep.prepare(c)
out=BASE/'branch06'
field=c.fields.Fields(sc)
seed=lens.seed(sc)
tremor.oats(sc,seed)
setup=afterstep.install(sc,seed,c,out,"panicle")
import stem_rig
setup['grains']=stem_rig.install(sc,seed,c,out)
link=sc.objects[stem_rig.LINK]
qa,_=c.footing.prepare(sc,field)
c.write(out/'foot.json',qa)
grass=sc.objects['Short sward • seedbed']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (seed,grass,body,link):o.hide_viewport=True
graph=c.bpy.context.evaluated_depsgraph_get()
tri=faces(body.evaluated_get(graph))
def capture(o):
    model=o.evaluated_get(graph)
    p=world(get_xyz(model.data.vertices),model)
    return p,BVHTree.FromPolygons(p.tolist(),faces(model).tolist(),all_triangles=True)
root=np.array(seed.location)
xyz=np.array(lens.GEOMETRY[0])*SCALE
from strain import mesh
_,metrics=mesh()
rows=[]
last=None
previous=None
evidence=[]
links=[]
u=np.load(out/'grains.npz')
targets=u['targets'][:,:288]
fac=faces(seed)
fac=fac[(fac<288).all(1)].tolist()
def position(t):return targets[np.where(u['frames']==t)[0][0]]
for t in np.r_[np.arange(538.55078125,538.554688,1/16384),np.arange(538.556640625,538.75001,1/512)]:

    t=float(t)
    sc.frame_set(int(t),subframe=t%1)
    o=body.evaluated_get(graph)
    skin=world(get_xyz(o.data.vertices),o)
    near=tri[(np.linalg.norm(skin-root,axis=1)<1.5)[tri].any(axis=1)]
    ids,new=np.unique(near,return_inverse=True)
    tree=BVHTree.FromPolygons(skin[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
    p,ear=capture(seed)

    a,b=(538.,538.625)if t<=538.625 else(538.625,538.75)
    low=position(a)
    d=position(b)-low
    x=low+root
    for i in range(2):
        x[:,i]+=(xyz[:288,2]/(.62*SCALE[2]))**2*lens.offset(t)[i]*SCALE[i]
    def overlap(v):
        return len(tree.overlap(BVHTree.FromPolygons((x+d*v).tolist(),fac,all_triangles=True)))
    if overlap(0):
        lo=0.
        hi=1.
        for k in range(11):
            mid=(lo+hi)*.5
            if overlap(mid):lo=mid
            else:hi=mid
        print(t,round(hi,4),flush=True)
