"""F639〜678に架構の隙間から見える灯火。全シーンを置いたまま光線の密度だけ上げる。"""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'scene05')]
import measured
from project_points import project_points

SAMPLES = 384
BOUNDS = measured.ROOT/'assets/v6_retake_assets/scene05/survey01/bounds.json'
BEACON = next(p for p in measured.read(BOUNDS) if p['name']=='S04_LUT_Beacon')
CENTER = np.r_[np.mean([BEACON['lo'], BEACON['hi']],axis=0), 1.]
standard = measured.update

def expose(shot, group, f):
    assert 625 <= f <= 687 and group == 'frames' and not shot.preview
    sc = shot.sc
    rd = sc.render
    rd.use_border = False
    row = standard(shot, group, f)
    w, h = row['size']
    assert (w,h)==(1280,720) and rd.resolution_percentage==100
    cam = row['camera']
    origin = np.array(row['vfx']['placement_check']['origin'])
    xy, inside, z = project_points(cam['camera_world'],cam['projection'],[(origin@CENTER)[:3]],w,h)
    assert inside[0] and z[0]>0
    # 画素座標、レンズ応答、グレアのスケールも保つためコンポジットは全面のまま。
    x, y = map(round,xy[0])
    r = 64
    assert r<x<w-r and r<y<h-r
    rd.use_border, rd.use_crop_to_border = True, False
    rd.border_min_x, rd.border_max_x = (x-r+.25)/w, (x+r+.25)/w
    rd.border_min_y, rd.border_max_y = (h-y-r+.25)/h, (h-y+r+.25)/h
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.samples = SAMPLES
    assert rd.use_compositing and sc.cycles.use_denoising
    row.update(samples=sc.cycles.samples, adaptive=sc.cycles.use_adaptive_sampling,
               region=[x-r,y-r,x+r,y+r], light_center=xy[0].tolist(),
               program=measured.sha(Path(__file__)), bounds=measured.sha(BOUNDS),
               projection=measured.sha(HERE/'project_points.py'))
    return row

normal_shoot = measured.driver.shoot

def insert(shot, folder, spec):
    measured.driver.update = expose
    shot.build_id = measured.seal(folder/'optical.json', dict(base=shot.build_id,
        program=measured.sha(Path(__file__)),bounds=measured.sha(BOUNDS),
        projection=measured.sha(HERE/'project_points.py')))
    normal_shoot(shot, folder, spec)

if __name__=='__main__':
    i = sys.argv.index('--')
    measured.driver.shoot = insert
    measured.run(Path(sys.argv[i+1]),sys.argv[i+2])
