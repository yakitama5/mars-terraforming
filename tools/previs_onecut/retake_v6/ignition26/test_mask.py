"""透明膜から消える面の数を、実際に評価したノード出力と照合する。描画なし。"""
from pathlib import Path
import sys
import numpy as np
import bpy
from types import SimpleNamespace
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import membrane

sc=bpy.context.scene
d=bpy.context.view_layer
me=bpy.data.meshes.new('Breakup rig')
grid=np.arange(10*121*27).reshape(10,121,27)[:,:-1,:-1]
faces=np.stack([grid,grid+1,grid+28,grid+27],axis=-1).reshape(-1,4)
me.from_pydata([(0.,0.,0.)]*(10*121*27),[],faces.tolist())
ob=bpy.data.objects.new('Liquid test',me)
sc.collection.objects.link(ob)
ob.shape_key_add(name='Basis')
ob.shape_key_add(name='Water')
me.attributes.new(name='amount',type='FLOAT',domain='POINT')
membrane.build(ob)
shot=SimpleNamespace(sc=sc,dawn=d,deluge=SimpleNamespace(fan=SimpleNamespace(obj=ob)))
for n in (0,1,2,3,4,2):
    a=np.ones((10,121,27),'f')
    a[4:7:2,-(12+n*14):,:]=0.
    me.attributes['amount'].data.foreach_set('value',a.ravel())
    result=membrane.adjust(shot,165+n,'amount')
    assert result['air']==(11+n*14)*2*26
    assert sc.cycles.transparent_max_bounces==48
    print('AUDIT',n,result)
