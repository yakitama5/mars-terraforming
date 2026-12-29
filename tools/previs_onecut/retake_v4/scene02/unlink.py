"""未変更の stage から受光指定と遮光指定を外した撮影用複製を作る。"""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shoot import *

def inspect_lights(sc):
    return {o.name:dict(color=list(o.data.color),energy=o.data.energy,hidden=o.hide_render,
       world=[list(r)for r in o.matrix_world],angle=getattr(o.data,'angle',None),
       size=getattr(o.data,'size',None),spread=getattr(o.data,'spread',None),
       nodes=[(n.name,[list(s.default_value) if hasattr(s.default_value,'__iter__') else str(s.default_value) for s in n.inputs if hasattr(s,'default_value')]) for n in o.data.node_tree.nodes]if o.data.node_tree else [])
       for o in sc.objects if o.type=='LIGHT'}

def check_links(sc):
    assert not any(o.light_linking.receiver_collection or o.light_linking.blocker_collection for o in sc.objects)

def main():
    path=OUT/'rebuild'
    path.mkdir(exist_ok=True)
    sc=bpy.context.scene
    metal(sc)
    meta=dict(source=digest(Path(bpy.data.filepath)),scenes={s.name:dict(layers=[v.name for v in s.view_layers],
       world=getattr(s.world,'name',None),camera=getattr(s.camera,'name',None))for s in bpy.data.scenes})
    lamps={}
    emission={}
    for o in bpy.data.objects:
        if o.type=='LIGHT':
            lamps[o.name]=dict(data=o.data.name,group=[c.name for c in o.users_collection],
               target=getattr(o.light_linking.receiver_collection,'name',None),type=o.data.type,
               curves={k:{fc.data_path+str(fc.array_index):[list(p.co) for p in fc.keyframe_points] for fc in curves(obj.animation_data.action)}
               for k,obj in [('object',o),('data',o.data)] if obj.animation_data and obj.animation_data.action})
        elif o.type in ('MESH','CURVE','CURVES'):
            mats=[s.material for s in o.material_slots if s.material and s.material.node_tree]
            emissive=[m.name for m in mats if any(n.type in ('EMISSION','VOLUME_PRINCIPLED','GROUP') or n.type=='BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].is_linked or n.inputs['Emission Strength'].default_value>0)for n in m.node_tree.nodes)]
            if emissive:emission[o.name]=dict(group=[c.name for c in o.users_collection],material=emissive)
        if o.light_linking.receiver_collection:o.light_linking.receiver_collection=None
        if o.light_linking.blocker_collection:o.light_linking.blocker_collection=None
    check_links(sc)
    meta.update(lamps=lamps,possible_emitters=emission)
    output=OUT/'motion01/unlinked.blend'
    assert not output.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=False,copy=True)
    meta.update(copy=digest(output))
    rims(sc)
    meta['levels']={}
    for f in [1,120,175,214,249,341,421,541,554,590,648,694,720,756]:
        sc.frame_set(f)
        meta['levels'][f]=inspect_lights(sc)
    save(path/'inventory.json',meta)
if __name__=='__main__':main()
