"""選別した工房の複製。机側と射場側は同じ室内基準を共有。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from basis04 import *
import bpy
from mathutils import Vector,Quaternion
import workshop as room
import projection as pr
import coastal,detail04

STAGE=CACHE/'stage01'
LOCATION=Vector((94.09386533184,22.93312232561,-15.22000038147))
ROTATION=Quaternion((0,0,1),math.radians(63.))
ORBIT=Quaternion((0,0,1),math.radians(153.))
room.ORIGIN=LOCATION
room.BANK=HAND/'animated.blend'
room.ROOM_Q=pr.ROOM_Q=ROTATION
room.ORBIT=pr.ORBIT=coastal.ORBIT=detail04.ORBIT=ORBIT
FOOT=pr.FOOT=coastal.FOOT=detail04.FOOT=room.space(pr.INK)
old_rotate=coastal.rotate_sky
def daylight(world):
    nodes=world.node_tree.nodes
    before=set(nodes)
    old_rotate(world)
    added=[node for node in nodes if node not in before and node.bl_idname=='ShaderNodeVectorRotate']
    for node in added:
        assert abs(node.inputs['Angle'].default_value-math.radians(16))<1.e-5
        node.inputs['Angle'].default_value=-math.radians(153.)
    assert added
coastal.rotate_sky=daylight
def prepare():
    assert Path(bpy.data.filepath)==ORIG
    assert sha(ORIG)=='bafb2e012423432567720804205b51e589db95cc724414474a0aa5e4314eb7e0'
    sc=room.select(bpy.context.scene)
    bpy.data.objects.remove(sc.camera,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    ban=[o.name for o in sc.objects if o.type in ('LIGHT','ARMATURE','CAMERA') or o.name.startswith(('WS_WindowGlass','WS_RightFrame','WS_AccessorySheet_','Harbor designer'))]
    assert not ban,ban
    sc.view_layers[0].update()
    assert (sc.objects['Workshop_Root'].location-LOCATION).length<1e-6
    dest=STAGE/'room.blend'
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    dump(STAGE/'room.json',dict(source=sha(ORIG),room=sha(dest),objects=len(sc.objects),
        origin=list(LOCATION),rotation=list(ROTATION),orbit=list(ORBIT),foot=list(FOOT),
        sources={str(x.relative_to(BASE)):sha(x)for x in (Path(__file__),Path(room.__file__))}))
def mount_room(sc):
    with bpy.data.libraries.load(str(STAGE/'room.blend'),link=False)as (src,dst):
        assert not set(src.objects).intersection(sc.objects.keys())
        dst.objects=src.objects
    for o in dst.objects:sc.collection.objects.link(o)
    return room.Study(sc)
if __name__=='__main__':prepare()
