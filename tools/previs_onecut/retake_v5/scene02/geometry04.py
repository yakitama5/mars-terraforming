"""評価後の頂点と実レンズから、撮影前に画面上の水平間隔を測定する。"""
import numpy as np
import bpy
import grip
import lens
from footing import get_xyz,world,FUR
from timing import source
import json


def inspect(sc,folder):
    graph=bpy.context.evaluated_depsgraph_get()
    actors=list(grip.actors(sc))
    mammoth=sc.objects[FUR].parent
    grain=sc.objects['Wild oat']
    trees=[sc.objects[name]for name in ('Acacia 1.01','Acacia 1.204','Acacia 2.204','Acacia 1.03')]
    wood=actors[1][3]
    staff=actors[1][1]
    visible={grain,*trees,mammoth,wood,actors[0][2],actors[1][2]}
    for obj in sc.objects:
        if obj.type in ('MESH','VOLUME') and obj not in visible:
            obj.hide_viewport=True
    def points(obj):
        ob=obj.evaluated_get(graph)
        return world(get_xyz(ob.data.vertices),ob)
    def camera(n):
        f=source(n)
        sc.frame_set(int(f),subframe=f%1)
        m=np.array(sc.camera.matrix_world.inverted())
        mm=sc.camera.data.lens
        def project(p):
            local=p@m[:3,:3].T+m[:3,3]
            z=-local[:,2:]
            return np.c_[[640,360]+local[:,:2]*[1,-1]*(1280*mm/36)/z,z]
        return project
    macro=[]
    for n in range(414,486):
        project=camera(n)
        vertices=points(grain)
        upper=vertices[:,2]>lens.ROOT[2]+.597
        tip=project(vertices[upper])
        crowns={ob.name:project(points(ob)) for ob in trees}
        bounds={k:[v.min(0).tolist(),v.max(0).tolist()] for k,v in crowns.items()}
        crown=np.concatenate([crowns['Acacia 1.01'],crowns['Acacia 1.204']])
        all_trees=np.concatenate(list(crowns.values()))
        # 最小水平距離を直近の遠景樹まで含めて併記する。
        leftmost=tip[:,0].min()
        clear_far=leftmost-all_trees[:,0].max()
        focus=sc.camera.data.dof.focus_distance
        depth=tip[:,2]
        macro.append(dict(frame=n,range_px=[float(tip[:,0].min()),float(tip[:,0].max())],
                          crown_right_px=float(crown[:,0].max()),tree_boxes=bounds,far_gap_px=float(clear_far),
                          center_x_px=float(np.median(tip[:,0])),focus_m=focus,
                          tip_depth_m=np.quantile(depth,[.05,.22,.5,.95]).tolist(),
                          separation_px=float(tip[:,0].min()-crown[:,0].max())))
    (folder/'macro.json').write_text(json.dumps(macro))
    tracking=[]
    for n in range(595,655):
        project=camera(n)
        heads=[]
        for arm,stick,skin,weapon in actors[:2]:
            center=np.array(arm.matrix_world@arm.pose.bones['Head'].head)
            xyz=points(skin)
            region=np.linalg.norm(xyz-(center+[0,0,.061]),axis=1)<.185
            uv=project(xyz[region])
            heads.append([float(uv[:,0].min()),float(uv[:,0].max())])
        body=project(points(mammoth))
        stick=points(wood)
        m=np.array(staff.matrix_world.inverted())
        local=stick@m[0,:3]+m[0,3]
        tip=project(stick[local>local.max()-.16])
        tracking.append(dict(frame=n,source=source(n),headA=heads[0],headB=heads[1],
                       heads_px=heads[0][0]-heads[1][1],prey_left_px=float(body[:,0].min()),
                       tip_right_px=float(tip[:,0].max()),clearance_px=float(body[:,0].min()-tip[:,0].max())))
    (folder/'tracking.json').write_text(json.dumps(tracking))
