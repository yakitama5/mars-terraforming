"""打鍵前に原板のポーズを計測し、同じ骨・同じ鉛筆に対する修正候補を検証する。"""
import json
from math import radians
import bpy
import numpy as np
from mathutils import Quaternion,Vector
from basis04 import HAND,read
from designer_source import RIG,BODY
from retime import curves
from rehearsal import pivot,corrections,ease

def revise(owner,name,fn):
    path=owner.path_from_id('rotation_quaternion')
    channels=sorted((fc for fc in curves(owner.id_data.animation_data.action) if fc.data_path==path),key=lambda x:x.array_index)
    if not channels:
        print('TEST constant',name,flush=True)
        return
    assert len(channels)==4
    n=len(channels[0].keyframe_points)
    pts=np.empty((4,n,2),'f')
    for a,c in zip(pts,channels):
        c.keyframe_points.foreach_get('co',a.ravel())
    for i,t in enumerate(pts[0,:,0]):
        t=float(t)
        if t<0 or t>430:continue
        q=Quaternion(pts[:,i,1])
        result=fn(t,q)
        if result is None:continue
        if result.dot(q)<0:result.negate()
        pts[:,i,1]=tuple(result.normalized())
    for a,c in zip(pts,channels):
        c.keyframe_points.foreach_set('co',a.ravel())
        c.update()
    owner.id_data.animation_data.action.update_tag()

def key_pose(sc):
    rig=sc.objects[RIG]
    bones=rig.pose.bones
    with (HAND/'complete.jsonl').open() as log:
        table={r['f']:r for r in map(json.loads,log)if 0<=r['f']<=430}
    delta={f:corrections(f)for f in table}
    for key in corrections(120):
        def finger(f,q):
            d=delta[f][key]
            if not d:return None
            a=q.to_euler('XYZ')
            a.x+=radians(d)
            return a.to_quaternion()
        revise(bones[key],key,finger)
    def lean(f):
        tip=Vector(table[f]['tip'])
        c=Vector(table[f]['arms']['R_Clavicle'][0])
        times=[248,256,264,268,270,272,273,274,276,278,280,282,283,284,285,286,287,288,290,293,296,299,302,304,306,307.5,310,315,320]
        angles=[0.,.41,1.53,1.95,1.4,.84,.77,.84,1.33,1.57,1.65,1.73,1.76,1.72,1.88,1.97,1.81,1.61,1.32,1.08,.95,.93,.94,.9,.77,.72,.58,.24,0.]
        i=max(0,min(len(times)-2,int(np.searchsorted(times,f))-1))
        def slope(j):
            if not 0<j<len(times)-1:return 0.
            a,b,c=angles[j-1:j+2]
            if (b-a)*(c-b)<=0:return 0.
            return 2./((times[j]-times[j-1])/(b-a)+(times[j+1]-times[j])/(c-b))
        span=times[i+1]-times[i]
        x=min(1.,max(0.,(f-times[i])/span))
        a=angles[i]+(angles[i+1]-angles[i])*x*x*(3.-2.*x)+span*x*(1.-x)*((1.-x)*slope(i)-x*slope(i+1))
        return Quaternion((tip-c).normalized(),radians(a))
    def clavicle(t,q):
        if not 248<t<320:return None
        axis=Quaternion(table[t]['arms']['R_Clavicle'][1])
        return q@axis.inverted()@lean(t)@axis
    revise(bones['R_Clavicle'],'R_Clavicle',clavicle)
    def motion(f):
        r=table[f]
        shoulder,elbow=[Vector(r['arms'][k][0]) for k in ('R_Upperarm','R_Forearm')]
        tip=Vector(r['tip'])
        spin=Quaternion((tip-shoulder).normalized(),radians(pivot(f)))
        # 短い位置合わせでは肘と芯を動かさずに前腕を返す。
        arc=1.14*ease(f,213,231)-1.86*ease(f,240,267)+1.44*ease(f,268,301)-.72*ease(f,308,324)
        pronation=Quaternion((tip-elbow).normalized(),radians(arc))
        return spin,pronation
    for key in ('R_Upperarm','R_Forearm'):
        def arm(t,q):
            if not 205<t<370:return None
            d=motion(t)[0 if key=='R_Upperarm'else 1]
            axis=Quaternion(table[t]['arms'][key][1])
            return q@axis.inverted()@d@axis
        revise(bones[key],key,arm)
    def marker(t,q):
        if not 205<t<370:return None
        s,d=motion(t)
        return lean(t)@s@d@q
    revise(sc.objects['Pencil socket'],'Pencil socket',marker)
    # 視線の切り替わりに続いて頸部がわずかに沈み、離紙を見届けてから戻る。
    def head(t,q):
        u=.93*(ease(t,214,246)-ease(t,313,337))
        v=-1.62*(ease(t,275,310)-ease(t,320,351))
        if not (u or v):return None
        return q@Quaternion((1.,0.,0.),radians(u))@Quaternion((0.,1.,0.),radians(v))
    revise(bones['Head'],'Head',head)
    # 65mmの離紙を5フレームから16.5へ。手・肩・芯・定規を同じ時間で動かす。
    done=set()
    for ob in (rig,rig.parent,sc.objects['Pencil socket'],sc.objects['WS_Forma_BrassRuler']):
        if not ob or not ob.animation_data or not ob.animation_data.action:continue
        action=ob.animation_data.action
        if action in done:continue
        done.add(action)
        for fc in curves(action):
            n=len(fc.keyframe_points)
            if n<2:continue
            points=np.empty((n,2),'f')
            fc.keyframe_points.foreach_get('co',points.ravel())
            times=points[:,0]
            if not np.any((times>307.5)&(times<362.)):continue
            t=np.clip((times-312.5)/49.5,0.,1.)
            delay=11.5*np.clip((times-307.5)/5.,0.,1.)*(1.-t*t*(3.-2.*t))
            points[:,0]+=delay
            fc.keyframe_points.foreach_set('co',points.ravel())
            fc.update()
        action.update_tag()
    # 離紙中の接触を失う順に巻いた指をほどく。伸びに伴い指間が開く。
    for side,name,start,finish,bends,spread in [
        ('R','Ring',308.8,319.,(-3.7,-8.7,-4.8),-.83),
        ('R','Pinky',311.2,323.,(-5.3,-11.2,-6.4),-2.45),
        ('L','Ring',254.,296.,(1.13,1.61,1.3),.58),
        ('L','Pinky',267.,309.,(2.25,3.48,1.63),1.77)]:
        for i,bend in enumerate(bends):
            key=side+'_'+name+str(i+1)
            def loosen(f,q):
                j=i*.41
                amount=ease(f,start+j,finish+j)*(1.-ease(f,326.+j,362.+j))
                if not amount:return None
                r=q.to_euler('XYZ')
                r.x+=radians(bend*amount)
                if not i:r.z+=radians(spread*amount)
                return r.to_quaternion()
            revise(bones[key],key,loosen)
    print('VERIFIED gesture rows' ,len(table),flush=True)

def roll(sc):
    """袖口の布と皮膚の回内を分離。新しい補助骨は肘から手根への振りだけに従う。"""
    rig=sc.objects[RIG]
    ob=sc.objects[BODY]
    layer=bpy.context.view_layer
    layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    edit=rig.data.edit_bones
    fore=edit['R_Forearm']
    helper=edit.new('R_ForearmCloth')
    helper.parent=fore.parent
    helper.head=fore.head
    helper.tail=fore.tail
    helper.roll=fore.roll
    bpy.ops.object.mode_set(mode='OBJECT')
    bone=rig.pose.bones['R_ForearmCloth']
    follow=bone.constraints.new('DAMPED_TRACK')
    follow.target=rig
    follow.subtarget='R_Hand'
    follow.track_axis='TRACK_Y'
    names=[g.name for g in ob.vertex_groups]
    adj=[[]for v in ob.data.vertices]
    for e in ob.data.edges:
        i,j=e.vertices
        adj[i].append(j)
        adj[j].append(i)
    skin={v.index for v in ob.data.vertices if any(names[g.group]=='R_Index2'for g in v.groups)}
    queue=list(skin)
    while queue:
        i=queue.pop()
        for j in adj[i]:
            if j in skin:continue
            skin.add(j)
            queue.append(j)
    orig=ob.vertex_groups['R_Forearm']
    cloth=ob.vertex_groups.new(name=bone.name)
    for v in ob.data.vertices:
        if v.index in skin:continue
        w=sum(g.weight for g in v.groups if g.group==orig.index)
        if w<.0001:continue
        cloth.add([v.index],w*.92,'REPLACE')
        orig.add([v.index],w*.08,'REPLACE')
    relax=ob.modifiers.new('Bias cut','CORRECTIVE_SMOOTH')
    relax.vertex_group=cloth.name
    relax.factor=.48
    relax.iterations=5
    relax.smooth_type='LENGTH_WEIGHTED'
    relax.use_only_smooth=True
    ob.modifiers.move(len(ob.modifiers)-1,1)
    layer.update()
    bearing(sc)
    print('VERIFIED cloth',len(skin),follow.is_valid,flush=True)

def bearing(sc):
    """顔に当たる指腹は中心側が潰れて周囲の皮膚が少し張る。両指にのみ適用。"""
    body=sc.objects[BODY]
    scale=float(body.matrix_world.to_scale()[0])
    labels=[g.name for g in body.vertex_groups]
    material=[labels[max(v.groups,key=lambda g:g.weight).group]if v.groups else ''for v in body.data.vertices]
    modifier=body.modifiers.new('Thumb and index • contact','NODES')
    tree=modifier.node_group=bpy.data.node_groups.new('Skin pads','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    add=tree.nodes.new
    def connect(n,k,v):
        if hasattr(v,'is_output'):tree.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    def mask(name,match):
        attr=body.data.attributes.new(name,'FLOAT','POINT')
        attr.data.foreach_set('value',np.array([match(key)for key in material],'f'))
        n=add('GeometryNodeInputNamedAttribute')
        n.data_type='FLOAT'
        n.inputs['Name'].default_value=attr.name
        return n.outputs['Attribute']
    def math(op,a,b):
        n=add('ShaderNodeMath')
        n.operation=op
        connect(n,0,a)
        connect(n,1,b)
        return n.outputs[0]
    face=mask('jawline',lambda key:key in ('Head','Neck'))
    pad=mask('skin support',lambda key:key.startswith(('L_Thumb','L_Index')))
    source=add('NodeGroupInput').outputs['Geometry']
    part=add('GeometryNodeSeparateGeometry')
    part.domain='FACE'
    connect(part,'Geometry',source)
    connect(part,'Selection',math('GREATER_THAN',face,.64))
    close=add('GeometryNodeProximity')
    close.target_element='FACES'
    connect(close,0,part.outputs['Selection'])
    delta=add('ShaderNodeVectorMath')
    delta.operation='SUBTRACT'
    connect(delta,0,close.outputs['Position'])
    connect(delta,1,add('GeometryNodeInputPosition').outputs[0])
    dist=close.outputs['Distance']
    smooth=add('ShaderNodeMapRange')
    smooth.interpolation_type='SMOOTHERSTEP'
    smooth.clamp=True
    for index,val in enumerate([dist,.00064/scale,.00351/scale,.77,0.]):connect(smooth,index,val)
    factor=math('MULTIPLY',smooth.outputs[0],math('MAXIMUM',0.,math('SUBTRACT',1.,math('DIVIDE',.00014/scale,dist))))
    out=add('ShaderNodeVectorMath')
    out.operation='SCALE'
    connect(out,0,delta.outputs[0])
    connect(out,'Scale',factor)
    move=add('GeometryNodeSetPosition')
    connect(move,'Geometry',source)
    connect(move,'Selection',math('GREATER_THAN',pad,.57))
    connect(move,'Offset',out.outputs[0])
    connect(add('NodeGroupOutput'),'Geometry',move.outputs[0])
    bpy.context.view_layer.update()
