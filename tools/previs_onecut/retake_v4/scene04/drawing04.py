"""作図区間の全露光で芯と木軸の実頂点を投影。手、顔、髪の下地、定規を遮蔽候補にする。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit04 import *
from cover04 import Mesh
def run(sc):
    poses={r['frame']:r for r in read(CACHE/'survey01/trace.json')['rows']}
    rig=rig_view(sc)
    root=sc.objects[GROUP]
    root.rotation_mode='QUATERNION'
    root.rotation_quaternion=ZROOM;root.location=ROOM
    sc.render.use_simplify=False
    sc.frame_set(269)
    dg=bpy.context.evaluated_depsgraph_get()
    actor=sc.objects[BODY]
    actor.modifiers['S04_Subsurf'].levels=actor.modifiers['S04_Subsurf'].render_levels
    bpy.context.view_layer.update()
    arrays=[]
    for o in (actor,rig.pen,rig.edge):
        mesh=o.evaluated_get(dg).data
        arrays.append(Mesh(len(triangulation(mesh))))
    index=np.empty((len(rig.pen.data.vertices),3),'f')
    rig.pen.data.vertices.foreach_get('co',index.ravel())
    rows=[]
    for i in range(251*8,316*8+1):
        f=i/8
        r=poses[f]
        sc.frame_set(i//8,subframe=f%1)
        mat=np.asarray(r['camera_world'])
        cam=np.ascontiguousarray(mat[:3,3])
        def projection(pos):
            v=(pos-cam)@mat[:3,:3]
            return [640,360]-v[...,:2]/v[...,2,None]*[1,-1]*(1280*r['lens_mm']/36)
        for o,tree in zip((actor,rig.pen,rig.edge),arrays):
            v=o.evaluated_get(dg)
            pts=np.ascontiguousarray(coords(v.data,v.matrix_world),'d')
            tree.refresh(pts,triangulation(v.data))
            if o==rig.pen:
                pen=pts
                tip=np.array(rig.marker.evaluated_get(dg).matrix_world.translation)
        blockers=[tree.occlusion(cam,pen)for tree in arrays]
        a,b,c=blockers
        cuts=[]
        for low,high in ((-.0001,.001),(.001,.00431),(.00431,.024)):
            pick=(index[:,2]>=low)&(index[:,2]<high)
            direct=pick&(b<.00001)
            visible=direct&(a<.00001)&(c<.00001)
            cuts.append(dict(count=int(pick.sum()),direct=int(direct.sum()),visible=int(visible.sum()),
                 covered_by_body=int(np.sum(direct&(a>=.00001))),by_rule=int(np.sum(direct&(c>=.00001)))))
        ray=[float(tree.occlusion(cam,tip[None,:])[0])*1000 for tree in arrays]
        rows.append(dict(frame=f,tip=tip.tolist(),projection=projection(tip).tolist(),parts=cuts,occlusion_mm=ray))
    dump(HAND/'tip.json',dict(script=sha(Path(__file__)),body=sha(Path(bpy.data.filepath)),rows=rows))
    for k in range(3):
        print('visible',k,min(v['parts'][k]['visible']for v in rows),[v['frame']for v in rows if not v['parts'][k]['visible']][:18])
    print('ray',np.max([r['occlusion_mm']for r in rows],axis=0))
if __name__=='__main__':run(bpy.context.scene)
