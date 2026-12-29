"""前作の草地・光・土煙を保ち、見えていない地点にだけ株を足す。"""
from rail03 import *
import continuity
from materials import Shader,connect
sys.path.insert(0,str(BASE/"v3"))
import moonlight

def grass_hash(field):
    layers=[]
    for o,base,pts,attrs in field.layers:
        mesh=o.data
        verts=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',verts.ravel())
        values={}
        for name,(key,typ,source)in attrs.items():
            if not len(verts):continue
            a=np.empty((len(verts),source.shape[1]),'f')
            mesh.attributes[name].data.foreach_get(key,a.ravel())
            values[name]=continuity.hash_arrays(a)
        layers.append(dict(name=o.name,matrix_world=[list(r)for r in o.matrix_world],count=len(verts),points=continuity.hash_arrays(verts),
             attributes=values,seed=230+fields.xhash(o.name)))
    return layers

def inherited(sc,field):
    ref=read(PAST/'qa/continuity.json')
    clock(sc,0)
    assert grass_hash(field)==ref['layers']
    assert sc['continue_to']==780 and field.block==7
    graph=bpy.context.evaluated_depsgraph_get()
    owners=list(grip.actors(sc))
    rigs={'animal':sc.objects['Armature'],**{k:r[0]for k,r in zip('ABC',owners)}}
    keyblocks=sc.objects[FUR].data.shape_keys.key_blocks
    rows=[]
    for record in ref['samples']:
        t=record['f']
        if t>758.75:continue
        clock(sc,t-OFFSET)
        err=defaultdict(float)
        def compare(name,a,b):
            err[name]=max(err[name],float(np.max(abs(np.asarray(a)-b))))
        for person,r in rigs.items():
            arm=r.evaluated_get(graph)
            original=record['rigs'][person]
            compare('body',arm.matrix_world,original['matrix_world'])
            for b in arm.pose.bones:compare('bones',arm.matrix_world@b.matrix,original['bones'][b.name])
        for name,(a,s,b,w)in zip('ABC',owners):
            compare('staff',s.matrix_world,record['staff'][name]['matrix_world'])
            compare('staff',w.matrix_world,record['staff'][name]['wood'])
        for key,val in record['fur'].items():compare('fur',keyblocks[key].value,val)
        for name,item in record['grit'].items():
            ob=sc.objects[name]
            assert not ob.hide_render
            compare('grit',ob.matrix_world,item['matrix_world'])
            compare('grit',ob.color[3],item['alpha'])
        for g in bpy.data.node_groups:
            if 'field layer' not in g.name:continue
            v=g.nodes['Value'].outputs[0].default_value
            compare('grass',v,record['grass_time'][g.name]['Value'])
        assert relight.state(sc)==record['lamps']
        rows.append(dict(t=t,count=len(record['grit']),errors=err,lights=c1.fingerprint(relight.state(sc))))
        print('PROGRESS shared',t,dict(err),flush=True)
        assert max(err.values())<1e-5
    clock(sc,0)
    return dict(layers=ref['layers'],samples=rows)

def strike_grass(o,mesh,dist,impact):
    g=next(m.node_group for m in o.modifiers if m.type=='NODES')
    weights=np.clip(1-(dist/.45)**2,0.,1.).astype('f')
    mesh.attributes.new('shaft_press','FLOAT','POINT').data.foreach_set('value',weights)
    attribute=g.nodes.new('GeometryNodeInputNamedAttribute')
    attribute.data_type='FLOAT'
    attribute.inputs['Name'].default_value='shaft_press'
    response=g.nodes.new('ShaderNodeValue').outputs[0]
    for t,v in [(0,0),(.27,.53),(.86,1.),(2,.72),(4,.43),(7,.57),(12,.48)]:
        key(response,impact+t,default_value=v)
    amp=g.nodes.new('ShaderNodeMath')
    amp.operation='MULTIPLY'
    g.links.new(response,amp.inputs[0])
    g.links.new(attribute.outputs['Attribute'],amp.inputs[1])
    for node,channel,op,idx,gain,base in [('GeometryNodeInstanceOnPoints','Scale','MULTIPLY',2,-.64,1.),('FunctionNodeEulerToRotation','Euler','ADD',0,-.54,0.)]:
        socket=next(n for n in g.nodes if n.bl_idname==node).inputs[channel]
        calc=g.nodes.new('ShaderNodeMath')
        calc.operation='MULTIPLY_ADD'
        g.links.new(amp.outputs[0],calc.inputs[0])
        calc.inputs[1].default_value=gain
        calc.inputs[2].default_value=base
        extra=g.nodes.new('ShaderNodeCombineXYZ')
        for c in extra.inputs:c.default_value=base
        g.links.new(calc.outputs[0],extra.inputs[idx])
        add=g.nodes.new('ShaderNodeVectorMath')
        add.operation=op
        g.links.new(socket.links[0].from_socket,add.inputs[0])
        g.links.new(extra.outputs[0],add.inputs[1])
        g.links.new(add.outputs[0],socket)

def foliage(sc,field):
    shot=read(BANK/'impact.json')
    p=np.asarray(shot['point'])
    coords=[]
    for t in range(16,102,4):
        clock(sc,t)
        cam=sc.camera
        m=np.array(cam.matrix_world.inverted())
        coords.append((m,21/cam.data.lens))
    clock(sc,0)
    groups=[]
    first=frame(sc,0)
    proximity=[]
    minima={}
    extra=visible=0
    impact=shot['time']
    for g in bpy.data.node_groups:
        if 'field layer' in g.name:
            curves_by_name={fc.data_path:fc for fc in curves(g.animation_data.action)}
            world_tick=sum(fc.evaluate(impact)for k,fc in curves_by_name.items()if 'Value' in k or 'Continued wind' in k)
            break
    for o,base,pts,attrs in field.layers:
        old=o.data
        mm=np.asarray(o.matrix_world)
        world=pts@mm[:3,:3].T+mm[:3,3]
        keep=np.zeros(len(pts),bool)
        for transform,s in coords:
            q=world@transform[:3,:3].T+transform[:3,3]
            z=-q[:,2]
            keep|=(z>-.5)&(np.abs(q[:,0])<z*s+1.6)&(np.abs(q[:,1])<z*s*.63+1.6)
        verts=np.empty((len(old.vertices),3),'f')
        old.vertices.foreach_get('co',verts.ravel())
        ids={p.tobytes() for p in verts}
        keep&=np.fromiter((x.tobytes() not in ids for x in pts),dtype=bool)
        new_points=np.vstack((verts,pts[keep]))
        size=len(new_points)
        extra+=int(keep.sum())
        covered=projected(first,world[keep])
        visible+=int(((abs(covered[:,0]-640)<640)&(abs(covered[:,1]-360)<360)&((world[keep]-first['position_m'])@-np.asarray(first['camera_world'])[:3,2]>0)).sum())
        new=bpy.data.meshes.new('Passed grasses')
        new.vertices.add(size)
        if size:
            new.vertices.foreach_set('co',new_points.ravel())
            coords_world=new_points@mm[:3,:3].T+mm[:3,3]
            off=coords_world[:,:2]-p[:2]
            # 穂先と、その後ろで倒れ込む柄の低い約1mだけを判定する。
            along=np.asarray(shot['shaft'][:2])
            along/=np.linalg.norm(along)
            u=np.clip(-(off@along),0,.94)
            dist=np.linalg.norm(off+along*u[:,None],axis=1)
            minima[o.name]=float(dist.min())
            hit=dist<.45
            proximity.extend(dist[hit].tolist())
            if hit.any() and 'hoof_contact' not in attrs: strike_grass(o,new,dist,impact)
            for name,(key,typ,a)in attrs.items():
                prior=np.empty((len(verts),a.shape[1]),'f')
                if len(verts):old.attributes[name].data.foreach_get(key,prior.ravel())
                values=np.vstack((prior,a[keep]))
                if name=='hoof_contact':
                    values[hit,0]=world_tick
                    values[hit,1]=.89*np.clip(1-(dist[hit]/.45)**2,0,1)
                    values[hit,2]=np.tanh(off[hit]@np.array([.98,-.16])*12)
                new.attributes.new(name,typ,'POINT').data.foreach_set(key,values.ravel())
        new.update()
        groups.append((o,old,new))
    metrics=dict(original=field.active,extra=extra,new_visible_at_entry=visible,tufts_m=proximity,clock_impact=world_tick,nearest_m=minima)
    print('VERIFIED field',metrics,flush=True)
    assert visible==0
    return groups,metrics

def descend(sc):
    clock(sc,0)
    # 旧作と同じ材質処理。受光リンクは27灯で確定しているため、旧作の集合の再作成を止める。
    original=moonlight.valley_sun
    moonlight.valley_sun=lambda scene:None
    try:moonlight.drop_daylight(sc,OFFSET)
    finally:moonlight.valley_sun=original
    for obj in sc.objects:
        if obj.type!='LIGHT':continue
        base=RECEIVE['lights'][obj.name]
        if not base['energy'] or not base['visible']:continue
        name=obj.name
        rim=any(x in name for x in ('along the coat','raking','fringe across'))
        color=Vector(base['color'])
        strength=base['energy']
        data=obj.data
        data.animation_data_clear()
        for f in [-16,*range(0,89,2)]:
            evening=curve(f,4,26)
            blue=curve(f,32,42)
            target=Vector((1.,.393,.131) if rim else (1.,.556,.292))
            hue=color.lerp(target,evening*.87).lerp(Vector((.48,.679,1.)),blue)
            if rim:floor=.55
            elif 'Dust' in name:floor=.28
            elif 'open shade fill' in name:floor=4.35
            elif 'skylight reflected' in name:floor=.63
            elif 'Cliff' in name or 'sandstone' in name or 'ridge' in name:floor=.13
            elif 'Grass' in name or 'seed' in name or 'grass shadows' in name:floor=.41
            elif 'Savanna' in name:floor=.107
            elif 'Clouds' in name:floor=.015
            else:floor=.31
            dim=curve(f,4,52 if rim else 43)
            gain=1.+dim*(floor-1)
            if 'Savanna' in name or 'Grass' in name:
                gain+=.061*curve(f,18,25)*(1-curve(f,52,24))
            if 'Savanna' in name:
                hue=color.lerp(Vector((1.,.512,.205)),evening).lerp(Vector((.51,.64,1.)),curve(f,51,28))

            if 'open shade fill' in name:
                hue=hue.lerp(Vector((.54,.698,.962)),curve(f,17,17)*.81)
            key(data,OFFSET+f,energy=strength*gain,color=hue)
        for fc in curves(data.animation_data.action):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    trees={m for o in sc.objects if o.name.startswith('Acacia ') and hasattr(o.data,'materials')for m in o.data.materials if m and m.node_tree}
    for mat in trees:
        for node in mat.node_tree.nodes:
            if node.label=='Blue hour on the ridges':
                socket=node.outputs[0]
                for f in (0,3,20,33,47,70):key(socket,f+OFFSET,default_value=curve(f,13,42)*.21)
    clock(sc,0)
    assert relight.state(sc)==RECEIVE['lights']

def valley(sc):
    # 現在の視線側には前作の東尾根用の霧がない。既存の3D谷霧を西側の窪地に追加する。
    original=bpy.data.materials['Savanna • low mist across the far basin']
    material=original.copy()
    material.name='Evening • blue saddle air'
    nt=material.node_tree
    s=Shader(nt)
    fog=next(node for node in nt.nodes if node.type=='PRINCIPLED_VOLUME')
    haze=fog.inputs['Emission Color']
    connect(nt,haze,s.node('RGB').outputs[0])
    haze.links[0].from_socket.default_value=(.205,.356,.583,1.)
    veil=fog.inputs['Emission Strength']
    connect(nt,veil,s.mul(veil.links[0].from_socket,1.78))
    fog.inputs['Color'].default_value=(.44,.576,.79,1.)
    fog.inputs['Anisotropy'].default_value=.16
    direction=axis(-81.5,0)
    right=direction.cross(U).normalized()
    pockets=[]
    for i,(distance,side,x,y,z,depth,tilt) in enumerate([
        (112.,-.34,37.,14.,3.4,.83,-5),(158.,.16,69.,21.,4.1,.97,8),
        (207.,.56,63.,24.,4.8,1.23,-13),(231.,-.56,106.,22.,6.2,1.54,3),
        (346.,-.02,131.,32.,7.5,1.68,11),(402.,.42,111.,47.,10.1,1.37,-5)]):
        p=Vector((45,38,-24))+direction*distance+right*(distance*side)
        p.z+=z*.75-ground(p)
        bpy.ops.mesh.primitive_cube_add(size=2,location=p)
        obj=bpy.context.object
        obj.name=f'Western hollow {i}'
        obj.scale=(x,y,z)
        obj.rotation_euler.z=math.radians(81.5+tilt)
        obj.visible_shadow=False
        obj.data.materials.append(material)
        for f in (0,5,12,19,28,38,50,64,78,94):
            k=curve(f,5,36)*(1-.47*curve(f,49,41))
            key(obj,f+OFFSET,color=(1,1,1,k*depth))
        pockets.append(obj)
    # 低い雲の下を通る斜光をワールドに固定。足元の土には触らない。
    nt=bpy.data.materials['Savanna • dry loam, quartz and dead grass'].node_tree
    s=Shader(nt)
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
    original=out.links[0].from_socket
    pos=s.node('NewGeometry').outputs['Position']
    dist=s.node('CameraData').outputs['View Distance']
    band=s.vec('MULTIPLY',pos,(.055,.017,.074))
    sparse=s.noise(band,.88,4.5,.61,.22)
    shadow=s.range(sparse,.32,.68,.93,.24)
    far=s.range(dist,58.,176.,0.,1.)
    haze=s.range(dist,85.,440.,.018,1.)
    gain=s.value('Last light on the grass',0.)
    for f in (0,5,14,23,30,38,46,60,78,102):key(gain,f+OFFSET,default_value=curve(f,5,38))
    cover=s.mul(gain,s.mul(far,shadow))
    cold=s.mix(haze,(.0027,.0054,.0098),(.024,.044,.074))
    cooled=s.node('Emission',cold,1.).outputs[0]
    cover=s.mul(cover,s.range(dist,48.,121.,.7,1.))
    connect(nt,out,s.node('MixShader',cover,original,cooled).outputs[0])
    return pockets


def extend_wind(sc):
    # S2の実メッシュの風はFCurve末端で定値化。既存曲線を変更せず差分変形だけを足す。
    for i in range(4):
        obj=sc.objects[f'Steppe {i}']
        roots=obj.data.shape_keys
        for j in (0,1):
            shape=roots.key_blocks[f'Wind {j}']
            fc=next(c for c in curves(roots.animation_data.action) if c.data_path==shape.path_from_id('value'))
            original=[fc.evaluate(q/8)for q in range(755*8,757*8)]
            end=int(fc.keyframe_points[-1].co.x)
            phi=math.pi*j/2
            def wind(t):return .7*sin(t*.104+phi)+.24*cos(t*.23-phi)
            def mismatch(shift):
                return max(abs(k.co.y-wind(k.co.x+shift)) for k in list(fc.keyframe_points)[-9:])
            shift=min(range(-64,65),key=mismatch)
            print('PROGRESS phase',i,j,shift,mismatch(shift),flush=True)
            assert mismatch(shift)<1.e-5
            step=max(758,end-8)
            pos=np.empty((len(shape.data),3),'f')
            shape.data.foreach_get('co',pos.ravel())
            diff=obj.shape_key_add(name='Continued gust '+str(j),from_mix=False)
            diff.relative_key=shape.relative_key
            diff.data.foreach_set('co',pos.ravel())
            diff.slider_min,diff.slider_max=-2.,2.
            key(diff,756,value=0.)
            for k in range(step*4,900*4):
                f=k/4
                goal=wind(f+shift)
                key(diff,f,value=(goal-fc.evaluate(f))*curve(f,step,8))
            drive=next(c for c in curves(roots.animation_data.action)if c.data_path==diff.path_from_id('value'))
            for point in drive.keyframe_points:point.interpolation='LINEAR'
            drive.update()
            assert original==[fc.evaluate(q/8)+drive.evaluate(q/8)for q in range(755*8,757*8)]
            print('PROGRESS wind',i,j,end,step,flush=True)
