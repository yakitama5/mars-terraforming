"""原板中心位置にマージンを与え、全並走時刻で候補を比較。"""
from evidence import V4,read,np
D=np.array([.165,.986,0]);D/=np.linalg.norm(D)
R=np.cross(D,[0,0,1])
basis=np.array([R,D,np.array([0,0,1])])
raw=[r for r in read(V4/'scene02/final02/camera.json')['rows'] if 606<=r['frame']<=673]
frames=np.array([r['frame']for r in raw])
origin=np.array([-.247,-1.037,-24])+(4.33*(frames-541)/30-7.95)[:,None]*D+R*1.45
def actor(name,key='Head'):
    return (np.array([r[name]['points'][key]for r in raw])-origin)@basis.T
points=np.array([actor('A'),actor('B'),actor('B','tip'),actor('B','grip'),actor('B','R_Upperarm'),
                 (np.array([r['animal']['tripo::Spine_0']['p']for r in raw])-origin)@basis.T])
def test(x,y,z,az,el,mm):
    p=points-[x,y,z]
    a,e=np.radians([az,el])
    h=p@np.array([np.cos(a),-np.sin(a),0])
    d=p@np.array([np.sin(a),np.cos(a),0])
    v=p[:,:,2]*np.cos(e)-d*np.sin(e)
    depth=d*np.cos(e)+p[:,:,2]*np.sin(e)
    uv=mm*1280/36*np.stack((h,-v),-1)/depth[:,:,None]+[640,360]
    A,B,T,G,S,M=uv
    tangent=T-G
    u=np.clip(((A-G)*tangent).sum(1)/(tangent*tangent).sum(1),0,1)
    distance=np.linalg.norm(A-G-u[:,None]*tangent,axis=1)
    return dict(cam=[x,y,z,az,el,mm],tip=float((M[:,0]-T[:,0]).min()),heads=float((A[:,0]-B[:,0]).min()),
                Ashaft=float(distance.min()),headshaft=float(np.linalg.norm(B-G,axis=1).min()),
                shoulder=float(np.linalg.norm(p[4],axis=1).max()),
                bounds=np.round(np.stack((uv.min(1),uv.max(1)),1)).astype(int).tolist())
if __name__=='__main__':
    for x,y in ((1.,-1.1),(1.45,-.74),(1.55,-.62),(1.62,-.54),(1.68,-.55)):
        for z,el in ((1.14,7),(1.75,-4)):
            print(test(x,y,z,-42 if x>1 else -18,el,23))
