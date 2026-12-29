"""泡の切れた膜を取り除く。透明材を何重にも通すことで生じる黒い縁を残さない。"""
import numpy as np
import bpy

DEAD='Air only'
def build(obj):
    mesh=obj.data
    mesh.attributes.new(name=DEAD,type='BOOLEAN',domain='FACE')
    mod=obj.modifiers.new('Ruptured film','NODES')
    node_tree=bpy.data.node_groups.new('Only liquid cells','GeometryNodeTree')
    mod.node_group=node_tree
    for way in ['INPUT','OUTPUT']:
        node_tree.interface.new_socket(name='Geometry',in_out=way,socket_type='NodeSocketGeometry')
    new=node_tree.nodes.new
    attr=new('GeometryNodeInputNamedAttribute')
    attr.data_type='BOOLEAN'
    attr.inputs['Name'].default_value=DEAD
    node=new('GeometryNodeDeleteGeometry')
    node.domain='FACE'
    node.mode='ALL'
    link=node_tree.links.new
    link(new('NodeGroupInput').outputs['Geometry'],node.inputs['Geometry'])
    link(attr.outputs['Attribute'],node.inputs['Selection'])
    link(node.outputs['Geometry'],new('NodeGroupOutput').inputs['Geometry'])

def cover(f,weight):
    t=np.linspace(0.,1.764,121)[None,:,None]
    w=np.linspace(-1.,1.,27)[None,None,:]
    layers=weight.reshape(10,121,27).copy()
    for j,start in ((4,.238),(6,.123)):
        wave=t*91.-f*1.534+5.82*w
        # 同じ放水の断面に必ず戻る。端から空気が入る縦の溝を先に割く。
        gap=np.sin(11.75*w+.513*np.sin(wave))+.45*np.cos(9.31*w+wave*1.74)
        cut=np.clip((t-start)*3.694,0.,1.)
        cut=cut**2*(3.-2.*cut)
        liquid=np.clip(.439+.417*gap-.12*w*w,.014,.819)
        layers[j]*=(1-cut+cut*liquid)[0]
    assert np.min(layers)>=0 and np.max(layers)<=1.
    air=layers<.0029
    remove=air[:,1:,:-1]&air[:,:-1,:-1]&air[:,1:,1:]&air[:,:-1,1:]
    return layers.astype('f').ravel(),remove.ravel()

def adjust(shot,f,name):
    mesh=shot.deluge.fan.obj.data
    shot.sc.cycles.transparent_max_bounces=48
    weight=np.empty(len(mesh.vertices),'f')
    mesh.attributes[name].data.foreach_get('value',weight)
    wet,remove=cover(f,weight)
    mesh.attributes[name].data.foreach_set('value',wet)
    mesh.attributes[DEAD].data.foreach_set('value',remove)
    mesh.update()
    shot.dawn.update()
    final=shot.deluge.fan.obj.evaluated_get(shot.dawn.depsgraph).data
    assert len(final.polygons)==len(mesh.polygons)-int(remove.sum()),(f,len(final.polygons),int(remove.sum()))
    return dict(transparent=48,air=int(remove.sum()),lit=float(wet.mean()))
