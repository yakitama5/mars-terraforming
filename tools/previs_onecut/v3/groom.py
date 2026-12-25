"""足首のガードヘアと脚の下毛を、皮膚の面積に応じて配分する。"""
import bpy
import numpy as np


def ankle_coat(sc,skin,guides):
    rng=np.random.default_rng(47815)
    mesh=skin.data
    mesh.calc_loop_triangles()
    xyz=np.empty((len(mesh.vertices),3),dtype='f')
    skin.data.shape_keys.key_blocks['Shared ankle surface'].data.foreach_get('co',xyz.ravel())
    faces=np.empty((len(mesh.loop_triangles),3),dtype='i')
    mesh.loop_triangles.foreach_get('vertices',faces.ravel())
    faces=faces[(xyz[faces[:,0],2]>.043)&(xyz[faces[:,0],2]<.36)]
    # 以降の頂点群は脚ボーンの影響が支配的な領域のみ。
    groups={g.index:g.name for g in skin.vertex_groups if '_Limb_' in g.name}
    weights=np.zeros(len(xyz),dtype='f')
    for i in np.unique(faces):
        weights[i]=sum(g.weight for g in mesh.vertices[int(i)].groups if g.group in groups)
    faces=faces[weights[faces[:,0]]>.55]
    corners=xyz[faces]
    normals=np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])
    area=np.linalg.norm(normals,axis=1)
    valid=area>1e-10
    faces=faces[valid]
    area=area[valid]
    normals=normals[valid]/area[:,None]
    n=135000
    picks=rng.choice(len(faces),n,p=area.astype(float)/area.astype(float).sum())
    normal=normals[picks]
    tri=faces[picks]
    bary=rng.dirichlet([1,1,1],n)
    roots=np.sum(xyz[tri]*bary[:,:,None],axis=1)
    guard=rng.random(n)<.29
    band=np.clip((roots[:,2]-.044)/.061,.08,1)
    length=rng.uniform(.006,.018,n)*band*np.where(guard,2.05,1)
    end=rng.normal(0,.11,(n,3))+[-.21,0,-1]
    end-=normal*np.sum(end*normal,axis=1)[:,None]
    end/=np.maximum(1e-6,np.linalg.norm(end,axis=1))[:,None]
    side=np.cross(end,normal)
    side+=normal*rng.uniform(-1,1,(n,1))
    side*=rng.uniform(.00011,.00037,(n,1))
    t=np.array([0,.26,.63,1])[None,:,None]
    center=roots[:,None,:]+(end[:,None,:]*t**1.27+normal[:,None,:]*(.45*t-.26*t*t))*length[:,None,None]
    center-=.00048*normal[:,None,:]
    width=side[:,None,:]*(1.04-t**1.5)
    points=np.stack((center-width,center+width),axis=2).reshape(n,8,3).astype('f')
    base=np.arange(n*8).reshape(n,8)[:,:6:2].ravel()
    indices=np.column_stack((base,base+1,base+3,base+2)).astype('i')
    data=bpy.data.meshes.new('Leg wool')
    data.vertices.add(n*8)
    data.vertices.foreach_set('co',points.ravel())
    data.loops.add(indices.size)
    data.loops.foreach_set('vertex_index',indices.ravel())
    data.polygons.add(len(indices))
    data.polygons.foreach_set('loop_start',np.arange(0,indices.size,4,dtype='i'))
    shade=data.attributes.new('strand_shade','FLOAT','POINT')
    tint=rng.uniform(.08,.43,(n,1))+np.repeat(t.ravel(),2)[None,:]*np.where(guard[:,None],.36,.22)
    shade.data.foreach_set('value',tint.astype('f').ravel())
    data.materials.append(guides.active_material)
    data.update()
    obj=bpy.data.objects.new('Ankle wool',data)
    for col in guides.users_collection:
        col.objects.link(obj)
    obj.parent=skin
    source=tri[np.arange(n),bary.argmax(axis=1)]
    groups={}
    for i in np.unique(source):
        groups[i]=[(a.group,round(a.weight*32)/32) for a in mesh.vertices[int(i)].groups if a.weight>.015625]
    buckets={}
    for i,src in enumerate(source):
        for pair in groups[src]:
            buckets.setdefault(pair,[]).append(i)
    for group in skin.vertex_groups:
        obj.vertex_groups.new(name=group.name)
    for (idx,weight),ids in buckets.items():
        vertices=(np.asarray(ids)[:,None]*8+np.arange(8)).ravel()
        obj.vertex_groups[idx].add(vertices.tolist(),weight,'REPLACE')
    arm=obj.modifiers.new('Skin','ARMATURE')
    arm.object=sc.objects['Armature']
    obj.shape_key_add(name='Roots')
    for j,name in enumerate(('Left','Right')):
        motion=obj.shape_key_add(name='Leg lag '+name)
        mask=(roots[:,1]>0)==(j==0)
        target=points.copy()
        target[mask,:,0]+=(np.repeat(t.ravel(),2)**2)[None,:]*length[mask,None]*.44
        motion.data.foreach_set('co',target.ravel())
        motion.slider_min=-1.
        blocks=guides.data.shape_keys.key_blocks
        for f in range(420,sc.frame_end+3):
            src=guides.data.shape_keys.animation_data
            curves=src.action.layers[0].strips[0].channelbag(src.action_slot).fcurves
            motion.value=curves.find(blocks[f'Inertial response {j}'].path_from_id('value')).evaluate(f)
            motion.keyframe_insert('value',frame=f)
    print('ANKLE_GROOM',n,'area',float(area.sum()*5.265**2*.5),flush=True)
    return obj
