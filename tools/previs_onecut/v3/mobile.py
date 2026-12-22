"""移動発射台の既存の格子塔・トレイ・配管ラックから艤装を展開する。"""
from math import cos,sin,pi
from mathutils import Vector,Matrix
import bpy
from materials import material,Shader


class PipeRack:
    def __init__(self,sc,pad):
        self.sc,self.pad=sc,pad
        self.runs={}
        self.new=[]
        self.surfaces={}
        self.mat('Cold rolled',(.389,.411,.452),.74,.34)
        self.mat('Manifold',(.527,.467,.39),.57,.41)
        self.mat('Primer',(.245,.052,.021),.394,.54)
        self.mat('Return',(.099,.10,.096),.67,.49)
        self.mat('Jacket',(.609,.599,.54),.25,.64)
        self.mat('Caution',(.895,.389,.032),.48,.462)
        self.mat('Obstruction',(.437,.053,.010),.095,.44,3.65)

    def mat(self,name,color,metal,roughness,bright=0.):
        m,s,out=material(name)
        p=s.node('BsdfPrincipled')
        s.out(out,'Surface',p.outputs[0])
        v=s.node('TexCoord').outputs['Object']
        q=s.noise(v,6.,5,.61)
        patina=s.range(q,.295,.751,.005,.216)
        s.set(p,Base_Color=s.mix(patina,color,(.025,.018,.015)),Roughness=s.add(roughness,patina),
              Metallic=metal,Emission_Color=(1.,.192,.015),Emission_Strength=bright)
        self.surfaces[name]=m

    def add(self,obj,parent):
        self.sc.collection.objects.link(obj)
        obj.parent=parent
        self.new.append(obj)
        return obj

    def spline(self,name,r,*points,parent=None):
        parent=parent or self.pad
        if (name,parent) not in self.runs:
            data=bpy.data.curves.new(name+' feeds','CURVE')
            data.dimensions='3D'
            data.bevel_depth=.1
            data.bevel_resolution=1
            data.use_fill_caps=True
            data.materials.append(self.surfaces[name])
            ob=self.add(bpy.data.objects.new(data.name,data),parent)
            self.runs[name,parent]=data
        data=self.runs[name,parent]
        path=data.splines.new('POLY')
        path.points.add(len(points)-1)
        for p,q in zip(path.points,points,strict=True):
            p.co=(*q,1.)
            p.radius=r*10.

    def reuse(self,source,title,p,heading=0.,scale=(1.,1.,1.),parent=None):
        original=self.sc.objects[source]
        ref=original.parent.matrix_world.inverted()@original.matrix_world
        target=self.add(original.copy(),parent or self.pad)
        target.name=title
        target.matrix_parent_inverse=Matrix.Identity(4)
        target.matrix_basis=Matrix.Translation(Vector(p))@Matrix.Rotation(heading,4,'Z')@ref.to_3x3().to_4x4()
        target.scale=[a*b for a,b in zip(target.scale,scale)]
        def copy(src,dst):
            for o in src.children:
                child=self.add(o.copy(),dst)
                copy(o,child)
        copy(original,target)
        return target

    def conductors(self):
        pipe=self.spline
        # 冷却水マニホールドを左右の分岐へ。曲がりと、膨張を逃がすU字管。
        for sign in (-1,1):
            for i,r in enumerate((.364,.263,.174,.155)):
                x=sign*(9.15+i*.704)
                y=-17.6-i*1.37
                z=.439+i*.219
                start=sign*(43. if sign>0 else 62.)
                pts=[(start,y,z),(sign*29.,y,z),(sign*28.5,y,z+.52),(sign*28.5,y,z+1.47),
                     (sign*28.,y,z+1.88),(sign*25.,y,z+1.88),(sign*24.5,y,z+1.47),
                     (sign*24.5,y,z+.52),(sign*24.,y,z),(x+sign*1.3,y,z)]
                pts.extend((x+sign*(1.-sin(a))*1.3,y+(1.-cos(a))*1.3,z)
                           for a in [pi*j/14 for j in range(1,8)])
                pts.extend([(x,-5.,z),(x,-4.5,z+.53),(x,-4.5,1.55+i*.29),
                            (x-sign*.392,-4.5,1.91+i*.29),(sign*7.12,-4.5,1.91+i*.29)])
                pipe(('Return','Manifold','Cold rolled','Jacket')[i],r,*pts)
                for m in (14.,18.,22.,30.,34.,38.,42.,46.,52.,58.):
                    if m>abs(start): continue
                    pipe('Cold rolled',r*1.18,(sign*m,y,z),(sign*(m+.16),y,z))
                    pipe('Return',.107,(sign*m,y,.013),(sign*m,y,z))
            # 喉部の箱形断面の縁に沿って送水管を編む。
            for rail in range(2):
                points=[(sign*(8.61+rail*.31)*sin(j*pi/36),(8.61+rail*.31)*cos(j*pi/36),
                         .47+rail*.236) for j in range(37)]
                pipe('Manifold' if rail else 'Cold rolled',.126+rail*.035,*points)
            for i in range(8):
                a=i*pi/8+pi/16
                pipe('Return',.092,(sign*8.73*sin(a),8.73*cos(a),.02),
                     (sign*8.73*sin(a),8.73*cos(a),.959))
        for x in (-43.,-34.,-24.,-15.,12.,22.,32.,41.):
            for j in range(3):
                pipe(('Return','Cold rolled','Manifold')[j],.108+j*.07,(x,-28.8,.2),
                     (x,-29.7,.23),(x,-31.6,-.61),(x,-31.6,-2.5-j*.6),
                     (x+.75,-31.6,-3.25-j*.6),(x+8.,-31.6,-3.25-j*.6))
        # 取り外し可能な点検床と制御盤は元のTripo部品の寸法のまま反復。
        for x,y,h,angle in [(-45.,8.,0.,0.),(-44.,-3.,0.,0.),(-31.,-9.,0.,pi/2),
                           (32.,12.,0.,0.),(30.,-8.,0.,pi/2),(-52.,-9.,0.,0.)]:
            self.reuse('p1_13_pipe_rack_valves','Facilities manifold',(x,y,h),angle)
        for x,y in [(-47.,3.),(-22.,9.),(24.,-13.),(34.,-13.),(-29.,16.)]:
            self.reuse('p1_14_transformer_a','Control station',(x,y,0.))
        for x,y in [(-47.,-10.),(-41.,-10.),(-36.,-10.),(28.,-14.),(37.,-14.)]:
            self.reuse('p1_12_pad_rail_tray','Raised tray',(x,y,.21),pi/2)
        for x in (-52.,-45.,-38.,-31.,-24.,-17.,-10.,-3.,4.,11.,18.,25.,32.,39.):
            self.reuse('p1_22_guardrail_fence','Edge rail',(x,29.,.01),0.,(1.,1.,.476))
        for i,x in enumerate((-58.,-55.,-52.)):
            for y in (-23.,-7.):
                self.reuse('p1_15_control_box_b','Return controller',(x,y,.01),pi/2)
        # 既存の白い仮箱を外して設備の背面と深さを見せる。
        box=self.sc.objects['Pad_UtilityBox_L']
        box.hide_render=box.hide_viewport=True

    def gantry(self):
        pipe=self.spline
        # 昇降籠、消火主管、供給配管と、各踊り場の細い手摺。
        for i,(x,r) in enumerate([(15.3,.26),(15.94,.223),(16.47,.16),(17.,.118),(23.5,.358),(24.39,.283)]):
            top=(98.,72.,54.,41.,88.,93.)[i]
            y=-5.59-.31*(i%2)
            pipe(('Cold rolled','Jacket','Return','Cold rolled','Manifold','Jacket')[i],r,
                 (x,y-6.,.38),(x,y-2.,.38),(x,y,2.52),(x,y,top-.49),(x,y+.44,top),(20.,-1.,top))
            for j in range(5,int(top),5):
                pipe('Return',r*1.24,(x,y,j),(x,y,j+.284))
        for z in range(5,102,5):
            u=z+.94
            for y in (-5.81,8.72):
                pipe('Primer',.189,(13.1,y,z),(25.62,y,z))
                pipe('Caution' if z%20==0 else 'Primer',.063,(13.1,y,u),(25.62,y,u))
                for x in (13.1,16.,18.5,20.73,23.1,25.62):
                    pipe('Return',.059,(x,y,z),(x,y,u))
                pipe('Return',.119,(17.79,y,z),(17.79,y,z-5.))
                pipe('Primer',.117,(21.36,y,z),(21.36,y,z-5.))
                for j in range(7):
                    pipe('Return',.068,(21.36,y,z-j*.71),(22.55,y,z-j*.71))
            for x in (13.1,25.62):
                pipe('Primer',.224,(x,-5.81,z),(x,8.72,z))
                pipe('Primer',.081,(x,-5.81,u),(x,8.72,u))
        for x in (13.12,25.6):
            for y in (-5.81,8.72):
                pipe('Primer',.169,(x,y,0.),(x,y,100.))
                for z in (15.,50.,83.,100.):
                    pipe('Obstruction',.136,(x,y,z),(x,y,z+.269))
        for x in (18.,18.47,18.9,19.48,20.47,21.):
            pipe('Return',.142,(x,-2.,0.),(x,-2.,98.))
        for z in (4.,28.,53.,77.,94.):
            for j in range(17):
                t=j/16
                pipe('Primer',.096,(17.05,-3.,z+5.*t),(20.56,-3.,z+5.*t))
        for i,z in enumerate((36.,63.,88.)):
            holder=self.sc.objects[f'Swing arm {z}']
            length=14.36 if i==2 else 12.73
            coupling=(13.32,13.24,15.61)[i]
            pipe('Return',.492,(-coupling+.96,0.,1.26),(-coupling,0.,1.26),parent=holder)
            pipe('Cold rolled',.553,(-coupling+.354,0.,1.26),(-coupling+.188,0.,1.26),parent=holder)
            for side in (-1,1):
                for j in range(3):
                    pipe('Cold rolled' if j==0 else 'Return',.104,
                         *((-length*v/30.,side*(1.14+j*.34),.55-2.39*sin(v*pi/30.)*(1-j*.32))
                           for v in range(31)),parent=holder)
            pipe('Primer',.24,(.1,0.,-.43),(-8.2,0.,.2),parent=holder)
            pipe('Jacket',.149,(-.45,-.61,2.75),(-8.,-.61,2.75),
                 (-10.,-.61,2.35),(-13.,-.61,2.35),parent=holder)
        # 濃淡と塗膜の摩耗を鉄骨に限定。空と海の彩度は変えない。
        steel=self.sc.objects['S04_Red_LUT_Tower'].active_material
        s=Shader(steel.node_tree)
        p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
        v=s.node('TexCoord').outputs['Object']
        shade=s.noise(v,.868,6,.64)
        chipped=s.range(s.noise(v,7.6,3,.72),.672,.782)
        paint=s.mix(shade,(.138,.027,.018),(.425,.078,.038))
        s.set(p,Base_Color=s.mix(chipped,paint,(.107,.078,.059)),
              Metallic=.483,Roughness=s.range(shade,.275,.722,.24,.54))
        self.sc.objects['S04_LUT_Beacon'].scale*=.42


def detail(sc,pad):
    rack=PipeRack(sc,pad)
    rack.conductors()
    rack.gantry()
    return rack.new


def articulation(obj,phase):
    """実機の根元で回転。接続時の姿勢は原本が保持する。"""
    p=Vector(obj.get('installed',obj.location))
    a=obj.get('latched',obj.rotation_euler.z)
    obj['installed']=list(p)
    obj['latched']=a
    r=a-1.32*phase
    pivot=Vector((13.45,-.58,p.z))
    return dict(location=pivot+Matrix.Rotation(r-a,3,'Z')@(p-pivot),rotation_euler=(0.,0.,r))


def fairing(sc,hero):
    """既存の上段アダプタを両側の開口実寸に合わせる。黒い空洞になる段差をなくす。"""
    from mathutils.bvhtree import BVHTree
    profile=[(91.925,3.032),(92.163,3.077),(92.183,3.149),(92.231,3.154),
             (92.24,3.111),(92.29,3.079),(92.326,3.081),(92.72,2.937),(92.749,2.977),
             (92.803,2.951),(92.81,2.916),(93.351,2.716),(93.415,2.72),(93.448,2.747),
             (93.508,2.699),(93.589,2.558),(93.64,2.423),(96.262,2.43),
             (96.339,2.571),(96.404,2.647),(96.611,2.671),(96.643,2.661),(96.651,2.606),
             (96.875,2.436)]
    base=sc.objects['Service module adapter']
    mesh=base.data
    inv=base.matrix_world.inverted()@hero.matrix_world
    count=160
    vertices=[]
    faces=[]
    for j,(z,r) in enumerate(profile):
        for k in range(count):
            a=2*pi*k/count
            radius=r+.011*(k%2) if j in (6,7,10,11) else r
            vertices.append(Vector((radius*cos(a),radius*sin(a),z)))
            if j:
                lo=(j-1)*count
                b=lo+(k+1)%count
                faces.append((lo+k,b,b+count,lo+k+count))
    mesh.clear_geometry()
    mesh.from_pydata([inv@v for v in vertices],[],faces)
    mesh.update()
    mesh.materials.clear()
    for name,rgb,metal in [('Fairing white',(.671,.653,.609),.165),
                            ('Quick disconnect',(.40,.37,.325),.748),
                            ('Lock ring',(.034,.032,.029),.45)]:
        m,s,dst=material(name)
        p=s.node('BsdfPrincipled')
        v=s.node('TexCoord').outputs['Object']
        t=s.noise(v,28.,6,.717)
        s.set(p,Base_Color=s.mix(s.range(t,.36,.77,0.,.16),rgb,(.176,.109,.061)),
              Roughness=s.range(t,.24,.71,.277,.441),Metallic=metal)
        s.out(dst,'Surface',p.outputs[0])
        mesh.materials.append(m)
    for f in mesh.polygons:
        j=f.index//count
        f.use_smooth=True
        f.material_index=(1 if j in (1,2,3,7,8,12,13,18,19) else 2 if j in (5,9,16,20) else 0)
    tree=BVHTree.FromPolygons(vertices,faces)
    probes=[]
    for z,low in ((92.199,3.115),(92.23,3.074),(92.8,2.911),(93.31,2.701),
                  (93.577,2.518),(96.5,2.593),(96.601,2.625)):
        distances=[]
        for i in range(96):
            a=(i+.13)*pi/48
            v=Vector((cos(a),sin(a),0.))
            start=Vector((0,0,z))
            pt,_,_,d=tree.ray_cast(start,v,8.)
            if pt is None or d<low:
                raise ValueError(('上段外周',z,i,d))
            distances.append(d)
        probes.append(dict(height=z,rays=len(distances),min_radius=round(min(distances),5),
                           max_radius=round(max(distances),5)))
    return probes

