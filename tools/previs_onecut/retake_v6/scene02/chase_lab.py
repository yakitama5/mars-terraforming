"""旧画角と候補の同じ形状で先行走者の輪郭に手がかからないか測定。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from settle import BASE
from timing import source
from mathutils import Vector,Quaternion
from runners import R,D,U
import grip,numpy as np,math
from footing import world,get_xyz
import lash
from throw import world as joint
sc=c.bpy.context.scene
(a,_,leader,_),(b,staff,hero,_),_rest=list(grip.actors(sc))
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in [hero,leader]:o.hide_viewport=True
graph=c.bpy.context.evaluated_depsgraph_get()
curve=c.lens.Lens(c.shot_path.CHASE)
old={r['frame']:r for r in c.read(BASE/'cast01/trajectory.json')['rows']}
record=[]
for n in range(688,696):
    t=source(n)
    sc.frame_set(int(t),subframe=t%1)
    hand=joint(b,'R_Hand')
    shoulder=joint(b,'R_Upperarm')
    def sample(ob):
        obj=ob.evaluated_get(graph)
        return world(get_xyz(obj.data.vertices),obj)
    h=sample(hero)
    h=h[np.linalg.norm(h-hand,axis=1)<.14]
    g=sample(leader)
    base=curve(t)
    for scale in [0,.7,1.,1.3,1.6]:
        angle=lash.smooth(t,720.625,3.5)*(1-lash.smooth(t,724.125,4.875)) if scale else 0
        swing=Quaternion(D.cross(-U),math.radians(14*angle))
        points=np.array(shoulder)+(h-np.array(shoulder))@np.array(swing.to_matrix()).T
        center=shoulder+swing@(hand-shoulder)
        new=base+(lash.lens(base,t)-base)*scale
        before=old[n]
        cam=Vector(before['position'])+float(new[0]-base[0])*R+float(new[1]-base[1])*D
        cam=c.shot_path.point(cam.x,cam.y,base[2])
        q=Quaternion(U,math.radians(base[3]-new[3]))@Quaternion(before['quaternion'])
        def project(vertices):
            p=(vertices-np.array(cam))@np.asarray(q.to_matrix())
            return np.array([427,240])+p[:,:2]/(-p[:,2:])*854*new[5]/36*np.array([1,-1])
        p=project(points)
        l=project(g)
        x,y=project(np.array([center]))[0]
        mask=(l[:,1]>=p[:,1].min())&(l[:,1]<=p[:,1].max())
        sep=l[mask,0].min()-p[:,0].max() if mask.any() else None
        record.append(dict(frame=n,scale=scale,x=x,y=y,gap=sep,left=p.min(axis=0).tolist(),right=p.max(axis=0).tolist()))
        if scale in (0,1.,1.6):print(n,scale,round(x),round(y),round(sep,1)if sep is not None else '-')
c.write(BASE/'wrist01/chase.json',record)
