"""前後15枚の実カメラ、金面・機体・惑星の指標。f0は同一時刻の比較用。"""
from proof07 import *
def graph(folder,dest):
    dest.mkdir(exist_ok=True,parents=True)
    a=read(folder/'optical.json');v=read(folder/'trace.json')
    prior=read(PRIOR/'handoff.json')
    entry=read(folder/'entry.json')
    refs={p['frame']:p for p in v['samples']}
    opt={p['frame']:p for p in a['rows']}
    shared=[]
    for f in np.arange(-120,121)/8:
        r=refs[f];t=prior['samples'][int(f*8+128)]
        test=[k for k in r if k not in ['frame','time_s']and r[k]!=t.get(k)]
        assert not test,(f,test)
        z=opt[f]
        shared.append(dict(f=f,G=F0+f,actual=r,center_px=(np.array(z['center'])*[1280,720]).tolist(),gold_px=(np.array(z['visor_xy'])*[1280,720]).tolist(),
            hit=z['center_hit_m'],focus_error=z['focus_offset_mm']))
    def derivative(x):return np.gradient(x,axis=0,edge_order=2)*240
    def length(x):return np.linalg.norm(x,axis=-1)
    def items(k):return np.array([p['actual'][k]for p in shared])
    ts=np.array([p['f']for p in shared])
    v0=items('velocity_world_m_s');w=items('angular_velocity_world_rad_s')
    c,g=[np.array([p[k]for p in shared])for k in ['center_px','gold_px']]
    for d,k in [(derivative(v0),'acceleration'),(derivative(w),'alpha'),(derivative(c)/30,'motion_px'),(derivative(g)/30,'aim_px')]:
        for p,b in zip(shared,d):p[k]=b.tolist()
    def xyz(a):return dict(zip('XYZ',a.T))
    def curves(key):return {key:items(key)}
    plot(dest/'67_velocity.png','06 → 07    実カメラ｜位置・速度・加速度、姿勢と角速度　 f0 = G2675',ts,[
        ('m',xyz(items('position_m'))),('m/s',dict(**xyz(v0),speed=length(v0))),('m/s2',xyz(derivative(v0))),
        ('attitude',dict(zip('WXYZ',items('rotation_quaternion_wxyz').T))),('rad/s',dict(**xyz(w),norm=length(w))),('rad/s2',xyz(derivative(w)))],[0])
    plot(dest/'67_optics.png','06 → 07    投影と光学｜GOLDは照準点、COMは金面の頂点重心',ts,[
        ('mm',curves('lens_mm')),('FOV deg',{k:np.degrees(items('fov_'+k+'_rad'))for k in 'xy'}),
        ('deg/s',{k:np.degrees(items('fov_'+k+'_rad_s'))for k in 'xy'}),('focus m',curves('focus_m')),('f stop',curves('fstop')),('EV',curves('exposure_ev')),
        ('x px',dict(COM=c[:,0],GOLD=g[:,0])),('y px',dict(COM=c[:,1],GOLD=g[:,1])),
        ('px/f',dict(COM=length(derivative(c))/30,GOLD=length(derivative(g))/30))],[0])
    assert prior['actual_one_sided']==entry['rates']and not any(entry['delta'].values())
    dump(dest/'67.json',dict(source=sha(PRIOR/'handoff.json'),trace=sha(folder/'trace.json'),curves=entry,one_sided=v['one_sided'],
        speed_min=length(v0).min(),spin_min=length(w).min(),same=shared,shutter=[p for p in shared if abs(p['f'])<=.25]))
    print('Shared',len(ts),length(v0).min(),length(w).min())
    def array(k):return np.array([opt[f][k]for f in ts])
    for lo,hi,file in [(0,166,'approach'),(166,562-1,'departure')]:
        ts=np.arange(lo*8,hi*8+1)/8
        r=np.array([refs[f]['velocity_world_m_s']for f in ts])/S
        n=r/length(r)[:,None];q=array('clock').T
        panels=[('m/s local',dict(**xyz(r),speed=length(r))),('deg/frame',dict(turn=np.degrees(length(derivative(n)))/30)),
            ('deg/s',dict(pan=np.degrees(length(np.array([refs[f]['angular_velocity_world_rad_s']for f in ts]))),head=array('head_deg_s'))),
            ('mm',dict(lens=array('lens'))),('EV',dict(EV=array('exposure')))]
        if lo==0:
            panels.extend([('m',dict(target=array('gold_m'),focus=array('focus'))),('m/s',dict(radial=derivative(array('gold_m')))),
                ('deg',dict(yaw=np.degrees(np.arctan2(array('axis')[:,1],array('axis')[:,0]))-110))])
        else:
            panels.extend([('m',dict(range=array('range'),advance=array('progress'))),('frames',dict(offset=q[1]-q[0],anchor=q[1]-q[2],planet=q[1]-q[3])),('ds/df',dict(ratio=derivative(q[1])/30))])
        plot(dest/(file+'.png'),'実測｜'+('首の戻りと寄り・折返し・窓' if lo==0 else '飛行する船と追越すカメラ・注視の遅れ'),ts,panels,[16,45,69,97,116,143,185,233,277,301,351,432,458,494,533,560])
    ts=np.arange(301*8,561*8+1)/8
    plot(dest/'planet.png','船と火星の実投影｜火星と大気は各接線で独立評価',ts,[
        ('W',dict(ship=array('ship_xy')[:,0],planet=array('planet_xy')[:,0])),
        ('H',dict(ship=array('ship_xy')[:,1],planet=array('planet_xy')[:,1])),
        ('diameter H',dict(planet=array('disk'))),('px',dict(ship=length((array('nose')-array('tail'))*[1280,720]))),
        ('m/s',dict(retreat=derivative(array('range')))),('apparent px/s',dict(shrink=derivative(length((array('nose')-array('tail'))*[1280,720]))))],[321,362,389,432,458,494,533,560])
if __name__=='__main__':graph(CACHE/sys.argv[1],CACHE/sys.argv[1]/'qa')

