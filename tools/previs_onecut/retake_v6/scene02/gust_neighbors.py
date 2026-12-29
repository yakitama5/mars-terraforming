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
out=BASE/'branch07'
field=c.fields.Fields(sc)
seed=lens.seed(sc)
tremor.oats(sc,seed)
setup=afterstep.install(sc,seed,c,out,"panicle")
import gust_rig
setup['grains']=gust_rig.install(sc,seed,c,out)
link=sc.objects[gust_rig.LINK]
qa,_=c.footing.prepare(sc,field)
c.write(out/'foot.json',qa)
grass=sc.objects['Short sward • seedbed']

field_objects=[o for o in sc.objects if o.name.startswith(('Steppe ','Wind oat ','Short sward'))and o.type=='MESH']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in field_objects:o.hide_viewport=True
graph=c.bpy.context.evaluated_depsgraph_get()
src=np.load(out/'actual.npz')
F=faces(seed).tolist()
W=faces(link).tolist()
targets=src['positions']
trees={}
log=[]
for ob in field_objects:
    o=ob.evaluated_get(graph)
    v=world(get_xyz(o.data.vertices),o)
    near=((v>targets.min((0,1))-.35)&(v<targets.max((0,1))+.35)).all(1)
    tri=faces(o)
    ids,fac=np.unique(tri[near[tri].any(1)],return_inverse=True)
    if len(ids):trees[ob]=(ids,fac.reshape(-1,3).tolist())
links=src['links']
streams=[zip(src['frames'],targets,links)]
gust=np.load(out/'wind.npz')
streams.append(zip(gust['frames'],gust['positions'],gust['links']))
import itertools
for t,p,w in itertools.chain(*streams):
    sc.frame_set(int(t),subframe=t%1)
    h=BVHTree.FromPolygons(p.tolist(),F,all_triangles=True)
    k=BVHTree.FromPolygons(w.tolist(),W,all_triangles=True)
    hits={}
    for ob,(ids,fac) in trees.items():
        o=ob.evaluated_get(graph)
        v=world(get_xyz(o.data.vertices)[ids],o)
        b=BVHTree.FromPolygons(v.tolist(),fac,all_triangles=True)
        a=h.overlap(b)
        z=k.overlap(b)
        if a or z:
            hits[ob.name]=[len(a),len(z),int(max([max(F[i])for i,_ in a],default=-1)),sorted(set(int(ids[fac[b][0]])//(10 if ob==grass else 12 if ob.name=="Steppe 1" else 14) for _,b in a+z))]
    if t in [391,397,421,437,451,470,498,522,*range(536,548)]: print(t,{k:d[:3]for k,d in hits.items()},flush=True)
    log.append(dict(frame=float(t),hits=hits))
c.write(out/'neighbors.json',log)

ids=sorted(set(k for row in log for k in row['hits'].get('Steppe 0',[None,None,None,[]])[3]))
o=sc.objects['Steppe 0']
q=world(get_xyz(o.data.shape_keys.key_blocks[0].data),o)
roots=(q[::14]+q[1::14])*.5
print('replant',len(ids))
if '--identify' in sys.argv:
    c.write(out/'locations.json',dict(layer1=sorted(set(k for row in log for k in row["hits"].get("Steppe 1",[None,None,None,[]])[3])),grass=sorted(set(k for row in log for k in row['hits'].get(grass.name,[None,None,None,[]])[3])),ids=ids,roots=roots[ids].tolist(),affected=[i in qa['rows'][-1]['layers'][0]['evaluated_ids'] for i in ids]))
