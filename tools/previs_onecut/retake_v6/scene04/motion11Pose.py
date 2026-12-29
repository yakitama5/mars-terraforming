"""頸を先に起こす。定規は示指で押さえ、尺送りでは中指と親指を順に緩める。"""
from candidate import RIG,BODY,revise,ease,radians,curves,Quaternion
from motion10Pose import adjust as base
def adjust(sc):
    tracks=base(sc)
    b=sc.objects[RIG].pose.bones
    def neck(t,q):
        w=ease(t,129.75,135.4)-ease(t,135.4,141.)
        if w:return q@Quaternion((0,0,1),radians(5.8*w))
    def head(t,q):
        w=ease(t,129.75,135.4)-ease(t,135.4,141.)
        down=ease(t,132.,144.)-ease(t,149.,176.)
        if w or down:return q@Quaternion((0,0,1),radians(-4.4*w-14.2*down))
    revise(b['Neck'],'Neck',neck)
    revise(b['Head'],'Head',head)
    for finger in ('Index','Mid','Thumb'):
        for i in range(3):
            def press(t,q):
                def pulse(a,b,c,d):return ease(t,a,b)-ease(t,c,d)
                if finger=='Index':
                    amount=(1.49,-3.9,2.6)[i]*(.66*pulse(258,275,284,301)+pulse(296,313,322,337))
                elif finger=='Mid':
                    amount=(1.06,-2.93,2.0)[i]*pulse(265,281,295,308)
                    amount+=(-.5,3.8,1.4)[i]*pulse(309.3,319,322,339)
                else:
                    amount=(-1.72,-2.4,2.85)[i]*pulse(267+i,286+i,294+i,309+i)
                    amount+=(2.05,3.15,-4.2)[i]*pulse(312+i*.5,322+i,325+i,341+i)
                if amount:
                    r=q.to_euler('XYZ')
                    r.x+=radians(amount)
                    return r.to_quaternion()
            k='L_'+finger+str(i+1)
            revise(b[k],k,press)
    eyes(sc,tracks)
    return tracks

# 虹彩は支給の8K顔地図上にある。眼裂の傾きも黒目の初期位置も左右で異なる。
# 座標は目尻方向のUV横半径と、下向き縦半径を単位とする。
TARGET=((-0.315,.535),(-.103,.52))
def eyes(sc,tracks):
    from math import cos,sin
    tree=sc.objects[BODY].active_material.node_tree
    focus=tree.nodes.new('ShaderNodeValue')
    focus.label='S04_Near'
    v=focus.outputs[0]
    for f in range(129,171):
        v.default_value=ease(f,130.,137.)-ease(f,151.,169.)
        v.keyframe_insert('default_value',frame=f)
    action=tree.animation_data.action
    fc,=[c for c in curves(action)if c.data_path==v.path_from_id('default_value')]
    for p in fc.keyframe_points:p.interpolation='LINEAR'
    fc.update()
    tracks[focus.label]=fc
    for m in sc.objects[BODY].data.materials:
        if not m or not m.node_tree or not m.node_tree.animation_data:continue
        mt=m.node_tree
        lid={n.outputs[0].path_from_id('default_value')for n in mt.nodes if 'Lid'in n.label}
        if not lid:continue
        for c in curves(mt.animation_data.action):
            if c.data_path not in lid:continue
            for p in c.keyframe_points:
                t=p.co.x
                w=ease(t,132,141)-ease(t,151,167)
                if w:p.co.y+=.392*w*(1-p.co.y)
            c.update()
        mt.animation_data.action.update_tag()
    def incoming(n,i=0):return n.inputs[i].links[0].from_node
    def vec(op,a,b):
        n=tree.nodes.new('ShaderNodeVectorMath')
        n.operation=op
        if isinstance(a,tuple):n.inputs[0].default_value=a
        else:tree.links.new(a,n.inputs[0])
        tree.links.new(b,n.inputs['Scale' if op=='SCALE' else 1])
        return n.outputs[0]
    warps=[n for n in tree.nodes if n.type=='VECT_MATH' and n.operation=='SCALE' and n.inputs[0].is_linked and incoming(n).type=='COMBXYZ' and incoming(n).inputs[1].is_linked and incoming(incoming(n),1).type=='MATH' and incoming(incoming(n),1).inputs[0].is_linked and incoming(incoming(incoming(n),1)).label=='S04_GazeY']
    assert len(warps)==2,len(warps)
    for n,(dx,dy),a in zip(warps,TARGET,(18,-20)):
        uv,=[link.to_socket for link in n.outputs[0].links]
        edge=incoming(incoming(n,'Scale'),1)
        assert edge.type=='MAP_RANGE'
        rad=edge.inputs['Value'].links[0].from_socket
        # 半径1.12で変位・勾配とも0、最大傾きは1.5/1.12。写像の反転を防ぐ。
        m=tree.nodes.new('ShaderNodeMapRange')
        m.interpolation_type='SMOOTHSTEP'
        m.inputs[2].default_value=1.12
        m.inputs[3].default_value=1.
        m.inputs[4].default_value=0.
        tree.links.new(rad,m.inputs[0])
        c,s=cos(radians(a)),sin(radians(a))
        shift=vec('SCALE',(.0072*dx*c-.0036*dy*s,.0072*dx*s+.0036*dy*c,0.),m.outputs[0])
        old=n.outputs[0]
        result=vec('ADD',old,vec('SCALE',vec('SUBTRACT',shift,old),v))
        tree.links.new(result,uv)
    action.update_tag()
