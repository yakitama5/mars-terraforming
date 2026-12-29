from pathlib import Path
from PIL import Image
import numpy as np,json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]/'assets/v6_retake_assets/scene04'
im=np.array(Image.open(HERE/'graduations.png'))
for side,n in ((im,441),(im[::-1,::-1],273)):
    def strips(y):
        ids=np.flatnonzero(side[y]>100)
        return [x for x in np.split(ids,np.where(np.diff(ids)>1)[0]+1)if len(x)]
    assert len(strips(17))==n
    print('marks',n,'major',len(strips(238)),'width mm',len(strips(238)[0])*.05)
sys.path.insert(0,str(HERE.parent/'scene04'))
from bearing08 import axis
for f in [230,270,290,307,325,350]:
    p=ROOT/f'motion12/{f*32:07}.npz'
    if not p.exists():continue
    cam=json.loads((ROOT/f'masterV6_01/frames/{f:04}.json').read_text())['camera']
    eye=(np.array(cam['position_m'])-[94.09386533184,22.93312232561,-15.22000038147])@axis()
    rot=axis().T@np.array(cam['camera_world'])[:3,:3]
    q=(np.load(p)['rule']-eye)@rot
    xy=q[:,:2]/q[:,2:]*[-1,1]*(cam['lens_mm']*1280/36)
    direction=np.linalg.svd(xy-xy.mean(0),full_matrices=False)[2][0]
    length=np.ptp(xy@direction)
    print(f,round(length,1),np.round(length/455.6*np.array([.42,.85]),3))
