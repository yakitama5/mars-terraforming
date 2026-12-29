"""裁ち直した上腕。布の半径を可変断面へ合わせ、縫い目の両側で山を交互に逃がす。"""
import numpy as np
import bpy
from mathutils import Vector
from materials import material
import deposit


def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def pattern(b,w,u,r,angle,unit):
    # 形状は肩と肘をまたいで置かない。腕の外側を計測し、縫い代の直線状の陥没を一度解く。
    m=np.array(b['rest'])[:3,:3]
    radius=r*np.linalg.norm(m[:,0])
    taper=.104-.020*ease((u-.428)/.46)+.0018*np.cos(angle-2.24)
    front=np.arctan2(np.sin(angle-2.016),np.cos(angle-2.016))
    cloth=ease((w-.51)/.325)*ease((u-.075)/.23)*ease((1.062-u)/.24)
    cloth*=ease((1.337-np.abs(front))/.366)*ease((.039-np.abs(radius-taper))/.018)
    assert 220<(cloth>.62).sum()<2400, int((cloth>.62).sum())
    cut=np.zeros_like(u)
    for j,(seam,width,bias,amplitude)in enumerate([
        (.27,.077,.20,.00153),(.45,.058,-.029,.00261),(.638,.069,.102,.00334),
        (.736,.049,.085,.00241),(.826,.052,-.254,.00313),(.966,.056,-.12,.00173)]):
        position=seam+bias*front+.052*np.sin(front*3.2+j*1.52)+.025*np.cos(front*5.18-1.59)
        depth=(u-position)/width
        gathers=.5+.35*np.sin(front*(3.1+.33*j)+1.633*j)
        cut+=amplitude*(np.exp(-depth**2)-.61*np.exp(-((depth-1.09)*1.19)**2))*gathers
    cut+=.00068*np.sin(16*angle+3.54*u+.5*np.sin(9.451*u))
    target=taper+cut
    bias=cloth*np.clip(target-radius,-.016,.016)
    direction=unit/np.maximum(1.e-5,np.linalg.norm(unit,axis=1)[:,None])
    return direction*bias[:,None],cloth


def hatch(stage,ob,contact):
    # 水切りとヒンジの部材は面合わせから通常のメッシュを作る。前方からの日照と地表反射で面を分ける。
    verts,faces,materials=[],[],[]
    def tube(path,profile,alloy):
        count=0
        for i,(a,b)in enumerate(zip(path,path[1:])):
            prev=None
            for mix in np.linspace(0,1,1+int(np.ceil(np.linalg.norm(np.array(b)-a)*1.3))):
                p=np.array(a)+mix*(np.array(b)-a)
                hit=contact(*p)
                if hit is None:
                    prev=None
                    continue
                if prev is None:prev=hit;continue
                va,n=prev
                vb,m=hit
                along=vb-va
                prev=hit
                if along.length<1.e-5 or along.length>.088 or n.dot(m)<.27:continue
                rim=n+m
                tangent=along.normalized()
                edge=tangent.cross(rim).normalized()
                floor=len(verts)
                for pt,normal in ((va,n),(vb,m)):
                    for x,z in profile:
                        verts.append(tuple(pt+normal*z+edge*x))
                for j in range(len(profile)-1):
                    k=floor+j
                    faces.append((k,k+1,k+len(profile)+1,k+len(profile)))
                    materials.append(alloy[j])
                count+=1
        return count
    # 圧延金属が途切れる位置に一段奥まった断熱帯を見せる。
    seal=[(-.026,-.009),(-.024,.008),(-.010,.019),(.001,.024),(.011,.018),(.023,.007),(.026,-.008)]
    fast=[(-.036,-.009),(-.034,.024),(-.027,.049),(-.007,.059),(.022,.048),(.039,.011),(.04,-.015)]
    sets=[]
    for path in [[(232,169),(232,145),(236,142),(255,142),(260,146),(260,168),(257,170),(236,170)],
                 [(271,138),(294,139)],[(274,143),(288,144),(284,156),(274,158)],
                 [(273,118),(275,128),(289,113)],[(197,127),(215,131)]]:
        sets.append(tube(path,seal,[2,0,1,0,2,2]))
    for x,y in [(259,148),(259,159),(230,150),(230,159)]:
        sets.append(tube([(x,y),(x,y+4)],fast,[2,0,3,0,3,2]))
    for y in (147.5,151.4,155.3):
        sets.append(tube([(275,y),(286,y+.27)],seal,[2,2,0,3,2,2]))
    assert sum(sets)>70 and len(faces)>425,(sets,len(faces))
    mesh=bpy.data.meshes.new('Hatch | weather strip, hinges and thermal vents')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    target=bpy.data.objects.new(mesh.name,mesh)
    target.parent=stage.root
    ob.users_collection[0].objects.link(target)
    for name,value,rgh,metal in [('brushed alloy',.627,.361,.63),('silica tape',.731,.83,.053),
                                  ('insulator',.021,.56,.191),('nickel cap',.34,.316,.89)]:
        mat,s,out=material('Hatch | '+name)
        b=s.node('BsdfPrincipled')
        s.set(b,Base_Color=(value,value*.986,value*.941,1.),Metallic=metal,Roughness=rgh)
        s.out(out,'Surface',b.outputs[0])
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(materials,'i'))
    print('VERIFIED Hatch relief',len(faces),sets,flush=True)
