"""左靴底が草地に沈む時刻を、本編の撮影窓に投影。足先の標点と靴底の最低点を区別する。"""
from timeline import *
from project_points import project_points
import numpy as np
import sys

from project_points import project_points
def camera_basis(row,w,h):
    s,x,y,z=np.array(row['quaternion'],float)/np.linalg.norm(row['quaternion'])
    mat=np.array([[0,-z,y],[z,0,-x],[-y,x,0.]])
    world=np.eye(4)
    world[:3,:3]+=2*(s*mat+mat@mat)
    world[:3,3]=row['position']
    scale=row['lens']/18.
    proj=[[scale,0,0,0],[0,scale*w/h,0,0],[0,0,-1.00000012,-.07],[0,0,-1.,0]]
    return world,proj

def examine(take,complete):
    source=OUT/'scene02'
    folder=source/take
    path=folder/'trajectory.json'
    camera={r['frame']:r for r in read(path)['rows']}
    before=source/'extend52/grip.json'
    motion={r['frame']:r for r in read(before) if 667.5<=r['frame']<=669.5}
    keys={r['frame']:r for r in read(source/'grip18/grip.json')}
    assert all(float(np.max(np.abs(np.subtract(keys[k]['foot']['L'],v['foot']['L']))))<.0001
               for k,v in motion.items() if k in keys) and 669 in keys
    proxy=take.startswith('preview')
    w,h=(854,480) if proxy else (1280,720)
    output=[]
    for f,r in motion.items():
        row=camera[f]
        assert abs(row['source']-r['source'])<1e-4
        # 撮影記録の投影は両フォーマットとも16:9。854pxの丸めについても保守側で再計算。
        world,proj=camera_basis(row,1280,720)
        if complete and f==int(f):
            ref=read(folder/f'frames/{int(f):04}.json')['camera']
            assert np.abs(np.subtract(world,ref['camera_world'])).max()<.00001
            assert np.abs(np.subtract(proj,ref['projection'])).max()<.00001
        marker=r['foot']['L']
        point,inside,depth=project_points(world,proj,[marker],w,h)
        assert depth[0]>0 and not inside[0] and point[0,1]>h
        def below(matrix):
            view=matrix@np.linalg.inv(world)
            normal=view[3]+view[1]
            return -float(normal@np.r_[marker,1.]/np.linalg.norm(normal[:3]))
        distance=min(below(np.array(proj)),below(np.array(camera_basis(row,w,h)[1])))
        output.append(dict(frame=f,source=r['source'],toe=marker,lowest_sole_gap_mm=r['sole_gap_mm'],
            pixel=point[0].tolist(),below_px=float(point[0,1]-h),below_plane_m=distance))
    low=min(output,key=lambda r:r['lowest_sole_gap_mm'])
    assert low['frame']==668.75 and min(r['below_plane_m'] for r in output)>.50
    report=dict(take=take,source_sha=sha(before),trajectory_sha=sha(path),size=[w,h],
        confirmed_integer_exposures=complete,low=low,samples=output)
    print('VERIFIED',len(output),low['frame'],low['lowest_sole_gap_mm'],low['below_px'],low['below_plane_m'])
    if complete:dump(OUT/f'master_tests/sole/{take}.json',report)

if __name__=='__main__':examine(sys.argv[1],'estimate' not in sys.argv)
