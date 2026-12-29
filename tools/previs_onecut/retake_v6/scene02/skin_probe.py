"""新形状を手首につないだ時の頂点構成を保存。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
import opposition,grip
from settle import BASE
import numpy as np
sc=c.bpy.context.scene
opposition.resculpt(sc)
_,_,body,w=list(grip.actors(sc))[1]
print([k.name for k in body.data.shape_keys.key_blocks])
print([(m.name,m.type)for m in body.modifiers])
print([a.name for a in body.data.attributes])
v=np.empty((len(body.data.vertices),3),'f')
body.data.attributes['knuckle_coordinates'].data.foreach_get('vector',v.ravel())
np.savez(BASE/'wrist01/resculpt.npz',verts=v,faces=grip.faces(body))
