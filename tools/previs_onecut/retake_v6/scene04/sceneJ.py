"""I06j 専用。最終レイアウト時の室内物と灯具全体を比較。"""
import numpy as np
from mathutils.bvhtree import BVHTree
from desk_check import coords,faces
from frame04 import LOCATION,ROTATION
from basis04 import dump
def validate(shot,ob,folder):
    dg=shot.office.depsgraph
    others={}
    group=[ob,shot.sc.objects['Edison sleeve'],shot.sc.objects['Pivot • 45.92 mm'],*shot.study.bulb,
           *[shot.sc.objects[k]for k in ('Pull • return spring','Filament supports','Porcelain cup','Feed contact -1','Feed contact 1')]]
    raw=np.load(folder/'assembly.npz')
    s,c=np.sin(np.deg2rad(38)),np.cos(np.deg2rad(38))
    Q=np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])
    index=0
    points,faces0=[],[]
    for i,o in enumerate(group):
        p=raw[str(i)+'p']@Q+[-718.,620.,1057.]
        t=raw[str(i)+'t']
        points.append(p)
        faces0.append(index+t)
        index+=len(p)
    xyz=np.vstack(points)
    atlas=BVHTree.FromPolygons(xyz.tolist(),np.vstack(faces0).tolist(),all_triangles=True)
    for obj in shot.study.room.children_recursive:
        if obj in group or obj.type not in ('MESH','FONT') or obj.hide_render:continue
        ev=obj.evaluated_get(dg)
        me=ev.to_mesh()
        if not len(me.vertices):
            ev.to_mesh_clear()
            continue
        p=((coords(me,ev.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix()))*1000
        delta=np.maximum(p.min(0)-xyz.max(0),xyz.min(0)-p.max(0))
        row=others[obj.name]=dict(separation=float(delta.max()))
        if delta.max()<2.:
            tri=faces(me)
            if len(tri):
                sub=BVHTree.FromPolygons(p.tolist(),tri.tolist(),all_triangles=True)
                row['hits']=len(atlas.overlap(sub))
        ev.to_mesh_clear()
    hits={k:x['hits']for k,x in others.items()if x.get('hits',0)}
    print('ROOM',len(others),'near',sum('hits' in x for x in others.values()),'overlap',hits,flush=True)
    dump(folder/'roomJ.json',dict(room=others,overlap=hits))
    light={}
    for k,(o,energy)in shot.study.lamps.items():
        if k not in ['Green shade return','Window strip','Brass lip','Temple','Crown']:continue
        rec=o.light_linking.receiver_collection
        light[k]=dict(energy=energy,size=getattr(o.data,'size',None),size_y=getattr(o.data,'size_y',None),
           type=o.data.type,visible_camera=o.visible_camera,glossy=o.visible_glossy,transmission=o.visible_transmission,
           receiver=rec is None or ob.name in rec.objects,location=(1000.*o.location).to_tuple())
    m=ob.data.materials[1]
    tree=m.node_tree
    outer,=[n for n in tree.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].is_linked]
    liner,=[n for n in tree.nodes if n.type=='BSDF_PRINCIPLED' and n!=outer]
    vol,=[n for n in tree.nodes if n.type=='VOLUME_ABSORPTION']
    body=dict(ior=outer.inputs['IOR'].default_value,edge_emission=outer.inputs['Emission Strength'].default_value,
              milk_ior=liner.inputs['IOR'].default_value,milk_passthrough=liner.inputs['Transmission Weight'].default_value,
              milk_link=liner.inputs['Emission Strength'].is_linked,density=vol.inputs['Density'].default_value,
              color=tuple(vol.inputs['Color'].default_value),edge_link=outer.inputs['Emission Strength'].is_linked)
    dump(folder/'lightJ.json',dict(light=light,body=body))
    assert not body['edge_emission'] and not body['edge_link'] and body['milk_link'] and body['density']==852.
    assert not light['Green shade return']['glossy'] and not light['Green shade return']['transmission']
    assert light['Window strip']['receiver'] and not light['Temple']['receiver'] and not light['Crown']['receiver']
