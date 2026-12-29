"""GPUを使わず書斎部だけ組み、メッシュと筆跡を検証。描画も原板保存も行わない。"""
import sys
from types import SimpleNamespace
from pathlib import Path
import bpy,numpy as np
from mathutils import Euler
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
OUT=BASE/'assets/v6_retake_assets'
sys.dont_write_bytecode=True
sys.path[:0]=list(map(str,[HERE,BASE/'retake_v5/scene04',BASE/'retake_v4/scene04',OUT/'reference/kit']))
import frame04
sys.path.insert(0,str(HERE))
def reject_gpu(*args,**kwargs):raise AssertionError("CPU inspection only")
for module in list(sys.modules.values()):
    if getattr(module,"__name__","")=="render" and hasattr(module,"metal"):module.metal=reject_gpu
from basis04 import dump
from timing04 import source
from joinery import dress,finish_cup
from fitdesk import place
from lighting import night
from portraitlight import relight
from acting import performance
from leadmark import current

def inspect(folder):
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    sc.render.use_simplify=False
    assert not bpy.data.filepath
    for ob in list(sc.objects):bpy.data.objects.remove(ob,do_unlink=True)
    shot=SimpleNamespace(sc=sc,office=bpy.context.view_layer,study=frame04.mount_room(sc))
    shot.study.room.rotation_quaternion=Euler((0.,0.,np.deg2rad(63.)),'XYZ').to_quaternion()
    sc.frame_set(120)
    shot.office.update()
    dress(shot)
    finish_cup(shot)
    shot.fasten=True
    if folder.name in ('fit21','fit23'):
        control=folder/'handlecontrol'
        control.mkdir(exist_ok=True)
        place(shot,control)
    place(shot,folder)
    if (folder/'motion08.json').exists():
        from bindings04 import bind
        bind(shot)
    night(shot,folder)
    shot.office.update()
    from desk_check import coords,faces
    from glassmap import local
    lamp=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH')
    items=[lamp,sc.objects['Edison sleeve'],sc.objects['Pivot • 45.92 mm'],*shot.study.bulb,sc.objects['Pull • return spring']]
    items.append(sc.objects['Filament supports'])
    items.extend(sc.objects[k] for k in ('Porcelain cup','Feed contact -1','Feed contact 1'))
    graph=bpy.context.evaluated_depsgraph_get()
    parts={}
    for j,ob in enumerate(items):
        ev=ob.evaluated_get(graph)
        me=ev.to_mesh()
        q=local((coords(me,ev.matrix_world)-np.array(frame04.LOCATION))@np.array(frame04.ROTATION.to_matrix()))
        tri=faces(me)
        mat=np.array([x.material_index for x in me.loop_triangles])
        if j==0:
            coat=np.empty(len(q),'f')
            me.attributes['Milk glass'].data.foreach_get('value',coat)
            mat[(mat==1)&(coat[tri].mean(1)>.5)]=2
        elif j in (3,4):mat[:]=3
        parts[str(j)+'p']=q
        parts[str(j)+'t']=tri
        parts[str(j)+'m']=mat
        print('VERIFIED part',j,ob.name,len(q),flush=True)
        ev.to_mesh_clear()
    np.savez_compressed(folder/'assembly.npz',**parts)
    from mathutils.bvhtree import BVHTree
    trees=[BVHTree.FromPolygons(parts[f'{i}p'].tolist(),parts[f'{i}t'].tolist(),all_triangles=True)for i in range(len(items))]
    crosses={f'{i},{j}':len(trees[i].overlap(trees[j]))for i in range(len(items))for j in range(i)}
    print('VERIFIED lamp cross',crosses,flush=True)
    dump(folder/'lamp_cross.json',crosses)
    relight(shot)
    performance(shot)
    report=[]
    extra=(310,312,314,315,317,318,320,326) if (folder/'nail_probe.json').exists() else ()
    revised=(folder/'motion08.json').exists()
    if revised:extra=(*extra,17,360,365)
    for f in sorted((110,120,130,190,230,270,290,307,325,350,367,368,423,424,549,*extra)):
        k=f+87 if f>423 else f
        study=shot.study.update(shot.office,max(36,source(f)) if revised else source(f))
        sc.frame_set(k)
        shot.office.update()
        diff=frame04.mesh_probe(shot,f)if study[1]and study[2]else None
        mark=current(shot,k)
        if folder.name=='fit23' and f<=248:
            import json
            sys.path.insert(0,str(HERE.parent/'master'))
            from blocker import export
            sys.path.pop(0)
            camera=json.loads((folder.parent/'gesture01/frames'/f'{f:04}.json').read_text())['camera']
            data={'camera':camera}
            export(shot,data,folder/'frames'/f'{f:04}.png',f)
            mark['foreground']=data['foreground']
            assert data['foreground']['pixels']>0

        if revised and f in (17,110,120,130,230):
            import json
            sys.path.insert(0,str(HERE.parent/'master'))
            from occupied import export
            sys.path.pop(0)
            prior=folder.parent/'gesture04/frames'/f'{f:04}.json'
            if not prior.is_file():prior=BASE/'assets/v4_retake_assets/scene04/final01/frames'/f'{f:04}.json'
            data={'camera':json.loads(prior.read_text())['camera']}
            export(shot,data,folder/'frames'/f'{f:04}.png',f)
            mark['foreground']=data['foreground']
        report.append(dict(f=f,error_mm=diff,mark=mark))
        print('VERIFIED',f,diff,mark,flush=True)
    dump(folder/'assembly.json',report)
if __name__=='__main__':
    folder=OUT/'scene04'/sys.argv[-1]
    folder.mkdir(exist_ok=True)
    inspect(folder)
