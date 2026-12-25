"""本編に挿入しない検査用接写と、基部・接続面の実測。"""
from math import atan2,degrees
import json
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from projection import FOOT,ORBIT,HEIGHT,rise
from workshop import space,LAMP_SHIFT
from designer_source import BODY


class Eyes:
    """角膜の光が虹彩を覆う瞬間を見つけるため、支給原画の両眼を追跡する。"""
    def __init__(self,sc):
        mesh=sc.objects[BODY].data
        uv=np.empty((len(mesh.loops),2),'f')
        mesh.uv_layers.active.uv.foreach_get('vector',uv.ravel())
        self.anchors=[]
        for u in (.5640,.6091):
            d=np.linalg.norm(uv-[u,.8370],axis=1)
            i=int(d.argmin())
            if d[i]>.002:
                raise ValueError(('v40の瞳のUV',u,float(d[i])))
            self.anchors.append(mesh.loops[i].vertex_index)
        self.lamp=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH')
        self.shape=np.empty((len(self.lamp.data.vertices),3),'f')
        self.lamp.data.vertices.foreach_get('co',self.shape.ravel())

    def marks(self,shot,n):
        if not 91<=n<=245 or shot.details:
            return None
        layer=shot.office
        layer.update()
        dg=layer.depsgraph
        body=shot.sc.objects[BODY].evaluated_get(dg)
        cam=shot.cam.evaluated_get(dg)
        points=[body.matrix_world@body.data.vertices[i].co for i in self.anchors]
        if not .048<(points[0]-points[1]).length<.077:
            raise ValueError(('両眼の距離',n))
        near=min(points,key=lambda p:(p-cam.matrix_world.translation).length)
        v=world_to_camera_view(shot.sc,cam,near)
        eye=[round(v.x,6),round(1.-v.y,6)]
        orb=shot.sky.orb.evaluated_get(dg)
        moon=world_to_camera_view(shot.sc,cam,orb.matrix_world.translation)
        lamp=self.lamp.evaluated_get(dg)
        local=np.asarray(cam.matrix_world.inverted()@lamp.matrix_world,'f')
        x=self.shape@local[0,:3]+local[0,3]
        z=self.shape@local[2,:3]+local[2,3]
        right=float(.5+cam.data.lens/cam.data.sensor_width*np.max(-x/z))
        return dict(eye_xy=eye,moon=[round(moon.x,6),round(1.-moon.y,6)],
                    shade_right=round(right,6),gap_px=round((moon.x-right)*1280.,3))

# 時刻、カメラ位置、注視点、実焦点距離。機体側は起立後の現地座標。
DESK={
    89:((-.263+LAMP_SHIFT,.151,.869),(-.572+LAMP_SHIFT,.601,1.057),59.),
    111:((.023,.184,1.177),(.336,.540,1.132),73.),
    121:((.233,.016,.846),(.378,.469,.81),61.),
    157:((-.133,.022,1.332),(.292,.465,1.043),55.),
    168:((-.286,-.177,1.414),(.259,.499,.998),51.),
    216:((-.23,.138,.942),(.41,.427,1.216),72.),
    270:((-.02,.096,1.053),(.239,.44,.817),53.),
    289:((.165,.126,1.121),(.201,.378,.813),42.),
    308:((-.064,.193,1.038),(.084,.468,.804),56.),
    540:((.692,.301,1.018),(.294,.606,.793),54.),
}
SITE={
    675:((3.,-35.,46.),(0.,0.,45.),52.),
    678:((0.,-33.,79.),(0.,0.,79.6),54.),
    680:((20.,-28.,95.),(0.,0.,94.1),70.),
    683:((.0,-3.86,-5.21),(.0,-2.02,.0),5.67),
    684:((0.,-.135,-3.99),(.0,.0,.0),4.31),
    686:((-13.65,-12.95,3.71),(-6.92,-6.69,2.06),54.),
    688:((-11.,-15.7,1.90),(-16.,-12.,1.684),53.),
    690:((-19.,-29.,3.7),(0.,0.,4.85),38.)
}


def close_lens(shot,n):
    sc=shot.sc
    cam=sc.objects.get('Contact macro')
    if not cam:
        cam=bpy.data.objects.new('Contact macro',bpy.data.cameras.new('50 mm'))
        sc.collection.objects.link(cam)
        cam.data.clip_start=.008
        cam.data.clip_end=350000.
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=True
        cam.data.sensor_width=36.
        cam.data.dof.aperture_fstop=32.
    if n in DESK:
        cam.parent=None
        origin,subject,mm=DESK[n]
        origin,subject=map(space,(origin,subject))
    elif n in SITE:
        # 本編の拡大率をシャッターの両端でも一致させる。撮影地点は
        # 発射場のローカル座標。ズームのぶれで取付金具を隠さない。
        cam.parent=shot.cape.root
        origin,subject,mm=SITE[n]
        origin,subject=Vector(origin),Vector(subject)
    else:
        raise ValueError(n)
    sc.camera=cam
    cam.location=origin
    cam.rotation_quaternion=(subject-origin).to_track_quat('-Z','Y')
    cam.data.dof.focus_distance=(subject-origin).length*(cam.parent.scale.x if cam.parent else 1.)
    cam.data.lens=mm
    sc.view_settings.exposure=.45 if n in DESK else .49
    sc.cycles.samples=48
    # 排炎道の内部からだけ断面を見るための検査灯。プレビューや完成原画では生成しない。
    fixture=sc.objects.get('Inspection light')
    if n in (683,684):
        if fixture is None:
            data=bpy.data.lights.new('Inspection light','AREA')
            fixture=bpy.data.objects.new(data.name,data)
            sc.collection.objects.link(fixture)
        data=fixture.data
        fixture.hide_render=fixture.hide_viewport=False
        data.energy=5920.
        data.shape='DISK'
        data.size=7.6
        fixture.location=FOOT+ORBIT@Vector((-.41,-.12,-2.92))
        fixture.rotation_euler=(FOOT+ORBIT@Vector((0.,0.,1.832))-fixture.location).to_track_quat('-Z','Y').to_euler()
    elif fixture:
        fixture.hide_render=fixture.hide_viewport=True


def inspect(shot):
    """一つの根にぶら下がった骨格と機体を、紙の UV と独立に投影して比較する。"""
    cape=shot.cape
    root=cape.hero
    sc=shot.sc
    sheet=sc.objects['WS_Blueprint_Sheet']
    measurements=[]
    failures=[]
    gate_width=1280
    gate_height=720
    def film(p):
        v=world_to_camera_view(sc,shot.cam,p)
        return np.array([v.x*gate_width,(1.-v.y)*gate_height])
    frames=[510,511,515,520,*range(521,586),590,608,621,634,642,653,662,666,671,680,685,690]
    peak=0.
    for n in frames:
        sc.frame_set(n)
        top=root.matrix_world@Vector((0,0,HEIGHT))
        tip=film(top)
        bottom=film(root.matrix_world.translation)
        up=ORBIT.inverted()@(top-root.matrix_world.translation)
        tilt=degrees(atan2(up.z,up.y))
        expected=90.*rise(n)
        dev=abs(expected-tilt)
        if dev>.005 or measurements and tilt<measurements[-1]['inclination_deg']-.005:
            failures.append(['起立角',n])
        if not (0<bottom[1]<720 and 0<tip[1]<720):
            failures.append(['フレーム外',n])
        row=dict(frame=n,inclination_deg=round(tilt,5),tip=tip.round(3).tolist(),
                 base=bottom.round(3).tolist(),projection_errors_px=[])
        if n in (510,511):
            for z in (0.,42.,47.,76.,82.8,92.2,96.6,HEIGHT):
                v=.15380+z/HEIGHT*.7565
                printed=sheet.matrix_world@Vector((.06150,.5625*(v-.5),0.))
                target=root.matrix_world@Vector((0.,0.,z))
                diff=round(float(np.linalg.norm(film(printed)-film(target))),5)
                peak=max(peak,diff)
                row['projection_errors_px'].append(diff)
        if n>=666:
            gap=cape.gaps()
            row['maximum_gap_mm']=gap['maximum_gap_mm']
            if gap['maximum_gap_mm']>1.:
                failures.append(['段間',n])
        measurements.append(row)
    if peak>1.:
        failures.append(['投影の不一致',peak])
    record=dict(verdict='FAIL' if failures else 'PASS',errors=failures,
              units='1280×720 上端からの画素、機体の傾きは紙面が0度',
              projection_px=peak,assembly=gap,rows=measurements)
    (shot.folder/'joints.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
    if failures:
        raise ValueError(failures[:4])
