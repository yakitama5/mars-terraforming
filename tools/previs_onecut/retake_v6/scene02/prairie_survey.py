"""原板の材質・握りの向き・画角内への進入時刻を評価する。"""
import numpy as np
import grip
from mathutils import Vector
from throw import world
import runners


def audit(sc,c,folder):
    actors=list(grip.actors(sc))
    fur=sc.objects[c.footing.FUR]
    objs=[fur,fur.parent,sc.objects['Ankle wool'],sc.objects['Wool undercoat']]
    for _,_,skin,staff in actors:objs.extend((skin,staff))
    items={}
    sc.frame_set(678)
    for obj in objs:
        mats={}
        for m in obj.data.materials:
            if not m or not m.node_tree:continue
            nodes=m.node_tree.nodes
            mats[m.name]=[dict(name=n.name,type=n.type,
                         input={s.name:s.links[0].from_node.name if s.is_linked else
                                (s.default_value if isinstance(s.default_value,(str,int,float)) else list(s.default_value))
                                for s in n.inputs if s.is_linked or hasattr(s,'default_value') and s.type in ('VALUE','INT','RGBA','VECTOR')})
                          for n in nodes]
        items[obj.name]=dict(materials=mats,verts=len(obj.data.vertices),scale=list(obj.matrix_world.to_scale()))
    c.write(folder/'actors.json',items)
    a,s,b,w=actors[1]
    mutes=[o for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and not o.hide_viewport and o!=fur.parent]
    for o in mutes:o.hide_viewport=True
    poses=[]
    graph=c.bpy.context.evaluated_depsgraph_get()
    sc.frame_set(451)
    view=sc.camera.matrix_world.inverted().copy()
    lens=sc.camera.data.lens
    occ=[]
    distances=[]
    for tick in range(521*4,556*4+1):
        n=tick/4
        sc.frame_set(int(n),subframe=n%1)
        body=fur.parent.evaluated_get(graph)
        m=np.array(sc.camera.matrix_world.inverted()@body.matrix_world)
        lens=sc.camera.data.lens
        v=c.footing.get_xyz(body.data.vertices)@m[:3,:3].T+m[:3,3]
        visible=np.sum((v[:,2]<-.035)&(abs(v[:,0])*lens< -18*v[:,2])&(abs(v[:,1])*lens< -10.125*v[:,2]))
        d=np.linalg.norm(v-[0,0,-sc.camera.data.clip_start],axis=1).min()
        distances.append([n,float(d)])
        occ.append([n,int(visible)])
    for n in (560,580,600,618,629,640,649,656,665,671,675,*range(678,695)):
        f=c.source(n)
        sc.frame_set(int(f),subframe=f%1)
        basis=np.stack((runners.R,runners.D,runners.U))
        shoulder=world(a,'R_Upperarm')
        def point(p):return list(basis@(np.array(p)-np.array(shoulder)))
        p=s.matrix_world@Vector((s['holds']['R'],0,0))
        poses.append(dict(n=n,f=f,elbow=point(world(a,'R_Forearm')),wrist=point(world(a,'R_Hand')),
                      handle=point(p),axis=(basis@np.array(s.matrix_world.to_3x3())).tolist(),head=point(world(a,'Head'))))
    c.write(folder/'survey.json',dict(enter=occ,near_m=distances,poses=poses,hold=s['holds']['R'],guides=list(s['guides_R'])))
    for o in mutes:o.hide_viewport=False
