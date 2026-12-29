import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tissue04 import *
from mathutils import Euler,Matrix
from math import cos,sin,pi,radians,degrees
from flight import curve
DIGITS=('Index','Mid','Ring','Pinky','Thumb')
def rot(*args):
    return Euler(tuple(map(radians,args)),'XYZ').to_quaternion()
def axes(side,tilt=0,twist=0,yaw=0):
    # 右手長軸は左、掌は下。左手の屈曲は局所 -X。
    return rot(0,0,yaw)@rot(0,0,90)@rot(0,180 if side=='R'else 0,0)@rot(tilt,twist,0)
def numeric(m):
    return np.array(m,dtype=float)
def move(v,m):
    m=np.array(m)
    return v@m[:3,:3].T+m[:3,3]
def aim(axis,roll=0):
    z=Vector(axis).normalized()
    x=Vector((0,0,1)).cross(z).normalized()
    return Matrix((x,z.cross(x),z)).transposed().to_quaternion()@rot(0,0,roll)
def apply(obj,a):
    obj.rotation_quaternion=rot(*a)
class Pads:
    def __init__(self,sc):
        self.sc=sc
        self.arm=arm=sc.objects[RIG]
        self.b=arm.pose.bones
        self.o=obj=sc.objects[BODY]
        self.old=Pose(sc,arm,270)
        self.pre=Pose(sc,arm,115)
        sc.frame_set(270)
        arm.animation_data_clear()
        arm.parent.animation_data_clear()
        self.local={}
        for b in self.b:
            k=b.name
            self.local[k]=(b.parent.bone.matrix_local.inverted()@b.bone.matrix_local).to_quaternion() if b.parent else b.bone.matrix_local.to_quaternion()
        self.mesh=skin=Skin(sc)
        self.shell=next(o for o in sc.objects[PENCIL].children_recursive if o.type=='MESH')
        self.graph=skin.dg
        self.pen=coords(self.shell.data,Matrix.Identity(4))
        self.pen_tri=faces(self.shell.data)
        m=obj.evaluated_get(self.graph).data
        names=[g.name for g in obj.vertex_groups]
        labels=self.labels=np.array([names[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in m.vertices])
        self.tri=tri=faces(m)
        self.regions=skin.regions
        for side in 'LR':
            for digit in DIGITS:
                group=side+'_'+digit
                for j in ('','1','2','3'):
                    self.regions[group+j]=Region(tri,np.char.startswith(labels,group+j))
        self.palm={}
        for side in 'LR':
            b=self.b[side+'_Hand']
            self.palm[side]=(arm.matrix_world@b.matrix).copy()
        self.write=sc.objects['Pencil socket'].matrix_world.copy()
        self.part=self.write.inverted()@self.palm['R']
    def update(self):
        bpy.context.view_layer.update()
    def xyz(self,side):
        b=self.b[side+'_Hand']
        m=self.o.evaluated_get(self.graph)
        return coords(m.data,(self.arm.matrix_world@b.matrix).inverted()@m.matrix_world)*self.arm.matrix_world.to_scale().x
    def load(self,side,digits):
        for k,angles in zip(DIGITS,digits):
            for i,a in enumerate(angles,1):apply(self.b[side+'_'+k+str(i)],a if type(a)in (list,tuple)else (a,0,0))
        self.update()
    def points(self,a,group):return a[self.regions[group].vertices]
    def self_hit(self,a,side,details=False):
        r=self.regions[side+'_hand'];b=r.tree(a)
        pairs=[(i,j)for i,j in b.overlap(b) if i<j and set(r.faces[i]).isdisjoint(r.faces[j])]
        labels=self.labels
        group=Counter(tuple(sorted((str(labels[r.vertices[r.faces[i][0]]]),str(labels[r.vertices[r.faces[j][0]]]))))for i,j in pairs)
        if details:print('hit',group)
        return pairs
    def summary(self,side,q):
        a=self.xyz(side)@numeric(q.to_matrix()).T
        self.self_hit(a,side,True)
        for d in DIGITS:
            g=side+'_'+d
            t=self.points(a,g+'3')
            print(side,d,'lowest',v(t[np.argmin(t[:,2])]),'mid',v(t.mean(axis=0)),'all',v(self.points(a,g).min(axis=0)))
    def diagnostics(self):
        print('tool to palm',v(self.part),v(self.part.to_quaternion()))
        print('palm to tool',v(self.part.inverted()))
        for side in 'LR':
            print('rest',side,v(axes(side).to_matrix()))
            self.summary(side,axes(side))
        for a in [((18,0,4),27,14),((26,0,3),31,18),((34,0,3),41,25)]:
            self.load('R',[a,((36,0,-2),52,26),((44,0,-4),58,36),((49,0,-7),59,37),((-15,0,10),(6,0,-7),0)])
            self.summary('R',axes('R',5,0,18))
        print('pen')
        for z in np.unique(self.pen[:,2].round(5)):
            p=self.pen[self.pen[:,2].round(5)==z]
            print(z,len(p),v(p.min(axis=0)),v(p.max(axis=0)),v(p[:3]))
if __name__=='__main__':Pads(bpy.context.scene).diagnostics()
