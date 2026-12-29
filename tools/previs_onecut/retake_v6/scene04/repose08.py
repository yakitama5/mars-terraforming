"""顎を中節で支え、尺を押さえたまま肘支点で筆跡から引き離す。"""
import json
from math import radians
from mathutils import Quaternion,Vector
from candidate import revise,RIG,curves,np,ease
from turnback import ROOT

def fingers(sc):
    b=sc.objects[RIG].pose.bones
    jaw={'PalmControl':(-8.,7.),'Index1':(-8.15,0.),'Index2':(1.,0.),'Index3':(-5.,0.),
         'Thumb1':(7.,-5.3),'Mid1':(-1.6,0.),'Mid2':(-2.,0.)}
    for name,(x,z) in jaw.items():
        def change(t,q):
            weight=1.-ease(t,132,144)
            if weight==0:return
            r=q.to_euler('XYZ')
            r.x+=radians(x*weight)
            r.z+=radians(z*weight)
            if name=='PalmControl':
                r.z+=radians(1.95*(ease(t,131.5,136.)-ease(t,136.,141.)))
            return r.to_quaternion()
        revise(b['L_'+name],name,change)
    for key,on,end in [('Ring',209,245),('Pinky',218,260)]:
        for j in range(3):
            def relax(t,q):
                u=ease(t,on,end)*(1.-ease(t,329.,343.))
                if not u:return
                if key=='Ring':
                    pressure=ease(t,246,283)-ease(t,298,316)
                    release=ease(t,310,328)
                    angle=[-13.95+1.94*pressure+4.*release,-14.-3.8*pressure-4.8*release,-7.42-2.*pressure-3.6*release][j]
                    spread=1.5+.52*pressure-1.1*release
                else:
                    curl=ease(t,260,301)-ease(t,317,332)
                    release=ease(t,314,329)
                    angle=[-14.8-1.4*curl+3.1*release,-19.-5.7*curl-9.8*release,-10.-4.*curl-5.*release][j]
                    spread=8.4+1.35*curl-2.1*release
                r=q.to_euler('XYZ')
                r.x+=(radians(angle)-r.x)*u
                if not j:r.z+=(radians(spread)-r.z)*u
                return r.to_quaternion()
            revise(b['L_'+key+str(j+1)],key,relax)

def turn(t):
    a=3.4*ease(t,311.,332.)+10.75*ease(t,334.,359.)-14.15*ease(t,359.,377.)
    return Quaternion((0,0,1),radians(a))

def uncover(sc):
    # 既に同時刻へ補間済みの肘の軸を使用。紙面の法線のまわりに前腕と尺を回す。
    rows=json.loads((ROOT/'motion07/report.json').read_text())
    frames=[r['f']for r in rows]
    axis=np.array([r['arms']['L_Forearm'][1]for r in rows])
    origin=np.array([r['arms']['L_Forearm'][0]for r in rows])
    def value(t,values):
        i=int(np.searchsorted(frames,t))
        return values[i-1]+(values[i]-values[i-1])*((t-frames[i-1])/(frames[i]-frames[i-1]))
    def move(t,q):
        if not 311<t<377:return
        a=Quaternion(value(t,axis)).normalized()
        return q@a.inverted()@turn(t)@a
    revise(sc.objects[RIG].pose.bones['L_Forearm'],'L_Forearm',move)
    ob=sc.objects['WS_Forma_BrassRuler']
    ob.delta_location*=.99
    print('RULER',ob.rotation_mode,ob.parent.name,list(ob.location),list(ob.delta_location),flush=True)
    revise(ob,'尺',lambda t,q:turn(t)@q if 311<t<377 else None)
    channels=sorted((c for c in curves(ob.animation_data.action) if c.data_path=='location'),key=lambda c:c.array_index)
    print('KEYS',[(c.data_path,len(c.keyframe_points))for c in curves(ob.animation_data.action)],flush=True)
    for point in zip(*(c.keyframe_points for c in channels)):
        t=point[0].co.x
        if not 311<t<377:continue
        p=Vector(tuple(a.co.y for a in point))
        e=Vector(value(t,origin))-ob.delta_location
        d=turn(t)@(p-e)+e
        for a,y in zip(point,d):a.co.y=y
    for c in channels:c.update()
    ob.update_tag()
    edge=next(o for o in ob.children_recursive if o.type=='MESH')
    rel=ob.matrix_world.to_quaternion().inverted().to_matrix()@edge.matrix_world.to_3x3()
    inv=rel.inverted()
    vertices=[rel@v.co for v in edge.data.vertices]
    low=min(p.z for p in vertices)
    cnt=0
    for v,p in zip(edge.data.vertices,vertices):
        if .00035<p.z-low<.00037:
            v.co+=inv@Vector((0.,0.,-.00025))
            cnt+=1
    assert cnt>0
    edge.data.update()
def amend(sc):
    fingers(sc)
    uncover(sc)
