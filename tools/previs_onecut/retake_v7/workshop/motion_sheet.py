"""本番カメラの画角と逆側の形状比較。CPU調査専用で本番画に重ねない。"""
from pathlib import Path
import sys
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OUT = BASE/'assets/v7_retake_assets/workshop'
sys.path.insert(0,str(BASE/'retake_v6/rest81'))
import front


def sheet(folder, frames, title, other=False):
    obj = np.load(folder/'profile.npz')
    values = obj['xyz']
    records = obj['records']
    select = np.char.startswith(obj['tags'], 'L_Index')
    triangles = obj['triangles']
    images = []
    for frame in frames:
        ix = int(np.flatnonzero(records[:,0]==frame)[0])
        f, focal = records[ix]
        xyz = values[ix].astype(float)
        target = xyz[select].mean(0)
        if other:
            # 窓側から斜め40度下に振る。手のひらと顎の奥の接点を同時に見る。
            axis = np.array([-.89, -.27, -.41])
            axis /= np.linalg.norm(axis)
            across = np.cross([0, 1, 0], axis)
            across /= np.linalg.norm(across)
            up = np.cross(axis, across)
            xyz = (xyz-target) @ np.array([across,up,axis]).T - [0,0,1450]
            focal = 1010.
            target = xyz[select].mean(0)
        center = np.rint([640,360]+[1,-1]*target[:2]*focal/-target[2]).astype(int)
        box = (center[0]-83,center[1]-67,166,157)
        img = front.view(xyz,triangles,focal,2,box=box)
        cv2.putText(img,str(frame),(6,24),0,.74,233,1,cv2.LINE_AA)
        images.append(img)
    while len(images)%4:
        images.append(images[0]*0)
    assert cv2.imwrite(str(folder/(title+'.png')),
                       np.vstack([np.hstack(images[i:i+4]) for i in range(0,len(images),4)]))


if __name__=='__main__':
    folder = OUT/sys.argv[1]
    sheet(folder, [57,73,87,120,129,132,134,136,138,140,142,144,147,150,153,156,159,162,165,172],
          'motion')
    sheet(folder, [73,120,132,135,140,150,159,165], 'reverse', True)
