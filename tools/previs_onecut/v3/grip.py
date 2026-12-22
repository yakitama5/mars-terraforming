"""手骨の位置を基準に石槍の握りを整える。"""
import math
import bpy
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree


def actors(sc):
    for i in range(1,4):
        arm=sc.objects[f'Armature.{i:03}']
        grip=sc.objects.get(f'Staff {i}') or next(c for c in arm.children if c.name.startswith('Spear grip'))
        skin=next(c for c in arm.children if c.type=='MESH')
        wood=next(c for c in grip.children_recursive if c.type=='MESH')
        yield arm,grip,skin,wood


def xyz(obj,base):
    m=np.array(base.matrix_world.inverted() @ obj.matrix_world)
    v=np.empty((len(obj.data.vertices),3),'f')
    obj.data.vertices.foreach_get('co',v.ravel())
    return v@m[:3,:3].T+m[:3,3]


def faces(obj):
    tri=np.empty((len(obj.data.loop_triangles),3),'i')
    obj.data.loop_triangles.foreach_get('vertices',tri.ravel())
    return tri


def shape_haft(grip,wood,contacts):
    if wood.data.users>1:
        wood.data=wood.data.copy()
    pts=xyz(wood,grip)
    x,yz=pts[:,0],pts[:,1:]
    # 柄を真直ぐにし、巻き革と先端の石器・繊維の特徴は残す。
    handle=np.clip((.172-np.min([abs(x-offset) for offset in contacts],axis=0))/.073,0,1)
    point=np.clip((x-.71)/.19,0,1)
    dist=np.linalg.norm(yz,axis=1)
    r=(.32+.31*point)*dist
    radius=r*(1-handle)+(.01185+.00032*np.sin(x*225))*handle
    yz[:]*=(radius/np.maximum(1e-6,dist))[:,None]
    m=np.array(wood.matrix_world.inverted() @ grip.matrix_world)
    wood.data.vertices.foreach_set('co',(pts@m[:3,:3].T+m[:3,3]).astype('f').ravel())
    wood.data.update()
    # 体積重心の近似。密度は石刃と柄で一様としたモデル値。
    tri=pts[faces(wood)]
    a,b,c=tri.transpose(1,0,2).astype(float)
    volume=np.einsum('ij,ij->i',a,np.cross(b,c))
    center=(volume@((a+b+c)/4))/volume.sum()
    print('SPEAR_CENTROID',grip.name,center.tolist(),flush=True)
    return center[0]


def fit(sc,f):
    from v4.s02_performers import _carrying_hand
    import carry
    sc.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    bindings=[]
    for index,(arm,g,skin,wood) in enumerate(actors(sc),1):
        offset=(-.544,.21,0.)[index-1]
        center=shape_haft(g,wood,[offset,0.] if index==1 else [offset])
        if index==2:
            offset=float(center)
        coords=xyz(wood,g)
        bindings.append((arm,g,skin,wood,coords,offset))
        if index==1:
            second=bpy.data.objects.new('Forward socket',None)
            sc.collection.objects.link(second)
            bones,targets,_,_=_carrying_hand(arm,dict(grip_bone='L_Hand',root=second))
            for bone,target in zip(bones,targets):
                target.rotation_quaternion=(arm.matrix_world@bone.bone.matrix_local).to_quaternion()
            bindings.append((arm,second,skin,wood,coords,0.))
        g['center_m']=float(center)
    bpy.context.view_layer.update()
    for arm,grip,skin,wood,coords0,offset in bindings:
        side=grip.parent_bone[0]
        grip['offset_m']=offset
        # 母指を親指球側へ戻し、各節の曲げ量を個別に緩める。
        for digit,amount in [('Index',.90),('Mid',.97),('Ring',.94),('Pinky',.84),('Thumb',.77)]:
            for k in range(1,4):
                bone=arm.pose.bones[f'{side}_{digit}{k}']
                rot=bone.rotation_quaternion.copy()
                if arm.name.endswith('002') and digit!='Thumb':
                    rot.angle*=(1.03,1.31,1.24)[k-1]
                else:
                    rot.angle*=amount
                bone.rotation_quaternion=rot
        bpy.context.view_layer.update()
        evaluated=skin.evaluated_get(graph)
        pts=xyz(evaluated,grip)
        tri=faces(evaluated)
        radius=np.linalg.norm(pts[:,1:],axis=1)
        select=(abs(pts[:,0]+.18)<.105)&(np.abs(pts[:,1])<.09)&(pts[:,2]<.127)&(pts[:,2]>-.084)
        ids=np.flatnonzero(select)
        # 肌の押し潰し。指の重量を手骨に焼き付け、前腕の捻りによる柄のドリフトを避ける。
        hand=arm.pose.bones[grip.parent_bone]
        inv=skin.matrix_world.inverted() @ arm.matrix_world @ hand.bone.matrix_local @ hand.matrix.inverted() @ arm.matrix_world.inverted() @ grip.matrix_world
        local=np.array(inv)
        target=pts.copy()
        # 握りの中心へ指腹を寄せ、接触面はこの後の断面処理で作る。
        target[ids,1:]*=np.clip(1-.105*np.exp(-(radius[ids]/.027)**2),.84,1.)[:,None]
        group=skin.vertex_groups[grip.parent_bone]
        used={a.group for idx in ids for a in skin.data.vertices[int(idx)].groups}
        for g in used:
            skin.vertex_groups[g].remove(ids.tolist())
        group.add(ids.tolist(),1.,'REPLACE')
        coords=target[ids]@local[:3,:3].T+local[:3,3]
        for idx,p in zip(ids,coords):
            skin.data.vertices[int(idx)].co=p
        skin.data.update()
        import grip_skin
        grip_skin.replace(skin,ids,inv,target,tri,3 if side=='L' else int(arm.name[-1]))
        resurface(skin,grip,inv)
        # 巻き革の凹凸へ当てる。浮動小数点のワールド変換誤差分だけを逃がす。
        mapped=coords0.copy()
        mapped[:,0]-=offset+.18
        tree=BVHTree.FromPolygons(mapped.tolist(),faces(wood).tolist(),all_triangles=True)
        to_grip=inv.inverted()
        candidates={}
        for vertex in skin.data.vertices:
            pt=to_grip@vertex.co
            if abs(pt.x+.18)<.083 and pt.y**2+pt.z**2<.013**2:
                hit,normal,idx,gap=tree.find_nearest(pt)
                if gap<.00043:
                    candidates[vertex.index]=(gap,hit+(pt-hit).normalized()*.000015)
        triangles=faces(skin)
        near={i:[] for i in candidates}
        for tri in triangles[np.isin(triangles,list(candidates)).any(axis=1)]:
            for i in tri:
                if i in candidates:
                    near[i].append(tri)
        snapped=0
        for i,(gap,alt) in sorted(candidates.items(),key=lambda e:e[1][0]):
            ids,ind=np.unique(near[i],return_inverse=True)
            pos=[to_grip@skin.data.vertices[int(j)].co for j in ids]
            idx=ids.tolist().index(i)
            pos[idx]=alt-math.hypot(alt.y,alt.z)**-1*Vector((0,alt.y,alt.z))*.000008
            ring=BVHTree.FromPolygons(pos,ind.reshape(-1,3).tolist(),all_triangles=True)
            if not ring.overlap(tree):
                skin.data.vertices[i].co=inv@alt
                snapped+=1
                if snapped>=12:
                    break
        skin.data.update()
        print('GRIP',arm.name,side,offset,snapped,flush=True)
    bpy.context.view_layer.update()
    carry.bake(sc,bindings)


def contact(sc):
    graph=bpy.context.evaluated_depsgraph_get()
    report=[]
    for arm,g,skin,wood in actors(sc):
        body=skin.evaluated_get(graph)
        v=xyz(body,g)
        w=xyz(wood,g)
        t=faces(body)
        b=faces(wood)
        near=np.where((np.linalg.norm(v[:,1:],axis=1)<.145)&(abs(v[:,0]+.18)<.16))[0]
        mask=np.zeros(len(v),bool)
        mask[near]=True
        t=t[mask[t].any(axis=1)]
        bt=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        wt=BVHTree.FromPolygons(w.tolist(),b.tolist(),all_triangles=True)
        pairs=bt.overlap(wt)
        dist=[wt.find_nearest(Vector(v[i]))[3] for i in near]
        report.append(dict(hand=arm.name,crossings=len(pairs),min_mm=min(dist)*1e3,
                           near=sum(i<.001 for i in dist),contact_x=[round(float(v[near[j],0]),4) for j in np.argsort(dist)[:4]]))
    return report


def resurface(skin,grip,inv):
    """握りで変形した皮膚だけ法線を再計算。古いUVの陰影を使わず掌の座標で毛穴を作る。"""
    mesh=skin.data
    local=np.array(inv.inverted())
    coords=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',coords.ravel())
    points=coords@local[:3,:3].T+local[:3,3]
    axial=np.abs(points[:,0]+.18)
    radial=np.linalg.norm(points[:,1:],axis=1)
    fade=np.minimum(np.clip((.136-axial)/.044,0,1),np.clip((.168-radial)/.059,0,1))
    blend=fade**2*(3-2*fade)
    for item in list(mesh.attributes):
        if item.name in ('custom_normal','sharp_edge'):
            mesh.attributes.remove(item)
    other=mesh.attributes.get('finger_pad')
    existed=other is not None
    active=blend>0
    if existed:
        previous=np.empty(len(points),'f')
        other.data.foreach_get('value',previous)
        blend[~active]=previous[~active]
    att=other if existed else mesh.attributes.new('finger_pad','FLOAT','POINT')
    att.data.foreach_set('value',blend.astype('f'))
    attr=mesh.attributes.get('knuckle_coordinates')
    att=attr if existed else mesh.attributes.new('knuckle_coordinates','FLOAT_VECTOR','POINT')
    mapped=points.astype('f')
    if existed:
        previous=np.empty_like(mapped)
        att.data.foreach_get('vector',previous.ravel())
        mapped[~active]=previous[~active]
    att.data.foreach_set('vector',mapped.ravel())
    sign=-1. if grip.parent_bone[0]=='L' else 1.
    x,y,z=points.T
    y=y*sign
    # 爪甲に皮膚と別の反射を与える。立ち上がりの外周に細い爪溝を残す。
    def nail(horizontal,vertical,side):
        d=(np.abs(horizontal)**2.7+np.abs(vertical)**2.7)**(1/2.7)
        return np.clip((1.13-d)/.27,0,1)*np.clip(side,0,1)
    plate=nail((x+.158)/.0088,(z+.001)/.0076,(y-.048)/.003)
    for finger,level in [(-.226,-.002),(-.197,-.001),(-.167,.001),(-.134,-.004)]:
        plate=np.maximum(plate,nail((x-finger)/.0062,(z-level+.002)/.007,(y-.029)/.002)*np.clip((.039-y)/.003,0,1))
    data=mesh.attributes.get('nails') if existed else mesh.attributes.new('nails','FLOAT','POINT')
    if existed:
        previous=np.empty(len(points),'f')
        data.data.foreach_get('value',previous)
        plate[~active]=previous[~active]
    data.data.foreach_set('value',plate.astype('f'))
    # UVの境で頂点番号が違っても、同一位置には同一の変位を使う。
    unique,first,indices=np.unique(coords,axis=0,return_index=True,return_inverse=True)
    idx=indices.ravel()
    p=unique.astype(float)
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    a,b=idx[edges].T
    a,b=np.r_[a,b],np.r_[b,a]
    amount=active[first]*blend[first]*np.clip((radial[first]-.035)/.02,0,1)*np.clip((.072-radial[first])/.015,0,1)
    active=(amount[a]>.0001)&(a!=b)
    a,b=a[active],b[active]
    count=np.bincount(a,minlength=len(p))
    keep=count>0
    for _ in range(3):
        for j in range(3):
            ave=np.bincount(a,weights=p[b,j],minlength=len(p))/np.maximum(1,count)
            p[keep,j]+=.25*amount[keep]*(ave[keep]-p[keep,j])
    mesh.vertices.foreach_set('co',p[idx].astype('f').ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.update()
    if existed:
        return
    if skin.active_material.users>1:
        skin.active_material=skin.active_material.copy()
    nt=skin.active_material.node_tree
    new,link=nt.nodes.new,nt.links.new
    position=new('ShaderNodeAttribute')
    position.attribute_name='knuckle_coordinates'
    mask=new('ShaderNodeAttribute')
    mask.attribute_name='finger_pad'
    skinshader=new('ShaderNodeBsdfPrincipled')
    skinshader.inputs['Specular IOR Level'].default_value=.28
    skinshader.inputs['Roughness'].default_value=.63
    skinshader.inputs['Subsurface Weight'].default_value=.072
    skinshader.inputs['Subsurface Scale'].default_value=.0011
    actor=grip.parent.name
    base={'Armature.001':(.254,.096,.052),'Armature.002':(.311,.143,.076),'Armature.003':(.337,.191,.125)}[actor]
    def grain(size,stretch):
        vec=new('ShaderNodeVectorMath')
        vec.operation='MULTIPLY'
        vec.inputs[1].default_value=stretch
        link(position.outputs['Vector'],vec.inputs[0])
        n=new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=size
        n.inputs['Detail'].default_value=4
        n.inputs['Roughness'].default_value=.69
        link(vec.outputs[0],n.inputs['Vector'])
        return n.outputs['Fac']
    field=grain(60,(1.1,1.,1.3))
    pores=grain(800,(1.,1.15,.85))
    ridges=grain(173,(.61,1.2,1.91))
    dust=new('ShaderNodeValToRGB')
    link(field,dust.inputs[0])
    stops=dust.color_ramp.elements
    stops[0].position=.18
    stops[0].color=(*(c*.55 for c in base),1)
    stops[1].position=.87
    stops[1].color=(*(c*1.33 for c in base),1)
    nail_mask=new('ShaderNodeAttribute')
    nail_mask.attribute_name='nails'
    painted=new('ShaderNodeMixRGB')
    link(nail_mask.outputs['Fac'],painted.inputs[0])
    link(dust.outputs[0],painted.inputs[1])
    painted.inputs[2].default_value=(*(c*.93+.044 for c in base),1.)
    link(painted.outputs[0],skinshader.inputs['Base Color'])
    gloss=new('ShaderNodeMapRange')
    link(nail_mask.outputs['Fac'],gloss.inputs[0])
    gloss.inputs['To Min'].default_value=.61
    gloss.inputs['To Max'].default_value=.30
    link(gloss.outputs[0],skinshader.inputs['Roughness'])
    normal=None
    for signal,scale,strength in [(ridges,.00069,.63),(pores,.00042,.69),(nail_mask.outputs['Fac'],.0007,.74)]:
        bump=new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=scale
        bump.inputs['Strength'].default_value=strength
        link(signal,bump.inputs['Height'])
        if normal is not None:
            link(normal,bump.inputs['Normal'])
        normal=bump.outputs[0]
    link(normal,skinshader.inputs['Normal'])
    result=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
    mix=new('ShaderNodeMixShader')
    link(mask.outputs['Fac'],mix.inputs[0])
    link(result.links[0].from_socket,mix.inputs[1])
    link(skinshader.outputs[0],mix.inputs[2])
    link(mix.outputs[0],result)
