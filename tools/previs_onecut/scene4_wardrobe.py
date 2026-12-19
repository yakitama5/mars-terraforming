"""設計者リグの古い上衣を置換。ローカル骨座標で衣服を追従させる。"""
import bpy
import numpy as np
import math
from mathutils import Matrix,Vector
from v4 import s04_workshop as ws


def dress(body,arm,root):
    cotton=ws._make_pbr_solid("Ivory oxford",(.50,.47,.40),roughness=.74,noise_scale=330.,bump_strength=.085)
    fold=ws._make_pbr_solid("Cuff",(.60,.57,.48),roughness=.72,noise_scale=360.,bump_strength=.075)
    tweed=ws._make_pbr_solid("Walnut herringbone",(.074,.037,.024),roughness=.73,noise_scale=155.,bump_strength=.14)
    edge=ws._make_pbr_solid("Lapel edge",(.034,.019,.011),roughness=.53,noise_scale=180.,bump_strength=.11)
    trouser=ws._make_pbr_solid("Serge",(.024,.032,.045),roughness=.82,noise_scale=110.,bump_strength=.11)
    bones=arm.data.bones
    pelvis=arm.matrix_world@bones["Pelvis"].head_local
    base=Matrix.Translation(pelvis)@root.matrix_world.to_quaternion().to_matrix().to_4x4()
    def rest(name):
        return base.inverted()@arm.matrix_world@bones[name].head_local
    mesh=body.data
    count=len(mesh.materials)
    mesh.materials.append(cotton)
    mesh.materials.append(tweed)
    mesh.materials.append(trouser)
    slots=[g.name for g in body.vertex_groups]
    coords=np.array([v.co[:] for v in mesh.vertices])
    m=np.array(base.inverted()@body.matrix_world)
    xyz=coords@m[:3,:3].T+m[:3,3]
    # 折った袖を被せるため手首までの旧布を内側へ収める。顔と指は保持。
    labels=np.zeros(len(xyz),np.int32)
    for i,v in enumerate(mesh.vertices):
        if not v.groups:continue
        part=slots[max(v.groups,key=lambda w:w.weight).group]
        x,y,z=xyz[i]
        if any(s in part for s in ("Upperarm","Elbow","Forearm")):
            labels[i]=1
            a,b=("Forearm","Hand") if "Forearm" in part else ("Upperarm","Forearm")
            start=rest(part[:2]+a)
            axis=rest(part[:2]+b)-start
            t=max(-.15,min(1.12,(Vector(xyz[i])-start).dot(axis)/axis.length_squared))
            if b=="Hand" and t>.70:
                labels[i]=0
            else:
                amount=.46*(min(1.,max(0.,(.70-t)/.30)) if b=="Hand" else 1.)
                xyz[i]=np.array(start+t*axis)*amount+(1.-amount)*xyz[i]
        elif z<.514 and (not part.startswith(("L_","R_")) or "Clavicle" in part):
            labels[i]=2
            xyz[i,0]=-.021+(x+.021)*.62
            xyz[i,1]*=.72
            if z>.43:
                xyz[i,2]=.43+(z-.43)*.60
        elif part.startswith(("Pelvis","Hip")) or any(s in part for s in ("Thigh","Calf","Knee")):
            labels[i]=3
        if z>.48 and z<.564 and abs(y)<.20 and x<-.096:
            xyz[i,0]=-.096+(x+.096)*.12
        # 旧上衣のうち、鎖骨・首・上腕の複数骨にまたがる毛皮も襟の内側へ収める。
        if .31<z<.574 and abs(y)<.29:
            w=min(1.,(.574-z)/.038,(z-.31)/.048,(.29-abs(y))/.05)
            if abs(y)<.135 and z>.505:
                w*=min(1.,max(0.,(.555-z)/.019))
            if w>.08:
                labels[i]=2
                xyz[i]=(1.-w)*xyz[i]+w*np.array([-.021+.29*(x+.021),.32*y,.38+.43*(z-.38)])
    mesh.vertices.foreach_set("co",((xyz-m[:3,3])@np.linalg.inv(m[:3,:3]).T).astype(np.float32).ravel())
    for face in mesh.polygons:
        k=np.bincount(labels[list(face.vertices)],minlength=4).argmax()
        if k:
            face.material_index=int(count+k-1)
    mesh.update()
    # 手首の捻りで潰れる三角形を、手指と離れた範囲だけ変形後に緩和。
    group=body.vertex_groups.new(name="Cuff join")
    for v in mesh.vertices:
        w=sum(g.weight for g in v.groups if g.group<len(slots) and slots[g.group]=="R_Hand")
        t=sum(g.weight for g in v.groups if g.group<len(slots) and slots[g.group]=="R_Forearm")
        if min(w,t)>.002:
            group.add([v.index],min(1.,min(w,t)*10.),"REPLACE")
    relax=body.modifiers.new("Wrist relaxation","SMOOTH")
    relax.vertex_group=group.name
    relax.factor=.63
    relax.iterations=4

    def garment(name,rows,shades,cyclic=True):
        verts=[]
        faces=[]
        weights=[]
        n=len(rows[0])
        for j,row in enumerate(rows):
            for i,(p,w) in enumerate(row):
                verts.append(base@Vector(p))
                weights.append(w)
                if j and (cyclic or i):
                    a=(j-1)*n+(i-1)%n
                    b=(j-1)*n+i
                    faces.append((a,b,b+n,a+n))
        if "sleeve" in name:
            faces.append(tuple(reversed(range(n))))
        data=bpy.data.meshes.new(name)
        data.from_pydata(verts,[],faces)
        obj=bpy.data.objects.new(name,data)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent=body
        obj.matrix_world=Matrix.Identity(4)
        obj.visible_glossy=False
        for idx,w in enumerate(weights):
            for k,amount in w.items():
                if amount>0:
                    group=obj.vertex_groups.get(k) or obj.vertex_groups.new(name=k)
                    group.add([idx],amount,"REPLACE")
        for mat in dict.fromkeys(shades):
            data.materials.append(mat)
        for i,f in enumerate(data.polygons):
            f.use_smooth=True
            f.material_index=data.materials.find(shades[i//(n if cyclic else n-1) if i<(len(rows)-1)*(n if cyclic else n-1) else 0].name)
        mod=obj.modifiers.new("Pose","ARMATURE")
        mod.object=arm
        sub=obj.modifiers.new("Tailoring","SUBSURF")
        sub.levels=1
        sub.render_levels=2
        return obj

    circle=np.arange(48)*math.tau/48
    rows=[]
    for j,(z,xr,yr) in enumerate([(-.02,.149,.168),(.02,.146,.17),(.09,.135,.17),(.19,.142,.163),(.31,.169,.19),(.381,.178,.204),(.438,.165,.238),(.478,.132,.184),(.49,.101,.11),(.493,.09,.088)]):
        row=[]
        for t in circle:
            x=-.015+math.cos(t)*xr
            y=math.sin(t)*yr
            w=max(0.,min(1.,(z-.11)/.20))
            row.append(((x,y,z-.034*abs(math.sin(t))**2*max(0,(j-5)/3)),{"Spine02":w,"Spine01":1-w}))
        rows.append(row)
    garment("Waistcoat",rows,[edge]+[tweed]*8)
    # 折り返し襟。首の後ろで立て、前中心に左右の三角の襟先を出す。
    rings=[]
    for r,z,drop in [(.078,.463,0.),(.083,.53,0.),(.092,.535,0.),(.10,.528,.01),(.118,.475,.055),(.119,.469,.062)]:
        row=[]
        for t in circle:
            front=max(0.,math.cos(t))
            d=drop*max(0.,1.-abs(abs(math.sin(t))-.43)/.42)*front
            row.append(((-.022+(r+d)*math.cos(t),r*math.sin(t),z-d),{"Spine02":.77,"Neck":.23}))
        rings.append(row)
    garment("Spread collar",rings,[cotton,fold,fold,cotton,fold])
    for side in ("L_","R_"):
        shoulder,elbow,wrist=[rest(side+k) for k in ("Upperarm","Forearm","Hand")]
        up=elbow-shoulder
        fore=wrist-elbow
        rows=[]
        for j,(t,r) in enumerate([(-.43,.054),(-.22,.094),(.0,.102),(.18,.092),(.45,.084),(.80,.074),(.94,.073),
                                   (1.,.070),(1.12,.068),(1.32,.066),(1.49,.060),(1.50,.070),(1.54,.070),(1.72,.065),(1.76,.061),(1.76,.042),(1.74,.037)]):
            axis=(up if t<=1 else fore).normalized()
            origin=shoulder+t*up if t<=1 else elbow+(t-1)*fore
            e=axis.cross(Vector((1,0,0))).normalized()
            b=axis.cross(e)
            fore_w=max(0.,min(1.,(t-.80)/.38))
            row=[]
            for a in circle:
                rad=r*(1.+(.022 if j>10 else .053)*math.cos(8*a+j*.81))
                p=origin+rad*(math.cos(a)*e+math.sin(a)*b)
                row.append((p,{side+"Upperarm":1-fore_w,side+"Forearm":fore_w}))
            rows.append(row)
        garment(side+"Rolled sleeve",rows,[cotton]*10+[fold]*6)
