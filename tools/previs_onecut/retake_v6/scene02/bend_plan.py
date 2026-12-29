"""候補形の事前投影。旧メッシュを正面から見た包絡で選別し、採用前は体表と三角形交差を検査。"""
import numpy as np
from board import DEST,read
import flex


def project(az,pose,frame):
    where=DEST/'branch01'
    p=np.load(where/'stem.npz')
    cam=np.array(read(DEST/f'oat05/frames/{int(frame):04}.json')['camera']['camera_world'])
    body=np.load(where/f'{int(frame*8)}.npz')
    base=p['xyz']
    pts=flex.bent(base*flex.SCALE,az,pose)
    pts[:,:2]+=(base[:,2:]/.62)**2*body['wind']*flex.SCALE[:2]
    q=(p['root']+pts-cam[:3,3])@cam[:3,:3]
    pix=np.array([427.,240.])+q[:,:2]/(-q[:,2:])*24.6*854/36*np.array([1,-1])
    active=np.vstack([pts[:288].reshape(-1,6,3).mean(axis=1),pts[288:]])
    surf=body['xyz']
    low=surf[(surf[:,1]<.28)&(surf[:,0]<.35)]
    lut=np.full((125,218),.5)
    for s in [low]:
        y=np.clip(((s[:,1]+.92)*100).astype(int),0,124)
        z=np.clip((s[:,2]*200).astype(int),0,217)
        np.minimum.at(lut,(y,z),s[:,0])
    lut=np.minimum.reduce([np.roll(lut,(i,j),axis=(0,1))for i in range(-1,2)for j in range(-2,3)])
    y=np.clip(((active[:,1]+.92)*100).astype(int),0,124)
    z=np.clip((active[:,2]*200).astype(int),0,217)
    gap=lut[y,z]-active[:,0]
    m=gap.argmin()
    print(az,pose,frame,'axis',pix[285].round().astype(int).tolist(),'bnd',np.percentile(pix[288:,1],[1,99]).round().astype(int).tolist(),
          'mm',round(gap.min()*1000),np.round(active[m]*1000).astype(int).tolist())


if __name__=='__main__':
    for az in [36,44,50,60]:
        for pose in [[32,27,18,12,5],[47,39,21,17,6],[63,48,25,15,9],[75,56,29,25,12]]:
            project(az,pose,538.5)
            project(az,pose,539.5)
