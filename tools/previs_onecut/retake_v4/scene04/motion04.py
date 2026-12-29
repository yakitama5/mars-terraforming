"""室内の実評価カメラと投影軌跡、両端の15コマ。"""
from gesture04 import *
SURVEY=CACHE/'survey01'
def analyze():
    rows=read(SURVEY/'trace.json')['rows'][1:-1]
    poses=read(SURVEY/'controls.json')
    col=lambda key:np.array([r.get(key,np.nan)for r in rows])
    f=col('frame')
    assert np.all(np.diff(f)==.125)
    rate=lambda a:np.gradient(a,axis=0)*240
    x=col('position_m');v=col('velocity_world_m_s');w=col('angular_velocity_world_rad_s')
    ang=np.rad2deg([col('fov_x_rad'),col('fov_y_rad')]);l=col('lens_mm')
    chart=lambda a:{**dict(zip('XYZ',a.T)),'total':norm(a)}
    base=[('m',chart(x)),('m/s',chart(v)),('m/s^2',chart(rate(v))),('rad/s',chart(w)),('rad/s^2',chart(rate(w))),
        ('deg',dict(horizontal=ang[0],vertical=ang[1])),('deg/s',dict(horizontal=rate(ang[0]),vertical=rate(ang[1]))),
        ('mm',dict(lens=l)),('mm/s',dict(lens=rate(l))),('EV',dict(exposure=col('exposure_ev')))]
    marks=lambda name:np.array([r['targets'].get(name,[np.nan,np.nan])for r in rows])
    out={}
    for label,title,a,b,tags,events in [
            ('entry','共通露光と海面',-15,15,['moon'],[-.25,0,.25,8]),
            ('exit','発射台　共通時刻の転写',621,651,['foot','joint','top'],[630,635.75,636,636.25]),
            ('full','全域の評価カメラ',0,636,[],[16,34,76,116,131,176,198,270,307.5,411,450,510,585,630]),
            ('window','海から室内へ',16,116,['sill','column','moon'],[16,34,56,76,116]),
            ('paper','真俯瞰から起立',450,530,['sheet','paper_tip','paper_foot'],[450,490,510,511,520])]:
        q=(a<=f)&(f<=b)
        p=base.copy()
        for tag in tags:
            pts=marks(tag)
            p.extend([('px',{tag+'_x':pts[:,0],tag+'_y':pts[:,1]}),('px/s',chart(rate(pts)))])
        if label in ('entry','window'):
            g=col('horizon_y');d=col('diameter_px')
            p.extend([('px',dict(horizon=g,diameter=d)),('px/s',dict(horizon=rate(g),diameter=rate(d)))])
        if label=='exit':
            k=np.array([r.get('pad_m',[np.nan]*3)for r in rows])
            p.extend([('pad m',chart(k)),('pad m/s',chart(rate(k))),('scale',dict(scale=col('scale')))])
        plot(SURVEY/(label+'.png'),title+'　実カメラ・30fps・1/8fサンプル',f[q],
             [(unit,{k:y[q]for k,y in gg.items()})for unit,gg in p],events)
        out[label]=dict(speed=span(norm(v[q]),f[q]),spin=span(norm(w[q]),f[q]),accel=span(norm(rate(v)[q]),f[q]),
             angular_accel=span(norm(rate(w)[q]),f[q]),min_dot=float(np.min((v[q][1:]*v[q][:-1]).sum(axis=1))),
             count=int(q.sum()))
    out.update(axes=poses['post']['rates'],input_delta=poses['entry']['delta'],output_delta=poses['post']['delta'])
    t=(f>=450)&(f<=510)
    start=marks('paper_foot')
    end=marks('paper_tip')
    length=norm(start-end)
    out['drawing_px']=span(length[t],f[t])
    out['top_down_error_deg']=float(np.max(np.rad2deg(np.arccos(np.clip(col('camera_world')[t,2,2],-1,1)))))
    out['window_Y_max_delta']=float(np.max(np.diff(col('room_m')[(f>=0)&(f<=116),1])))
    dump(SURVEY/'metrics.json',out)
    print(out)
if __name__=='__main__':analyze()
