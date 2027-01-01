"""窓辺のセットで、演者の輪郭、月、筒先と手前の記録台の位置を照合する。"""
from math import cos,pi,sin,tan
import bpy
from mathutils import Vector
import numpy as np
from bench.contacts import vertices
from window.observation import Observation, points
from window import lookout
from window.mount import aim
from optics.barrel import EXIT
from clock9 import frames, save
import stage as s


def sample(sc,actor,card,g):
    cam=sc.camera
    eye=cam.matrix_world.translation
    probes={'record':(1.384,-.155,1.222),'page':(1.246,-.408,.923),
            'tip':(1.228,-.551,.894)}
    here=card(sc,g)
    for role,pt in probes.items():here[role]=s.follow(sc,pt)
    if g<2125:
        # 満月中心と輪郭上の8点が、本物の窓を通る範囲。
        d=lookout.DIRECTION
        side=d.cross(Vector((0,0,1))).normalized()
        high=side.cross(d)
        graph=bpy.context.evaluated_depsgraph_get()
        world=[]
        for i in range(-1,8):
            m=d if i==-1 else (d+tan(.055)*(cos(i*pi/4.)*side+sin(i*pi/4.)*high)).normalized()
            hit,loc,normal,idx,obj,matrix=sc.ray_cast(graph,eye,m,distance=8.)
            world.append(obj.name if hit else None)
        here["sky"]=world
        # 望遠鏡から月へ通る軸と、カメラから筒先の背景に見えるものを分ける。
        ring=aim(g)[0]
        sky=[]
        for j in range(-1,8):
            r=.0 if j<0 else .047
            pt=ring@Vector((r*cos(j*pi/4.),r*sin(j*pi/4.),EXIT))
            normal=(pt-eye).normalized()
            hit,_,_,_,ob,_=sc.ray_cast(graph,pt+.119*normal,normal,distance=8.)
            sky.append(ob.name if hit else None)
        here['behind_objective']=sky
        body=actor.body
        p=points(body.matrix_world,vertices(body))
        # 体・服から記録台の外縁と炎まで。机の脚も含めて箱で保守的に検査。
        desk=np.abs(p-np.array([1.228,-.29,.447]))-np.array([.273,.261,.447])
        slide=np.abs(p-np.array([1.569,-.391,.891]))-np.array([.071,.151,.031])
        here["leaf_mm"]=float(np.min(np.max(slide,axis=1))*1000.)
        here["table_mm"]=float(np.min(np.max(desk,axis=1))*1000.)
        here["fire_mm"]=float(np.sqrt(np.min(((p-np.array(probes['record']))**2).sum(axis=1)))*1000.)
    return here


def theatre(sc,args,path):
    players=[]
    def person(*args):
        action=Observation(*args)
        players.append(action.actor)
        return action
    picks=frames(args.frames,2008,2316)
    setup,card=lookout.stage(sc,not args.full_mesh,picks,person)
    report={}
    for g in picks:
        sc.frame_set(g)
        setup(g)
        bpy.context.view_layer.update()
        r=sample(sc,players[0],card,g)
        report[str(g)]=r
        print('POSE',g,r.get('sky',[]).count(None),r['moon_pixel'][:2],r['record'][:2],flush=True)
    save(path/'theatre.json',report)
