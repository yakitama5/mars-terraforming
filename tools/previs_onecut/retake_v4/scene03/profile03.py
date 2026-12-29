"""全域の速度と二つの境界を、実撮影カメラの検査記録から作図する。"""
from source03 import *
import sys
sys.path[:0]=[str(PRIOR),str(LOCAL.parent)]
from lab import plot
import numpy as np

def rails(path):
    data=read(path/'trace.json')
    controls=read(path/'controls.json')
    records=data['rows'][1:-1]
    t=np.asarray([a['frame']for a in records])
    assert np.all(np.diff(t)==.125)
    col=lambda k:np.asarray([r[k] for r in records])
    norm=lambda v:np.linalg.norm(v,axis=-1)
    rate=lambda v:np.gradient(v,axis=0)*240
    pos=col('position_m')
    vel=col('velocity_world_m_s')
    omega=col('angular_velocity_world_rad_s')
    motion=norm(vel)
    spin=norm(omega)
    angles=col('angles')
    lens=col('lens_mm')
    mv=col('moon_px')
    diameter=col('diameter_px')
    horizon=col('horizon_y')
    fov=np.rad2deg([col('fov_x_rad'),col('fov_y_rad')])
    selected=lambda a:{**{k:x for k,x in zip('XYZ',a.T)},'total':norm(a)}
    planes=[('m',selected(pos)),('m/s',selected(vel)),('m/s^2',selected(rate(vel))),
            ('rad/s',selected(omega)),('rad/s^2',selected(rate(omega))),
            ('deg',{'horizontal':fov[0],'vertical':fov[1]}),('deg/s',{'horizontal':rate(fov[0]),'vertical':rate(fov[1])}),
            ('mm',{'lens':lens}),('mm/s',{'lens':rate(lens)})]
    out={}
    for index,(label,start,end,center)in enumerate([('rail',0,300,None),('entry',-15,15,0),('exit',285,315,300)]):
        q=(t>=start)&(t<=end)
        pts=col('anchor') if index else mv
        if index==1:
            body=[r['cast']['prey']['tripo::Head_1'] for r in records if -15.875<=r['frame']<=15.875]
            pts[:len(body)]=np.asarray(body)
        dp=rate(pts)
        marks=[('px',{'x':pts[:,0],'y':pts[:,1]}),('px/s',{'dx':dp[:,0],'dy':dp[:,1],'total':norm(dp)})]
        title=['全域　月球中心の投影','前作の共通露光　マンモスの頭部','次作のガード　沖合47mの静止点'][index]
        events=[16,34,55,78,102,124,156,194,240,285]if center is None else [center-.25,center,center+.25]
        plot(path/(label+'.png'),title+'　局所F・30fps・1/8コマ刻み・中央0.5f',t[q],[(k,{a:b[q]for a,b in s.items()})for k,s in planes+marks],events)
        def limits(y):
            return [float(y[q].min()),float(t[q][np.argmin(y[q])]),float(y[q].max()),float(t[q][np.argmax(y[q])])]
        out[label]=dict(speed=limits(motion),spin=limits(spin),accel=limits(norm(rate(vel))),angular_accel=limits(norm(rate(omega))),
            min_forward=float(np.min((vel[q][:-1]*vel[q][1:]).sum(axis=1))),points=int(q.sum()))
        assert out[label]['min_forward']>0 and out[label]['speed'][0]>2
    q=(t>=100)&(t<=315)
    plot(path/'pull.png','引きと空　月の投影径・中心・水平線と変化率',t[q],[
         ('px',{'diameter':diameter[q],'moon y':mv[q,1],'horizon y':horizon[q]}),
         ('px/s',{'diameter':rate(diameter)[q],'moon y':rate(mv)[q,1],'horizon y':rate(horizon)[q]}),
         ('m/s',{'speed':motion[q]}),('mm/s',{'lens':rate(lens)[q]})],[124,194,240,285,300])
    frames=t[(t%1==0)&(diameter>=diameter.max()*.99)].tolist()
    out.update(peak=frames,first_sea_potential=next(r['frame']for r in records if r['frame']>130 and r['horizon_y']<=720),
               last15=[dict(f=r['frame'],moon=r['moon_px'],diameter=r['diameter_px'],horizon=r['horizon_y'])for r in records if 285<=r['frame']<=315 and r['frame']%1==0])
    out.update(analytic_error=controls['analytic_error'],exit=out['exit'],shift=controls['shift']['max_eval_error'])
    assert len(frames)<=6 and max(out['shift'].values())==0
    dump(path/'metrics.json',out)
    print({k:v for k,v in out.items() if k not in ('last15','shift','analytic_error')})
if __name__=='__main__':rails(CACHE/sys.argv[1])
