"""手首を机側に置き、鉛筆の周りの指腹を作業原板の細分面上で解く。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grasp04 import *
from time import monotonic
NAMES=['Index','Mid','Thumb']
def opp(q):
    q=q.copy();q.negate();return q
def turn(a,b,t):
    return a.slerp(opp(b)if a.dot(b)<0 else b,t)
def tool_axes(z,yaw,roll=0):
    return rot(0,0,yaw)@rot(0,-z,0)@aim((1.,0.,0.),roll)
def gap(skin,tool):
    # 現軸の断面を利用して指側の最小半径を近似し、両面で交互射影する
    m=skin.find_nearest((0,0,0))[0]
    z=m.z
    for _ in range(30):
        x,n,i,d=skin.find_nearest((0.,0.,z))
        if abs(z-x.z)<.0000008:break
        z=x.z
    axial=x.copy()
    x,n,i,d=skin.find_nearest((0.,0.,x.z))
    for _ in range(10):
        y,tn,_,_=tool.find_nearest(x)
        x,n,i,d=skin.find_nearest(y)
    return axial,x,y,n,d
def finger_centers(p,r):
    return np.array([p.points(r,'R_'+d+'3').mean(axis=0)for d in NAMES])
def tripod(p):
    a=write_angles(p)
    a[2]=((43,0,-4),(56,0,0),(34,0,0))
    a[3]=((48,0,-7),(58,0,0),(37,0,0))
    # 第2骨の補正は支給ポーズの既存の対立軸を基準とする
    return a
def pickup(p):
    a=tripod(p)
    a[0]=((18,0,10),(27,0,0),(17,0,0))
    a[1]=((36,0,-1),(52,0,0),(26,0,0))
    a[4]=((-8,0,6),(6,0,-7.33),(1,0,0))
    return a
def fingertree(p,r,d):
    return p.regions['R_'+d+'3'].tree(r)
def examine(p,a,q,offset,verbose=True):
    r=set_angles(p,'R',a)@numeric(q.to_matrix()).T+offset/1000
    shell=p.regions['R_hand'].tree(r)
    hits=shell.overlap(p.tool)
    pairs=p.self_hit(r,'R',verbose)
    if verbose:
        print('offset',v(offset),'axis',v(q),'overlap',len(hits))
        print('centers',v(finger_centers(p,r)*1000))
        for d in NAMES:
            x=gap(fingertree(p,r,d),p.tool)
            print(d,v(x[0]*1000),v(x[1]*1000),round(x[-1]*1000,3),v(x[-2]))
        print('palm below',r[p.regions['R_hand'].vertices,1].min()*1e3)
    return r,len(hits),len(pairs)

if __name__=='__main__':
    p=Pads(bpy.context.scene);prep(p)
    W=tripod(p)
    A=pickup(p)
    print('initial')
    q=tool_axes(0,0).inverted()@axes('R',4,0,0)
    off=np.array([13.,96.,201.])
    examine(p,A,q,off)
    print('end')
    examine(p,W,p.part.to_quaternion(),numeric(p.part.translation)*1000)
    t=monotonic()
    for i in range(100):
        A[0,0,0]=18+sin(i)
        xyz=set_angles(p,'R',A)
    print('100',monotonic()-t)
