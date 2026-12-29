"""運搬時に握りと後頭部の間に輪郭が残る高さで前腕の角度を比較。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from bearing import *
old={r['frame']:r for r in read(BASE/'wrist01/eyes-0.json')}
poses=[]
for row in data['rows']:
    f=row['frame']
    if f in old and f<=665:poses.append(row)
def test(r0,d0,z0):
    values=[]
    for row in poses:
        f,t=row['frame'],row['source']
        raw=Matrix(row['staff'])
        sh,e,h=(Vector(row[k])for k in ('s','e','h'))
        pose,roll=gesture(t,raw,off,R,D,True,False)
        wrist,elbow,fore,reach,adj,d=align(t,sh,e,h,Quaternion(row['fore']),pose,sockets,rest,R,D,False)
        cam=cameras[f]
        def point(v):
            xyz=Quaternion(cam['quaternion']).inverted()@(v-Vector(cam['position']))
            return Vector(xyz[:2])/(-xyz.z)*cam['lens']*854/36
        oldp=pose@Vector((off,0,0))
        p0=point(oldp)
        delta=sh-oldp
        pose.translation+=R*(delta.dot(R)+r0)+U*(delta.dot(U)+z0)+D*(delta.dot(D)*.55+d0)
        wrist,elbow,fore,reach,adj,d=align(t,sh,e,h,Quaternion(row['fore']),pose,sockets,rest,R,D,False)
        p=pose@Vector((off,0,0))
        screen=point(p)
        k=degrees((point(wrist)-point(elbow)).angle(screen-point(wrist)))
        gap=old[f]['head_top']-old[f]['hand_bottom']+screen.y-p0.y
        margin=old[f]['hand_top']-(screen.y-p0.y)
        values.append([f,d,k,gap,margin,adj*1000])
    v=np.array(values)
    score=v[:,1].max()*.6+v[:,2].max()+v[:,2].mean()+max(0,25-v[:,4].min())+np.maximum(0,-v[:,3]).mean()*3+np.maximum(0,8-v[:,3]).mean()*2+v[:,5].max()
    return score,v
ranking=[]
for r in [.03,.06,.09,.12,.15,.18,.21]:
 for d in [-.08,-.04,0,.04,.08,.12]:
  for z in [.34,.36,.38,.4,.42,.44]:
    score,v=test(r,d,z)
    ranking.append((float(score),r,d,z))
ranking.sort()
print(ranking[:4])
for q in ranking[:1]:
 v=test(*q[1:])[1]
 print(v[np.isin(v[:,0],[600,612,624,639,649,655,658,664])].round(1))
