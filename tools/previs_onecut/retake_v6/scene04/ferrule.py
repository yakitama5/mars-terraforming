"""既存の球と同じ位置、同じ軸。軸方向Y、断面XZ、単位mm。"""
import bpy
from math import cos,sin,tau,pi,atan2
from materials import material

def lathe(label,profile,mat,n=96,ring=False,flat=()):
    points=[]
    faces=[]
    smooth=[]
    for j,(y,r) in enumerate(profile):
        for k in range(n):
            x=r*cos(tau*k/n)
            z=r*sin(tau*k/n)
            points.append((.001*x,.001*y,.001*z))
            if j or ring:
                a,b=j*n+k,j*n+(k+1)%n
                faces.append(((a-n)%(len(profile)*n),a,b,(b-n)%(len(profile)*n)))
                smooth.append(j not in flat)
    if not ring:
        lo=len(points)
        points.extend([(0.,profile[0][0]*.001,0.),(0.,profile[-1][0]*.001,0.)])
        for k in range(n):
            g=(k+1)%n
            faces.extend([(lo,k,g),(lo+1,lo-n+g,lo-n+k)])
            smooth.extend([False,False])
    mesh=bpy.data.meshes.new(label)
    mesh.from_pydata(points,[],faces)
    mesh.materials.append(mat)
    for poly,value in zip(mesh.polygons,smooth):poly.use_smooth=value
    mesh.update()
    return mesh

def solid(name,color,rough,metal):
    mat,s,out=material(name)
    p=s.node('BsdfPrincipled')
    s.set(p,Base_Color=color,Roughness=rough,Metallic=metal)
    s.out(out,'Surface',p.outputs[0])
    return mat

def collar(shot):
    bulb=shot.study.bulb[0]
    ref=shot.sc.objects['Edison sleeve']
    def place(name,profile,color,offset=(0,0,0),flat=()):
        ob=bpy.data.objects.new(name,lathe(name,profile,color,flat=flat))
        shot.study.props.objects.link(ob)
        ob.parent=ref
        ob.location=offset
        return ob
    ceramic=solid('Heat resistant ceramic',(.31,.211,.154),.49,0.)
    nickel=solid('Nickel contacts',(.42,.32,.22),.28,.84)
    # 磁器の端面は円筒内の肩に乗る。球端を高さ2.2mmの壁で囲う。
    place('Porcelain cup',[(-55.995,12.17),(-55.84,12.394),(-48.05,12.394),(-47.8,12.1),
        (-47.8,9.37),(-47.96,9.2),(-50.005,9.2),(-50.005,6.4),(-50.14,6.28),(-52.,6.28)],ceramic,flat=(4,7))
    for sign in (-1,1):
        place('Feed contact '+str(sign),[(-51.995,1.49),(-50.1,1.49),(-50.005,1.37)],nickel,(sign*.0025,0,.001))
    profile=[(-50.,9.04),(-49.86,9.165),(-48.05,9.165),(-47.68,9.195),(-47.,9.45),
             (-46.,9.91),(-45.,10.52),(-44.,11.06),(-43.,11.53),(-42.,11.98)]
    for i in range(1,154):
        a=2.536*(1.-i/154.)
        profile.append((51.*cos(a),20.97*sin(a)))
    # ガラス壁の厚みを実寸で回す。元の長軸拡大後のSolidifyは先端で厚みが倍だった。
    inner=[]
    for i in range(len(profile)-1,2,-1):
        y,r=profile[i]
        prev=profile[i-1]
        nxt=profile[i+1] if i<len(profile)-1 else (51.,0.)
        a=atan2(nxt[1]-prev[1],nxt[0]-prev[0])
        inner.append((y+.61*sin(a),r-.61*cos(a)))
    inner.extend([(-48.05,8.555),(-49.18,8.58),(-49.39,8.39)])
    for mod in list(bulb.modifiers):bulb.modifiers.remove(mod)
    mat=bulb.active_material
    bulb.scale=(1.,1.,1.)
    # 両極のキャップを分離。内壁と外壁は閉じた2枚のガラス面。
    bulb.data=lathe('Bulb • outside',profile,mat,n=192)
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(bulb.data)
    inside=lathe('Bulb • inside',inner,mat,n=192)
    bm.from_mesh(inside)
    bm.to_mesh(bulb.data)
    bm.free()
    bpy.data.meshes.remove(inside)
    shot.office.update()
