"""一体の真鍮針を外し、支給ケースの輪郭を使って風防と盤の受けを削り直す。"""
import bpy
from mathutils import Vector
from math import pi,cos,sin,tau
from materials import material

def compass(shot):
    sc=shot.sc
    shell=next(o for o in sc.objects['WS_Forma_CompassCase'].children_recursive if o.type=='MESH')
    dial,needle,glass=(sc.objects['WS_Compass_'+s]for s in ('Dial','Needle','CrystalGlass'))
    bronze=shell.active_material
    def metal(name,color,m=.56):
        mat,s,out=material(name)
        p=s.node('BsdfPrincipled')
        s.set(p,Base_Color=color,Metallic=m,Roughness=.369)
        s.out(out,'Surface',p.outputs[0])
        return mat
    ivory=metal('Vellum',(.68,.49,.247),.08)
    silver=metal('Tail',(.46,.52,.54),.69)
    ink=metal('Ink',(.033,.019,.015),.04)
    def replace(ob,points,faces,mats,tags):
        inv=(shot.study.room.matrix_world.inverted()@ob.matrix_world).inverted()
        mesh=bpy.data.meshes.new(ob.name+' • assembled')
        mesh.from_pydata([inv@Vector((-.373+x*.001,.328+y*.001,.78+z*.001))for x,y,z in points],[],faces)
        for m in mats:mesh.materials.append(m)
        for face,(index,smooth) in zip(mesh.polygons,tags):
            face.material_index=index
            face.use_smooth=smooth
        mesh.update()
        ob.data=mesh
    def turn(obj,profile,mats,n=144):
        pts=[]
        faces=[]
        tags=[]
        for j,(r,z)in enumerate(profile):
            for k in range(n):
                q=k*tau/n
                pts.append((r*cos(q),r*sin(q),z))
                if not j:continue
                a,b=j*n+k,j*n+(k+1)%n
                faces.append((a-n,b-n,b,a))
                color=0
                if obj==dial:
                    if j in (3,6,7,10):color=2
                    if j in (4,5) and k%2==0 and (j==4 or k%6==0):color=2
                    if j in (8,9) and k%18 in (0,1,17):color=2
                    if j>10:color=1
                tags.append((color,obj==glass or abs(profile[j-1][1]-z)>.01))
        # 支持面の中央から全周へ扇形。多角形の自動三角化で細長く潰れるのを防ぐ。
        cap=len(pts)
        pts.extend([(0.,0.,profile[0][1]),(0.,0.,profile[-1][1])])
        for k in range(n):
            nxt=(k+1)%n
            faces.extend([(cap,nxt,k),(cap+1,cap-n+k,cap-n+nxt)])
            tags.extend([(0,obj==glass),(int(obj==dial),obj==glass)])
        replace(obj,pts,faces,mats,tags)
    turn(shell,[(56.,0.),(57.6,.7),(58.2,2.2),(58.2,24.),(59.3,25.5),(59.4,26.9),
                (59.3,28.3),(58.5,29.4),(57.4,30.2),(56.,30.46),(54.6,30.2),(53.5,29.4),
                (52.7,28.3),(52.4,26.9),(52.4,23.),(49.8,23.),(49.8,11.2)],[bronze])
    turn(dial,[(49.55,11.204),(49.55,12.6),(48.,12.6),(47.4,12.6),(43.,12.6),
               (40.,12.6),(39.7,12.6),(39.1,12.6),(34.,12.6),(14.,12.6),(13.6,12.6),
               (4.,12.6),(4.,13.8),(2.8,14.4),(1.16,15.13),(.79,16.7),(.49,17.59),(.372,17.93)],[ivory,bronze,ink])
    # 接線方向の反射は残す。旧風防の一律16%の鏡面層を廃止。
    crystal,s,out=material('Mineral glass • polished exterior')
    ref=s.node('Fresnel',1.504).outputs[0]
    back=s.node('NewGeometry').outputs['Backfacing']
    polish=s.noise(s.node('TexCoord').outputs['Generated'],8.,4,.51)
    glossy=s.node('BsdfAnisotropic')
    s.set(glossy,Color=(.82,.90,.93),Roughness=s.range(polish,.22,.81,.18,.32))
    clear=s.node('BsdfTransparent',(.992,.996,.991))
    reflect=s.mul(ref,s.range(back,0.,1.,.31,.026))
    s.out(out,'Surface',s.node('MixShader',reflect,clear.outputs[0],glossy.outputs[0]).outputs[0])
    turn(glass,[(r,23.004+3.6*(1-(r/49.9)**2))for r in range(3,50,2)]+[(49.90,23.004),
                (52.22,23.004),(52.22,24.43)]+[(r,24.43+3.65*(1-(r/52.22)**2))for r in range(51,2,-2)],[crystal])
    q=32*pi/180
    # 長軸42mm・短軸4.7mm。底面中央に深さ0.83mmの円錐状の受けを切る。
    n=96
    coords=[]
    faces=[]
    tags=[]
    for j,(r,z) in enumerate([(.42,17.934),(.64,17.674),(1.12,17.104),
                               (None,17.104),(None,18.07),(2.48,19.16),(1.81,19.42)]):
        for k in range(n):
            a=k*tau/n
            rad=r if r is not None else 1./(abs(cos(a))/42.+abs(sin(a))/4.7)
            coords.append((rad*cos(a+q),rad*sin(a+q),z))
            if not j:continue
            x,y=j*n+k,j*n+(k+1)%n
            faces.append((x-n,y-n,y,x))
            tags.append((2 if j<3 or j>=6 else int(cos(a+pi/n)<0.),j in (1,2,6)))
    cap=len(coords)
    coords.extend([(0.,0.,17.934),(0.,0.,19.42)])
    for k in range(n):
        nxt=(k+1)%n
        faces.extend([(cap,nxt,k),(cap+1,cap-n+k,cap-n+nxt)])
        tags.extend([(2,False),(2,False)])
    replace(needle,coords,faces,[needle.active_material,silver,bronze],tags)
    shot.office.update()


def connect(shot):
    # 支給データにはフィラメントの子に二本の導線がある。球内で終わっていた両端を
    # 封止したガラス首を通って真鍮の受けの内側に収める。
    stem=shot.sc.objects['Filament supports']
    for sign,path in zip((1,-1),stem.data.splines):
        path.points.add(2)
        if sign<0:
            # 元の短い側はY=-38→-35→-43と逆行し、その折り返しが食い込んでいた。
            path.points[1].co=(-.0018,-.039,.00086,1.)
            path.points[2].co=(-.0031,-.041,.00172,1.)
        path.points[-2].co=(.0025*sign,-.048,.001,1.)
        path.points[-1].co=(.0025*sign,-.0511,.001,1.)
    stem.data.use_fill_caps=True
    wire=shot.study.bulb[1]
    wire.data.use_fill_caps=True
    # 曲線のベベルと端面を同一点で接合。
    for ob in (wire,stem):
        seam=ob.modifiers.new('Fused leads','WELD')
        seam.merge_threshold=.00001
    shot.office.update()

