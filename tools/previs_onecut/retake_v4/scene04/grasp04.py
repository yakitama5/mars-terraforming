import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pads04 import *
from mathutils import Matrix,Euler,Vector
Z=Vector((0,0,1))
ZERO=Vector((0.,0.,0.))
X=Vector((1,0,0))
Y=Vector((0,1,0))
def as_list(q):return list(map(float,q))
def compose(p,q):
    return Matrix.LocRotScale(Vector(p),q,Vector((1.,1.,1.)))
def unit_matrix(m):
    return compose(m.translation,m.to_quaternion())
def angles(q):return np.array(q.to_euler('XYZ'))*(180/pi)
def write_angles(p):
    return np.array([[angles(p.old.base['R_'+d+str(j)])for j in range(1,4)]for d in DIGITS])
def set_angles(p,side,a):
    for digit,values in zip(DIGITS,a):
        for j,values0 in enumerate(values,1):
            p.b[side+'_'+digit+str(j)].rotation_quaternion=rot(*values0)
    p.update()
    return p.xyz(side)
def near(p,points,digit,details=False):
    region=p.regions['R_'+digit+'3']
    t=region.tree(points)
    d,x,z=closest_axis(t)
    for _ in range(8):
        y=p.tool.find_nearest(x)[0]
        x,n,fi,d=t.find_nearest(y)
    if details:print(digit,v(np.array(x)*1000),v(n),round(d*1000,3),v(y*1000))
    return x,n,fi,d
def prep(p):
    p.tool=BVHTree.FromPolygons(p.pen.tolist(),p.pen_tri.tolist(),all_triangles=True)
def show(p,a,q,l):
    p.self_hit(a,'R',True)
    b=a@numeric(q.to_matrix()).T+numeric(l)
    t=p.regions['R_hand'].tree(b)
    print('tool overlaps',len(t.overlap(p.tool)))
    for d in DIGITS:
        near(p,b,d,True)
    print('marker',v(q.to_matrix()),v(l))
    print('fingertips',*[v(p.points(b,'R_'+d+'3').mean(axis=0)*1000)for d in DIGITS])
if __name__=='__main__':
    p=Pads(bpy.context.scene)
    prep(p)
    a=write_angles(p)
    print('angle',np.round(a,2))
    a[2]=((43,0,-4),(56,0,0),(34,0,0))
    a[3]=((48,0,-7),(58,0,0),(37,0,0))
    show(p,set_angles(p,'R',a),p.part.to_quaternion(),p.part.translation)
    print('pen to hand',v(p.write.to_quaternion()),v(p.palm['R'].to_quaternion()))
    print('targets',angle(axes('R').inverted()@p.palm['R'].to_quaternion()))
    for roll in range(0,360,30):
        m=aim((1.,0,0),roll)
        pos=m@p.part.translation
        q=m@p.part.to_quaternion()
        print(roll,v(pos),angle(axes("R").inverted()@q),*(v(m@k)for k in [X,Y,Z]))
