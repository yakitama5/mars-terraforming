"""新08〜11。机と同じセットとカメラから雲台、眼、光軸へ寄る。"""
from math import sin,cos,pi
from mathutils import Vector
import bpy
import stage as s
from clock9 import smooth
from bench.room import build_room
from window import desk,raking
from window.mount import Mount,aim,AZIMUTH,ELEVATION,PIVOT,SHIFT
from window.tracking import key
from optics.barrel import aperture,shutter

DIRECTION=Vector((sin(AZIMUTH)*cos(ELEVATION),cos(AZIMUTH)*cos(ELEVATION),sin(ELEVATION)))


def illumination(scene,point):
    # 手前の机から右頬と指に蝋燭の色を返し、窓は白髪と肩だけを冷たく縁取る。
    folio=s.light("Folio • amber return","AREA",(1.,.644,.378),10.16,
            (1.066,-.907,1.284),point,(.641,.472))
    # 柱は机と窓で共有する実物。右頬への返しが手前の木目と鉄帯を直射しないよう遮る。
    flag=bpy.data.collections.new("Folio • post flag")
    for ob in scene.objects:
        if ob.name.startswith(("Foreground post","Post • tie","Rose nail")):
            flag.objects.link(ob)
    for link in flag.collection_objects:
        link.light_linking.link_state='EXCLUDE'
    folio.light_linking.receiver_collection=flag
    s.light("Lamp • warm fill","AREA",(1.,.848,.652),10.81,
            (3.021,-1.205,2.031),point,(.641,.851))
    s.light("Casement • hair","AREA",(.58,.754,1.),24.6,
            (2.234,1.452,2.413),point,(.98,1.08))


def stage(sc,draft,picks,player=None):
    room=build_room(draft)
    # 接眼の横を通るときに映る、妻壁の奥の短い返し。空が左端に覗くのを防ぐ。
    import craft as c
    plaster=next(o.data.materials[0] for o in room.root.children if o.name.startswith('Gable'))
    c.box("South • return",(-1.441,-3.066,1.64),(2.74,.244,3.34),plaster,room.root,.007)
    # 窓の両側の石積みを広げ、横顔から月への見通しを取る。
    room.arch.location+=Vector((-.101,.101,.0))
    room.arch.scale.x=1.653
    table_light=desk.build(room)
    for lamp in room.root.children:
        for tag,multiplier in (('Cold sky • arch',.506),('Moon • lintel',.521)):
            if lamp.name.startswith(tag):
                lamp.data.energy*=multiplier
                lamp.visible_glossy=False
    # 斜めの外壁から外へ突き出た天井梁の先端を、壁の厚みの中で止める。
    for timber in room.root.children:
        if timber.name.startswith('Ceiling • planks'):
            for v in timber.data.vertices:
                v.co.x=min(v.co.x,4.34-timber.location.x-timber.location.y-v.co.y)
            timber.data.update()
        if timber.name.startswith('Joist') and timber.location.x>2.2:
            fore,back=-2.559,4.233-timber.location.x
            timber.scale.y=(back-fore)/4.63
            timber.location.y=(back+fore)*.5
    scope=Mount(sc,room.root)
    illumination(sc,SHIFT+Vector((1.745,-.173,1.458)))
    s.light("Moon • cheekbone","AREA",(.629,.801,1.),4.154,
            (2.819,.637,1.931),SHIFT+Vector((1.817,-.119,1.46)),(.279,.54))
    # 白い壁からの二次入射は残し、巨大な矩形の映り込みは小さな縁光に分ける。
    for lamp in sc.objects:
        if lamp.name.startswith(('Casement • hair','Moon • cheekbone')):
            lamp.visible_glossy=False
    streak=s.light("Arch • ribbon","AREA",(.76,.85,1.),1.21,
                   (2.718,1.419,2.36),(2.515,.676,1.618),(.174,.393))
    streak.visible_diffuse=False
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
    raking.rake(sc,action,room)
    cards={}
    for g in range(2008,2317):
        scope.pose(g)
        key(cam,g)
        sc.render.motion_blur_shutter=(shutter(g)*(1.-.852*smooth(2010.5,2014.25,g)*smooth(2038.,2026.,g))
            *(1.-.25*smooth(2140.,2149.,g)*smooth(2172.,2163.,g))
            *(1.-.41*smooth(2226.,2233.,g)*smooth(2247.,2237.,g))
            *(1.-.57*smooth(2238.,2246.,g)*smooth(2257.,2250.,g)))
        s.key(sc,g,"render.motion_blur_shutter")
        if action:cards[g]=action.pose(g)

    def setup(g):
        room.pose(g)
        table_light.pose(g+103)

    def card(sc,g):
        p=aperture(sc,scope.glass)
        tip=scope.draw.matrix_world
        p.update(pupil=s.follow(sc,tip.translation),collar=s.follow(sc,tip@Vector((.0239,0.,0.))))
        origin=cam.matrix_world.translation
        p.update(moon=list(DIRECTION),moon_pixel=s.follow(sc,origin+1000.*DIRECTION),
                 pivot=s.follow(sc,PIVOT),barrel=scope.record,
                 axis=list(scope.glass.matrix_world.to_3x3()@Vector((0.,0.,1.))))
        if g>=2110:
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
