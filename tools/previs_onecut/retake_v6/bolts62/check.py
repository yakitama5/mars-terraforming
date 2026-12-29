"""実原板の塔に対する非描画の材質・投影・遮蔽検査。"""
import bpy,sys,json
from pathlib import Path
from types import SimpleNamespace
from mathutils import Matrix,Vector
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[1]
P=R.parent
V=P/'assets/v6_retake_assets'
sys.path[:0]=[str(R),str(R/'scene05'),str(P/'v3'),str(V/'reference/kit')]
import structure
sc=bpy.context.scene
sc.cycles.device='CPU'
with bpy.data.libraries.load(str(P/'assets/v3_retake_models/cape/ready.blend')) as (src,dst):
    dst.objects=['S04_Red_LUT_Tower','Launchpad_Root']
tower,root=dst.objects
for ob in dst.objects: sc.collection.objects.link(ob)
root.scale=(1.,)*3
shot=SimpleNamespace(sc=sc,dawn=bpy.context.view_layer,cape=SimpleNamespace(root=root))
print(structure.fittings(shot))
plates,morph=shot.structural
shot.dawn.update()
local=root.matrix_world.inverted()@tower.matrix_world
print(local)
def camera(f):
    row=json.loads((V/f'scene05/launch26WA/frames/{f:04}.json').read_text())
    c=row['camera']
    eye=(Matrix(row['vfx']['placement_check']['origin'])@local).inverted()@Matrix(c['camera_world'])
    clip=Matrix(c['projection'])@eye.inverted()
    def px(v):
        x,y,z,w=clip@v.to_4d()
        return Vector((640*(1+x/w),360*(1-y/w)))
    return eye.translation,px
from mathutils.bvhtree import BVHTree
morph.value=0
shot.dawn.update()
dg=bpy.context.evaluated_depsgraph_get()
from refinery51 import rims
from bolts62 import seats
shot.rim_finish=[rims.surface(m,'plate',root) for m in plates.data.materials]
def light(name):
    c=bpy.data.collections.new(name)
    c.objects.link(plates)
    o=bpy.data.objects.new(name,bpy.data.lights.new(name,'AREA'))
    o.light_linking.receiver_collection=c
    return [o]
shot.crossfeed=light('Crossfeed')
shot.rim_lights=light('Rims')
(V/"bolts62").mkdir(exist_ok=True)
original=[p.material_index for p in plates.data.polygons]
report=seats.build(shot)
obj=sc.objects[report['object']]
assert [p.index for p in plates.data.polygons if p.material_index!=original[p.index]]==sorted(a for a,b,c in seats.ROWS)
assert report["heads"]==12 and report["faces"]==1056
assert all(obj.name in o.light_linking.receiver_collection.objects for o in shot.crossfeed+shot.rim_lights)
assert len(shot.rim_finish)==10
assert not obj.data.validate()
for m in [*plates.data.materials,*obj.data.materials]:
    assert all(link.is_valid for link in m.node_tree.links)
tree=BVHTree.FromObject(plates,dg)
body=BVHTree.FromObject(tower,dg)
bolts=BVHTree.FromObject(obj,dg)
report['frames']={}
for f in (381,400,419,442):
    eye,px=camera(f)
    rows=[]
    for i,center in enumerate(report['local_centers']):
        q=Vector(center)
        n=plates.data.polygons[seats.ROWS[i//2][0]].normal
        seat=q-.145*n
        hit=bolts.ray_cast(eye,q-eye)
        assert hit[2] is not None and (hit[0]-q).length<.001
        for t in (tree,body):
            assert t.ray_cast(eye,q-eye,(q-eye).length-.001)[2] is None,(f,i)
        v=n.cross(Vector((0,0,1))).normalized()*.153
        rows.append(dict(xy=list(px(q)),height_px=(px(q)-px(seat)).length,
                         width_px=(px(seat+v)-px(seat-v)).length))
    assert all(0<r["xy"][0]<1280 and 0<r["xy"][1]<720 and r["height_px"]>1 and r["width_px"]>9 for r in rows)
    report['frames'][f]=rows
    print(f,[(round(min(r[k] for r in rows),2),round(max(r[k] for r in rows),2)) for k in ('height_px','width_px')])
(V/'bolts62/verified.json').write_text(json.dumps(report,indent=2))
