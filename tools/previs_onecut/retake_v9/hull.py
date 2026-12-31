"""Tripo原本の照合、実際の吃水・甲板高、艤装のための船体断面の採取。"""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector,Matrix

sys.path.insert(0,str(Path(__file__).resolve().parent))
from clock9 import INPUT,ASSETS,check,sha,save

FBX = ASSETS/"tripo_blender/voyage_carrack_hull_8k.fbx"
FBX_SHA = "cdab8660c828fb15eb91fec1ec4fbd45b94c9917aa680d19f7626204de968a02"


def model(source=FBX, digest=FBX_SHA, name="Nau • shell"):
    check(sha(source)==digest,str(source))
    before = set(bpy.data.objects)
    bpy.ops.wm.fbx_import(filepath=str(source),use_anim=False)
    bpy.context.view_layer.update()
    parts=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
    check(len(parts)==1,[(o.name,len(o.data.vertices)) for o in parts])
    obj=parts[0]
    obj.data.transform(obj.matrix_world)
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    obj.name=name
    return obj


def points(obj):
    a = np.empty(3*len(obj.data.vertices),dtype='f')
    obj.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)


def inspect():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hull=model()
    xyz=points(hull)
    print("shape",len(xyz),len(hull.data.polygons),xyz.min(0),xyz.max(0),flush=True)
    print("images",[(x.name,list(x.size),x.colorspace_settings.name,bool(x.packed_file)) for x in bpy.data.images])
    for m in hull.data.materials:
        print(m.name,[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])
    np.save(INPUT/"lines.npy",xyz)
    for a in [0,1]:
        d=xyz[:,a]
        for u in (0.,.25,.5,.75,1.):
            h=xyz[np.abs((d-d.min())/np.ptp(d)-u)<.023]
            print(a,u,len(h),np.round(h.min(0),4),np.round(h.max(0),4))


if __name__=="__main__":
    inspect()
