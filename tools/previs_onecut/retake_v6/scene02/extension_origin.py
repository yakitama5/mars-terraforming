"""前脚の支持と解放の位相を、同一シーンの補正前後で実測する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,press,transfer,nip,biceps,coil
from timing import source
from throw import world
import numpy as np
from mathutils import Vector
import daylight,pelage,underfur

sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
from runners import actors
from huntqa import ground
from stride import marker
sc.frame_set(720)
for o in (a,a.parent,s,wood,body,*[g for n in actors(sc)[2][2].values()for g in n[2]]):
 if not o:continue
 print(o.name,o.parent and o.parent.name,o.location[:],o.matrix_world.translation[:],o.constraints[:])
 if o.animation_data:
  ad=o.animation_data
  for f in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
   if f.data_path=='location'and f.array_index==0:print(len(f.keyframe_points),[round(p.co.x,4)for p in f.keyframe_points if 718<=p.co.x<=720])
print('parent',a.parent.matrix_world)
print('children',[o.name for o in a.parent.children])
from runners import R,D,U
for o in sc.objects:
 if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
for k in range(688,751):
 sc.frame_set(k)
 print(k,[(round(ground(p)*1000),round(1000*(ground(p+.065*R-.15*D)-ground(p))))for p in [marker(a,n)for n in ('L','R')]])
