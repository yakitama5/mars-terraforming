"""境界の同時刻検査と、シャッター区間を含めたカメラ周囲の3D検査。"""
import json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from liftoff import PORTS,FRAMES,altitude,path
from projection import ORBIT,FOOT


def write(folder,file,data):
    (folder/(file+'.json')).write_text(json.dumps(data,indent=2,allow_nan=False,ensure_ascii=False))


def entry(folder,cape,state):
    held=cape.state(690)
    fault=[name for name in state['cape'] if held[name]!=state['cape'][name]]
    anchorage=cape.verify_latched(bpy.context.view_layer.depsgraph)
    launch=cape.root.matrix_world.inverted()
    ports=[(launch@o.matrix_world).translation for o in cape.ports]
    error=max((p-Vector((*v,0.))).length for p,v in zip(ports,PORTS,strict=True))
    if error>.0001:
        fault.append('F-1')
    write(folder,'cape_entry',dict(moored=anchorage,state=held,error_mm=error*1000,
           errors=fault,verdict='FAIL' if fault else 'PASS'))
    if fault:
        raise ValueError(('発射台の引き継ぎ',fault))


def moves(obj):
    while obj:
        if obj.name.startswith(('Swing arm ','Clamp hinge')):
            return True
        obj=obj.parent
    return False


def matrices(objects,pad):
    return np.array([[tuple((pad@o.matrix_world)@Vector(b)) for b in o.bound_box]
                    for o in objects],float)


class Sight:
    def __init__(self,cape,base,folder):
        inv=cape.root.matrix_world.inverted()
        self.items=sorted([o for o in cape.coast.objects if o.type in ('MESH','CURVE')
                           and not o.hide_render and not moves(o)],key=lambda o:o.name)
        corners=matrices(self.items,inv)
        self.vehicle=sorted(cape.surface,key=lambda o:o.name)
        shells=matrices(self.vehicle,inv)
        tracks=[path(base,t) for t in range(FRAMES+2)]
        positions=np.array([tuple(inv@v[0]) for v in tracks])
        directions=np.array([(ORBIT.inverted()@v[1]).to_matrix() for v in tracks])
        focal=np.array([v[2] for v in tracks],float)
        elevations=np.array([altitude(t) for t in range(FRAMES+2)],float)
        local=positions.copy()
        local[:,2]-=elevations
        def frustum(verts,cam,margin):
            decisions=[]
            for start in range(0,len(cam),22):
                ix=slice(start,start+22)
                rel=verts[None,:,:,:]-cam[ix,None,None,:]
                view=np.einsum('tovd,tdi->tovi',rel,directions[ix])
                u,v,d=view.transpose(3,0,1,2)
                z=-d
                width=z*18./focal[ix,None,None]
                high=width*.563
                tests=[z+margin,width+margin-u,width+margin+u,high+margin-v,high+margin+v]
                decisions.extend(np.logical_and.reduce([x.max(axis=-1)>=0 for x in tests]))
            mask=np.array(decisions)
            both=np.zeros_like(mask)
            for i in range(len(cam)):
                both[i]=mask[max(0,i-8):i+9].any(axis=0)
            return both
        pad=frustum(corners,positions,7.)
        self.ground=pad
        # 打ち上げ時、真横の塔と発射台の機器は局所的な光の反射、投影に寄与する。
        linkage=[i for i,o in enumerate(self.items) if o.name.startswith(
            ('S04_Red_LUT','Pad_Deck','Pad_Clamp','Trench','pad_shoe','Pad_Trench','floodlight'))]
        self.ground[:315,linkage]=True
        self.ground[:20]=True
        # 低いレールの下側はコンクリート床で遮られる。海面は残す。
        for i,o in enumerate(self.items):
            if o.name.startswith(('Pad_GrassField','Pad_CoastalForest','S04_Dune','S04_Coastal')):
                self.ground[168:,i]=False
        self.rocket=frustum(shells,local,9.)
        self.rocket[:98]=True
        # カメラ中心と最寄りの実際の三角形を照合。1/4刻みは線形の位置キーと同一。
        positions=np.vstack([positions[i]+(positions[i+1]-positions[i])*np.arange(4)[:,None]*.25
                             for i in range(FRAMES+1)])
        distances=[]
        empty=[]
        for i,o in enumerate(self.items):
            box=corners[i]
            delta=np.maximum(np.maximum(box.min(axis=0)-positions,positions-box.max(axis=0)),0.)
            ids=np.where(np.max(delta,axis=1)<3.2)[0]
            if len(ids)==0:
                continue
            obj=o.evaluated_get(bpy.context.view_layer.depsgraph)
            data=obj.to_mesh()
            if not data.polygons:
                empty.append(o.name)
                obj.to_mesh_clear()
                continue
            m=inv@obj.matrix_world
            vertices=np.empty((len(data.vertices),3),'f')
            data.vertices.foreach_get('co',vertices.ravel())
            coordinates=vertices@np.asarray(m,float)[:3,:3].T+np.asarray(m,float)[:3,3]
            tree=BVHTree.FromPolygons(coordinates,[list(p.vertices) for p in data.polygons])
            obj.to_mesh_clear()
            tested=[(tree.find_nearest(Vector(positions[j]))[-1],j/4.) for j in ids]
            if tested:
                distances.append((*min(tested),o.name,len(tested)))
        distances.sort()
        faults=[v for v in distances if v[0]<.5]
        delta=np.diff(positions,axis=0)
        speed=np.linalg.norm(delta,axis=1)*120
        travel=np.arange(len(speed))*.25
        moving=speed[(travel<238.)|(travel>301.)]
        if np.min(moving)<.01:
            faults.append('周回中のカメラ停止')
        write(folder,'clearance',dict(verdict='FAIL' if faults else 'PASS',errors=faults,
              tests=distances,no_faces=empty,minimum_speed=float(moving.min()),maximum_speed=float(speed.max()),
              samples=len(positions),steady_assets=len(corners),flight_assets=len(shells)))
        if faults:
            raise ValueError(faults)

    def update(self,n,inspect=False):
        count=[0,0]
        for k,(group,table) in enumerate(((self.items,self.ground),(self.vehicle,self.rocket))):
            for o,on in zip(group,table[n],strict=True):
                off=not (on or inspect)
                if o.hide_render!=off:
                    o.hide_render=off
                    # 非表示の段間でも同じ時刻の変形後の頂点を検査する。
                    if k==0:
                        o.hide_viewport=off
                count[k]+=int(off)
        return count


MACROS={
    0:((43.,-247.,50.),(0.,0.,53.),39.),
    90:((-82.,-180.,61.),(0.,0.,53.),31.),
    121:((21.,-27.,91.),(10.,-.61,87.),48.),
    165:((-16.5,-14.6,26.1),(-4.,-4.81,24.4),65.),
    174:((-24.,-41.,2.4),(-22.,-29.,1.1),40.),
    176:((-24.,-30.,5.1),(-26.,-21.,2.),28.),
    181:((-16.,5.51,4.4),(-9.81,.48,2.16),33.),
    220:((13.81,4.1,5.47),(8.71,2.71,2.4),31.),
    231:((-6.,17.,3.1),(-5.,5.,2.3),46.),
    239:((-12.,12.4,4.21),(-6.81,6.1,3.8),53.),
    244:((11.6,-11.37,4.71),(6.12,-6.53,3.6),45.),
    248:((13.4,12.6,4.7),(6.81,6.86,3.7),56.),
    250:((-14.,-12.23,3.8),(-6.85,-6.6,3.66),47.),
    254:((-.1,14.5,2.6),(0.,5.135,1.9),43.),
    324:((-17.,9.3,8.),(4.,6.2,5.9),28.),
    330:((-16.,13.9,6.8),(1.4,5.4,7.6),22.),
    337:((.0,.1,.96),(0.,.0,15.),15.3),
    350:((.1,2.,1.14),(.0,.0,17.),19.4),
}


def close(shot,n):
    sc=shot.sc
    cam=sc.objects.get('Firing line macro')
    if not cam:
        cam=bpy.data.objects.new('Firing line macro',bpy.data.cameras.new('Service lens'))
        sc.collection.objects.link(cam)
        cam.parent=shot.cape.root
        cam.data.clip_start=.008
        cam.data.clip_end=350000.
        cam.rotation_mode='QUATERNION'
        cam.data.dof.use_dof=True
        cam.data.sensor_width=36.
        cam.data.dof.aperture_fstop=26.
    start,target,mm=MACROS[n]
    v=Vector(target)-Vector(start)
    sc.camera=cam
    cam.location=start
    cam.rotation_quaternion=v.to_track_quat('-Z','Y')
    cam.data.dof.focus_distance=v.length
    cam.data.lens=mm
    # 撮影用の照明は変更しない。逆光のみ絞りによる測光差を記録。
    sc.view_settings.exposure+=.52 if n<221 else .117


def bracket_motion(shot):
    """撮影前に毎コマと1/4時刻の接合座標を評価。ベル、火口、支点を同じ物差しで測る。"""
    sc,c=shot.sc,shot.cape
    hinges=sorted([o for o in sc.objects if o.name.startswith('Clamp hinge')],key=lambda o:o.name)
    forces=[rec[0] for rec in shot.burn.cells.list if rec[-1]=='fuel']
    arms=[sc.objects['Swing arm '+str(h)] for h in (88.,63.,36.)]
    stage=c.panels+c.stages
    sockets=[np.array(c.sockets[o.name]) for o in stage]
    if len(forces)!=5 or len(hinges)!=4 or len(arms)!=3:
        raise ValueError('発射台の設備')
    # 開口の全周を実頂点から求める。リブの付いた下端が撮影の基準面。
    sc.frame_set(shot.offset)
    seat=next(o for o in c.surface if o.name=='Heat shield')
    rel=c.hero.matrix_world.inverted()@seat.matrix_world
    plane=min((rel@p.co).z for p in seat.data.vertices)
    shield=max(float(np.hypot(*(rel@p.co)[:2])) for p in seat.data.vertices)
    mast=sc.objects['S04_LUT_Beacon']
    beacon=np.array([tuple(mast.matrix_world@p.co) for p in mast.data.vertices])
    top=[]
    ports=[]
    for o in c.ports:
        wall=next(v for v in o.children if v.name.startswith('Inconel wall'))
        rel=o.matrix_world.inverted()@wall.matrix_world
        verts=np.array([tuple(rel@p.co) for p in wall.data.vertices])
        active=verts[np.abs(verts[:,2])<.001]
        radii=np.linalg.norm(active[:,:2],axis=1)
        ports.append([float(radii.min()),float(radii.max()),len(active)])
    if any(abs(outer-2.46)>.001 or abs(inner-2.33)>.001 or count<64 for inner,outer,count in ports):
        raise ValueError(('ベル開口',ports))
    track=[]
    errors=[]
    nearest=[]
    max_gap=[0.,0.]
    toe=Vector((3.41,0.,.32872))
    for i in range(FRAMES*4+1):
        t=i/4.
        sc.frame_set(shot.offset+i//4,subframe=(i%4)/4.)
        inv=c.root.matrix_world.inverted()
        rig=inv@c.hero.matrix_world
        ref=c.hero.matrix_world.inverted()
        if t<=90.25:
            eye=np.array(sc.camera.matrix_world.inverted())
            ray=beacon@eye[:3,:3].T+eye[:3,3]
            h=360.+1280./36.*sc.camera.data.lens*ray[:,1]/ray[:,2]
            top.append([float(h.min()),t])
            if h.min()<7.:
                errors.append([t,'塔頂の縁',float(h.min())])
        delta=max(float(np.abs(np.array(ref@o.matrix_world)-socket).max())
                  for o,socket in zip(stage,sockets,strict=True))*1000.
        if delta>.1:
            errors.append([t,'stage',delta])
        # 開口の接平面と熱源の中心線。発生前の非表示時間を判定に含めない。
        jet_mm=0.
        if 230<=t<=350:
            for o,bell in zip(forces,c.ports,strict=True):
                m=bell.matrix_world.inverted()@o.matrix_world
                rel=m.translation
                jet_mm=max(jet_mm,1000.*float(np.hypot(rel.x,rel.y)))
                if m[2][2]<=0. or abs(m[2][0])+abs(m[2][1])>1.e-5:
                    errors.append([t,'排気方向'])
            if jet_mm>1.:
                errors.append([t,'jet',jet_mm])
        jaw=[]
        for obj in hinges:
            j=ref@obj.matrix_world
            contact=j@toe
            vertical=1000.*(plane-contact.z)
            dist=float(np.hypot(contact.x,contact.y))
            if t<247.75 and (abs(vertical)>.26 or dist>=shield):
                errors.append([t,obj.name,vertical,dist])
            if vertical<-.035:
                errors.append([t,'支持金具',vertical])
            if t>=248.75 and dist<shield:
                errors.append([t,'拘束解除',dist])
            if t>=261. and abs(obj.rotation_euler.z+2.55)>.0001:
                errors.append([t,'解除終端',float(obj.rotation_euler.z)])
            q=obj.matrix_world.inverted()@sc.camera.matrix_world.translation
            # 金具の局所座標で支持金具全体とホースの保守的な包囲箱を検査。
            bound=Vector((max(-1.14,min(3.69,q.x)),max(-1.11,min(1.11,q.y)),max(-.58,min(.59,q.z))))
            nearest.append([(bound-q).length*obj.matrix_world.to_scale().x,t,obj.name])
            jaw.append([round(1000*dist,4),round(vertical,4),round(float(obj.rotation_euler.z),6)])
        if i%4==0 or 236.<=t<=256.:
            dg=bpy.context.view_layer.depsgraph
            result=c.gaps(dg)
            max_gap=max(max_gap,[result['maximum_gap_mm'],t])
        if i%4==0 or 225<=t<=256:
            track.append(dict(frame=t,altitude=rig.translation.z,jaw=jaw,offset_mm=delta,engine_mm=jet_mm,
                              arm=[round(float(o.rotation_euler.z),6) for o in arms]))
    for u,v in zip(track,track[1:]):
        if any(b[2]>a[2]+.0001 for a,b in zip(u['jaw'],v['jaw'])):
            errors.append([v['frame'],'拘束の逆行'])
        if any(a<b-.0001 for a,b in zip(u['arm'],v['arm'])):
            errors.append([v['frame'],'退避逆行'])
        if v['altitude']<u['altitude']-.0001:
            errors.append([v['frame'],'逆落下'])
    if min(nearest)[0]<.5 or max_gap[0]>.1:
        errors.append(['離隔',min(nearest),max_gap])
    release=[next((r['frame'] for r in track if r['jaw'][k][0]>shield*1000),None) for k in range(4)]
    write(shot.folder,'mounted',dict(verdict='FAIL' if errors else 'PASS',errors=errors,
        samples=FRAMES*4+1,gap_mm=max_gap,opening_m=ports,camera_to_jaw=min(nearest),track=track,
        shield_radius=shield,beacon_margin_px=min(top),release=release))
    sc.frame_set(shot.offset)
    if errors:
        raise ValueError(errors[:4])
