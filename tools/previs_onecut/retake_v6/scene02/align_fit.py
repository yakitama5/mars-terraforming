"""原板上のポーズに対する可動域・投影の予備検算。Blender の CPU 幾何のみ。"""
import sys,json
sys.dont_write_bytecode=True
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from alignment import *
from settle import BASE,read
import numpy as np
data=read(BASE/'wrist01/basis.json')
sockets=Matrix(data['socket'])
rest=Quaternion(data['rest'])
off=data['offset']
R,D=Vector(data['R']),Vector(data['D'])
cameras={r['frame']:r for r in read(BASE/'grip01/trajectory.json')['rows']}
def stats(angle,height,lateral,depth,bias,whip=False):
    measurements=[]
    for row in data['rows']:
        frame,t=row['frame'],row['source']
        if frame>688:continue
        old=Matrix(row['staff'])
        pose,roll=gesture(t,old,off,R,D,True,whip,angle,height,lateral,depth)
        sh,e,h=(Vector(row[k])for k in ('s','e','h'))
        wrist,elbow,fore,reach,adj,d=align(t,sh,e,h,Quaternion(row['fore']),pose,sockets,rest,R,D,whip,bias=bias)
        palm=pose.to_quaternion()@Quaternion(X,3.46)@(-U)
        p=pose@Vector((off,0,0))
        cam=cameras[frame]
        v=Quaternion(cam['quaternion']).inverted()@(p-Vector(cam['position']))
        y=240+v.y/v.z*cam['lens']*854/36
        screen=((wrist-elbow).angle(p-wrist))
        measurements.append([frame,d,degrees(screen),palm.dot(R),palm.dot(U),adj*1000,y,(elbow-sh).z*1000,(elbow-wrist).dot(D)*1000])
    return np.array(measurements)


def run():
    results=[]
    for angle in [-27,-32,-37]:
        for h in [.046,.082,.112]:
            for r in [-.075,-.026,.016]:
                for d in [-.043,.015,.063]:
                    for bias in [0.,.25,.48]:
                        p=stats(angle,h,r,d,bias)
                        a=p[(p[:,0]>=600)&(p[:,0]<=661)]
                        score=np.mean(a[:,1])+a[:,1].max()*.5+a[:,2].max()*.3+abs(np.mean(a[:,3])+.215)*65+max(0,79-min(a[:,6]))+max(a[:,5])
                        results.append([float(score),angle,h,r,d,bias,np.round(a.mean(axis=0),2).tolist(),np.round(a.max(axis=0),2).tolist()])
    results.sort()
    (BASE/'wrist01/rank.json').write_text(json.dumps(results,indent=2))
    print(*results[:3],sep='\n')
    for args in [(-30,.071,.014,.016,.4),results[0][1:6]]:
        p=stats(*args,True)
        print(args,'POSE',p[p[:,0]==639].round(2),'MAX',p.max(axis=0).round(2))


if __name__=='__main__':run()
