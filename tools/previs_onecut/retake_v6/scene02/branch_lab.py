"""接触形状の候補を検討するためのローカル収録。レイと交差照合の範囲を根周辺に限定。"""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
import numpy as np
from footing import FUR,get_xyz,world
from grip import faces
import head

def sample():
    path=HERE.parents[1]/'assets/v6_retake_assets/scene02'
    dst=path/'branch01'
    dst.mkdir(exist_ok=True)
    sc=c.bpy.context.scene
    body=sc.objects[FUR].parent
    info={}
    for o in sc.objects:
        if o.type!='MESH' or not o.vertex_groups:continue
        info[o.name]=dict(count=len(o.data.vertices),scale=list(o.matrix_world.to_scale()),
          groups=[k.name for k in o.vertex_groups],mats=[x.name for x in o.data.materials if x],
          attrs=[k.name for k in o.data.attributes],keys=[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
    c.write(dst/'weave.json',info)
    light={}
    for o in sc.objects:
        if o.type=='LIGHT':
            members=o.light_linking.receiver_collection
            light[o.name]=dict(watts=o.data.energy,kind=o.data.type,location=list(o.location),
                collection=members.name if members else None,receivers=[x.name for x in members.all_objects] if members and len(members.all_objects)<99 else [])
    c.write(dst/'lights.json',light)
    for o in sc.objects:
        if o.type in ('MESH','VOLUME') and o!=body:o.hide_viewport=True
    sc.frame_set(536)
    graph=c.bpy.context.evaluated_depsgraph_get()
    tri=faces(body.evaluated_get(graph))
    root=np.array(c.read(path/'oat05/stalk.json')['position'])
    seed=c.lens.seed(sc)
    seed.location=root
    head.apply(seed,c.lens)
    g=c.lens.GEOMETRY[0]
    np.savez(dst/'stem.npz',xyz=g,faces=faces(seed),root=root)
    for tick in range(536*8,543*8+1):
        t=tick/8
        sc.frame_set(int(t),subframe=t%1)
        o=body.evaluated_get(graph)
        xyz=world(get_xyz(o.data.vertices),o)-root
        mask=((abs(xyz[:,:2])<.915).all(axis=1))&(xyz[:,2]<.91)
        mesh=tri[mask[tri].any(axis=1)]
        ids,new=np.unique(mesh,return_inverse=True)
        np.savez(dst/f'{tick}.npz',xyz=xyz[ids],faces=new.reshape(-1,3),wind=c.lens.offset(t))
    print('READY',dst,flush=True)

if __name__=='__main__':sample()

if __name__=='__main__':
    import runpy
    runpy.run_path(str(HERE/'branch_fit.py'),run_name='__main__')

if __name__=='__main__':
    # 形状・腕IKの予備検査は同じ読込にまとめる。原板には書き戻さない。
    import daylight,casting,contact_check
    sc=c.bpy.context.scene
    dst=HERE.parents[1]/'assets/v6_retake_assets/scene02/branch01'
    log=daylight.install(sc)
    c.write(dst/'surface.json',log)
    print('READY surface',log['groom'],flush=True)
    c.write(dst/'ik.json',casting.solve(sc,True,True))
    import grip
    obj=list(grip.actors(sc))[1]
    for o in obj:o.hide_viewport=False
    marks=[*range(587,680,4),*range(680,686),*(k/8 for k in range(686*8,691*8+1))]
    c.write(dst/'grip.json',contact_check.measure(sc,marks))
    print('READY grip',flush=True)
