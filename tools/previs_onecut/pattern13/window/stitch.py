"""望遠鏡に掛けた手首と袖口。同じ関節から亜麻のひだと縫い目を曲げる。"""
import bpy
import numpy as np
from mathutils import Quaternion,Vector
import stage as s
import craft as c
from bench.linen import Wrist, bend_keys, activate
from people.elder import smooth_vec


# 手の原型上で掌から手首へ向かう軸。袖は前腕で支え、返した袖口だけを手に寄せる。
AXIS={'L':Vector((-.019,-.069,-.008)).normalized(),'R':Vector((.012,-.026,-.075)).normalized()}


def fold(part,v,side):
    weight=.43+.28*smooth_vec(.003,-.017,v[:,2])
    if side=='R':
        weight*=1.246
    return bend_keys(part,v,v,weight)


def stitches(root,side,shape):
    """袖の段に合わせて新しく二重にかがる。1針ずつ斜めに針を通す。"""
    thread=s.pigment('Hem • umber twist',(.112,.058,.039),rough=.792)[0]
    flax=s.pigment('Hem • raised linen',(.712,.547,.342),rough=.8)[0]
    rows=shape.reshape(-1,128,3)
    keys=[]
    for part,mat in enumerate((thread,flax)):
        vertices=[]
        faces=[]
        paths=[]
        if not part:
            paths=[(rows[k],True) for k in (6,9)]
        else:
            for i in range(0,128,3):
                a,b,cross=rows[7,i],rows[7,(i+1)%128],rows[8,(i+2)%128]
                paths.append((np.array([a,(a+b)*.5,.91*b+.09*cross,.62*b+.38*cross]),False))
        for path,closed in paths:
            start=len(vertices)
            for j,q in enumerate(path):
                outward=q*np.array([1.,1.,.0])
                outward/=np.linalg.norm(outward)
                h=.00042 if not part else .00039
                for a,b in ((-.06,-1.),(1.,-.75),(1.63,.0),(1.,.75),(-.06,1.)):
                    vertices.append(q+h*(a*outward+(0.,0.,b)))
                if j or closed:
                    m=start+5*((j-1)%len(path))
                    n=start+5*j
                    for k in range(4):
                        faces.append((m+k,n+k,n+k+1,m+k+1))
        v=np.asarray(vertices,dtype='f')
        ob=c.mesh('Inset • backstitch '+side,v,faces,mat,root,smooth=True)
        keys.append(fold(ob,v,side))
    return keys


def bind(sleeve,hands):
    cloth={}
    for side,root in sleeve.cuffs.items():
        grip=hands[side]
        wrist=Wrist(grip.hand,grip.wrist,AXIS[side],grip=True)
        part=next(o for o in root.children if o.name.startswith('Sleeve • pleated inset'))
        # 組立時に仮の袖と一緒に生成された糸と釦だけを外す。外套は後で付ける。
        for o in list(root.children):
            if o!=part:
                bpy.data.objects.remove(o,do_unlink=True)
        v=np.empty((len(part.data.vertices),3),'f')
        part.data.vertices.foreach_get("co",v.ravel())
        x,y,z=v.T
        angle=np.arctan2(y,x)
        tip=smooth_vec(-.008,-.034,z)
        edge=smooth_vec(-.023,-.002,z)
        factor=1.23-.303*edge+.109*tip+.022*np.sin(5.*angle+27.*z)
        if side=='R':
            factor+=.147*tip+.069*(1.-edge)
            z+=.00215*tip
        x*=factor
        y*=factor
        z+=.0073+.0074*tip+.00082*np.cos(angle*4.+.28)
        part.data.vertices.foreach_set('co',v.ravel())
        part.data.update()
        cloth[side]=wrist,[fold(part,v,side),*stitches(root,side,v)]
    return cloth


def pose(cloth,sleeve,hands,turn,g):
    z=Vector((0.,0.,1.))
    for side,root in sleeve.cuffs.items():
        wrist,groups=cloth[side]
        cuff=turn@root.rotation_quaternion
        palm=hands[side].root.rotation_quaternion
        through=cuff.inverted()@palm@AXIS[side]
        delta=Quaternion().slerp(z.rotation_difference(through),.947)
        for keys in groups:
            activate(keys,g,delta)
        wrist.pose(g,palm.inverted()@cuff@z)
