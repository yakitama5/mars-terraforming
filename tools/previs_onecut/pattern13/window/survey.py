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


def visible_iris(sc,actor):
    """右の眼球を撮影機へ投影し、白目だけになる瞬間を探す。屈折や睫毛の透過は含まない。"""
    cam=sc.camera
    pupil=next(e for e in actor.face.eyes if e.side=='R')
    shape=pupil.keys[0][0].id_data
    surface=next(ob for ob in actor.face.root.children if ob.type=='MESH' and ob.data.shape_keys==shape)
    inverse=pupil.pupil.matrix_world.inverted()
    start=cam.matrix_world.translation
    # 画角内の眼球を720p換算の2px間隔で測る。撮影者側へ見えている部分の面積を比べる。
    world=points(surface.matrix_world,vertices(surface))
    local=points(cam.matrix_world.inverted(),world)
    if np.any(local[:,2]>=0.):
        return None
    f=1280.*cam.data.lens/cam.data.sensor_width
    screen=local[:,:2]*np.array([-f,f])/local[:,2:3]+np.array([640.,360.])
    x,y=np.maximum(np.floor(screen.min(axis=0)).astype(int),0)
    u,v=np.minimum(np.ceil(screen.max(axis=0)).astype(int),(1279,719))
    graph=bpy.context.evaluated_depsgraph_get()
    basis=cam.matrix_world.to_3x3()
    hits=[]
    for j in range(y,v+1,2):
        for i in range(x,u+1,2):
            ray=basis@Vector(((i+.5-640.)/f,(359.5-j)/f,-1.))
            hit,at,_,_,ob,_=sc.ray_cast(graph,start,ray.normalized(),distance=2.)
            if hit and ob.original==surface:
                q=inverse@at
                hits.append((i,j,(q.x*q.x+q.z*q.z)**.5/.0086))
    iris=[p for p in hits if p[2]<.663]
    dark=[p for p in hits if p[2]<.339]
    centre=np.mean(np.array(dark)[:,:2],axis=0).round(1).tolist() if dark else None
    return dict(globe=len(hits),iris=len(iris),pupil=len(dark),centre=centre)


def reach(sc,hand,step=3):
    """上映画角から調整棒と左手を探す。手前の右腕、頬、机も遮る。"""
    cam=sc.camera
    bounds=points(cam.matrix_world.inverted()@hand.matrix_world,vertices(hand))
    f=1280.*cam.data.lens/cam.data.sensor_width
    pixels=bounds[:,:2]*np.array([-f,f])/bounds[:,2:3]+np.array([640.,360.])
    i,j=np.maximum(np.floor(pixels.min(axis=0)).astype(int)-16,0)
    w,h=np.minimum(np.ceil(pixels.max(axis=0)).astype(int)+16,(1279,719))
    graph=bpy.context.evaluated_depsgraph_get()
    origin=cam.matrix_world.translation
    basis=cam.matrix_world.to_3x3()
    samples={'hand':0,'lever':0}
    for y in range(j,h+1,step):
        for x in range(i,w+1,step):
            ray=basis@Vector(((x+.5-640.)/f,(359.5-y)/f,-1.))
            hit,at,_,_,ob,_=sc.ray_cast(graph,origin,ray.normalized(),distance=4.)
            if not hit:continue
            if ob.original==hand:
                samples['hand']+=1
            elif ob.name.startswith(('Handle •','Foot •','Tilt •')):
                samples['lever']+=1
    return samples


def sample(sc,actor,card,g):
    cam=sc.camera
    eye=cam.matrix_world.translation
    probes={'record':(1.384,-.155,1.222),'page':(1.246,-.408,.923),
            'tip':(1.228,-.551,.894)}
    here=card(sc,g)
    if 2035<=g<=2099 or 2180<=g<=2244:
        here['visible_eye']=visible_iris(sc,actor)
    for role,pt in probes.items():here[role]=s.follow(sc,pt)
    if g<=2156:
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
        players.append(action)
        return action
    picks=frames(args.frames,2008,2316)
    setup,card=lookout.stage(sc,not args.full_mesh,picks,person)
    report={}
    for g in picks:
        sc.frame_set(g)
        setup(g)
        bpy.context.view_layer.update()
        r=sample(sc,players[0].actor,card,g)
        if 2038<=g<=2106:
            r['reach']=reach(sc,players[0].left.hand)
        report[str(g)]=r
        print('POSE',g,r.get('sky',[]).count(None),r['moon_pixel'][:2],r['record'][:2],flush=True)
    save(path/'theatre.json',report)
