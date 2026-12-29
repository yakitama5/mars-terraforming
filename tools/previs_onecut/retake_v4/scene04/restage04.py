"""休止を本レンズから読めるように、机奥の右手候補を射影と床面距離から比較する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reach04 import *
Curves.searching=True
from weights04 import Map
from itertools import product
D=np.load(HAND/'stencil.npz')
labels=np.load(CACHE/'hand01/topology.npz')['labels']
camera={r['frame']:r for r in read(CACHE/'survey01/trace.json')['rows']}
origin=numeric(Vector((94.09386533184,22.93312232561,-15.22000038147)))
room=numeric(rot(0,0,63).to_matrix())
def project(x,n):
    m=np.array(camera[n]['camera_world'])
    d=(x@room.T+origin-m[:3,3])@m[:3,:3]
    return np.array([640,360])+np.array([-1,1])*d[:,:2]*camera[n]['lens_mm']*1280/36/d[:,2,None]
def search(r,s):
    r.point(115)
    m=Map(D,'R')
    ix=(m.matrix[:,3::4].sum(axis=1)>.999)
    verts=m.points(r.rest_fingers)[ix]
    labels0=labels[m.idx[ix]]
    hs=s.regions['R_hand'];arm=s.regions['R_arm']
    results=[]
    for pitch,twist,yaw in product((-12,-10,-8,-6,-4,-2,0),[12,18,24,29,36,42],[8,14,20,26,32,38]):
        r.seat_turn=(pitch,twist,yaw)
        q=axes('R',*r.seat_turn)
        local=verts@numeric(q.to_matrix()).T
        for x,y in product((.34,.36,.38,.40,.42),(.748,.772,.797,.824,.845)):
            p=local+[x,y,0]
            z=np.max(np.where(p[:,0]<.41725,.7825,.780)-p[:,2])
            if z>.834:continue
            r.pose0=(x,y,z+.00035)
            try:r.frame(115)
            except ValueError:continue
            ang=r.commands['R']
            el=r.side['R']['elbow']
            if abs(ang[2])>12 or abs(ang[0])>17 or np.linalg.norm(ang)>18:continue
            if el.x<.555 and el.z<.827:continue
            u=p+[0,0,z+.00035]
            a=project(u[labels0=='R_Mid1'],115).mean(axis=0)
            score=np.linalg.norm(ang)*.35+abs(a[0]-838)*.56+abs(a[1]-494)*.3+max(0,.83-el.z)*180
            results.append((score,r.pose0,r.seat_turn))
    print('INITIAL',len(results),flush=True)
    found=[]
    for _,goal,turn0 in sorted(results)[:70]:
        r.pose0=goal;r.seat_turn=turn0
        for i in range(2):
            r.point(115)
            pts=s.vertices()
            z0=above(pts[hs.vertices])
            r.pose0=(*r.pose0[:2],r.pose0[2]+(.36-z0)*.001)
        if above(pts[arm.vertices])<.08:continue
        points=pts[hs.vertices]
        h=hs.tree(pts)
        pen=coords(r.pen.data,r.pen.matrix_world)
        d=nearest(pen,h,.04)
        if d<.8:continue
        proj=project(points,115)
        lo=proj.min(axis=0);hi=proj.max(axis=0)
        if hi[0]>938:continue
        heights=[above(pts[s.regions['R_'+digit+'3'].vertices])for digit in ('Index','Mid','Ring','Pinky')]
        score=.3*sum(np.clip(heights,0,32))+.7*max(0.,hi[0]-900)+np.linalg.norm(r.commands['R'])*.55+max(0,12.-d)+max(0.,814-lo[0])*.25
        found.append((score,r.pose0,turn0,d,lo.tolist(),hi.tolist(),r.commands['R'].tolist(),heights))
    print('CANDIDATES',len(found),flush=True)
    dump(HAND/'restage.json',sorted(found))
    for a in sorted(found)[:12]:print(a)
if __name__=='__main__':
    sc=bpy.context.scene
    search(Curves(sc),Areas(sc))
