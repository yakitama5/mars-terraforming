"""CPUの形状評価のみ。露光両端で位置と速度、削除面数、再開順を確認。"""
from pathlib import Path
import sys
from types import SimpleNamespace as Box
import bpy
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R.parent/'v3')]
from spindrift52 import water,jet
from ignition26 import membrane
import spray
from materials import Shader
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
pad=bpy.data.objects.new('Anchor',None)
sc.collection.objects.link(pad)
deck=bpy.data.objects.new('Pad_DeckTop',bpy.data.meshes.new('Deck'))
sc.collection.objects.link(deck)
deck.data.materials.append(spray.drops())
mat=deck.active_material
s=Shader(mat.node_tree)
p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
s.set(p,Coat_Normal=s.node('Bump').outputs[0],Coat_Roughness=s.value('wet',.14))
shot=Box(sc=sc,cape=Box(root=pad),dawn=bpy.context.view_layer,
         deluge=Box(water=spray.drops(),fan=spray.Flood(sc,pad),sheet=spray.Torrent(sc,pad,spray.drops())))
fan=shot.deluge.fan.obj
membrane.build(fan)
water.install(shot)
prior={}
for f in [136,195,286,365,409,413,489,626,136]:
    sc.frame_set(f)
    fan.data.attributes[membrane.DEAD].data.foreach_set('value',np.zeros(len(fan.data.polygons),bool))
    r=water.update(shot,f)
    if f in prior:assert prior[f]==r
    prior[f]=r
    dg=shot.dawn.depsgraph
    assert len(fan.evaluated_get(dg).data.polygons)==9*120*26
    assert len(shot.deluge.sheet.obj.evaluated_get(dg).data.polygons)==(9*52+1)*32*7
    if not r['count']: continue
    d,_=jet.sample(f)
    live=d['r']>0
    coords=np.zeros((jet.COUNT,6,3),'f')
    for dt in [-.25,.25]:
        sc.frame_set(int(np.floor(f+dt)),subframe=dt%1.)
        dg=shot.dawn.depsgraph
        o=shot.torrent39[0].object.evaluated_get(dg)
        o.data.vertices.foreach_get('co',coords.ravel())
        assert coords[live,:,2].min()>0
        expected=d['p']+dt*d['v']/30
        assert np.max(abs(coords[live].mean(1)-expected[live]))<1.e-5
    print('TEST',f,r)
print('PASS',water.identity())
