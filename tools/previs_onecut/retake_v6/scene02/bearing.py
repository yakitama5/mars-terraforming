"""横から見た肘、手首、柄と手の接点の方向を投影。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from align_fit import *

def projected(angle,height,lateral,depth,bias,whip=False):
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
        def point(v):
            xyz=Quaternion(cam['quaternion']).inverted()@(v-Vector(cam['position']))
            return Vector(xyz[:2])/(-xyz.z)*cam['lens']*854/36
        y=240-point(p).y
        k=degrees((point(wrist)-point(elbow)).angle(point(p)-point(wrist)))
        measurements.append([frame,d,degrees((wrist-elbow).angle(p-wrist)),k,palm.dot(R),palm.dot(U),adj*1000,y,(elbow-sh).z*1000,(elbow-wrist).dot(D)*1000])
    return np.array(measurements)
if __name__=='__main__':
    for bias in [.94]:
        v=projected(-27,.082,-.075,.063,bias)
        print(bias,'measures',v[np.isin(v[:,0],[600,639,649,655,680,685])][:,:5].round(2),v[(v[:,0]>=600)&(v[:,0]<=664),3].max())
