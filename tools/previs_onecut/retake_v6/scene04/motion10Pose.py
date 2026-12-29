"""閉瞼中の視線移動、頸の引き、顎を離してからの会釈、紙を離す指。"""
from candidate import RIG,BODY,revise,ease,radians,curves,Quaternion
def adjust(sc):
    b=sc.objects[RIG].pose.bones
    def nod(t,q):
        if 132.<t<163.:
            free=ease(t,132.,140.)-ease(t,142.,155.)
            down=ease(t,137.,153.)-ease(t,153.,163.)
            return q@Quaternion((0,0,1),radians(-3.2*down+1.3*free))@Quaternion((0,1,0),radians(2.8*free+3.1*down))
    def withdraw(t,q):
        if 128.75<t<160.:
            pull=ease(t,128.75,140.)-ease(t,141.,158.)
            return q@Quaternion((0,0,1),radians(3.65*pull))
    revise(b['Neck'],'Neck',withdraw)
    revise(b['Head'],'Head',nod)
    for key,a in [('Pinky',[-.6,-4.85,-5.5]),('Ring',[-.45,-1.9,-2.4])]:
        for i,amp in enumerate(a):
            def lag(t,q):
                if 307.5<t<323.:
                    r=q.to_euler('XYZ')
                    t0=307.5+i*.10
                    r.x+=radians(amp*(ease(t,t0,t0+6.1)-ease(t,314.,323.)))
                    return r.to_quaternion()
            name='R_'+key+str(i+1)
            revise(b[name],name,lag)
    for key,angle in [('Index1',.83),('Index2',-1.68),('Index3',-.54),('Thumb3',-.42)]:
        name='R_'+key
        def express(t,q):
            dt=.7 if key.startswith('Thumb')else 0.
            amount=ease(t,303.2+dt,308.+dt)-ease(t,309.5+dt,317.+dt)
            if not amount:return
            r=q.to_euler('XYZ')
            r.x+=radians(angle*amount)
            return r.to_quaternion()
        revise(b[name],name,express)
    # 同じ芯先を中心に、示指を緩めて親指で軸を受け直す。
    def lift(t,q):
        w=ease(t,304.1,309.3)-ease(t,310.2,316.8)
        if not w:return
        return q@Quaternion((0,1,0),radians(-.148*w))@Quaternion((1,0,0),radians(-.098*w))
    revise(sc.objects['Pencil socket'],'Pencil socket',lift)
    tree=sc.objects[BODY].active_material.node_tree
    sockets={n.outputs[0].path_from_id('default_value'):n.label for n in tree.nodes if n.label in ['S04_GazeX','S04_GazeY','S04_Lid']}
    tracks={sockets[c.data_path]:c for c in curves(tree.animation_data.action) if c.data_path in sockets}
    for k in ('S04_GazeX','S04_GazeY'):
        fc=tracks[k]
        values=[(p,fc.evaluate(p.co.x+4.))for p in fc.keyframe_points if 124<=p.co.x<=143]
        for p,v in values:p.co.y=v
        fc.update()
    tree.animation_data.action.update_tag()
    return tracks
