"""支給v3の検査用レンズを、各fの親に移して使う。"""
from stage07 import *
import eva
def lens_test(sc,route,n):
    # 棚の手前・頭の後ろ・手袋・噴射口・翼の取付部の確認用。カメラのキーは変更しない。
    from orbital_path import view
    from moon_path import world
    h,b=route.head(n)
    if n<=170:
        d={72:(.635,.221,-.118),111:(.551,-.064,.061),133:(.733,.046,.014),
           158:(.7,.117,.008),166:(-.679,.145,.318)}.get(n,(.846,0.,0.))
        c=h+b@V((.107 if d[0]>0 else -.09,0.,-.014))
        eye=h+b@V(d)
        lens=68.
    else:
        a,b,lens={
            179:((.816,14.6,.63),(.26,14.59,.551),37.),
            184:((.14,14.832,.475),(-.067,15.04,.131),45.),
            188:((.611,15.042,.435),(.761,14.799,.139),43.),
            191:((.423,14.946,.476),(.251,15.325,.212),38.),
            194:((.119,15.125,.707),(.206,14.655,.574),29.),
            212:((1.87,14.913,1.215),(.261,14.631,.578),62.),
            244:((1.816,10.153,1.416),(1.876,8.88,.037),57.),
            265:((2.141,-6.982,2.247),(1.867,-4.96,.65),61.),
            290:((4.,-17.,2.),(0.,-16.,.24),29.),
            306:((3.642,-21.904,1.912),(0.,-17.78,1.661),64.),
            325:((6.737,-26.38,3.7),(0.,-17.871,.012),52.),
            346:((13.,-18.6,4.47),(0.,-20.81,.191),43.),
            381:((.2,-30.7,2.48),(0.,-18.491,.109),58.),
        }[n]
        c=route.ship(n)+ORBIT@V(b)
        eye=route.ship(n)+ORBIT@V(a)
    if sc.camera.name!='Orbit macro':
        cam=bpy.data.objects.new('Orbit macro',bpy.data.cameras.new('Orbit inspection'))
        sc.collection.objects.link(cam)
        cam.data.sensor_width=36.
        cam.data.clip_start=.004
        cam.data.clip_end=2.e6
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=True
        sc.camera=cam
    cam=sc.camera
    cam.parent=sc.objects[eva.HEAD] if n<=170 else sc.objects['AURORA_ROOT']
    cam.matrix_parent_inverse=cam.parent.matrix_world.inverted()
    viewshot=eye,view(c-eye),lens,(c-eye).length,14.,sc.view_settings.exposure
    cam.location,cam.rotation_quaternion,cam.data.lens,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,_=world(
        route.origin,route.spin,viewshot)


