"""露光前後の評価形状、光源、インスタンス、表示、材質を名前順で別に照合する。"""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unlink import *
import numpy as np
from collections import defaultdict
from itertools import chain

def signature(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

def array(items,field):
    a=np.empty((len(items),3),np.float32)
    items.foreach_get(field,a.ravel())
    return hashlib.sha256(a).hexdigest()

def inputs(nodes):
    for n in sorted(nodes,key=lambda t:t.name):
        values=[]
        for k in chain(n.inputs,n.outputs):
            if not hasattr(k,'default_value'):continue
            val=k.default_value
            if hasattr(val,'name'):val=val.name
            if hasattr(val,'__len__') and not isinstance(val,str):val=list(val)
            values.append(str(val))
        yield n.type,n.name,values

def evaluate(sc):
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    props=defaultdict(dict)
    for o in sorted(graph.objects,key=lambda ob:ob.name):
        name=o.name
        props['matrix'][name]=signature([list(r) for r in o.matrix_world])
        props['flags'][name]=[o.hide_render,o.hide_viewport,o.visible_shadow,o.visible_camera,
                              o.visible_diffuse,o.visible_glossy,o.visible_transmission,o.visible_volume_scatter]
        if o.type=='MESH' and not o.hide_render:
            mesh=o.data
            props['vertices'][name]=[len(mesh.vertices),array(mesh.vertices,'co')]
            props['normal'][name]=array(mesh.vertices,'normal')
            props['material'][name]=[s.material.name if s.material else '' for s in o.material_slots]
        if o.type=='CURVES' and not o.hide_render:
            props['hair'][name]=array(o.data.points,'position')
    batches=defaultdict(list)
    for obj in graph.object_instances:
        if obj.is_instance:
            batches[obj.object.name].append(tuple(v for r in obj.matrix_world for v in r))
    for name,items in batches.items():
        props['instances'][name]=[len(items),hashlib.sha256(np.asarray(sorted(items),'f')).hexdigest()]
    for m in bpy.data.materials:
        if m.node_tree:
            tree=m.evaluated_get(graph).node_tree
            props['shader'][m.name]=signature(list(inputs(tree.nodes)))
    props['world'][sc.world.name]=signature(list(inputs(sc.world.evaluated_get(graph).node_tree.nodes)))
    props['lights']=inspect_lights(sc)
    return props

def main():
    sc=bpy.context.scene
    metal(sc)
    check_links(sc)
    make(sc)
    rims(sc)
    grid=fields.Fields(sc)
    look.optics(sc)
    seq=sys.argv[sys.argv.index('--')+1]
    folder=OUT/'rebuild'/('graph_'+seq)
    folder.mkdir(exist_ok=True)
    sc.frame_set(341)
    volumes={}
    for o in sc.objects:
        if o.type!='VOLUME':continue
        volumes[o.name]={}
        for mat in o.data.materials:
            if mat and mat.node_tree:
                volumes[o.name][mat.name]=list(inputs(mat.node_tree.nodes))
    save(folder/'volume.json',volumes)
    for i,f in enumerate(map(int,seq.split(','))):
        sc.frame_set(f)
        save(folder/f'{i}_frame.json',evaluate(sc))
        grid.update(sc,f)
        save(folder/f'{i}_tufts.json',evaluate(sc))
        prior=[(o,o.hide_render,o.hide_viewport)for o in sc.objects]
        hunt.cull(sc,f)
        for dt in (0,-.25,.25):
            t=f+dt
            sc.frame_set(math.floor(t),subframe=t%1)
            save(folder/f'{i}_cull{dt}.json',evaluate(sc))
        sc.frame_set(f)
        for o,r,v in prior:
            if o.hide_render!=r:o.hide_render=r
            if o.hide_viewport!=v:o.hide_viewport=v
        print('STATE',i,f,flush=True)
if __name__=='__main__':main()
