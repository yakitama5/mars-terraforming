"""撮影と同じ光学軌道を毎1/8f、入口出口は実ハンドルも使って検査。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail04 import *
from math import pi,sin,cos
def metrics(row,orb):
    f=row['frame']
    mat=np.asarray(row['camera_world'])
    view=mat[:3,:3]
    p=mat[:3,3]
    forward=-view[:,2]
    focal=row['lens_mm']*1280/36
    def px(v):
        a=(np.asarray(v)-p)@view
        return (np.array([640,360])+np.array([1,-1])*focal*a[:2]/max(-a[2],1.e-6)).tolist()
    row['targets']={}
    if f<=250:
        row['horizon_y']=360+focal*float(forward[2])/float(np.linalg.norm(forward[:2]))
        row['moon_px']=px(orb)
        row['targets']['moon']=row['moon_px']
        row['diameter_px']=2*focal*previous.radius(300+f)/math.sqrt(np.sum((p-orb)**2)-previous.radius(300+f)**2)
    row['room_m']=list(ROTATION.inverted()@(Vector(p)-LOCATION))
    if f<=130:
        row['targets']['sill']=px(room.space((0,1.7,.96)))
        row['targets']['column']=px(room.space((-.722,1.65,1.4)))
        row['targets']['bulb']=px(room.space((-.688,.603,1.057)))
    if 80<=f<=550:
        row['targets']['sheet']=px(room.space(room.SHEET))
        row['targets']['paper_tip']=px(room.space(pr.TOP))
        row['targets']['paper_foot']=px(FOOT)
    if f>=480:
        k=int(f)
        # 倍率を1/8fにして実キー時刻で比較。
        u=f-k
        factor=float(np.float32(pr.scale(f)))
        a=pr.rise(f)*pi/2
        row['scale']=factor
        row['formula_scale']=pr.scale(f)
        row['pad_m']=list((ORBIT.inverted()@(Vector(p)-FOOT))/factor)
        for label,height in [('foot',0.),('joint',41.),('top',pr.HEIGHT)]:
            xyz=Vector((0,cos(a),sin(a)))*height+Vector((0,0,.154*(1-pr.rise(f))))
            row['targets'][label]=px(FOOT+ORBIT@(xyz*factor))

def run(sc,folder):
    shot,patch,outgoing=receive(sc,folder)
    dump(folder/'controls.json',patch)
    dump(folder/'track.json',outgoing)
    rows=[]
    for tick in range(-16*8,END*8+1):
        f=tick/8
        r=frame(sc,f)
        metrics(r,np.asarray(shot.sky.orb.matrix_world.translation))
        rows.append(r)
        if not tick%480:print('PROGRESS',f,r['position_m'],r['lens_mm'],flush=True)
    edges={str(j):camera_trace.measure([r for r in rows if abs(r['frame']-j)<=16],j)for j in (0,N)}
    camera_trace.measure(rows,N)
    src=read(PREVIOUS.parent/'survey01/trace.json')['rows']
    old={r['frame']-300:r for r in src if 284<=r['frame']<=316}
    assert len(old)==257
    for r in rows[:257]:
        for k in ('camera_world','projection','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev','lens_mm','clip_m','global_time_s'):
            assert old[r['frame']][k]==r[k],(r['frame'],k,r[k],old[r['frame']][k])
    dump(folder/'trace.json',dict(rows=rows,edges=edges,patch=patch['sha256']))
    # 検査専用の時計0。次作のカメラや舞台は作成しない。
    camera,state=shift_launch(sc,sc.camera,outgoing,patch)
    check=[]
    for r in rows[-257:]:
        f=r['frame']-N
        sample=camera_trace.sample(sc,f,0,G0+N)
        for k in ('camera_world','projection','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev','lens_mm','clip_m','global_time_s'):
            assert r[k]==sample[k],(r['frame'],k,r[k],sample[k])
        check.append(sample)
    dump(folder/'shift.json',dict(state=state,rows=check,matched_start=len(old),matched_end=len(check)))
    print('VERIFIED TRACE',len(rows),state['delta'],flush=True)
if __name__=='__main__':run(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
