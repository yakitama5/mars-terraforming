"""鼻の輪郭を整え、皮膚に刻まれた溝と泥を変形前の座標で固定する。"""
import numpy as np


def treatment(body):
    mesh=body.data
    points=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',points.ravel())
    indices={g.index for g in body.vertex_groups if 'tripo::Head_' in g.name and int(g.name[-1])>=2}
    limb={g.index for g in body.vertex_groups if '_Limb_' in g.name}
    raw=np.zeros((len(points),2),'f')
    for i,vert in enumerate(mesh.vertices):
        for g in vert.groups:
            if g.group in indices:
                raw[i,0]+=g.weight
            if g.group in limb:
                raw[i,1]+=g.weight
    unique,first,index=np.unique(points,axis=0,return_index=True,return_inverse=True)
    index=index.ravel()
    mask=raw[first,0]
    # 上顎から突き出る牙には柔らかい鼻の平滑化を掛けない。
    along=unique[:,0]*.984306+unique[:,1]*.176469
    side=abs(unique[:,1]*.984306-unique[:,0]*.176469-.032)
    mask*=1.-np.clip((along-.34)/.052,0,1)*np.clip((side-.047)/.033,0,1)
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    a,b=index[edges].T
    a,b=np.r_[a,b],np.r_[b,a]
    keep=(a!=b)&(mask[a]>.004)
    a,b=a[keep],b[keep]
    subset,offset=np.unique(a,return_inverse=True)
    count=np.bincount(offset)
    p=unique.astype(float)
    for _ in range(25):
        for j in range(3):
            mean=np.bincount(offset,weights=p[b,j])/count
            p[subset,j]+=.68*mask[subset]*(mean-p[subset,j])
    correction=body.shape_key_add(name='Soft folds',from_mix=False)
    correction.data.foreach_set('co',p[index].astype('f').ravel())
    correction.value=1
    att=mesh.attributes.new('hide_mask','FLOAT','POINT')
    att.data.foreach_set('value',np.maximum(raw[:,0],raw[:,1]*np.clip((.24-points[:,2])*12,0,1)).astype('f'))
    tree=body.active_material.node_tree
    new,link=tree.nodes.new,tree.links.new
    bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    attr=new('ShaderNodeAttribute')
    attr.attribute_name=att.name
    weight=attr.outputs['Fac']
    tc=new('ShaderNodeTexCoord').outputs['Generated']
    scale=new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.6,.82,1.17)
    link(tc,scale.inputs[0])
    coords=scale.outputs[0]
    def scalar(op,x,y):
        n=new('ShaderNodeMath')
        n.operation=op
        for socket,value in zip(n.inputs,[x,y]):
            if isinstance(value,(int,float)):
                socket.default_value=value
            else:
                link(value,socket)
        return n.outputs[0]
    def noise(freq,detail):
        node=new('ShaderNodeTexNoise')
        link(coords,node.inputs[0])
        node.inputs['Scale'].default_value=freq
        node.inputs['Detail'].default_value=detail
        node.inputs['Roughness'].default_value=.68
        return node.outputs['Fac']
    cracks=new('ShaderNodeTexVoronoi')
    cracks.feature='DISTANCE_TO_EDGE'
    cracks.inputs['Scale'].default_value=69
    link(coords,cracks.inputs[0])
    grooves=scalar('SUBTRACT',1.,scalar('MULTIPLY',cracks.outputs[0],12))
    grooves.node.use_clamp=True
    high=noise(313,2)
    mid=noise(54,4)
    coarse=noise(11,3)
    source=scalar('ADD',scalar('MULTIPLY',mid,.66),scalar('MULTIPLY',coarse,.34))
    source=scalar('SUBTRACT',source,scalar('MULTIPLY',grooves,.13))
    ramp=new('ShaderNodeValToRGB')
    link(source,ramp.inputs[0])
    r=ramp.color_ramp
    r.elements[0].position=.23
    r.elements[0].color=(.012,.006,.004,1)
    r.elements[1].position=.79
    r.elements[1].color=(.35,.24,.153,1)
    r.elements.new(.52).color=(.104,.06,.032,1)
    tint=new('ShaderNodeMixRGB')
    link(scalar('MULTIPLY',weight,.82),tint.inputs[0])
    link(bs.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
    link(ramp.outputs['Color'],tint.inputs[2])
    link(tint.outputs[0],bs.inputs['Base Color'])
    for value,dist in [(source,.011),(high,.0016)]:
        bump=new('ShaderNodeBump')
        link(scalar('MULTIPLY',weight,.76),bump.inputs['Strength'])
        bump.inputs['Distance'].default_value=dist
        link(value,bump.inputs['Height'])
        link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
        link(bump.outputs[0],bs.inputs['Normal'])
    print('FOLDS',len(subset),float(np.abs(p-unique).max()),flush=True)


def toes(body):
    """既存の足の皮膚を局所的に押し出して、爪・爪溝・泥が同じ足骨に追随するようにする。"""
    data=body.data
    base=data.shape_keys.key_blocks['Shared ankle surface']
    p=np.empty((len(data.vertices),3),'f')
    base.data.foreach_get('co',p.ravel())
    z=p[:,2]
    coords=p.copy()
    q=np.zeros_like(p)
    # 足ごとの踵から爪の外周までの測定値（変形前）。前足は5枚、後足は4枚。
    from column import SHAPES
    for (cx,cy,*_),(dx,dy,start,num) in zip(SHAPES,[(0.,.004,.38,4),(.004,-.006,.28,5),
                                                 (.002,.002,-.19,4),(.003,0.,-.08,5)]):
        x,y=cx+dx,cy+dy
        v=p[:,:2]-[x,y]
        r=np.linalg.norm(v,axis=1)
        ids=np.flatnonzero((r<.091)&(r>.033)&(z<.058))
        a=np.arctan2(v[ids,1],v[ids,0])-start
        h=z[ids]
        dist=np.full_like(a,10)
        for j in range(num):
            offset=j-(num-1)*.5
            width=.221-.011*abs(offset)
            height=.030-.0021*abs(offset)
            ax=(a-.513*offset-.014*np.sin(290*h+offset))/width
            dy=np.maximum(0,h-.006-.0013*np.cos(8*a))/height
            dist=np.minimum(dist,(np.abs(ax)**2.4+np.abs(dy)**2.1)**.45)
        fall=np.clip((.058-h)/.014,0,1)*np.clip((h-.002)/.006,0,1)
        pad=np.clip((1.12-dist)*2.8,0,1)
        edge=np.exp(-((dist-1.06)*6.5)**2)
        # 皮膚の環状の折れは溝から上へ浅くする。
        pleat=np.sin(481*h+1.2*np.cos(11*a)+.25*np.sin(51*a))
        fold=pleat*np.clip((h-.017)/.021,0,1)*np.clip((dist-1.)*3,0,1)
        # 乾燥した踵では荷重を受けて横に寄る皮膚の畝を残す。
        heel=np.clip((-np.cos(a)+.15)*1.4,0,1)
        radial=(.00165*pad-.0011*edge+(.00048+.00057*heel)*fold)*fall
        coords[ids,:2]+=(radial/r[ids])[:,None]*v[ids]
        q[ids,0]=pad
        q[ids,1]=np.clip(edge+.75*np.maximum(0,-fold)**2,0,1)
        q[ids,2]=np.clip((.051-h)*23,0,1)
    base.data.foreach_set('co',coords.ravel())
    attr=data.attributes.new('keratin','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',q.ravel())
    nt=body.active_material.node_tree
    new,link=nt.nodes.new,nt.links.new
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    a=new('ShaderNodeAttribute')
    a.attribute_name=attr.name
    split=new('ShaderNodeSeparateXYZ')
    link(a.outputs['Vector'],split.inputs[0])
    nail,crease,mud=split.outputs
    xyz=new('ShaderNodeTexCoord').outputs['Generated']
    fractal=new('ShaderNodeTexNoise')
    fractal.inputs['Scale'].default_value=27
    fractal.inputs['Detail'].default_value=5
    fractal.inputs['Roughness'].default_value=.76
    link(xyz,fractal.inputs[0])
    stain=new('ShaderNodeMapRange')
    link(fractal.outputs['Fac'],stain.inputs['Value'])
    stain.inputs['From Min'].default_value=.48
    stain.inputs['From Max'].default_value=.611
    patches=new('ShaderNodeMath')
    patches.operation='MULTIPLY'
    link(mud,patches.inputs[0])
    link(stain.outputs['Result'],patches.inputs[1])
    for trait,surface,value in [(nail,'Base Color',(.069,.038,.018,1)),(nail,'Roughness',(.62,)*4),
           (crease,'Base Color',(.013,.004,.002,1)),(patches.outputs[0],'Base Color',(.031,.013,.004,1)),
           (patches.outputs[0],'Roughness',(.46,)*4)]:
        socket=bs.inputs[surface]
        layer=new('ShaderNodeMixRGB')
        link(trait,layer.inputs[0])
        link(socket.links[0].from_socket,layer.inputs[1])
        layer.inputs[2].default_value=value
        link(layer.outputs[0],socket)
    # 足底は濡れた土と乾燥した皺で褐色に落とし、白い縁取りを作る透過と鏡面を抑える。
    for name,amount in [('Specular IOR Level',.21),('Emission Strength',0.),('Coat Weight',0.)]:
        s=bs.inputs[name]
        mix=new('ShaderNodeMixRGB')
        link(mud,mix.inputs[0])
        if s.is_linked:
            link(s.links[0].from_socket,mix.inputs[1])
        else:
            mix.inputs[1].default_value=(s.default_value,)*4
        mix.inputs[2].default_value=(amount,amount,amount,1.)
        link(mix.outputs[0],s)
    for val,amount in [(nail,.002),(patches.outputs[0],.005)]:
        b=new('ShaderNodeBump')
        b.inputs['Strength'].default_value=.69
        b.inputs['Distance'].default_value=amount
        link(val,b.inputs['Height'])
        link(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
        link(b.outputs[0],bs.inputs['Normal'])
