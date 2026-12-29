"""与圧服の型紙の余りを肘に寄せ、金属外被の折り返しは上昇段の実面に沿わせる。"""
import json
import numpy as np
from mathutils import Vector
import bpy
from materials import material
from base06 import S
import deposit


def ease(u):
    v=np.clip(u,0.,1.)
    return v*v*(3.-2.*v)


def sleeves(body):
    # 着替え前の型紙に対して変形する。シェイプキーは指先と親指の腹に使う。
    source=deposit.ROOT/'assets/v4_retake_assets/scene06/survey01'
    rig=json.loads((source/'rig.json').read_text())
    m=np.array(rig['objects'][body.name]['source'])
    d=body.data
    p=np.ones((len(d.vertices),4))
    xyz=np.empty((len(p),3),'f')
    d.vertices.foreach_get('co',xyz.ravel())
    p[:,:3]=xyz
    rest=p@m.T
    ids={g.index:g.name.split(':')[-1]for g in body.vertex_groups}
    pressure=np.zeros(len(p))
    delta=np.zeros((len(p),3))
    replacement=np.zeros_like(delta)
    occupancy=np.zeros_like(pressure)
    tailored=deposit.ground.DIR.name>='bed04'
    for side in ('Right','Left'):
        k=side+'Arm'
        b=rig['bones'][k]
        w=np.array([sum(g.weight for g in v.groups if ids[g.group]==k)for v in d.vertices])
        axial=rest@np.linalg.inv(b['rest']).T
        u=axial[:,1]/b['length']
        angle=np.arctan2(axial[:,0],axial[:,2])
        r=np.hypot(axial[:,0],axial[:,2])
        soft=ease((w-.175)/.51)*ease((u-.01)/.297)*ease((1.26-u)/.33)
        assert (soft>.57).sum()>400
        pressure+=soft
        # 縦の折り目が台形に切れないよう縫目の下を緩ませる。最大約4mm。
        radial=axial[:,[0,2]]/np.maximum(.014,r[:,None])
        unit=radial@np.array(b['rest'])[:3,[0,2]].T
        waves=np.sin(28.1*u+.72*np.sin(3*angle+10.4*u)+1.75*np.cos(angle+2.3))
        waves+=.64*np.cos(12.2*u+1.61*np.cos(angle+7.1*u))
        delta+=unit*(.00123*waves*soft)[:,None]
        if tailored and side=='Right':
            import pressure_suit
            replacement,occupancy=pressure_suit.pattern(b,w,u,r,angle,unit)
    # 不整三角形の密度に依存しないよう距離の逆数を重みにする。
    edges=np.empty((len(d.edges),2),'i')
    d.edges.foreach_get('vertices',edges.ravel())
    left,right=edges.T
    i,j=np.r_[left,right],np.r_[right,left]
    keep=pressure[i]>0.
    i,j=i[keep],j[keep]
    h=1./np.maximum(.0035,np.linalg.norm(rest[i,:3]-rest[j,:3],axis=1))
    denom=np.maximum(np.bincount(i,h,minlength=len(p)),.001)
    moved=rest[:,:3].copy()
    for n in range(12):
        mean=np.stack([np.bincount(i,h*x[j],minlength=len(p))/denom for x in moved.T],axis=1)
        moved+=.494*pressure[:,None]*(mean-moved)
    diff=moved-rest[:,:3]+delta
    norm=np.linalg.norm(diff,axis=1)
    diff*=np.minimum(1.,.0105/np.maximum(norm,1.e-6))[:,None]
    if tailored:
        diff=diff*(1-occupancy[:,None])+replacement
        norm=np.linalg.norm(diff,axis=1)
    local=diff@np.linalg.inv(m[:3,:3]).T
    for key in d.shape_keys.key_blocks:
        shape=np.empty_like(xyz)
        key.data.foreach_get('co',shape.ravel())
        shape+=local
        key.data.foreach_set('co',shape.ravel())
    vertex=xyz.copy()
    vertex+=local
    d.vertices.foreach_set('co',vertex.ravel())
    layer=d.attributes.new('Upper sleeve ease','FLOAT','POINT')
    layer.data.foreach_set('value',pressure.astype('f'))
    d.update()
    return dict(changed=int(np.sum(norm>1e-5)),replaced=int((occupancy>.62).sum()),maximum_mm=float(1000*np.max(np.linalg.norm(diff,axis=1))),
                stayed=int(np.sum(norm==0.)))


def folds(stage,ob,bvh):
    # F183の採寸写真のカメラを測量器にする。一度だけ三角形に当て、全視点で同じ立体を使う。
    ref=deposit.OUT/'sand02/frames/0183.json'
    survey=json.loads(ref.read_text())['camera']
    world=np.array(survey['camera_world'])
    origin=Vector(world[:3,3]/S)
    projection=survey['projection']
    vertices,faces,slots=[],[],[]
    runs=[]
    def datum(x,y):
        local=[(x/640.-1)/projection[0][0],(1.-y/360.)/projection[1][1],-1.]
        direction=Vector(world[:3,:3]@local).normalized()
        point,n,idx,_=bvh.ray_cast(origin,direction)
        if idx is None or abs(n.dot(direction))<.17:return
        return point,n if n.dot(direction)<0 else -n
    def roll(a,b,width,height,surface):
        length=0.
        count=int(np.linalg.norm(np.subtract(a,b))*1.6)
        hits=[datum(*(np.array(a)*(1-t)+np.array(b)*t))for t in np.linspace(0,1,count+1)]
        for x,y in zip(hits,hits[1:]):
            if x is None or y is None:continue
            first,n=x
            last,m=y
            span=(last-first)
            if span.length>.049 or n.dot(m)<.63:continue
            outward=(n+m).normalized()
            tangent=span.normalized()
            lateral=tangent.cross(outward).normalized()
            base=len(vertices)
            for pt,norm in (x,y):
                for shift,h in [(-1.,-.007),(-1.,.002),(-.67,height),(.27,height*.91),(.81,.005),(1.,-.005)]:
                    vertices.append(pt+norm*h+lateral*shift*width)
            for u in range(5):
                k=base+u
                faces.append((k,k+1,k+7,k+6))
                slots.append(surface if u!=3 else 2)
            length+=span.length
        runs.append(float(length))
    # 舷窓の補強、前面ハッチ周縁の水切り、右手の外皮の重ね、左の合わせ。
    for profile,w,h,index in [
        ([(231,169),(231,144),(234,141),(258,142),(261,146),(261,168),(258,170),(234,170)],.0175,.017,0),
        ([(229,136),(262,137)],.013,.014,2),
        ([(266,101),(293,110),(269,132)],.015,.012,0),
        ([(271,135),(298,137)],.018,.018,1),
        ([(272,140),(292,141),(287,156),(273,163)],.013,.008,1),
        ([(273,151),(288,151)],.012,.009,2),
        ([(177,123),(192,136),(215,141)],.014,.012,1),
        ([(187,105),(216,117)],.012,.008,0),
        ([(234,123),(252,124),(261,124)],.012,.011,1)]:
        if deposit.ground.DIR.name>='bed04' and profile[0] in ((231,169),(271,135),(272,140),(273,151)):continue
        for a,b in zip(profile,profile[1:]):roll(a,b,w,h,index)
    assert len(faces)>260 and sum(runs)>1.65,(runs,origin)
    mesh=bpy.data.meshes.new('Ascent | standing seams and hatch lip')
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    item=bpy.data.objects.new(mesh.name,mesh)
    item.parent=stage.root
    ob.users_collection[0].objects.link(item)
    for name,silver,rough in [('Galvanic alloy',.44,.357),('Black foil',.137,.49),('Seal',.043,.62)]:
        mat,s,out=material('Lip | '+name)
        b=s.node('BsdfPrincipled')
        s.set(b,Base_Color=(silver,silver*.946,silver*.863,1.),Metallic=.80 if rough<.59 else .16,Roughness=rough)
        s.out(out,'Surface',b.outputs[0])
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.array(slots,'i'))
    print('VERIFIED LM folds',len(faces),round(sum(runs),3),flush=True)
    if deposit.ground.DIR.name>='bed04':
        import pressure_suit
        pressure_suit.hatch(stage,ob,datum)
