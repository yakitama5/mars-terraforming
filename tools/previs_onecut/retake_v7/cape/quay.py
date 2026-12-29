"""V4の組立棟と既存の海岸に付く配管桟橋、組立棟の庇、風向計と追跡局。単位は発射台のm。"""
from math import cos,pi,sin

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from materials import Shader,material


# 色、金属度、粗さ、自己発光量。設置照明は増やさず、遠距離の安全灯は自発光。
SURFACES=[
    ('concrete',(.238,.218,.19),0.,.84,0.),
    ('steel',(.116,.137,.15),.53,.43,0.),
    ('paint',(.824,.783,.685),.22,.39,0.),
    ('hangar',(.266,.328,.352),.3,.48,0.),
    ('shutters',(.028,.045,.069),.64,.23,0.),
    ('zinc',(.44,.516,.551),.74,.32,0.),
    ('oxide',(.482,.066,.034),.51,.54,0.),
    ('light',(.982,.372,.072),.0,.35,3.7),
]


class Parts:
    def __init__(self,scene,cape):
        self.cape=cape
        self.v=[]
        self.faces=[]
        self.index=[]
        land=scene.objects['Pad_CoastalCape']
        bm=bmesh.new()
        bm.from_mesh(land.data)
        assert land.parent==cape.root
        bm.transform(land.matrix_parent_inverse@land.matrix_basis)
        self.bvh=BVHTree.FromBMesh(bm)
        bm.free()
        self.feet=[]

    def terrain(self,x,y):
        pt=self.bvh.ray_cast((x,y,90.),(0.,0.,-1.))[0]
        assert pt and -28<pt.z<4
        self.feet.append((x,y,round(pt.z,3)))
        return pt.z

    def add(self,verts,faces,slot):
        start=len(self.v)
        self.v.extend(verts)
        self.faces.extend(tuple(start+j for j in tri) for tri in faces)
        self.index.extend([slot]*len(faces))

    def box(self,x,y,z,w,d,h,k,direction=0.):
        a=cos(direction)
        b=sin(direction)
        verts=[(x+a*u*w-b*v*d,y+b*u*w+a*v*d,z+h*q) for q in (-.5,.5)
               for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
        self.add(verts,[(3,2,1,0),(4,5,6,7),*((i,(i+1)%4,4+(i+1)%4,i+4) for i in range(4))],k)

    def tube(self,p0,p1,r,k,n=10,tip=None):
        u=Vector(p1)-Vector(p0)
        assert u.length>1.e-4
        s=u.orthogonal().normalized()
        t=u.cross(s).normalized()
        ring=[s*cos(2*pi*j/n)+t*sin(2*pi*j/n) for j in range(n)]
        verts=[tuple(Vector(c)+d*rad) for c,rad in ((p0,r),(p1,r if tip is None else tip)) for d in ring]
        self.add(verts,[tuple(reversed(range(n))),tuple(range(n,2*n)),
                  *((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))],k)

    def truss(self,x,y,z,h,base):
        def corner(q,t):
            r=base*(1.-.775*t)
            return x+r*cos(q*2*pi/3.),y+r*sin(q*2*pi/3.),z+h*t
        for j in range(8):
            color=2 if j%2==0 else 6
            for i in range(3):
                a=corner(i,j/8)
                b=corner(i+1,j/8)
                self.tube(a,corner(i,(j+1)/8),.37,color,n=6,tip=.31)
                self.tube(a,b,.235,color,n=6)
                self.tube(a,corner(i+1,(j+1)/8),.214,color,n=6)
        self.tube((x,y,z+h-.9),(x,y,z+h+3.7),.27,5)
        self.tube((x,y,z+h+3.52),(x,y,z+h+4.6),.552,7)

    def reflector(self,foot,normal,radius):
        # 口径に合わせて主鏡と支持腕、受信部を配置する。裏面も同じ皿の輪郭に沿わせる。
        axis=Vector(normal).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        point=Vector(foot)
        self.tube(point,point+Vector((0,0,1.22*radius)),.248*radius,1,tip=.145*radius)
        here=point+Vector((0,0,1.16*radius))
        focus=here+axis*(.57*radius)
        n=28
        def p(j,s):
            a=j*2*pi/n
            return here+radius*(s*(cos(a)*u+sin(a)*v)+.26*s*s*axis)
        vert=[p(j,d/5.) for d in range(1,6) for j in range(n)]
        faces=[]
        for j in range(n):
            k=(j+1)%n
            faces.append((5*n,j,k))
            for d in range(4):
                faces.append((d*n+j,(d+1)*n+j,(d+1)*n+k,d*n+k))
        self.add([*vert,here],faces,2)
        for i in range(0,n,7):
            self.tube(p(i,.98),focus,.105,1,6)
        self.tube(focus,focus+.89*axis,.42,3,10)

    def apron(self):
        # VAB北側の設備。地表 -15.2 m に合わせて埋める。
        self.truss(-508.,766.,-15.9,43.,3.27)
        for q,x in enumerate((-541.,-519.,-476.,-451.,-419.)):
            top=11.7 if q in (0,1) else 5.9
            self.box(x,752.,-15.14+top/2,17.5,16,top,2 if q!=0 else 3)
            self.box(x,752.,-15.14+top,18.7,17,.86,5)
            self.box(x,743.89,-15.14+top*.46,13,.4,top*.4,4)
            for j in (-4.,3.6):
                self.box(x+j,753.,-14.5+top,2.8,7.,1.24,1)
        # 組立棟を垂直に分割する扉と東壁の庇。既存の旗と制御室の窓には手を加えない。
        for x in (-463.,-439.):
            y=788.2-(x+450)*.2126
            self.box(x,y,24.,1.61,2.45,77.,2,-.21)
        for z in (9.,58.,66.8):
            self.box(-451.1,787.81,z,26.,3.1,1.88,3,-.21)
        for x,y in ((-393.,745.),(-365.,747.),(-525.,786.)):
            self.tube((x,y,-15.85),(x,y,10.74),.44,3)
            self.box(x,y,10.8,4.4,1.21,1.45,4)
            self.box(x,y-.65,11.14,4.,.25,.63,7)

    def dock(self):
        # 系留杭は底泥に貫入。取水管は二列、手前のふ頭にのみ赤い先端標識。
        for x in (-360.,-356.4):
            self.tube((x,751.,-12.8),(x,512.,-12.8),1.09,5,14)
            self.tube((x,512.,-12.8),(x,512.,-22.),1.14,1,14)
        self.box(-358.2,627.6,-15.43,8.5,243.,1.83,0)
        for y in range(514,743,14):
            for x in (-361.7,-354.7):
                self.tube((x,y,-29.7),(x,y,-14.),.696,1,8)
            self.box(-358.2,y,-14.25,9.24,1.13,.98,1)
            if y%28==10:
                self.tube((-361.95,y,-14.62),(-361.95,y,-6.26),.261,5)
                self.box(-361.95,y,-6.0,1.51,1.01,1.,2)
        self.box(-351.5,512.,-15.46,37.,18.2,2.7,0)
        self.box(-347.4,512.5,-10.44,15.9,12.6,7.7,3)
        self.box(-347.4,512.5,-6.35,17.34,13.2,.68,2)
        for x in (-368.,-354.,-335.):
            for y in (505.,519.):
                self.tube((x,y,-29.8),(x,y,-12.36),1.17,1)
                self.tube((x,y,-12.36),(x,y,-11.64),1.17,6)
        self.truss(-365.8,515.7,-14.44,18.,1.38)

    def telemetry(self):
        for x,y,r,dir in ((305.,557.,8.4,(-.84,-.53,.59)),(343.,560.,6.5,(-.63,-.46,.85))):
            h=self.terrain(x,y)
            self.box(x,y,h-.83,19.,16.,5.,0)
            self.reflector((x,y,h+1.58),dir,r)
        for x,y,w,d in ((321.,591.,48.,19.),(361.,588.,21.,26.),(382.,579.,16.,12.)):
            h=self.terrain(x,y)
            self.box(x,y,h+1.32,w,d,9.6,3)
            self.box(x,y,h+6.47,w+1.4,d+1.3,.68,2)
            self.box(x,y-d*.5-.16,h+4.1,w*.93,.48,1.61,4)
        self.truss(389.,591.,self.terrain(389.,591.)-1.,32.5,2.2)

    def realize(self):
        mesh=bpy.data.meshes.new('Cape service detail')
        mesh.from_pydata(self.v,[],self.faces)
        assert not mesh.validate()
        for suffix,rgb,metal,roughness,energy in SURFACES:
            m,s,out=material('Quay '+suffix)
            p=s.node('BsdfPrincipled')
            s.set(p,Base_Color=rgb,Metallic=metal,Roughness=roughness,
                  Emission_Color=rgb,Emission_Strength=energy)
            s.out(out,'Surface',p.outputs[0])
            mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.index)
        mesh.update()
        o=bpy.data.objects.new('Pad_VAB_V7_services',mesh)
        o.parent=self.cape.root
        self.cape.coast.objects.link(o)
        return o,dict(vertices=len(self.v),polygons=len(self.faces),sites=self.feet)
