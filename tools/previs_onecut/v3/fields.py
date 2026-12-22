"""草株をインスタンス化する前に、カメラ空間でセルを絞る。"""
import bpy
import numpy as np


def scene_time(recovery):
    """草の倒伏、風の位相も撮影用に引き直した時間を使う。"""
    for group in bpy.data.node_groups:
        if 'field layer' not in group.name:
            continue
        clocks=[n for n in group.nodes if n.bl_idname=='GeometryNodeInputSceneTime']
        if not clocks:
            continue
        src=group.nodes.new('ShaderNodeValue').outputs[0]
        for t,v in recovery:
            src.default_value=v
            src.keyframe_insert('default_value',frame=t)
        for n in clocks:
            for edge in list(n.outputs['Frame'].links):
                group.links.new(src,edge.to_socket)
            if not n.outputs['Seconds'].links:
                group.nodes.remove(n)


class Fields:
    def __init__(self,scene):
        self.layers=[]
        self.block=None
        if not scene.get('sward_prepared'):
            far_sward(scene)
            scene['sward_prepared']=True
        for obj in scene.objects:
            if obj.type!='MESH' or 'tuft_size' not in obj.data.attributes:
                continue
            mesh=obj.data
            pts=np.empty((len(mesh.vertices),3),'f')
            mesh.vertices.foreach_get('co',pts.ravel())
            attrs={}
            for attr in mesh.attributes:
                if attr.name in ('tuft_size','tuft_anim','hoof_contact','meadow_recovery'):
                    scalar=attr.data_type=='FLOAT'
                    key='value' if scalar else 'vector'
                    values=np.empty((len(pts),1 if scalar else 3),'f')
                    attr.data.foreach_get(key,values.ravel())
                    attrs[attr.name]=(key,attr.data_type,values)
            if obj.name.endswith('layer 1'):
                pts=extend_margin(pts,attrs,obj.name)
            if obj.name.endswith('layer 0'):
                x,y,_=pts.T
                # 着地の直前までは元の穂を見せる。足縁〜レンズの間の茎が圧力で外へ倒れる。
                along=.594*(x-.415)+.804*(y-.485)
                across=.804*(x-.415)-.594*(y-.485)
                u=np.clip((1.23-((along+.25)/.68)**2-(across/.53)**2)*1.55,0,1)
                contact=attrs['hoof_contact'][2]
                hit=(u>0)&(u>=contact[:,1])
                contact[hit,0]=451.92
                contact[hit,1]=u[hit]
                contact[hit,2]=np.tanh(9*across[hit])
            # 近景の種と根は保持。遠くで重なり合う草は固定座標のまま株の幅で補う。
            # 撮影の途中で間引き率を切り替えない。
            d=np.linalg.norm(pts[:,:2],axis=1)
            spread=np.clip((d-43.)/145.,0.,1.)
            rate=1/(1+spread*(3.+4.*spread))
            mask=np.random.default_rng(230+xhash(obj.name)).random(len(pts))<rate
            pts=pts[mask]
            for name,(key,typ,values) in attrs.items():
                vals=values[mask]
                if name=='tuft_size':
                    # 植物は横風で回転するので、幅の拡大だけでも穂先が高くなる。
                    d0=d[mask]
                    border=np.clip((d0-39)/61,0,1)
                    bound=1.63-.31*border
                    vals[:,:2]=np.minimum(vals[:,:2],bound[:,None])
                    vals[:,2]=np.minimum(vals[:,2],1.34-.21*border)
                attrs[name]=(key,typ,vals)
            self.layers.append((obj,mesh,pts,attrs))

    def update(self,sc,f):
        block=0 if f<250 else 1 if f<306 else 2 if f<354 else 3 if f<551 else 4 if f<620 else 5 if f<665 else 6
        if f>722 and sc.get('continue_to'):
            block=7
        if block==self.block:
            return
        self.block=block
        span=[(),range(245,314,4),range(296,362,4),range(345,566,15),range(541,631,6),range(614,671,4),range(659,722,4),range(712,int(sc.get('continue_to',718))+3,6)][block]
        views=[]
        for t in span:
            sc.frame_set(t)
            cam=sc.camera
            # 下降中は草原の親も動く。撮影時刻ごとに地形の座標へ視錐台を戻す。
            to_eye=cam.matrix_world.inverted()
            views.append(([np.asarray(to_eye@layer[0].matrix_world,dtype='f') for layer in self.layers],22/cam.data.lens))
        sc.frame_set(f)
        total=0
        for idx,(ob,base,pts,attrs) in enumerate(self.layers):
            keep=np.zeros(len(pts),dtype=bool)
            for matrices,s in views:
                m=matrices[idx]
                q=pts @ m[:3,:3].T + m[:3,3]
                z=-q[:,2]
                keep|=(z>-2.)&(np.abs(q[:,0])<z*s+2.1)&(np.abs(q[:,1])<z*s*.65+2.1)
            mesh=bpy.data.meshes.new('Active tufts')
            n=int(keep.sum())
            total+=n
            mesh.vertices.add(n)
            if n:
                mesh.vertices.foreach_set('co',pts[keep].ravel())
                for name,(key,typ,values) in attrs.items():
                    target=mesh.attributes.new(name,typ,'POINT')
                    target.data.foreach_set(key,values[keep].ravel())
            mesh.update()
            prev=ob.data
            ob.data=mesh
            if prev!=base and not prev.users:
                bpy.data.meshes.remove(prev)
        self.active=total
        print('FIELD',block,total,flush=True)


def xhash(name):
    import zlib
    return zlib.crc32(name.encode('utf8'))


def inspect_layers(sc):
    """奥行きの境目と影を区別するため、草だけを層番号ごとに識別色で表示。"""
    colors=[(.9,.02,.02,1),(.02,.9,.08,1),(.01,.02,1,1),(1,.8,.01,1),(.9,.01,.8,1),(.01,.8,.9,1)]
    for o in sc.objects:
        if 'template L' not in o.name:
            continue
        i=int(o.name[-1])
        m=bpy.data.materials.new('Layer '+str(i))
        m.use_nodes=True
        e=m.node_tree.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value=colors[i]
        m.node_tree.links.new(e.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
        m.cycles.emission_sampling='NONE'
        for j in range(len(o.data.materials)):
            o.data.materials[j]=m


def extend_margin(pts,attrs,name):
    # 第1層の矩形と東斜面の間を、斜めに入り組んだ密度勾配でつなぐ。
    from v4.s02_terrain import stage,height
    rng=np.random.default_rng(986+xhash(name))
    x,y=rng.uniform((31,-43),(132,72),(12700,2)).T
    fade=np.clip((121-x+9*np.sin(y*.29))/37,0,1)
    keep=rng.random(len(x))<fade*np.clip((x-30)/9,0,1)
    add=np.array([stage(a,b,height(a,b)-.009) for a,b in zip(x[keep],y[keep])],dtype='f')
    sample=rng.integers(len(pts),size=len(add))
    for k,(key,typ,values) in attrs.items():
        extra=values[sample].copy()
        if k=='tuft_size':
            extra[:,:2]*=1.36
            extra[:,2]=rng.uniform(.57,1.42,len(add))*(1+.22*np.sin(y[keep]*.27+x[keep]*.24))
        elif k=='meadow_recovery':
            extra[:]=0
        attrs[k]=(key,typ,np.concatenate([values,extra]))
    return np.concatenate([pts,add])


def far_sward(scene):
    # 光線の交点が奥の谷へ切り替わる稜線。中遠景の地肌を穂の粗密と同じ色域で覆う。
    nt=bpy.data.materials['Savanna • dry loam, quartz and dead grass'].node_tree
    new,link=nt.nodes.new,nt.links.new
    pos=new('ShaderNodeNewGeometry').outputs['Position']
    length=new('ShaderNodeVectorMath')
    length.operation='LENGTH'
    link(pos,length.inputs[0])
    ramp=new('ShaderNodeMapRange')
    ramp.interpolation_type='SMOOTHERSTEP'
    ramp.inputs['From Min'].default_value=39
    ramp.inputs['From Max'].default_value=85
    link(length.outputs['Value'],ramp.inputs['Value'])
    noise=new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=.36
    noise.inputs['Detail'].default_value=5.
    noise.inputs['Roughness'].default_value=.77
    link(pos,noise.inputs[0])
    palette=new('ShaderNodeValToRGB')
    link(noise.outputs['Fac'],palette.inputs[0])
    r=palette.color_ramp
    r.elements[0].position=.25
    r.elements[0].color=(.153,.106,.038,1)
    r.elements[1].position=.76
    r.elements[1].color=(.53,.399,.155,1)
    ground=new('ShaderNodeBsdfDiffuse')
    link(palette.outputs[0],ground.inputs[0])
    ground.inputs['Roughness'].default_value=.82
    stem=new('ShaderNodeEmission')
    link(palette.outputs[0],stem.inputs[0])
    stem.inputs[1].default_value=.59
    add=new('ShaderNodeAddShader')
    link(ground.outputs[0],add.inputs[0])
    link(stem.outputs[0],add.inputs[1])
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
    mix=new('ShaderNodeMixShader')
    link(ramp.outputs['Result'],mix.inputs[0])
    link(out.links[0].from_socket,mix.inputs[1])
    link(add.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out)
