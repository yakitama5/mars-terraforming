"""新版演技の準備を本撮影と同じ順で行い、CPUのみで比較する。"""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import assemblycheck as check
import motion12Film as acting
import motion12Ready as ready
import motion10Surface as surface
import motion10View as views
import numpy as np
from frame04 import BODY,ROTATION,LOCATION
from desk_check import coords,faces
from basis04 import dump,sha
from vellum import mount
folder=ready.BASE/sys.argv[sys.argv.index("--")+1]
assert folder.name.startswith('motion12room')
folder.mkdir(exist_ok=False)
ready.await_input()
dump(folder/'motion08.json',dict(inputs=sha(folder.parent/'motion12/input.json')))
sources=ready.SRC+('motion12Room.py','motion10View.py','motion10Surface.py','motion12Ready.py','bindings04.py','volumes04.py',
   'lighting.py','assemblycheck.py','ferrule.py','studio.py','compass04.py','opaline.py','opalineJ.py','shadeJ.py','pullK.py','vellum.py')
dump(folder/'nail_probe.json',{str(x.name):sha(x)for x in [*(HERE/key for key in sources),folder.parent/'turnbackF.npz']})
old=check.night
def night(sh,folder):
    mount(sh)
    old(sh,folder)
check.night=night

def start(shot):
    acting.performance(shot)
    dump(folder/'pressure.json',surface.check(shot))
    origin=check.frame04.mesh_probe
    import detail04
    anchors=detail04.Eyes(shot.sc).anchors
    def sample(sh,f):
        if f in (120,270,307):
            ticks={120:(130,132,134,136,138,140,144,146,150,152,154,156,158,160,165),270:(270,280,285,286,287,290,315,318,325,330),307:(307,307.5,308,309,310,311,312,313,314,315)}[f]
            extra={}
            for tick in ticks:
                sh.sc.frame_set(int(tick),subframe=tick-int(tick))
                sh.office.update()
                row=extra[tick]=dict(error=origin(sh,tick))
                body=sh.sc.objects[BODY].evaluated_get(sh.office.depsgraph)
                if f==120:
                    tree=sh.sc.objects[BODY].active_material.node_tree
                    row['eye']={n.label:n.outputs[0].default_value for n in tree.nodes if n.label in ['S04_GazeX','S04_GazeY','S04_Lid','S04_Near']}
                    row["tear"]=shot.tear.default_value
                    assert abs(row["eye"]["S04_Lid"]-row["tear"])<.00001
                    p=coords(body.data,body.matrix_world)
                    p=(p-np.array(LOCATION))@np.asarray(ROTATION.to_matrix())
                    row['uv_anchor']=p[anchors].tolist()
                    from mathutils.bvhtree import BVHTree
                    from mathutils import Vector
                    tri=faces(body.data)
                    use=(p[tri,2].max(1)>1.02)
                    tree=BVHTree.FromPolygons(p.tolist(),tri[use].tolist(),all_triangles=True)
                    hit=row['self_occlusion_mm']={}
                    for key in ('profile','regard'):
                        eye=Vector(views.VIEWS[key][0])
                        hit[key]=[]
                        for point in row['uv_anchor']:
                            d=(Vector(point)-eye).normalized()
                            h=tree.ray_cast(eye,d)[0]
                            hit[key].append(None if h is None else 1000*(Vector(point)-h).length)
                if f==307:row['mark']=check.current(sh,tick)
            dump(folder/f'check{f}.json',extra)
            sh.sc.frame_set(f)
            sh.office.update()
        return origin(sh,f)
    check.frame04.mesh_probe=sample
check.performance=start
check.inspect(folder)
