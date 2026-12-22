"""支給FBXの原画、机の小道具、露光内の実表面をまとめて検証・キャッシュ。"""
from pathlib import Path
import sys
import math
import json
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from designer_source import DATA,SOURCE,ROOT,BODY,RIG,GROUP,sha,inputs
from flight import key
import desk_check
import drafting
from camera_path import linear

PENCIL='WS_Tripo_Pencil4K'
RULER='WS_Forma_BrassRuler'
FILES=('designer_source.py','designer_bank.py','drafting.py','desk_check.py','flight.py','camera_path.py','retime.py')
BANK=DATA/'writing.blend'
PROOF=DATA/'ready.json'
AUDIT=DATA/'audit.json'


def append(sc,filename):
    with bpy.data.libraries.load(str(filename),link=False) as (src,dst):
        dst.objects=src.objects
    for o in dst.objects:
        sc.collection.objects.link(o)
    return sc.objects[GROUP]


def props(sc):
    sc.frame_set(172)
    keep={sc.objects[k] for k in (PENCIL,RULER)}
    for obj in list(keep):
        keep.update(obj.children_recursive)
    bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o not in keep])
    sc.world=None
    sc.camera=None
    sc.animation_data_clear()
    for o in keep:
        o.animation_data_clear()
        o.constraints.clear()
        o.hide_viewport=o.hide_render=False
    for k in (PENCIL,RULER):
        obj=sc.objects[k]
        obj.parent=None
        obj.matrix_parent_inverse=Matrix.Identity(4)
        obj.rotation_mode='QUATERNION'
        obj.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    tip=next(o for o in sc.objects[PENCIL].children_recursive if o.type=='MESH')
    tip.data.transform(tip.matrix_world)
    tip.parent=sc.objects[PENCIL]
    tip.matrix_parent_inverse=Matrix.Identity(4)
    tip.matrix_basis=Matrix.Identity(4)
    # 鉛筆メッシュの最先端を原点にする。元の削り面で軸側と芯側の径が
    # 逆転している。握る位置より下だけを連続した削り勾配にする。
    top=min(v.co.z for v in tip.data.vertices)
    for v in tip.data.vertices:
        v.co.z-=top
        if v.co.z<.001:
            v.co.xy=v.co.xy.normalized()*.000095
        elif v.co.z<.010:
            wood=v.co.xy.length>.002
            v.co.xy=v.co.xy.normalized()*(.00114 if wood else .001068)
            v.co.z=.00429 if wood else .00425
        elif v.co.z<.025 and v.co.xy.length<.002:
            v.co.xy=v.co.xy.normalized()*.004454
            v.co.z=.023757
    tip.data.update()
    for face in tip.data.polygons:
        if face.center.z<.02387:
            face.material_index=2 if face.center.z<.00427 else 1
    tip.data.update()
    sc.render.fps=30
    sc.frame_end=drafting.END
    bpy.data.orphans_purge(do_recursive=True)
    return tip


def mount(sc,rig):
    rule=sc.objects[RULER]
    rule.parent=sc.objects[GROUP]
    rule.scale=(1.34,)*3
    sc.objects[PENCIL].parent=rig.marker
    for f in range(-1,drafting.END+1):
        center,q=drafting.ruler(f)
        key(rule,f,location=center,rotation_quaternion=q)
    linear(rule)
    sc.frame_set(1)
    return next(o for o in rule.children_recursive if o.type=='MESH')


def spec(source):
    return {**inputs(),'workshop':sha(source),**{name:sha(HERE/name) for name in FILES}}


def proof(source):
    data=json.loads(PROOF.read_text())
    if (data['inputs']!=spec(source) or data['bank']!=sha(BANK)
            or data['audit']!=sha(AUDIT) or data['contacts']['errors']
            or data['contacts']['verdict']!='PASS'):
        raise ValueError('設計者の接触検証または版が一致しない')
    return data


def main():
    sc=bpy.context.scene
    source=Path(bpy.data.filepath)
    if source.stem!='scene04':
        raise ValueError(source)
    if json.loads((DATA/'source.json').read_text())!=dict(source=inputs(),bank=sha(SOURCE)):
        raise ValueError('FBXの姿勢原画を再取得する')
    tip=props(sc)
    append(sc,SOURCE)
    rig=drafting.bake(sc)
    rule=mount(sc,rig)
    demo='--sample' in sys.argv
    results=desk_check.audit(sc,rig,tip,rule,demo)
    print('AUDIT',results['summary'],flush=True)
    if demo:
        (DATA/'sample.json').write_text(json.dumps(results,ensure_ascii=False))
        return
    if results['summary']['errors']:
        (DATA/'failed.json').write_text(json.dumps(results,ensure_ascii=False))
        raise RuntimeError('接触違反')
    AUDIT.write_text(json.dumps(results,ensure_ascii=False))
    sc.objects[BODY].modifiers['S04_Subsurf'].levels=0
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BANK),compress=True)
    meta=dict(inputs=spec(source),bank=sha(BANK),audit=sha(AUDIT),contacts=results['summary'])
    PROOF.write_text(json.dumps(meta,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
