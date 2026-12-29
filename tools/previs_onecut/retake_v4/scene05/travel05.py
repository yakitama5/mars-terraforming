"""全域1/8f、境界の実カメラと点火後の固定方位を独立にグラフ化。"""
from base05 import *
from gallery04 import plot
from precision04 import one_sided
from exposure04 import check
import numpy as np
M=HERE/'motion02'
def norm(x):return np.linalg.norm(x,axis=-1)
def series(rows,k):return np.array([r[k]for r in rows],float)
def xyz(p):return dict(x=p[:,0],y=p[:,1],z=p[:,2],norm=norm(p))
def marker(rows,point):
    q=np.linalg.inv(series(rows,'camera_world'))@np.r_[point,1]
    return np.array([640.,360.])+q[:,:2]*np.array([-1.,1.])*(1280/36*series(rows,'lens_mm')/q[:,2])[:,None]
def guard(qa,data):
    out={}
    edges=read(M/'edges.json')
    for label,center,src in [('entry',0,LAST/'qa/handles.json'),('exit',END,M/'outgoing.json')]:
        r=read(src)
        assert not any(r['post']['delta'].values())
        edge=edges[str(center)]
        derivatives=one_sided(r,edge)
        check(qa,r,label,r['terminal'])
        rows=[data[i/8+center]for i in range(-120,121)]
        t=series(rows,'frame')
        x=series(rows,'position_m')
        v=series(rows,'velocity_world_m_s')
        w=series(rows,'angular_velocity_world_rad_s')
        grad=lambda x:np.gradient(x,1/240,axis=0,edge_order=2)
        a=grad(v);alpha=grad(w)
        camera=np.array(data[center]['camera_world'])
        point=(camera@np.array([.27,.07,-3.28 if center else -1.,1]))[:3]
        screen=marker(rows,point)
        speed=norm(grad(screen))
        pair=(v[1:]*v[:-1]).sum(axis=1)
        assert norm(v).min()>0 and norm(w).min()>0 and pair.min()>0
        plot(qa/(label+'.png'),('入口 f0　前作の実キー'if not center else '出口 f263　煙中の固定点と実キー')+'　左右15f　縦線は中央露光の始端・中心・終端',t,[
            ('m',xyz(x)),('m/s',xyz(v)),('m/s2',xyz(a)),('rad/s',xyz(w)),('rad/s2',xyz(alpha)),
            ('rad',dict(horizontal=series(rows,'fov_x_rad'),vertical=series(rows,'fov_y_rad'))),
            ('rad/s',dict(horizontal=series(rows,'fov_x_rad_s'),vertical=series(rows,'fov_y_rad_s'))),
            ('px/s',dict(witness=speed)),('EV',dict(exposure=series(rows,'exposure_ev')))], [center-.25,center,center+.25])
        out[label]=dict(derivatives=derivatives,exposure=read(qa/(label+'_exposure.json')),screen=screen.tolist(),
            point=point.tolist(),velocity=v.tolist(),acceleration=a.tolist(),spin=w.tolist(),angular_acceleration=alpha.tolist(),
            speed_min=norm(v).min(),spin_min=norm(w).min(),dot_min=pair.min(),samples=len(rows),input=sha(src))
    dump(qa/'boundaries.json',out)
def route(qa,data):
    rows=[data[j/8]for j in range(0,(END+16)*8+1)]
    t=series(rows,'frame')
    d=lambda x:np.gradient(x,1/240,axis=0,edge_order=2)
    local=series(rows,'local');p=local[:,:3,3]
    world=series(rows,'position_m')
    bearings=np.degrees(np.unwrap(np.arctan2(p[:,1],p[:,0])))
    bearings[t>=250]=-266.
    focus=series(rows,'focus_m')
    scale=norm(series(rows,'pad')[:,:3,0])
    loc=norm(d(p));absolute=norm(d(world))
    marks=[16,24,45,54,84,114,133.5,144,151.5,199,220,235,250,263]
    plot(qa/'route.png','組立から真下へ　実キーの速度、倍率、光学と全景の投影',t,[
       ('pad m',xyz(p)),('radial m',dict(radius=norm(p[:,:2]))),('deg',dict(azimuth=bearings)),
       ('deg/s',dict(pan=d(bearings))),('m/s',dict(pad=loc)),('m/s',dict(world=absolute)),
       ('m/s2',dict(pad=norm(d(d(p))),world=norm(d(d(world))))),
       ('scale',dict(pad=scale)),('mm',dict(lens=series(rows,'lens_mm'))),('m',dict(focus=focus,local=focus/scale)),
       ('f stop',dict(iris=series(rows,'fstop'))),('EV',dict(exposure=series(rows,'exposure_ev')))],marks)
    j=134*8
    row=rows[j:];tt=t[j:]
    phi=math.radians(94)
    side=p@np.array([-math.sin(phi),math.cos(phi),0])
    pitch=series(row,'pitch')
    v=np.diff(pitch)*240
    travel=series(row,'advance')
    assert min(v)>0 and np.max(np.abs(side[int(133.5*8):]))<.00003
    roll=series(row,'roll');axis=series(row,'axis_px')
    plot(qa/'pitch.png','点火前から真上へ　方位94度　横の残差は単精度の丸めを含む',tt,[
       ('deg',dict(pitch=pitch)),('deg/s',dict(tilt=d(pitch))),('deg/s2',dict(acceleration=d(d(pitch)))),
       ('m',dict(axial=travel,height=p[j:,2])),('m/s',dict(inward=-d(travel),up=d(p[j:,2]))),
       ('mm',dict(transverse=1000*side[j:])),('mm/s',dict(transverse=1000*d(side[j:]))),
       ('px',dict(axis_error=axis)),('deg',dict(roll=roll))],marks)
    report=dict(pitch_deg_s=[v.min(),v.max()],max_tilt_f=tt[v.argmax()],max_side_mm=1000*np.max(np.abs(side[int(133.5*8):])),
        max_side_speed_mm_s=1000*np.max(np.abs(d(side[j:]))),max_roll_deg=np.max(np.abs(roll)),max_axis_px=np.max(np.abs(axis)),
        min_world_m_s=absolute.min(),min_pad_m_s=loc.min(),speed_max=absolute.max(),speed_max_f=t[absolute.argmax()],
        min_advance_m=travel.min(),max_backstep_mm=max(0.,1000*np.diff(travel).max()),position=p.tolist(),side_m=side.tolist(),
        raw_azimuth=bearings.tolist(),local_speed=loc.tolist(),world_speed=absolute.tolist(),pitch=pitch.tolist(),time=t.tolist())
    dump(qa/'motion.json',report)
    print({k:float(x)for k,x in report.items()if not isinstance(x,list)})
if __name__=='__main__':
    qa=M/'qa'
    qa.mkdir(exist_ok=True)
    data={r['frame']:r for r in read(M/'trace.json')}
    guard(qa,data)
    route(qa,data)
