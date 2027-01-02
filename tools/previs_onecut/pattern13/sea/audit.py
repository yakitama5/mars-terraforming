"""甲板、照準器、手首、靴、キャメラと索の間隔を上映Gの撮影票で検査する。"""
import argparse
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent.parent/'retake_v9')]

import stage as s
import ship
import brass
from clock9 import OUT, check, load, save, sha
from sea import beacon, deck, rig, watch, hold, pointer, portrait, shortwave, reach
from sea.orbit import ride, orbit
from sea import helm, stern, wool


def coords(mesh):
    points = np.empty((len(mesh.vertices),3),dtype="f")
    mesh.vertices.foreach_get("co",points.ravel())
    return points


def shift(points,basis):
    m = np.asarray(basis,dtype="f")
    return points@m[:3,:3].T + m[:3,3]


def faces(mesh):
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles),3),dtype='i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    return tri


def nearest(values,points):
    j = int(np.argmin(values))
    return dict(distance_mm=round(float(values[j])*1000.,3),at_mm=np.round(1000.*points[j],2).tolist())


class Shape:
    """複数物体の三角形を同じ座標で評価し、原物名を保持して最近傍を求める。"""
    def __init__(self,objects,space,vertical=None):
        world = bpy.context.evaluated_depsgraph_get()
        all_faces = []
        names = []
        v = []
        nf = nv = 0
        for obj in objects:
            if obj.type not in ('MESH','CURVE','FONT'):
                continue
            test = obj.evaluated_get(world)
            mesh = test.to_mesh()
            vertices = shift(coords(mesh),space@test.matrix_world)
            tris = faces(mesh)
            test.to_mesh_clear()
            if vertical is not None:
                low,high = vertical
                allowed = (vertices[:,2]>=low)&(vertices[:,2]<=high)
                tris = tris[allowed[tris].any(axis=1)]
            if len(tris)==0:
                continue
            v.append(vertices)
            all_faces.append(nv+tris)
            nf += len(tris)
            nv += len(vertices)
            names.append((nf,obj.name))
        self.tree = BVHTree.FromPolygons(np.concatenate(v).tolist(),np.concatenate(all_faces).tolist(),
                                         all_triangles=True)
        self.names = names
        self.faces = nf
        self.vertices = nv

    def label(self,j):
        return next(name for n,name in self.names if j<n)

    def distance(self,q):
        point,_,j,d = self.tree.find_nearest(q)
        return dict(distance_mm=round(d*1000.,3),object=self.label(j),at=list(point))

    def interval(self,p,q):
        ray = Vector(q)-Vector(p)
        if ray.length<.00001:
            return None
        point,_,j,d = self.tree.ray_cast(p,ray.normalized(),ray.length)
        if point is not None:
            return dict(distance_mm=round(d*1000.,3),object=self.label(j),at=list(point))
        return None

    def overlap(self,verts,indices):
        if not len(indices):
            return {}
        local,remap = np.unique(indices.ravel(),return_inverse=True)
        other = BVHTree.FromPolygons(verts[local].tolist(),remap.reshape(-1,3).tolist(),all_triangles=True)
        hit = {}
        for idx,_ in self.tree.overlap(other):
            name = self.label(idx)
            hit[name] = hit.get(name,0)+1
        return hit


def fingertips(upper,lower):
    masks={}
    for name,cloud,marks in (("R",upper,hold.HOOK),("L",lower,hold.CRADLE)):
        # 指の各節は親と共に動く。指腹を構成する頂点番号は全コマで同一。
        for finger in (('index','thumb','middle','ring','little') if name=='L' else ('index','thumb')):
            a,b=marks[finger][:2]
            u,v=np.array(a[:3])*.001,np.array(b[:3])*.001
            projection=np.clip((cloud-u)@(v-u)/np.sum((v-u)**2),0.,1.)
            local=cloud-u-projection[:,None]*(v-u)
            masks[name,finger]=np.flatnonzero(np.linalg.norm(local,axis=1)<(max(a[3],b[3])+.59)*.001)
    return masks


def hand_test(grip,upper,lower,masks):
    values={}
    for name,cloud,pose in (("R",upper,grip.upper),("L",lower,grip.lower)):
        pts = shift(cloud,pose.matrix_local)
        x,y,z = pts.T
        h = np.hypot(x,y-hold.RING)
        ring = np.hypot(h-hold.INNER-hold.WIRE,z)-hold.WIRE
        r = np.abs(np.hypot(x,y)-.0876)-.0084
        d = np.abs(z-.00018)-.00421
        rim = np.hypot(np.maximum(r,0.),np.maximum(d,0.))+np.minimum(np.maximum(r,d),0.)
        values[name] = dict(ring=nearest(ring,pts),rim=nearest(rim,pts),
                            back=nearest(rim[z<0.],pts[z<0.]),front=nearest(rim[z>0.],pts[z>0.]))
        # 掛かりを指腹で調べる。左手は五指を分けて測る。吊り環と混同しないよう薬指は ring_finger と呼ぶ。
        for finger in (('index','thumb','middle','ring','little') if name=='L' else ('index','thumb')):
            selection=masks[name,finger]
            dist=ring if name=='R' else rim
            contact_name='ring_finger' if finger=='ring' else finger
            values[name][contact_name]=nearest(dist[selection],pts[selection])
            if name=='L' and finger=='index':
                # 裏指針の先細部を両側の斜面と平面で近似。負値は圧縮側。
                index=pts[selection]
                axis=grip.rule.rotation_euler.z+.5*math.pi
                ix,iy,iz=index.T
                along=ix*math.cos(axis)+iy*math.sin(axis)
                across=iy*math.cos(axis)-ix*math.sin(axis)
                flank=(np.abs(across)+(along-.144*hold.SCALE)*(.0087/.019))
                flank/=math.hypot(1.,.0087/.019)
                extent=np.minimum(.0087*hold.SCALE,np.maximum(.0,.144*hold.SCALE-along)*(.0087/.019))
                size=np.stack([along-.144*hold.SCALE, .021*hold.SCALE-along,
                         np.maximum(flank,np.abs(across)-.0087*hold.SCALE),
                         np.abs(iz+.01173*hold.SCALE)-.00341*hold.SCALE])
                plane=np.maximum(size[2],np.abs(across)-extent)
                dist=np.hypot(np.maximum(.0,plane),np.maximum(.0,size[3]))
                dist=np.hypot(dist,np.maximum(.0,np.maximum(size[0],size[1])))
                dist+=np.minimum(.0,np.max(size,axis=0))
                values[name]['pointer']=nearest(dist,index)
    return values


def hand_faces(dial,cloud,tris,pose):
    """袖まで曲げた掌と圧縮に触れる実物の部材名を、評価済みの三角形から取る。"""
    pts=shift(cloud,pose.matrix_local)
    narrow=(np.abs(pts[:,2])<.041)&(np.linalg.norm(pts[:,:2],axis=1)<.143)
    return dial.overlap(pts,tris[narrow[tris].any(axis=1)])


class CuffContact:
    """手根を包む亜麻の表に掌が出ないことを、左右の手の面で測る。"""
    def __init__(self,costume,upper,lower,upper_tris,lower_tris):
        mesh=costume.data
        depth=np.empty(len(mesh.vertices),dtype='f')
        mesh.attributes['Hem depth'].data.foreach_get('value',depth)
        # 裏に縫い込んだ継ぎ目と濃紺の外套を除く。亜麻の折り返しは片側152×16点。
        slot=next(i for i,m in enumerate(mesh.materials) if m.name.startswith('Sleeves • gathered'))
        tri=faces(mesh)
        parts=np.empty(len(tri),dtype='i')
        mesh.loop_triangles.foreach_get('material_index',parts)
        points=np.unique(tri[parts==slot])
        self.ids=points[depth[points]>.158]
        check(len(self.ids)==2*152*16,'袖口の外側の標本数')
        self.palms={}
        for side,cloud,indices in (('R',upper,upper_tris),('L',lower,lower_tris)):
            # メッシュの符号付き体積で外向きの法線を識別する。
            p,q,r=cloud[indices.T]
            sign=np.sign(np.sum(np.cross(p,q)*r))
            check(abs(sign)==1.,'掌の向き')
            self.palms[side]=indices,float(sign)

    def margins(self,body,root,grip,landmarks,upper,lower):
        sleeves=body[self.ids]
        result={}
        for side,hand in (('R',grip.right),('L',grip.left)):
            wrist=np.asarray(landmarks['wrist.'+side])
            points=sleeves[np.linalg.norm(sleeves-wrist,axis=1)<.117]
            check(len(points)==152*16,'左右の袖の分離')
            tri,sign=self.palms[side]
            cloud=upper if side=='R' else lower
            tree=BVHTree.FromPolygons(cloud,tri,all_triangles=True)
            space=hand.matrix_world.inverted()@root.matrix_world
            def distance(co):
                v=Vector(co)
                q,n,_,length=tree.find_nearest(v)
                return length if sign*(v-q).dot(n)>=0. else -length
            # 手の甲から袖の中まで連続した表面。手首が曲がるたびに張り直す。
            mm=min(distance(v) for v in shift(points,space))*1000.
            result[side]=round(mm,3)
        return result


def sighting_face(sc,deps,actor,cam):
    """照準から盤へ戻す左眼。肌と瞼の奥に隠れず、レンズから見える虹彩を調べる。"""
    eye=next(e for e in actor.face.eyes if e.side==watch.SIGHT_SIDE)
    surface=min((o for o in actor.face.root.children if o.name.startswith('Sclera')),
                key=lambda o:abs(o.data.vertices[36].co.x-eye.center.x))
    item=surface.evaluated_get(deps)
    ball=eye.pupil.matrix_world
    inv=ball.inverted()
    axis=ball.to_quaternion()@Vector((0.,1.,0.))
    visible=iris=pupil=0
    for j in range(1,19,2):
        for i in range(3,72,3):
            pt=item.matrix_world@item.data.vertices[73*j+i].co
            ray=pt-cam
            hit=sc.ray_cast(deps,cam,ray.normalized(),distance=ray.length+.0004)
            if not hit[0] or hit[4].name!=surface.name or (hit[1]-pt).length>.0001:
                continue
            visible+=1
            q=inv@pt
            # people.expression.cornea の虹彩の縁と黒目の内側の半径。面積率ではない。
            radius=math.hypot(q.x,q.z)/.0086
            iris+=int(radius<=.625)
            pupil+=int(radius<=.339)
    return dict(total=207,visible=visible,iris=iris,pupil=pupil,
                elevation=round(math.degrees(math.atan2(axis.z,math.hypot(axis.x,axis.y))),4))


def eye_line(sc,deps,g,actor,root,grip):
    # 顔リグの表面ランドマークからではなく、虹彩を回す眼球の中心からも測る。
    data={}
    for eye in actor.face.eyes:
        ball=eye.pupil.matrix_world
        origin=ball.translation
        seen=ball.to_quaternion()@Vector((0.,1.,0.))
        if 1477<=g<=1498:
            if eye.side!=watch.SIGHT_SIDE:
                continue
            direction=watch.STAR
            dist=64.
            key="sight"
            points=[grip.aperture(v) for v in (brass.NEAR,brass.FAR)]
        elif 1534<=g<=1563:
            key="read"
            tip=grip.back_index.matrix_world@pointer.TIP
            if g<1544:
                # 示指より数目盛り先にある点を、実物の針先と同じ半径でたどる。
                from clock9 import ease
                key='follow'
                frame=grip.root.matrix_world
                local=frame.inverted()@tip
                tip=frame@(Quaternion((0.,0.,1.),.492*(1.-ease(1534.,1544.,g)))@local)
            direction=(tip-origin).normalized()
            dist=(tip-origin).length-.002
            points=[tip]
        elif 1569<=g<=1579:
            key="light"
            lamp=root.matrix_world@(deck.LAMP+Vector((0.,0.,.155)))
            direction=(lamp-origin).normalized()
            dist=(lamp-origin).length-.119
            points=[lamp]
        else:
            continue
        contact=sc.ray_cast(deps,origin+seen*.028,seen,distance=dist-.028)
        delta=[round(1000.*((p-origin).cross(seen)).length,4) for p in points]
        theta=math.degrees(math.atan2(seen.cross(direction).length,seen.dot(direction)))
        data[eye.side]=dict(action=key,offset_mm=delta,error_deg=round(theta,6),
                            block=contact[4].name if contact[0] else None)
    return data


def stance(receipt,body,dial,indices,grip,root,feet):
    cam = receipt["deck_local"]
    marks = receipt["navigator"]["deck"]
    units = np.asarray(cam)
    foot = {}
    level = body[:,2]-deck.floor(body[:,0])
    for side in ('R','L'):
        ankle = np.array(marks['ankle.'+side])
        dx = np.linalg.norm(body-ankle,axis=1)
        mask = dx<.235
        foot[side] = nearest(level[mask],body[mask])
        foot[side]['planned_mm'] = round(feet[side]*1000.,3)
    local = shift(body,grip.root.matrix_world.inverted()@root.matrix_world)
    mask = ((np.abs(local[:,0])<.121)&(np.abs(local[:,1]-.02)<.144)&(np.abs(local[:,2])<.06))
    cast = dial.overlap(local,indices[mask[indices].any(axis=1)])
    return dict(shoes=foot,body_bronze=cast,camera_to_costume=nearest(
        np.linalg.norm(body-units,axis=1),body))


def linen_window(sc,deps,actor,mesh,shot):
    """盤の左下にのぞく白い帯。画面から最初に当たる面を同じ標本位置で数える。"""
    m=Matrix(shot['matrix'])
    x0,y0=640.-1280.*shot['shift'][0],360.+1280.*shot['shift'][1]
    f=1280.*shot['focal']/shot['sensor']
    rotation=m.to_3x3()
    seen=dict(linen=0,wool=0,body=0,other=0)
    material={'Sleeves • gathered linen':'linen','Sleeve • wool binding':'wool'}
    # G1494〜1500の照準板の下。1280×720の画面に固定し、被写体は追尾しない。
    for x in range(257,362,8):
        for y in range(263,404,4):
            ray=rotation@Vector((x-x0,y0-y,-f))
            ok,_,_,i,obj,_=sc.ray_cast(deps,m.translation,ray.normalized(),distance=5.)
            kind='other'
            if ok and obj==actor.body:
                check(0<=i<len(mesh.polygons),'袖の評価メッシュの面番号')
                name=mesh.materials[mesh.polygons[i].material_index].name.split('.')[0]
                kind=material.get(name,'body')
            seen[kind]+=1
    return seen


def snapshot(sc,folder,first,last,draft,rehearse):
    root,_,_ = ship.vessel()
    sc.frame_end = 3
    loft = rig.ShortSail(root,sc)
    loft.rig()
    deck.build(root)
    bpy.context.view_layer.update()
    hull = next(x.instance_collection.objects[0] for x in root.children if x.instance_collection)
    static = Shape([*root.children_recursive,hull],Matrix.Identity(4),(2.44,11.7))
    sc.frame_end = 1710
    sailor = watch.Watch(root,draft)
    initial_stance = {}
    for g in range(first-12,last+13):
        root.location,root.rotation_euler = ride(g)
        s.key(root,g,'location','rotation_euler')
        sailor.pose(g)
        motion = watch.attitude(watch.reading.clock(g),root.rotation_euler.to_quaternion())[0]
        initial_stance[g]={}
        for side in ('R','L'):
            p = motion['feet'][side][0]
            floor = watch.ORIGIN+watch.INITIAL@p
            initial_stance[g][side]=floor.z-deck.floor(floor.x)
    grip = sailor.grip
    # 指腹の頂点を示指が伸びる前の姿で固定。途中の区間だけを調べる場合も同じ。
    sc.frame_set(1525 if 1526<first<1583 else first)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    hard = [o for o in grip.root.children_recursive if o.parent not in (grip.upper,grip.lower)]
    bronze = Shape(hard,grip.root.matrix_world.inverted())
    upper = coords(grip.right.evaluated_get(deps).data)
    lower = coords(grip.left.evaluated_get(deps).data)
    upper_tris = faces(grip.right.evaluated_get(deps).data)
    lower_tris = faces(grip.left.evaluated_get(deps).data)
    masks=fingertips(upper,lower)
    costume=sailor.actor.body.evaluated_get(deps)
    topology = faces(costume.data)
    hem=CuffContact(costume,upper,lower,upper_tris,lower_tris)
    rows = {}
    prev=None
    for g in range(first,last+1):
        card = load(folder/f'camera/{g}.json')["camera"]
        sc.frame_set(g)
        if rehearse and g>=1416:
            stern.key_camera(sc.camera,root,helm.camera(g,sailor,root,orbit))
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        original = card['navigator']['deck']
        if rehearse:
            if g>=1416:
                card['deck_local']=list(root.matrix_world.inverted()@sc.camera.matrix_world.translation)
            points,pose=sailor.states[g]
            card['navigator']['deck']=points
        costume = sailor.actor.body.evaluated_get(deps)
        body = shift(coords(costume.data),root.matrix_world.inverted()@costume.matrix_world)
        row = stance(card,body,bronze,topology,grip,root,initial_stance[g])
        upper=coords(grip.right.evaluated_get(deps).data)
        lower=coords(grip.left.evaluated_get(deps).data)
        row['hem_mm']=hem.margins(body,root,grip,sailor.states[g][0],upper,lower)
        pos = card['deck_local']
        row.update(hand_test=hand_test(grip,upper,lower,masks),
                   scenery=static.distance(pos),segment=static.interval(prev,pos) if prev is not None else None)
        row['grip_overlap']={
            'R':hand_faces(bronze,upper,upper_tris,grip.upper),
            'L':hand_faces(bronze,lower,lower_tris,grip.lower)}
        row['check_mm'] = {name:round(1000.*(Vector(original[name])-q).length,4)
                           for name,q in sailor.states[g][0].items()}
        # 手根から中手の中心に向かうベクトルが前腕となす角。
        row['wrist_angle']={}
        for side,hand,palm in (('R',grip.upper,(-4.,55.,56.)),('L',grip.lower,(-24.,39.,-43.))):
            orientation=(root.matrix_world.inverted()@hand.matrix_world).to_quaternion()
            direction=orientation@Vector(palm)
            positions=sailor.states[g][0]
            forearm=positions['wrist.'+side]-positions['elbow.'+side]
            row['wrist_angle'][side]=round(math.degrees(direction.angle(forearm)),3)
        if 1450<=g<=1501:
            row['beacon_block']=static.interval(pos,beacon.BASE+beacon.BURNER*beacon.SCALE)
        if rehearse:
            row['scale']={k:v['scale'] for k,v in pose.items() if k!='G'}
            if g>=1416:
                cam = sc.camera.matrix_world.translation
                row['xy']={name:s.follow(sc,root.matrix_world@pt) for name,pt in points.items()}
                row['lamp']=s.follow(sc,root.matrix_world@(deck.LAMP+Vector((.0,.0,.155))))
                row['hood']=s.follow(sc,root.matrix_world@(deck.LAMP+Vector((.0,.0,.396))))
        if 1416<=g<1592:
            # 一部が頭や手の陰に入る瞬間も拾う。中心だけでなく目盛りの全周を採る。
            # 終点は盤の手前30mm。真鍮の厚みや指針自体は遮蔽物へ数えない。
            cam = root.matrix_world@Vector(pos)
            def first_hit(pt,extra=.03):
                heading=pt-cam
                if heading.length<=extra:
                    return None
                hit=sc.ray_cast(deps,cam,heading.normalized(),distance=heading.length-extra)
                if hit[0] and hit[4].name=='Sailor' and 1514<=g<=1574:
                    # 帽子越しに盤を失う場合と、支える袖や指先で縁を押さえる場合を分ける。
                    obj=hit[4].evaluated_get(deps)
                    face=obj.data.polygons[hit[3]]
                    weights={}
                    for vid in face.vertices:
                        for link in obj.data.vertices[vid].groups:
                            key=obj.vertex_groups[link.group].name
                            weights[key]=weights.get(key,0.)+link.weight
                    if weights:
                        return max(weights,key=weights.get)
                return hit[4].name if hit[0] else None
            wheel=grip.root.matrix_world
            if 1454<=g<=1507:
                row['sighting_face']=sighting_face(sc,deps,sailor.actor,cam)
            if 1497<=g<=1578:
                # 虹彩の向きに加え、カメラが帽子を越えて眼裂を捉えているか確かめる。
                # 変形した眼の中央の並びで各5本。瞳孔の露出量や受光量とは異なる。
                seen=[]
                for surface in (ob for ob in sc.objects if ob.name.startswith("Sclera")):
                    item=surface.evaluated_get(deps)
                    check(len(item.data.vertices)==19*73,"眼の格子と標本位置")
                    xy=[]
                    for i in (14,25,36,47,58):
                        pt=item.matrix_world@item.data.vertices[9*73+i].co
                        collision=first_hit(pt,-.004)
                        xy.append(1 if collision==surface.name else 0)
                    seen.append(sum(xy))
                check(len(seen)==2,"左右の眼")
                row["visible_eyes"]=sorted(seen,reverse=True)
                normal=wheel.to_quaternion()@Vector((0.,0.,1.))
                row["dial_incidence"]=round(abs(normal.dot((cam-wheel.translation).normalized())),3)
                frame=row['xy'] if rehearse else card['navigator']['frame']
                # 盤の中心から、読んでいる側の縁まで。投影は1280×720換算。
                row['dial_px']=round(math.dist(frame['centre'][:2],frame['rim'][:2]),3)
            row['occlusion']=first_hit(wheel.translation)
            if 1477<=g<=1574:
                # 輪の中心線上の48方向で、撮影機から最初に金属が見える割合を測る。
                radius=hold.INNER+hold.WIRE
                loop=grip.loop.matrix_world
                wire=[first_hit(loop@Vector((radius*math.sin(t),radius*math.cos(t),0.)),0.)
                      for t in np.arange(48)*(math.tau/48.)]
                row['ring_visible']=wire.count(grip.loop.name)
                row['ring_blocks']={name:wire.count(name) for name in sorted(set(wire)-{None,grip.loop.name})}
            hits=[first_hit(wheel@Vector((.088*math.sin(t),.088*math.cos(t),0.)))
                  for t in np.arange(24)*(math.tau/24.)]
            row['rim_visible']=hits.count(None)
            row['rim_blocks']={name:hits.count(name) for name in sorted(set(hits)-{None})}
            if 1531<=g<=1574:
                # 手と盤が同時に回る。左人差し指の末節を実際の盤へ投影し、下向きからの角度を測る。
                from sea import reach
                joint=reach.tip(g,hold.CRADLE['index'])
                mark=wheel.inverted()@(grip.lower.matrix_world@joint)
                if rehearse:
                    row['xy']['pointer']=s.follow(sc,grip.back_index.matrix_world@pointer.TIP)
                    row['xy']['index']=s.follow(sc,grip.lower.matrix_world@joint)
                row['slide_deg']=round(math.degrees(math.atan2(mark.x,-mark.y)),6)
                row['pointer_block']=first_hit(grip.back_index.matrix_world@pointer.TIP,.0011)
            # 船尾灯前面のほやを除き、カメラから灯への線に人・索が入る間も記録する。
            lamp=root.matrix_world@(deck.LAMP+Vector((0.,0.,.155)))
            row['light_block']=first_hit(lamp,.119)
        if 1477<=g<=1498:
            # 天体方向の視線を、両孔の外側の船体と索具に対して再検査。
            eye = sailor.states[g][0]['eye.'+watch.SIGHT_SIDE]
            sky = root.matrix_world.to_quaternion().inverted()@watch.STAR
            row['sight'] = static.interval(eye,eye+sky*64.)
        if not rehearse and 1494<=g<=1500:
            row['cuff_view']=linen_window(sc,deps,sailor.actor,costume.data,card['exposure'])
        if 1477<=g<=1579:
            row['iris']=eye_line(sc,deps,g,sailor.actor,root,grip)
        rows[g] = row
        prev=pos
        if g%30==0:
            print(g,row['shoes'],row['body_bronze'],flush=True)
    return dict(first=first,last=last,triangles=dict(bronze=bronze.faces,standing=static.faces),rows=rows)


def report(rows):
    def extreme(f,high=False):
        fn = max if high else min
        g=fn(rows,key=lambda k:f(rows[k]))
        return dict(mm=f(rows[g]),G=g)
    result = dict(camera_to_body=extreme(lambda r:r['camera_to_costume']['distance_mm']),
                  camera_to_ship=extreme(lambda r:r['scenery']['distance_mm']),
                  crossings=[g for g,r in rows.items() if r['segment']],
                  touch=[g for g,r in rows.items() if r['body_bronze']],
                  obstruction=[g for g,r in rows.items() if r.get('sight')],
                  dial_obscured=[g for g,r in rows.items() if r.get('occlusion') and 1430<=g<=1578],
                  dial_rim_minimum=min(((r['rim_visible'],g) for g,r in rows.items()
                                        if 1535<=g<=1566),default=None),
                  ring_read_minimum=min(((r['ring_visible'],g) for g,r in rows.items()
                                         if 1535<=g<=1566),default=None),
                  lamp_hidden=[g for g,r in rows.items() if 1540<=g<=1591 and r.get('light_block')],
                  reproduction=extreme(lambda r:max(r['check_mm'].values()),True))
    for key in ('middle','ring_finger','little'):
        result['L_'+key]=extreme(lambda r:r['hand_test']['L'][key]['distance_mm'])
    for side in ('R','L'):
        result[side+'_hem_mm']=extreme(lambda r:r['hem_mm'][side])
        result[side+'_grip_parts']=sorted({part for r in rows.values() for part in r['grip_overlap'][side]})
        result['sole_'+side] = extreme(lambda r:r['shoes'][side]['distance_mm'])
        result['max_wrist_'+side]=max((r['wrist_angle'][side],g) for g,r in rows.items())
        for key in ('ring','rim','back','front','index','thumb'):
            result[side+'_'+key] = extreme(lambda r:r['hand_test'][side][key]['distance_mm'])
        for action in ('sight','follow','read','light'):
            evidence=[(g,r['iris'][side]) for g,r in rows.items() if side in r.get('iris',{})
                      and r['iris'][side]['action']==action]
            if evidence:
                result['iris_'+side+'_'+action]=dict(
                    largest_mm=max((max(v['offset_mm']),g) for g,v in evidence),
                    largest_deg=max((v['error_deg'],g) for g,v in evidence),
                    blocked=[g for g,v in evidence if v['block']])
    result['head_over_rim']={
        str(g):sum(n for part,n in r['rim_blocks'].items()
                   if part in ('Sailor','Head','Neck','HeadTop_End'))
        for g,r in rows.items() if 1514<=g<=1574 and 'rim_blocks' in r}
    result['pointer_contact_mm']={str(g):r['hand_test']['L']['pointer']['distance_mm']
                                  for g,r in rows.items() if 1537<=g<=1567}
    result['pointer_contact_G']=[g for g,r in rows.items() if any(
        name.startswith(("Alidade.001","Reverse • altitude arrow","Reverse • sight line","Reverse • niello dot"))
        for name in r['grip_overlap']['L'])]
    if all(g in rows for g in range(1477,1504)):
        face={g:rows[g]['sighting_face'] for g in range(1477,1504)}
        result['eye_return']=dict(
            sight_min_pupil=min((face[g]['pupil'],g) for g in range(1477,1499)),
            descent_min_pupil=min((face[g]['pupil'],g) for g in range(1499,1504)),
            elevation=[face[g]['elevation'] for g in range(1498,1504)])
    moment=[(g,r) for g,r in rows.items() if 1534<=g<=1563]
    if moment:
        hold=[g for g,r in rows.items() if 1520<=g<=1568 and r['dial_px']>=150.
              and r['dial_incidence']>=.8 and r['rim_visible']>=15]
        result['reading_view']=dict(large=hold,
             samples=len(moment),eye_count=5,rim_count=24,
             through=[g for g,r in moment if r['visible_eyes'][0]>=2],
             dial_incidence_min=min((r['dial_incidence'],g) for g,r in moment),
             rim_mean=round(sum(r['rim_visible'] for _,r in moment)/len(moment),3))
    result['pointer_hidden']={str(g):r['pointer_block'] for g,r in rows.items() if r.get('pointer_block')}
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('--first',type=int,default=1400)
    cli.add_argument('--last',type=int,default=1589)
    cli.add_argument('--tag',default='audit')
    cli.add_argument('--full-mesh',action='store_true')
    cli.add_argument('--rehearse',action='store_true')
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    home=OUT/"Pattern13"/"Sea"
    folder=home/args.take
    output=folder/(args.tag+'.json')
    check(output.resolve().is_relative_to(home) and not output.exists(),"船上の検証先")
    check(1288<=args.first<=args.last<1592,"人物の撮影票")
    sc=s.reset(320,2,cpu=True)  # 露光しない立体計測。GPUは撮影に残す。
    result=snapshot(sc,folder,args.first,args.last,not args.full_mesh,args.rehearse)
    result['rehearse']=args.rehearse
    result['full_mesh']=args.full_mesh
    result['sources']={str(Path(m.__file__).name):sha(Path(m.__file__)) for m in (beacon,deck,rig,watch,hold,pointer,portrait,shortwave,helm,stern,wool,reach)}
    result['summary']=report(result['rows'])
    result['sha256']=sha(Path(__file__))
    result['exposure']=sha(folder/'take.json')
    stats=result['summary']
    print(stats)
    if args.full_mesh and not args.rehearse and args.first<=1477 and args.last>=1579:
        check(stats['reproduction']['mm']<.01,'保存した人物と検査時の関節座標')
        for side in ('L','R'):
            check(min(r['hem_mm'][side] for r in result['rows'].values())>0.,'袖口と掌 '+side)
        for g in range(1521,1549):
            check(max(result['rows'][g]['wrist_angle'].values())<65.,
                  f'G{g} 刻みを追う途中で手首が折れた')
        check(len(stats['head_over_rim'])==61 and not any(stats['head_over_rim'].values()),
              '盤を返す途中で頭が縁に被る')
        for name in ('L_sight','L_follow','R_follow','L_read','R_read','L_light','R_light'):
            glance=stats['iris_'+name]
            check(not glance['blocked'] and glance['largest_deg'][0]<.01,'目線と対象 '+name)
        returning=stats['eye_return']
        check(returning['sight_min_pupil'][0]>=8 and returning['descent_min_pupil'][0]>=3,
              '天体から手元へ戻す瞳が肌や眉に隠れた')
        elevation=returning['elevation']
        check(elevation[0]>18. and elevation[-1]<1. and
              all(0.<a-b<6. for a,b in zip(elevation,elevation[1:])),'手元へ目を戻す順序')
        check(not stats['pointer_hidden'] and not stats['lamp_hidden'],'指針か灯を遮る物')
        check(set(range(1539,1564))<=set(stats['reading_view']['through']),
              '指先を置く時に目元が隠れる')
        check(set(range(1531,1564))<=set(stats['reading_view']['large']),
              '読み取りの33コマは正面寄りの盤を大きく保つ')
        # 実メッシュ同士の接触を照合し、さらに接触した指と押し込み量を調べる。
        contact=list(range(1546,1568))
        check(stats['pointer_contact_G']==contact,'指針を押さえる期間')
        for g in range(1533,1580):
            row=result['rows'][g]
            check('Alidade' not in row['grip_overlap']['L'],f'G{g} 左手が表の照準尺に当たる')
            hand=row['hand_test']['L']
            for finger in ('thumb','middle','ring_finger','little','index'):
                check(-.5<hand[finger]['distance_mm']<=0.,f'G{g} 指腹と盤の縁 {finger}')
            gap=hand['pointer']['distance_mm']
            check(-.5<gap<=0. if g in contact else gap>0., f'G{g} 示指と指針')
    save(output,result)
