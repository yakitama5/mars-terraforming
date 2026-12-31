"""新08〜11。机と同じセットとカメラから雲台、眼、光軸へ寄る。"""
from math import sin,cos,pi
from mathutils import Vector
import bpy
import stage as s
from clock9 import smooth
from bench.room import build_room
from window import desk
from window.mount import Mount,aim,AZIMUTH,ELEVATION,PIVOT,SHIFT
from window.tracking import key
from optics.barrel import aperture,shutter

DIRECTION=Vector((sin(AZIMUTH)*cos(ELEVATION),cos(AZIMUTH)*cos(ELEVATION),sin(ELEVATION)))


def illumination(scene,point):
    # 手前の机から右頬と指に蝋燭の色を返し、窓は白髪と肩だけを冷たく縁取る。
    s.light("Folio • amber return","AREA",(1.,.644,.378),10.16,
            (1.066,-.907,1.284),point,(.641,.472))
    s.light("Lamp • warm fill","AREA",(1.,.848,.652),10.81,
            (3.021,-1.205,2.031),point,(.641,.851))
    s.light("Casement • hair","AREA",(.496,.718,1.),19.2,
            (2.234,1.452,2.413),point,(.98,1.08))


def stage(sc,draft,picks,player=None):
    room=build_room(draft)
    table_light=desk.build(room)
    for lamp in room.root.children:
        for tag,multiplier in (('Cold sky • arch',.506),('Moon • lintel',.521)):
            if lamp.name.startswith(tag):lamp.data.energy*=multiplier
    # 斜めの外壁から外へ突き出た天井梁の先端を、壁の厚みの中で止める。
    for timber in room.root.children:
        if timber.name.startswith('Joist') and timber.location.x>2.2:
            fore,back=-2.559,4.233-timber.location.x
            timber.scale.y=(back-fore)/4.63
            timber.location.y=(back+fore)*.5
    scope=Mount(sc,room.root)
    illumination(sc,SHIFT+Vector((1.745,-.173,1.458)))
    s.light("Moon • cheekbone","AREA",(.597,.781,1.),2.713,
            (2.819,.637,1.931),SHIFT+Vector((1.817,-.119,1.46)),(.279,.54))
    sc.cycles.use_light_tree=True
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=2
    sc.cycles.transparent_max_bounces=12
    sc.render.motion_blur_shutter=.5
    cam=sc.camera
    cam.data.dof.use_dof=True
    cam.data.clip_start=.000091
    cam.data.clip_end=140.
    cam.rotation_mode="QUATERNION"
    sc.frame_start,sc.frame_end=2011,2313
    action=player(room,scope,draft) if player else None
    cards={}
    for g in range(2008,2317):
        scope.pose(g)
        key(cam,g)
        sc.render.motion_blur_shutter=shutter(g)
        s.key(sc,g,"render.motion_blur_shutter")
        if action:cards[g]=action.pose(g)

    def setup(g):
        room.pose(g)
        table_light.pose(g+103)

    def card(sc,g):
        p=aperture(sc,scope.glass)
        origin=cam.matrix_world.translation
        p.update(moon=list(DIRECTION),moon_pixel=s.follow(sc,origin+1000.*DIRECTION),
                 pivot=s.follow(sc,PIVOT),barrel=scope.record,
                 axis=list(scope.glass.matrix_world.to_3x3()@Vector((0.,0.,1.))))
        if g>=2131:
            p["optical_path"]=transmission(sc,scope.glass)
        if action:
            p["player"]=cards[g]
            p["sample"]=action.measure(sc,g)
        return p
    return setup,card


def build(sc,draft,picks):
    return stage(sc,draft,picks)



def transmission(sc,glass):
    """対物の中心と外周から同じ月へ向かう平行光線。開口から水平距離6mで検査。"""
    root=glass.matrix_world
    graph=bpy.context.evaluated_depsgraph_get()
    traces=[]
    for i in range(-1,16):
        a=pi*i/8.
        r=.0241 if i>=0 else 0.
        point=root@Vector((r*cos(a),r*sin(a),.889))
        hit,loc,normal,idx,obj,matrix=sc.ray_cast(graph,point,DIRECTION,distance=6.)
        if hit:
            traces.append(dict(index=i,target=obj.name,range_m=round((point-loc).length,6)))
    return dict(rays=17,obstructions=traces)
