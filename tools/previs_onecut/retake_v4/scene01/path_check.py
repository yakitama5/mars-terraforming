"""半コマ標本の光学、姿勢、運動と末尾の余裕を照合する。"""
from check import rows, save, ROOT, np, project, json


def main():
    samples = json.loads((ROOT/'qa/inertia.json').read_text())
    series = []
    for r in samples:
        f = r['frame']
        series.append(dict(frame=f,lens=r['lens_mm'],fov=np.rad2deg(r['fov_x']),
                           pan=r['pan_deg_s'],inv_focus=1/r['focus_m'],fstop=r['fstop'],
                           exposure=r['exposure_ev'],title=r['title_alpha']))
    vals = {name:np.array([r[name] for r in series]) for name in series[0]}
    assert all(np.isfinite(col).all() for col in vals.values())
    assert (np.diff(vals['frame'])==.5).all()
    assert all(r['fps']==30 and r['view_transform']=='AgX' and r['shutter_frames']==.5 for r in rows)
    assert all(min(np.diff(vals[k]))>=-1e-5 for k in ('lens','fstop','title','exposure'))
    motion = np.array([r['inertial_ship_m'] for r in samples])
    velocity = np.diff(motion,axis=0)*60
    camera = np.array([r['inertial_eye_m'] for r in samples])
    speed = np.linalg.norm(np.diff(camera,axis=0)*60,axis=1)
    orientations = np.array([r['ship_world'] for r in samples])[:,:3,:3]
    angular = vals['pan']
    maxima = np.flatnonzero((angular[1:-1]>angular[:-2]) & (angular[1:-1]>=angular[2:]))+1
    focus = [project(r) for r in rows if r['frame']>=196]
    limb = np.array([r['limb'] for r in focus])
    widths = np.array([r['width'] for r in focus])
    report = dict(samples=len(rows), lens_mm=[vals['lens'].min(),vals['lens'].max()],
                  fov_deg=[vals['fov'].max(),vals['fov'].min()],title_first=vals['frame'][np.where(vals['title']>0)[0][0]],
                  title_set=vals['frame'][np.where(vals['title']==1)[0][0]],
                  eye_speed_m_s=[speed.min(),speed.max()], mean_ship_velocity=np.mean(velocity,axis=0).tolist(),
                  max_ship_velocity_error_m_s=np.linalg.norm(velocity-velocity.mean(0),axis=1).max(),
                  basis_delta=np.max(abs(orientations-orientations[0])),
                  peaks_deg_s=[(vals['frame'][i],angular[i]) for i in maxima if angular[i]>=angular.max()*.98],
                  limb_crossings=(196+np.where(np.diff(np.sign(limb))!=0)[0]*.5).tolist(),
                  width_increases=(196+np.where(np.diff(widths)>0)[0]*.5).tolist(),
                  end_depth=focus[-1]['depth'],end_focus=rows[-1]['focus_m'])
    save('optics.json',report)
    print(report)


if __name__=='__main__':
    main()
