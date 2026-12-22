"""描画と同じ分割面から接触対を抽出。実寸の机と紙は有限な区間で判定。"""
import math
import numpy as np
import bpy
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
from designer_source import BODY

PAPER=(.136,.54,.78250)
TABLE=(-1.38,.52,0.,1.24,.780)
SHEET=(PAPER[0]-.28125,PAPER[0]+.28125,.04,1.04,PAPER[2])
WRITING=('Index','Mid','Thumb')


def coords(mesh,transform):
    xyz=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',xyz)
    m=np.asarray(transform,'f')
    return xyz.reshape(-1,3)@m[:3,:3].T+m[:3,3]


def faces(mesh):
    mesh.calc_loop_triangles()
    data=np.empty(len(mesh.loop_triangles)*3,'i')
    mesh.loop_triangles.foreach_get('vertices',data)
    return data.reshape(-1,3)


class Region:
    def __init__(self,triangles,keep):
        marked=triangles[np.sum(keep[triangles],axis=1)>=2]
        self.vertices,sub=np.unique(marked.ravel(),return_inverse=True)
        self.faces=sub.reshape(-1,3).tolist()

    def tree(self,points):
        return BVHTree.FromPolygons(points[self.vertices].tolist(),self.faces,all_triangles=True)

    def bounds(self,points):
        v=points[self.vertices]
        return v.min(axis=0),v.max(axis=0)


def subset(mesh):
    return Region(faces(mesh),np.ones(len(mesh.vertices),bool))


def closest_axis(surface):
    def evaluate(mm):
        p,n,i,d=surface.find_nearest((0.,0.,.001*mm))
        return d,p,mm
    best=min((evaluate(z) for z in range(18,159,2)),key=lambda r:r[0])
    for step in (.5,.125,.03125):
        best=min((evaluate(best[2]+k*step) for k in range(-4,5)),key=lambda r:r[0])
    return best


class Skin:
    def __init__(self,sc):
        self.o=sc.objects[BODY]
        sub=self.o.modifiers['S04_Subsurf']
        sub.levels=sub.render_levels
        sc.render.use_simplify=False
        self.dg=bpy.context.evaluated_depsgraph_get()
        ev=self.o.evaluated_get(self.dg)
        m=ev.data
        names=[g.name for g in self.o.vertex_groups]
        labels=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in m.vertices])
        triangles=faces(m)
        def add(k,prefixes):
            ix=np.asarray([s.startswith(prefixes) for s in labels])
            self.regions[k]=Region(triangles,ix)
        self.regions={}
        for side in ('L_','R_'):
            for digit in WRITING:
                add(side+digit+'3',side+digit+'3')
            add(side+'hand',tuple(side+k for k in ('Index','Thumb','Mid','Ring','Pinky','Hand')))
            add(side+'arm',(side+'Upperarm',side+'Forearm'))
            add(side+'elbow',(side+'Upperarm',side+'Forearm'))
        add('head',('Head','Neck'))
        add('thumb_pad','L_Thumb')
        add('fist',('L_Index','L_Mid','L_Ring','L_Pinky'))
        add('chest','Spine')
        self.count=len(m.vertices)
        self.regions['all']=Region(triangles,np.ones(self.count,bool))

    def vertices(self):
        ob=self.o.evaluated_get(self.dg)
        if len(ob.data.vertices)!=self.count:
            raise ValueError('評価頂点数が変化')
        return coords(ob.data,ob.matrix_world)


def refine(sc,rig):
    """グリップは固定オフセット。母指ほか3指の指腹だけを軸の実半径へ寄せる。"""
    rig.frame(270)
    sc.frame_set(270)
    skin=Skin(sc)
    for i in range(14):
        rig.frame(270)
        sc.frame_set(270)
        obj=skin.o.evaluated_get(skin.dg)
        tool=rig.marker.matrix_world.inverted()
        points=coords(obj.data,tool@obj.matrix_world)
        residual=[]
        for digit in WRITING:
            k='R_'+digit+'1'
            surface=skin.regions['R_'+digit+'3'].tree(points)
            d,point,z=closest_axis(surface)
            error=d-{'Index':.00450,'Thumb':.004225,'Mid':.00469}[digit]
            residual.append(round(error*1000,4))
            normal=Vector((point.x,point.y,0)).normalized()
            bone=rig.arm.pose.bones[k]
            base=(tool@rig.arm.matrix_world@bone.matrix).inverted()
            origin=base@point
            # 自由端が指腹の法線に沿って動くようにレバー長を投影する。
            f=base.to_3x3()@normal
            lever=1.-origin.normalized().dot(f.normalized())**2
            target=origin-f*error*.91/max(.32,lever)
            dq=origin.rotation_difference(target)
            rig.corrections[k]=rig.corrections.get(k,Quaternion())@dq
        if max(map(abs,residual))<.022:
            break
    print('FINGER_RESIDUAL',i,residual)
    return skin

def tree(points,area):
    return area.tree(points)


def on_surface(points,rect):
    a,b,c,d,z=rect
    v=points[(points[:,0]>=a)&(points[:,0]<=b)&(points[:,1]>=c)&(points[:,1]<=d)]
    if not len(v):
        return 1000.
    return round(float(v[:,2].min()-z)*1000,4)


def above(points):
    return min(on_surface(points,SHEET),on_surface(points,TABLE))


def nearest(points,surface,limit=.012):
    best=limit
    for point in points:
        p,n,idx,d=surface.find_nearest(point,best)
        if p is not None:
            best=min(best,d)
    return round(best*1000,4)


def aabb(a,b,gap=0.):
    return bool((a[0]<=b[1]+gap).all() and (b[0]<=a[1]+gap).all())


def samples(end,demo):
    if demo:
        return sorted(set(range(0,end,6))|{75,113,130,131,133,144,151,155,172,187,
             235,261,267,269.75,307.5,308,309,312.5,315,351,355,359,372,375,377,381,382,390,end})
    return [i/8 for i in range(0,end*8+1)]


def audit(sc,rig,tip,rule,demo=False):
    from drafting import END,guide
    skin=rig.skin
    zones=skin.regions
    pen,straight=subset(tip.data),subset(rule.data)
    results=[]
    issues={}
    def issue(k,n):
        a=issues.setdefault(k,[0,n,n])
        a[0]+=1
        a[2]=n
    last={}
    turns={}
    origin,axis=guide()
    tangent=Vector((-axis.y,axis.x,0))
    joint_names=('L_Upperarm','L_Forearm','L_Hand','R_Upperarm','R_Forearm','R_Hand','Head')
    for i,n in enumerate(samples(END,demo)):
        sc.frame_set(int(n),subframe=n%1.)
        if i%400==0:
            print('CHECK',n,flush=True)
        row={'f':n}
        points=skin.vertices()
        p=coords(tip.data,tip.matrix_world)
        r=coords(rule.data,rule.matrix_world)
        objects={k:(points,zone) for k,zone in zones.items()}
        objects.update(pencil=(p,pen),ruler=(r,straight))
        trees={}
        bounds={}
        def get(k):
            if k not in trees:
                trees[k]=objects[k][1].tree(objects[k][0])
            return trees[k]
        def box(k):
            if k not in bounds:
                bounds[k]=objects[k][1].bounds(objects[k][0])
            return bounds[k]
        def touch(k,l):
            if aabb(box(k),box(l)) and get(k).overlap(get(l)):
                issue(k+'/'+l,n)
        for a,b in [('L_hand','R_hand'),('L_hand','head'),('R_hand','head'),
                    ('L_hand','ruler'),('L_arm','ruler'),('R_hand','ruler'),
                    ('R_arm','ruler'),('ruler','pencil'),('R_hand','pencil'),
                    ('L_hand','pencil'),('R_arm','pencil'),('L_arm','pencil'),
                    ('L_hand','chest'),('R_hand','chest'),('pencil','chest')]:
            touch(a,b)
        for part in ('L_hand','R_hand','L_arm','R_arm'):
            pts=points[zones[part].vertices]
            row[part]=above(pts)
            if row[part]<0:
                issue('机または紙/'+part,n)
        # 親指と握り込んだ指を分ける。掌の付け根で一つの頂点を共有する隣接面だけ除外。
        if n<=191:
            a,b=zones['thumb_pad'],zones['fist']
            count=sum(set(a.vertices[a.faces[i]]).isdisjoint(b.vertices[b.faces[j]])
                      for i,j in get('thumb_pad').overlap(get('fist')))
            row['thumb_intersections']=count
            if count:
                issue('左の親指と他指の干渉',n)
        if n<=148:
            # 指間の隙間も調べる。頂点から面までの両方向を比較。
            head=points[zones['head'].vertices]
            lh=points[zones['L_hand'].vertices]
            la,lb=box('L_hand')
            near_head=head[np.all((head>=la-.005)&(head<=lb+.005),axis=1)]
            ha,hb=box('head')
            near_hand=lh[np.all((lh>=ha-.005)&(lh<=hb+.005),axis=1)]
            row['chin']=min(nearest(near_hand,get('head')),nearest(near_head,get('L_hand')))
            if n<=130 and max(row['chin'],row['L_arm'])>1:
                issue('顎と肘の支持',n)
        if 188<=n<=383:
            contact=points[zones['L_hand'].vertices]
            contact=contact[contact[:,2]<.794]
            row['press']=nearest(contact,get('ruler'))
            if 191<=n<=381 and row['press']>1.:
                issue('定規の押さえ',n)
        tool=rig.marker.matrix_world
        inverse=np.asarray(tool.inverted(),'f')
        def local(v):
            return v@inverse[:3,:3].T+inverse[:3,3]
        for digit in WRITING:
            tag='R_'+digit+'3'
            zone=zones[tag]
            prism=local(points[zone.vertices])
            pad=BVHTree.FromPolygons(prism.tolist(),zone.faces,all_triangles=True)
            _,pt,at=closest_axis(pad)
            # 円筒の軸に近い指腹から、実際の六角軸と皮膚へ交互投影する。
            shell=get(tag)
            shaft=get('pencil')
            pos=tool@pt
            for _ in range(6):
                side=shaft.find_nearest(pos)[0]
                pos,_,tri,dist=shell.find_nearest(side)
            d=round(dist*1000,5)
            row[digit+'_shaft_mm']=round(at,4)
            row[digit]=d
            if d>.5:
                issue('鉛筆/'+digit,n)
        row['tip']=above(p)
        row['rule']=above(r)
        if row['tip']<0 or row['rule']<0:
            issue('紙と筆記具',n)
        if 270<=n<=307.5:
            mark=rig.marker.matrix_world.translation-origin
            row['line']=round(-mark.dot(axis)*1000,5)
            row['lateral']=round(abs(mark.dot(tangent))*1000,5)
            if row['tip']>.2 or row['lateral']>.30:
                issue('芯と紙',n)
        for tag in joint_names:
            bone=rig.arm.pose.bones[tag]
            q=bone.matrix.to_quaternion()
            if tag.endswith('_Hand'):
                bend=math.degrees((bone.tail-bone.head).angle(bone.head-bone.parent.head))
                row[tag+'_deg']=round(bend,3)
                if bend>38.:
                    issue('手首/'+tag,n)
            if tag in last:
                qp,t=last[tag]
                deg=math.degrees(q.rotation_difference(qp).angle)
                speed=min(deg,abs(360.-deg))/(n-t)
                turns[tag]=max(turns.get(tag,[0,0]),[round(speed,4),n])
            last[tag]=q,n
        results.append(row)
    stats={}
    for k in sorted(set().union(*(r.keys() for r in results))-{'f'}):
        test=[[r[k],r['f']] for r in results if k in r and
              not (k=='chin' and r['f']>130) and not (k=='press' and not 191<=r['f']<=381)]
        if test:
            stats[k]=[min(test),max(test)]
    span=stats['line'][1][0]-stats['line'][0][0]
    for tag,(v,n) in turns.items():
        if v>9.:
            issue('関節反転/'+tag,n)
    if abs(span-158.20)>.50:
        issue('長さ',307.5)
    for k in WRITING:
        a,b=stats[k+'_shaft_mm']
        if b[0]-a[0]>.5:
            issue('軸上の滑り/'+k,b[1])
    angles={k:stats.pop(k) for k in list(stats) if k.endswith('_deg')}
    return dict(summary=dict(verdict='FAIL' if issues else 'SAMPLE' if demo else 'PASS',
                 samples=len(results),mesh_vertices=skin.count,angles_deg=angles,distances_mm=stats,
                 max_step_deg_frame=turns,errors=issues),samples=results)

