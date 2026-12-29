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
checking='--apply' in sys.argv
if checking:
    out=out/'smoke'
    out.mkdir(exist_ok=True)
field=c.fields.Fields(sc)
seed=lens.seed(sc)
tremor.oats(sc,seed)
setup=afterstep.install(sc,seed,c,out,"panicle")
import gust_rig
setup['grains']=(gust_rig.apply if checking else gust_rig.install)(sc,seed,c,out)
link=sc.objects[gust_rig.LINK]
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
rows=[]
evidence=[]
links=[]
times=np.unique(np.r_[np.arange(536.,538.,.125),np.load(gust_rig.OUT/'grains.npz')['frames'][-110:],np.arange(538.,539.,.125),
                      np.arange(538.551513671875,538.55194,1/16384),np.arange(538.5546875,538.75,1/128),
                      np.arange(538.75,541.25,1/16)])
from gust_model import PICK
# 風のみの区間では全身の再評価を避ける。
body.hide_viewport=True
wind_times=np.unique(np.r_[np.arange(391.,536.,.5),(PICK[PICK<=536,None]+np.arange(-.25,.251,.125)).ravel()])
wind_pos=[]
wind_links=[]
wind_times=wind_times[wind_times<536]
for t in wind_times:
    sc.frame_set(int(t),subframe=t%1)
    for ob,save in [(seed,wind_pos),(link,wind_links)]:
        model=ob.evaluated_get(graph)
        save.append(world(get_xyz(model.data.vertices),model))
np.savez(out/'wind.npz',positions=wind_pos,links=wind_links,frames=wind_times)
del wind_pos,wind_links
body.hide_viewport=False
times=np.unique(np.r_[times,np.arange(536.,547.01,.125)])
for t in times:
    t=float(t)
    sc.frame_set(int(t),subframe=t%1)
    o=body.evaluated_get(graph)
    skin=world(get_xyz(o.data.vertices),o)
    near=tri[(np.linalg.norm(skin-root,axis=1)<1.5)[tri].any(axis=1)]
    ids,new=np.unique(near,return_inverse=True)
    tree=BVHTree.FromPolygons(skin[ids].tolist(),new.reshape(-1,3).tolist(),all_triangles=True)
    p,ear=capture(seed)
    v,patch=capture(grass)
    twig,wire=capture(link)
    evidence.append(p)
    links.append(twig)
    onset_hits=None
    if t==538.5:pre=p
    if t==538.5516357421875:contact=p
    if 538.55169677734375<=t<538.625:pre=contact
    if t==538.625:pre=evidence[np.where(times==538.5)[0][0]]
    if 538.551<=t<=538.625:
        onset_hits=len(tree.overlap(BVHTree.FromPolygons(pre.tolist(),faces(seed).tolist(),all_triangles=True)))
    if 538.551<=t<=538.625:print(t,onset_hits,len(ear.overlap(tree)),flush=True)
    info=report(p-root,xyz,root)
    info.update(onset_hits=onset_hits,wire_hits=len(wire.overlap(tree))+len(wire.overlap(patch)),wire_ground_mm=float(1000*clearance(twig).min()),section_mm=float(1000*np.linalg.norm(p[7754]-p[7758])),frame=t,body_hits=len(ear.overlap(tree)),grass_hits=len(ear.overlap(patch)),hoof_hits=len(tree.overlap(patch)))
    if info["body_hits"] or info["grass_hits"] or info["wire_hits"]:print("FAIL",t,info,flush=True)
    if not t%1:print(t,info['grass_hits'],info['hoof_hits'],info['body_hits'],info['wire_ground_mm'],flush=True)
    rows.append(info)
np.savez(out/'actual.npz',positions=evidence,links=links,frames=[r['frame']for r in rows])
c.write(out/'measured.json',dict(setup=setup,rows=rows))
if '--identify' not in sys.argv:
    assert all(not sum(r[x] for x in ('body_hits','grass_hits','hoof_hits','wire_hits'))for r in rows)

if checking:
    for file in ['wind.npz','actual.npz']:
        saved=np.load(gust_rig.OUT/file)
        current=np.load(out/file)
        for name in ('frames','positions','links'):
            assert np.array_equal(saved[name],current[name]),name
        print('MATCH',file)
