"""柄に当たる皮膚の、離手前の母指座標を特定。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from settle import BASE
import opposition,grip,numpy as np
from timing import source
import contact_check as check
from pad_check import millimeters,Pads
sc=c.bpy.context.scene
arm,staff,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
opposition.resculpt(sc)
sc.frame_set(617)
graph=c.bpy.context.evaluated_depsgraph_get()
shaft=check.tree(grip.xyz(wood,staff),grip.faces(wood))
faces=grip.faces(body.evaluated_get(graph))
offset=staff['holds']['R']
for n in [639,685,686,687,688,688.125,688.25,688.375,688.5,688.625,688.75]:
    f=source(n)
    sc.frame_set(int(f),subframe=f%1)
    xyz=grip.xyz(body.evaluated_get(graph),staff)
    if n==639:
        org=millimeters(xyz,offset)
        pads=Pads(xyz,faces,offset)
        print('Opposed',pads.evaluate(shaft,xyz))
    print(n,pads.evaluate(shaft,xyz)["tip_hits"])
    a=check.tree(xyz,faces).overlap(shaft)
    if not a:continue
    ids=np.unique(faces[[k for k,v in a]])
    if ids.any():
        q=org[ids]
        print('Overlap',len(q),q.min(axis=0).round(2),q.mean(axis=0).round(2),q.max(axis=0).round(2))
