"""カメラ台の上下動と風を独立して焼く。原板のF535.75〜545.25の時刻固定後に適用。"""
import math
import numpy as np
import lens
import head
import shot_path as rail

# 鼻先がF526に旧三脚位置を通る。同じ構図のまま、穂と三脚を一緒に走路の右へ移す。
OPTICS=(.014,-.770,.574,10.6,-6.6,25.65)
SHIFT=(.290,-.184)
lens.ROOT=np.array(rail.point(-.101+SHIFT[0],-.004+SHIFT[1],-.015))

STEPS=(397,437,470,498,522,541)
AMPLITUDE_MM=(1.35,2.0,3.2,4.5,6.3,12.0)


HERO_SCALE=np.array([1.55,1.55,1.11])
HERO_TRIANGLE=3670


def calibrate(optics):
    global OPTICS,SHIFT
    x,y,z,a,e,l=optics
    angle=math.radians(a-10.6)
    SHIFT=(.290+x-.014+.57*math.sin(angle),-.184+y+.770-.205*math.sin(angle))
    # 右前足の評価底面 F541 の三角形3670の重心。三脚の位置には追従させない。
    lens.ROOT=np.array(rail.point(.18111577,.38862991,-.015))
    OPTICS=tuple(optics)


def ease(x):
    t=max(0,min(1,x))
    return t**3*(10+t*(6*t-15))


def shock(f):
    # 先行振動を禁止。最初の押し下げ後、位相と減衰率をずらした2成分で収束。
    def response(t):
        if not 0<t<15:return 0.
        return -ease(t/.9)*(1-ease((t-9)/6))*math.exp(-.225*(t-1))*(
            .85*math.cos(1.43*(t-1))+.15*math.cos(2.12*(t-1)))
    return sum(a*response(f-s) for s,a in zip(STEPS,AMPLITUDE_MM))*.001


class Tripod(lens.Lens):
    def __call__(self,f):
        base=super().__call__(f)
        if self.chasing or not 370.5<f<556.25:
            return base
        # 最後の踏み込みまではレンズ・位置・姿勢を固定。動く籾の深度だけを送る。
        pose=super().__call__(451.)
        pose[:6]=OPTICS
        p=head.develop(lens.KERNELS)
        p[:,:2]+=(p[:,2:]/.62)**2*lens.offset(f)
        p*=HERO_SCALE
        az,el=map(math.radians,pose[3:5])
        g=(np.array(rail.D)*math.cos(az)+np.array(rail.R)*math.sin(az))*math.cos(el)
        g[2]=math.sin(el)
        pose[6]=np.quantile((p+lens.ROOT-np.array(rail.point(*pose[:3])))@g,.22)
        pull=ease((f-526)/15)
        pose[6]+=pull*(1.295-pose[6])
        pose[7]=1.32+pull*(5.4-1.32)
        w=ease((f-370.5)/20)*(1-ease((f-545.25)/9.5))
        if f>545.25:
            # 見上げの速度は中央に頂点を置く。画角はその前半に広げる。
            x=min(1.,(f-545.25)/11.)
            v=x*x*(3-2*x)
            result=base+w*(pose-base)
            end=super().__call__(556.25)
            result[3:5]=pose[3:5]+v*(end[3:5]-pose[3:5])
            result[5]=pose[5]+ease((f-545.25)/5.75)*(base[5]-pose[5])
            # 追走の接線を変えずに元の見上げへ接ぐ。
            result[3:5]+=ease((f-553.25)/3.)*(base[3:5]-result[3:5])
            return result
        if w==1:return pose
        return base+w*(pose-base)


def bake(cam):
    # shot_path.make は接地付近の時間を凍結するため、実時刻で曲線を書き直す。
    from mathutils import Quaternion
    railcurve=Tripod(rail.PATH)
    poses={}
    for tick in range(535*8+7,545*8+3):
        f=tick/8
        x,y,z,a,e,l,d,s=railcurve(f)
        g=Quaternion(rail.U,-math.radians(a))@rail.D
        q=(g*math.cos(math.radians(e))+rail.U*math.sin(math.radians(e))).to_track_quat('-Z','Y')
        poses[f]={'location':rail.point(x,y,z),'rotation_quaternion':q,
                  'lens':[l],'dof.focus_distance':[d],'dof.aperture_fstop':[s]}
    for track in (cam.animation_data,cam.data.animation_data):
        curves=track.action.layers[0].strips[0].channelbag(track.action_slot).fcurves
        for fc in curves:
            for k in fc.keyframe_points:
                f=k.co.x
                if not 390<=f<=556:continue
                if f in poses and fc.data_path in poses[f]:
                    v=poses[f][fc.data_path][fc.array_index]
                    if fc.data_path=='rotation_quaternion' and k.co.y*v<0:v=-v
                    k.co.y=v
                if fc.data_path=='location' and fc.array_index==2:
                    k.co.y+=shock(f)
            fc.update()


def oats(sc,seed):
    # 低い群れと離れた1本。地表を固定し、位置を変えた実メッシュの穂を異なる位相でなびかせる。
    seed.animation_data_clear()
    for f,s in [(370,.001),(371.25,1.),(553,1.),(566,.001)]:
        seed.scale=(s,)*3
        seed.keyframe_insert('scale',frame=f)
    rows=[]
    for i,(x,y,h,r,phase) in enumerate((
        (-.365,.018,.89,.6,5),(-.408,.053,.97,-.8,11),(-.448,.104,.84,-1.25,1),
        (-.302,.453,.93,.3,17),(-.265,.531,.90,.9,14),(.128,-.052,.735,.12,-4),
        (.181,.034,.68,-.5,-8),(.362,.126,.735,-.7,5),(.331,.114,.68,.41,8))):
        obj=seed.copy()
        obj.data=seed.data.copy()
        obj.name=f'Wind oat {i:02}'
        sc.collection.objects.link(obj)
        for c in seed.users_collection:
            if c!=sc.collection and c.name!='Sunlit awns':c.objects.link(obj)
        # 接地直前の足元に新しい穂の株を植えない。
        px,py=x+SHIFT[0],y+SHIFT[1]
        if math.hypot(px-.523,py-.502)<.437:py=.053
        obj.location=rail.point(px,py,-.015)
        obj.delta_scale=(.86,.86,h)
        obj.rotation_euler.z=r
        keys=obj.data.shape_keys
        keys.animation_data_clear()
        for index,k in enumerate(list(keys.key_blocks)[1:]):
            k.slider_min=-3
            k.slider_max=3
            for tick in range(369*2,568*2):
                f=tick/2
                dx,dy=lens.offset(f+phase)
                v=(dx*math.cos(r)+dy*math.sin(r),-dx*math.sin(r)+dy*math.cos(r))
                k.value=1.45*v[index]/lens.AMPLITUDE[index]
                k.keyframe_insert('value',frame=f)
        rows.append(dict(name=obj.name,root=list(obj.location),phase=phase))
    # F523直前に消えていた穂の縁光は、足が実際に遮るまで維持する。
    import bpy
    rim=bpy.data.lights['Late sun through oats']
    rim.animation_data_clear()
    for t,v in ((370.,0.),(399.,7.25),(523.,7.25),(541.,6.4),(556.,0.)):
        rim.energy=v
        rim.keyframe_insert('energy',frame=t)
    head.apply(seed,lens)
    seed.delta_scale=HERO_SCALE
    return rows


def press(seed,contacts,azimuth):
    from flex import delta
    xyz=np.array(lens.GEOMETRY[0])*HERO_SCALE
    seed.delta_scale=HERO_SCALE
    # 5節の形を節角ごとに生成。形状の差分を独立した風の実キーに加える。
    states=sorted(set(item['bend_deg'] for item in contacts)-{0.})
    for i,state in enumerate(states):
        key=seed.shape_key_add(name=f'Joint {i:02}',from_mix=False)
        shape=xyz+delta(xyz,azimuth,state)
        key.data.foreach_set('co',(shape/HERO_SCALE).astype('f').ravel())
        for row in contacts:
            key.value=float(row['bend_deg']==state)
            key.keyframe_insert('value',frame=row['frame'])
    keys=seed.data.shape_keys
    ad=keys.animation_data
    fc=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    onset=next(r['frame'] for r in contacts if r['bend_deg']>0.)
    for channel in fc:
        for k in channel.keyframe_points:
            if 'Wind' in channel.data_path:k.co.y*=1-ease(k.co.x-541)
            k.interpolation='CONSTANT' if 'Wind' not in channel.data_path and k.co.x==onset-.125 else 'LINEAR'
        channel.update()


def verify(sc,foot):
    import bpy
    from mathutils.bvhtree import BVHTree
    from footing import get_xyz,world
    o=sc.objects['Wild oat']
    pts=np.array(foot['projected']['points'])
    faces=foot['projected']['faces']
    centroid=pts[faces[HERO_TRIANGLE]].mean(0)
    assert np.linalg.norm(np.subtract(o.location[:2],centroid[:2]))<.00001
    tree=BVHTree.FromPolygons(pts.tolist(),faces,all_triangles=True)
    hit=tree.ray_cast((o.location.x,o.location.y,centroid[2]-.1),(0,0,1),.2)
    assert hit[2]==HERO_TRIANGLE
    mute=[obj for obj in sc.objects if obj.type in ('MESH','VOLUME','CURVE') and obj!=o and not obj.hide_viewport]
    for obj in mute:obj.hide_viewport=True
    graph=bpy.context.evaluated_depsgraph_get()
    seq=[]
    from pathlib import Path
    from grip import faces as mesh_faces
    cache=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/branch01'
    triangles=mesh_faces(o).tolist()
    old_root=np.load(cache/'stem.npz')['root']
    from load_check import surface
    for tick in [*range(382*8,393*8,8),*range(393*8,536*8,4),*range(536*8,543*8+1)]:
        f=tick/8
        sc.frame_set(int(f),subframe=f%1)
        mesh=o.evaluated_get(graph)
        p=world(get_xyz(mesh.data.vertices),mesh)
        cam=sc.camera
        m=np.array(cam.matrix_world)
        pts=(p-m[:3,3])@m[:3,:3]
        pix=np.array([427.,240.])+pts[:,:2]/(-pts[:,2:])*cam.data.lens*854/36*np.array([1,-1])
        axis=p[:288].reshape(48,6,3).mean(1)
        joints=np.diff(axis,axis=0)
        lengths=np.linalg.norm(joints,axis=1)
        bend=np.degrees(np.arccos(np.clip(joints[:,2]/lengths,-1.,1.)))
        bounds=np.percentile(pix[288:],[.3,99.7],axis=0)

        count=None
        if tick>=536*8:
            with np.load(cache/f'{tick}.npz') as body:
                skin=BVHTree.FromPolygons(body['xyz'].tolist(),body['faces'].tolist(),all_triangles=True)
                stem=BVHTree.FromPolygons((p-old_root).tolist(),triangles,all_triangles=True)
                count=len(stem.overlap(skin))
        seq.append(dict(frame=f,body_hits=count,ear_gap_mm=float(1000*surface(p[288:]).min()),tip_z=float(p[:,2].max()-o.location.z),
                        root_mm=float(np.linalg.norm(p[:6].mean(0)-np.array(o.location))*1000),
                        axis_tip=pix[282:288].mean(0).tolist(),ear_bounds=bounds.tolist(),height_share=float(np.diff(bounds[:,1])[0]/480),
                        axis_length_m=float(sum(lengths)),slope_degrees=bend[::5].tolist(),fstop=cam.data.dof.aperture_fstop))
    for obj in mute:obj.hide_viewport=False
    print('READY evaluated stem collisions',[(q['frame'],q['body_hits']) for q in seq if q['body_hits']],flush=True)
    print('READY stalk',seq[-1]['tip_z'],max(s['root_mm'] for s in seq),flush=True)
    assert seq[-1]['tip_z']<.16 and max(s['root_mm'] for s in seq)<.01
    return dict(triangle=hit[2],position=list(o.location),hit=list(hit[0]),scale=list(o.delta_scale),rows=seq)
