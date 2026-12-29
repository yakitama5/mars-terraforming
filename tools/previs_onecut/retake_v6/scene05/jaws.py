"""圧力板と押さえ爪を離床直前の座標で測る。小数コマの補間には撮影用のFカーブを使う。"""
from retime import curves
from ascent import RELEASE,smooth
from math import sin,cos
from base05 import dump
import numpy as np


# Jet12の支持時の隙間144.899μmを詰める。引き込み後の端面位置は変えない。
SEAT=.0001366
STROKE=.045


def sleeve(profile=24):
    """取付面はx=2.18。外周、口の面取り、内筒、盲穴の底を連続した閉面にする。"""
    a=np.arange(profile)*2*np.pi/profile
    xy=np.column_stack([np.cos(a),np.sin(a)])
    vertices=[]
    faces=[]
    for k,(radius,z) in enumerate([(.321,-.211),(.336,-.195),(.336,.222),(.321,.237),
                                    (.196,.237),(.186,.227),(.186,.012),(.176,.002)]):
        ring=xy*radius
        # 水平配管の終端を受ける平面を設ける。口より下で底を閉じる。
        if k<4:
            flat=.215 if k in (0,3) else .230
            ring[:,0]=np.maximum(ring[:,0],-flat)
        vertices.extend((2.41+x,y,z) for x,y in ring)
        if k:
            for i in range(profile):
                j=(i+1)%profile
                t=(k-1)*profile
                faces.append((t+i,t+j,t+j+profile,t+i+profile))
    faces.extend([tuple(reversed(range(profile))),tuple(range(7*profile,8*profile))])
    return vertices,faces


def blued_steel():
    from materials import material
    m,s,out=material('Clamp | blued cylinder')
    p=s.node('BsdfPrincipled')
    v=s.node('TexCoord').outputs['Object']
    grain=s.noise(s.vec('MULTIPLY',v,(2.6,2.6,.8)),15.,4,.61)
    tint=s.mix(s.range(grain,.26,.78),(.068,.083,.101),(.146,.159,.172))
    s.set(p,Base_Color=tint,Roughness=s.range(grain,.25,.75,.45,.51),Metallic=.66)
    s.out(out,'Surface',p.outputs[0])
    m.cycles.emission_sampling='NONE'
    return m


def socket(pad,piston,steel):
    import bpy
    housing,=[o for o in pad.children if o.name.startswith('Return feeds')]
    paths=housing.data.splines
    end=paths[-1]
    assert np.allclose([p.co.x for p in end.points],[2.162,2.47])
    paths.remove(end)
    mesh=bpy.data.meshes.new('Blind socket')
    vertices,faces=sleeve()
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    mesh.materials.append(steel)
    guide=bpy.data.objects.new(mesh.name,mesh)
    housing.users_collection[0].objects.link(guide)
    guide.parent=pad
    for p in piston.data.splines[0].points:
        p.co.z+=SEAT
    return guide


def axis(obj,path,index):
    return next(c for c in curves(obj.animation_data.action)
                if c.data_path==path and c.array_index==index)


def prepare(shot):
    """先端の六角ピストンだけを受け筒へ引く。筒・側面の配管・ヒンジは既存の動き。"""
    shot.dawn.update()
    dg=shot.dawn.depsgraph
    # 組み立て時の機体姿勢によらず、支持腕を取り付けた台に対する倍率を取る。
    inv=np.linalg.inv(np.array(shot.cape.root.evaluated_get(dg).matrix_world))
    shot.pistons=[]
    scales=[]
    sockets=[]
    for i,joint in enumerate(shot.hinges):
        pad=shot.sc.objects[f'Pad_Clamp_{i}1']
        piston,=[o for o in pad.children if o.name.startswith('Manifold feeds')]
        assert pad.parent==joint and len(piston.data.splines)==1 and piston.location.z==0
        # 支持腕を台に合わせた倍率を含めて、機体座標で45mmと着座分。
        scale=(inv@np.array(pad.evaluated_get(dg).matrix_world))[2,2]
        assert 1.<scale<1.1,scale
        scales.append(scale)
        shot.pistons.append(piston)
    steel=blued_steel()
    for piston,scale in zip(shot.pistons,scales):
        guide=socket(piston.parent,piston,steel)
        shot.detail.detail.append(guide)
        sockets.append(guide.name)
        for k in range(65):
            f=RELEASE+k/32.
            piston.location.z=-(STROKE/scale+SEAT)*smooth(f,RELEASE,RELEASE+2)
            piston.keyframe_insert('location',index=2,frame=f)
        fc=axis(piston,'location',2)
        for key in fc.keyframe_points:key.interpolation='LINEAR'
        fc.update()
        piston.location.z=0.
    return dict(parts=[o.name for o in shot.pistons],sockets=sockets,stroke_m=[float(STROKE+s*SEAT) for s in scales],start=RELEASE,end=RELEASE+2)


def xyz(mesh,dg,origin):
    o=mesh.evaluated_get(dg)
    m=o.to_mesh()
    v=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',v)
    o.to_mesh_clear()
    mat=origin@np.array(o.matrix_world)
    return v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]


def projected(meshes,dg,origin):
    clouds,indices=[],[]
    offset=0
    for mesh in meshes:
        cloud=xyz(mesh,dg,origin)
        o=mesh.evaluated_get(dg)
        m=o.to_mesh()
        m.calc_loop_triangles()
        ids=np.empty(3*len(m.loop_triangles),np.int32)
        m.loop_triangles.foreach_get('vertices',ids)
        clouds.append(cloud)
        indices.append(ids.reshape(-1,3)+offset)
        offset+=len(cloud)
        o.to_mesh_clear()
    return np.vstack(clouds),np.vstack(indices)


def measure(shot,dest):
    assert shot.sc.frame_current==RELEASE
    shot.dawn.update()
    dg=shot.dawn.depsgraph
    def current(o):
        return np.asarray(o.evaluated_get(dg).matrix_world)
    c=shot.cape
    inv=np.linalg.inv(current(c.hero))
    shell,faces=projected([shot.sc.objects['Heat shield']],dg,inv)
    bottom=float(shell[:,2].min())
    radius=float(np.linalg.norm(shell[:,:2],axis=1).max())
    tower=shot.sc.objects['S04_Red_LUT_Tower']
    shot.heel=inv@current(tower)
    shot.fin_bind=[inv@current(o)for o in [*c.panels[:2],*(ob for ob,k in shot.straps)]]
    steel,plates=projected([tower,shot.structural[0]],dg,inv)
    # 矩形の重なりは衝突とは限らない。鉛直掃引を投影して三角形ごとに測るため、実形状を保存。
    fairing,fins=projected([shot.sc.objects['Section 1 '+str(side)]for side in [-1,1]]+
                          [o for o,k in shot.straps],dg,inv)
    np.savez_compressed(dest/'passage.npz',steel=steel,plates=plates,fairing=fairing,fins=fins)
    most=float(fairing[:,0].max())
    first=float(steel[:,0].min())
    assert first-most>.47,('max fin, min tower',most,first)
    # 外皮・翼・縁はpassage.npzと共用。遮熱板と各支持腕は部品ごとに実面を保存。
    frames=RELEASE+np.arange(-8,13*32+1)/32.
    lift=axis(c.hero,'location',2)
    heights=np.array([lift.evaluate(f) for f in frames])
    archive=dict(shield=shell,shield_faces=faces,frames=frames,heights=heights)
    results=[]
    for i,(joint,piston) in enumerate(zip(shot.hinges,shot.pistons,strict=True)):
        m=inv@current(joint)
        origin=np.linalg.inv(current(joint))
        curve=axis(joint,'rotation_euler',2)
        stroke=axis(piston,'location',2)
        part=shot.sc.objects[f'Pad_Clamp_{i}1']
        prefix=f'jaw{i}_'
        objects=[part,piston,*sorted((o for o in part.children if o!=piston),key=lambda o:o.name)]
        archive[prefix+'names']=np.array([o.name for o in objects])
        for j,obj in enumerate(objects):
            assert not obj.hide_render and not obj.hide_viewport,obj.name
            points,triangles=projected([obj],dg,origin)
            archive[prefix+str(j)]=points
            archive[prefix+str(j)+'_faces']=triangles
        cloud=archive[prefix+'0']
        tip=archive[prefix+'1']
        cap=tip[tip[:,2]>tip[:,2].max()-1.e-5].mean(axis=0)
        # 計測点は実際の上面の重心。機体の高さも撮影用の線形補間を使う。
        az=curve.evaluate(RELEASE)
        direction=(origin@current(part))[:3,2]
        archive[prefix+'bind']=m
        archive[prefix+'direction']=direction
        archive[prefix+'rotation']=angles=np.array([curve.evaluate(f)-az for f in frames])
        archive[prefix+'stroke']=shifts=np.array([stroke.evaluate(f) for f in frames])
        drop=-shifts[-1]*(m[:3,:3]@direction)[2]
        assert abs(drop-STROKE-SEAT*(m[:3,:3]@direction)[2])<1.e-5,(piston.name,drop)
        rows=[]
        for f,a,z,h in zip(frames,angles,shifts,heights):
            u,v=cos(a),sin(a)
            d=np.array([[u,-v,0.],[v,u,0.],[0.,0.,1.]])
            probes=np.vstack((cap+direction*z,cloud))
            local=probes@(m[:3,:3]@d).T+m[:3,3]
            rho=np.linalg.norm(local[:,:2],axis=1)-radius
            gap=bottom+h-local[:,2]
            rows.append([float(f),float(az+a),float(rho[0]),float(gap[0]),
                float(np.min(rho[1:])),float(np.min(gap[1:]))])
        def first_out(field):
            return next((row[0]for row in rows if row[field]>=0),None)
        results.append(dict(jaw=joint.name,mesh=part.name,vertices=len(cloud),release=first_out(2),
             radial_clearance=first_out(4),bottom_gap_mm=1000*min(r[5]for r in rows),samples=rows))
    np.savez_compressed(dest/'release.npz',**archive)
    report=dict(F=RELEASE,plane=bottom,radius=radius,steel_limit=first,body_limit=most,
          plane_difference=first-most,columns=['F','angle','toeR','toeGap','minVertexR','minVertexGap'],contacts=results)
    dump(dest/'support.json',report)
    print('VERIFIED support',round(bottom,5),round(radius,5),[(r['release'],round(r['bottom_gap_mm'],3))for r in results],flush=True)

def pose(shot,graph):
    """鉛直の掃引に含めた翼端と縁材の剛性、塔が近付いていないことを照合。"""
    def current(o):
        return np.asarray(o.evaluated_get(graph).matrix_world)
    c=shot.cape
    inverse=np.linalg.inv(current(c.hero))
    tower=inverse@current(shot.sc.objects['S04_Red_LUT_Tower'])
    delta=tower-shot.heel
    body=[inverse@current(o)for o in [*c.panels[:2],*(ob for ob,k in shot.straps)]]
    # 撮影したコマでも実際にピストンが動いたか、子のローカル位置を残す。
    pistons={o.name:float(o.evaluated_get(graph).location.z) for o in shot.pistons
             if not o.hide_viewport}
    return dict(piston_local_z=pistons,tower_horizontal=float(np.max(abs(delta[:2]))),height=float(-delta[2,3]),
                fin_residual=float(np.abs(np.subtract(body,shot.fin_bind)).max()))
