"""Scene06から07へ、金面の実際に見える輪郭と照明・頭部姿勢を渡す。"""
import math,json
import numpy as np
from mathutils import Vector

def matrix(m):
    return [list(row) for row in m]

def state(sc):
    import bpy
    objects=sc.objects
    camera=sc.camera
    cam=camera.matrix_world
    inv=cam.inverted()
    eye=cam.translation
    visor=objects['Gold visor']
    helmet=visor.parent
    shell=next(o for o in helmet.children_recursive if o!=visor and o.type=='MESH')
    arm=next(o for o in objects if o.type=='ARMATURE')
    material=visor.active_material
    bs=next(node for node in material.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
    sun=objects['Lunar noon']
    solar=sun.matrix_world.col[2].xyz.normalized()
    def project(p):
        x,y,z=inv@p
        return [640-1280*x*camera.data.lens/(36*z),360+1280*y*camera.data.lens/(36*z)]
    axes={'camera_position':list(eye),'camera_quaternion_wxyz':list(cam.to_quaternion()),
          'shift':[camera.data.shift_x,camera.data.shift_y],'clip':[camera.data.clip_start,camera.data.clip_end],
          'world_name':sc.world.name,'sky_color':list(sc.world.node_tree.nodes.get('Background').inputs['Color'].default_value),
          'sun':dict(name=sun.name,direction=list(solar),world=matrix(sun.matrix_world),color=list(sun.data.color),
                     angle=sun.data.angle,energy=sun.data.energy,specular=sun.data.specular_factor),
          'earth':matrix(objects['Distant Earth'].matrix_world),
          'flag':matrix(objects['S06 flag shaft'].parent.matrix_world),
          'lander':matrix(objects['LM'].matrix_world),
          'body_rig':arm.name,'rig_world':matrix(arm.matrix_world),
          'pose_world':{p.name:matrix(arm.matrix_world@p.matrix) for p in arm.pose.bones},
          'helmet':dict(root=helmet.name,shell=shell.name,world=matrix(helmet.matrix_world),shell_world=matrix(shell.matrix_world)),
          'visible':{o.name:not o.hide_render for o in [shell,visor,sun,objects['Distant Earth'],objects['Vapor transition'],objects['Vapor wisp']]}}
    center=visor.matrix_world.translation
    pole=visor.matrix_world@Vector((1,0,0))
    normal=(pole-center).normalized()
    incoming=(eye-pole).normalized()
    reflected=2*normal*normal.dot(incoming)-incoming
    gold=dict(name=visor.name,material=material.name,world=matrix(visor.matrix_world),
              center=list(center),front=list(pole),normal=list(normal),reflect_direction=list(reflected),
              front_px=project(pole),albedo=list(bs.inputs['Base Color'].default_value),metallic=bs.inputs['Metallic'].default_value,
              roughness=bs.inputs['Roughness'].default_value,local_scale=list(visor.scale),pixel_size=[1280,720])
    if sc.frame_current>=191:
        # 太陽光ハイライトと実効開口。殻が前にある領域を除く。
        graph=bpy.context.evaluated_depsgraph_get()
        def hit(ray):
            ok,p,n,idx,obj,mat=sc.ray_cast(graph,eye,ray.normalized(),distance=10.)
            if not ok or obj!=visor:return None
            return p,n
        h=hit(center-eye)
        assert h is not None
        p,n=h
        gold.update(center_hit=list(p),center_normal=list(n))
        outline=[]
        u,v=cam.col[0].xyz,cam.col[1].xyz
        for i in range(48):
            a=i*math.tau/48
            axis=u*math.cos(a)+v*math.sin(a)
            low,high=0.,.225
            for _ in range(13):
                mid=(low+high)*.5
                if hit(center-eye+axis*mid) is None:high=mid
                else:low=mid
            outline.append(project(center+axis*low))
        gold.update(outline_px=outline,bounds_px=[np.min(outline,axis=0).tolist(),np.max(outline,axis=0).tolist()])
    axes['visor']=gold
    return axes

def audit(sc,folder,data,end):
    before=end['previous']
    assert end['frame']==192 and before['frame']==191 and sc.render.use_motion_blur
    assert data['snapshots'][0]['color'][-1]==9 and end['color'][-1]==0
    seam=json.loads((folder/'spectrum_2.json').read_text())['seam']
    assert seam['previous288']['delta_max']==0 and seam['previous287']['delta_max']==0
    end['join05_preview']=seam
    end['packed_sha256']=data['sha256']
    end['motion_cache']={'path':'assets/motion_cache/scene06_p2_06_plant_flag.fbx',
                         'sha256':json.loads((folder/'motion_source.json').read_text())['sha256']}
    end['rates']={'camera_mps':list((Vector(end['camera_position'])-Vector(before['camera_position']))*24),
                  'visor_mps':list((Vector(end['visor']['front'])-Vector(before['visor']['front']))*24)}
    end['continuity']='Scene07はscene06.blendの複製。191→0、192→1として撮影機とリグ・殻・バイザーを継承。輪郭は1280×720左上原点の実効開口。前作との白はEEVEE試写比較。完成画同士の比較は回収後。'
