"""旧原板の検査用に保存された1/8コマ標本で軸方向と半径方向を分離。"""
import sys
import numpy as np
from evidence import V4,V5,read,json


def baseline(take):
    rows=[]
    for row in read(V4/'scene02/final02/camera.json')['rows']:
        if not 580<=row['frame']<=721:continue
        pose=row['B']['points']
        axis=np.subtract(pose['tip'],pose['butt'])
        axis/=np.linalg.norm(axis)
        offset=np.subtract(pose['R_Hand'],pose['grip'])
        rows.append(dict(old=row['frame'],axial_mm=1000*(axis@offset),
                         radial_mm=1000*np.linalg.norm(np.cross(axis,offset))))
    pre=[r for r in rows if r['old']<=720]
    before={k:float(np.ptp([r[k]for r in pre])) for k in ('axial_mm','radial_mm')}
    print(len(pre),before)
    (V5/take/'qa/old_grip.json').write_text(json.dumps(dict(variation_mm=before,samples=len(pre),rows=rows)))


if __name__=='__main__':baseline(sys.argv[1])
