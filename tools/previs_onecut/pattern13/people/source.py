"""制作原本の8K埋め込みFBXを実寸化。正面−Y、床面Z=0、人体の右は−X。"""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from people.measure import source
from clock9 import check
import hull

DIGEST={
    'astronomer':'d13a5d51129460bff34253eb846ff85b55df4113414400128d53dbf92647a1ed',
    'navigator':'71f716d93a8a2c8b485bee84be3bdd4630c39bef04feda50d9b4193cb651994c',
}


def body(person, height):
    sc=bpy.context.scene
    obj=hull.model(source(person),DIGEST[person],"Sailor" if person=="navigator" else "Scholar")
    sc.render.fps,sc.render.fps_base=30,1.
    assert len(obj.data.materials)==1
    data=obj.data
    tex=sorted([list(n.image.size) for n in data.materials[0].node_tree.nodes
        if n.type=='TEX_IMAGE' and n.image and n.image.packed_file])
    check(tex==[[4096,4096]]*3+[[8192,8192]],"人物の埋め込み画像")
    co=hull.points(obj)
    offset=Vector((co.max(0)+co.min(0))*.5)
    offset.z=float(co[:,2].min())
    scale=height/float(np.ptp(co[:,2]))
    basis=Matrix.Scale(scale,4)@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(-offset)
    data.transform(basis)
    data.update()
    return obj
