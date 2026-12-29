"""焼き込み済みカメラの全位置・回転から投影を計測。予測用の画角とは区別する。"""
from frameline import from_source,OUT,ascent,np,radians,cos,sin,sys
from timeline import read,dump,sha
from match import timing

def matrix(q):
    w,x,y,z=q/np.linalg.norm(q)
    return np.array([[1.-2.*(y*y+z*z),2.*(x*y-w*z),2.*(x*z+w*y)],
                     [2.*(x*y+w*z),1.-2.*(x*x+z*z),2.*(y*z-w*x)],
                     [2.*(x*z-w*y),2.*(y*z+w*x),1.-2.*(x*x+y*y)]])


def trace(name):
    folder=OUT/'scene05'/name
    source=folder/'source/optics.py'
    if not source.is_file():source=__import__('pathlib').Path(__file__).with_name('optics.py')
    rail=from_source(source,'TRACK')
    timing(name)
    keys=read(folder/'keys.json')
    col={k:np.array(v,dtype=float)[:,1]for k,v in keys.items()}
    t=np.array(keys['location[0]'])[:,0]
    pos=np.array([col[f'location[{i}]']for i in range(3)]).T
    quats=np.array([col[f'rotation_quaternion[{i}]']for i in range(4)]).T
    quats/=np.linalg.norm(quats,axis=1)[:,None]
    diff=np.linalg.norm(np.diff(pos,axis=0),axis=1)*240.
    omega=2*np.degrees(np.arccos(np.clip(abs(np.sum(quats[1:]*quats[:-1],axis=1)),0.,1.)))*8.
    assert np.allclose(np.diff(t),.125)
    # stage04で設定した発射台の +X はワールドで153°。遷移から離れた実測キーで原点を照合。
    a=radians(153.)
    rot=np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])
    foot=[]
    for f,d,z,phi,*rest in rail:
        if 170<=f<=660:
            p=pos[t==f][0]
            ref=np.array([d*cos(radians(phi)),d*sin(radians(phi)),z])
            foot.append(p-rot@ref)
    o=np.mean(foot,axis=0)
    spread=np.max(np.abs(foot-o))
    assert spread<.0001,(spread,foot)
    bounds=OUT/'scene05/survey01/bounds.json'
    beacon=max(read(bounds),key=lambda r:r['hi'][2])
    assert beacon['name']=='S04_LUT_Beacon'
    top=(np.array(beacon['lo'])+beacon['hi'])*.5
    top[2]=beacon['hi'][2]
    cap=ascent.solve(float(top[2]))
    cross=ascent.solve(121.70)
    exposures=[]
    for path in sorted((folder/'frames').glob('*.json')):
        r=read(path)
        if r['frame']<138:continue
        j=int(np.flatnonzero(t==r['frame'])[0])
        m=np.array(r['camera']['camera_world'])
        err=float(np.max(abs(m[:3,:3]-matrix(quats[j]))))
        assert err<.00004 and np.max(abs(m[:3,3]-pos[j]))<.00002
        exposures.append(dict(f=r['frame'],matrix_error=err,png=r['sha256']))
    rows=[]
    selected=(t>=134)&(t<=747)
    ixs=np.flatnonzero(selected)
    for j in ixs[::8]:
        f=t[j]
        q=matrix(quats[j])
        cam=rot.T@(pos[j]-o)
        lens=col['lens[0]'][j]
        h=ascent.height(f)
        def project(point):
            u,v,w=q.T@rot@(np.array(point)-cam)
            if w>=-.01:return [None,None]
            return [640-1280.*lens/36.*u/w,360+1280.*lens/36.*v/w]
        tip=project([0.,0.,h+110.54])
        jets=project([0.,0.,h])
        beacon_uv=project(top)
        rows.append([int(f),h,*cam,np.hypot(*cam[:2]),lens,*jets,*tip,*beacon_uv,diff[j],omega[j]])
    area=np.flatnonzero((t[:-1]>=490)&(t[:-1]<=747))
    movement=dict(speed_max=float(diff[area].max()),speed_max_f=float(t[area[np.argmax(diff[area])]]),
                  speed_min=float(diff[area].min()),angle_max_deg_f=float(omega[area].max()),
                  angle_max_f=float(t[area[np.argmax(omega[area])]]),stand_off_m=float(min(r[5]for r in rows if r[0]>=685)))
    dump(folder/'qa/rail.json',dict(camera=sha(folder/'keys.json'),headings=sha(source),survey=sha(bounds),
         pad_origin=o.tolist(),surveyed_beacon=top.tolist(),rounded_crossing=cross,exact_crossing=cap,exposures=exposures,
         estimate_max_m=float(spread),after_490=movement,columns=['F','altitude_m','eye_x','eye_y','eye_z',
            'horizontal_range_m','focal_mm','nozzle_u','nozzle_v','nose_u','nose_v','tower_u','tower_v','m_s','deg_f'],
         projection=[1280,720],rows=rows))
    print('VERIFIED',name,len(exposures),movement)
    print('VERIFIED crossing',cap)

if __name__=='__main__':
    for arg in sys.argv[1:]:trace(arg)
