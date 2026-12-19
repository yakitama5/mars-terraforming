"""移動中の鉛筆を評価後のベスト・体・本・袖と照合。軸+Zの尾端と手元を区別。"""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene4_metrics import meshes,points,apply

def report(sc,folder,i):
    ob=sc.objects
    pen=ob["WS_Tripo_Pencil4K"]
    tip=meshes(pen)[0]
    body=max(meshes(ob["Harbor designer"]),key=lambda o:len(o.data.vertices))
    targets=[("body",body),("vest",ob["Waistcoat"]),("collar",ob["Spread collar"])]
    for k in ("WS_Desk_Books","L_Rolled sleeve","R_Rolled sleeve","WS_Forma_BrassRuler"):
        targets.extend((k+str(index),obj) for index,obj in enumerate(meshes(ob[k])))
    data=[]
    for f in range(140,258):
        sc.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        base=pen.matrix_world.inverted()
        pv=apply(base@tip.matrix_world,points(tip,graph))
        faces=[list(t.vertices) for t in tip.data.loop_triangles]
        barrel=BVHTree.FromPolygons(pv,faces,all_triangles=True)
        cap=pv[pv[:,2]>.1759]
        end=Vector((0.,0.,.185))
        row=dict(frame=f,tip=list(pen.location),end=list(pen.matrix_local@end))
        display=[]
        for name,obj in targets:
            ev=obj.evaluated_get(graph)
            raw=apply(base@ev.matrix_world,points(obj,graph))
            me=ev.data
            if name=="body":
                # 前腕や手の内側は握りの交差と胸への貫通を分けて記録。
                tris=np.empty((len(me.loop_triangles),3),np.int32)
                me.loop_triangles.foreach_get("vertices",tris.ravel())
                nearby=(np.sum(raw[:,:2]**2,axis=1)<.15**2)&(raw[:,2]>-.13)&(raw[:,2]<.31)
                tris=tris[nearby[tris].any(axis=1)]
            else:tris=[tuple(t.vertices) for t in me.loop_triangles]
            tree=BVHTree.FromPolygons(raw,tris,all_triangles=True)
            hits=tree.overlap(barrel)
            edges=[]
            groups=set()
            for a,b in hits:
                edges.extend(raw[tris[a],2] if name=="body" else raw[list(tris[a]),2])
                if name=="body":
                    for idx in tris[a]:
                        vert=me.vertices[idx]
                        if vert.groups:groups.add(body.vertex_groups[max(vert.groups,key=lambda g:g.weight).group].name)
            pt,n,idx,dist=tree.find_nearest(end)
            signed=(end-pt).dot(n)
            closest=min(tree.find_nearest(p)[3] for p in cap)
            row[name]=dict(hits=len(hits),cap_dist_mm=round(closest*1000,4),end_signed_mm=round(signed*1000,4),groups=sorted(groups),face_extent_mm=[round(min(edges)*1000,2),round(max(edges)*1000,2)] if edges else [])
            if hits or name=="vest":display.append((name,len(hits),round(signed*1000,1),round(closest*1000,2),sorted(groups)))
        print(f,display,flush=True)
        data.append(row)
    (folder/f"cap_{i}.json").write_text(json.dumps(data,indent=2,default=float))
if __name__=="__main__":report(bpy.context.scene,Path(bpy.data.filepath).parent,sys.argv[-1])
