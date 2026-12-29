"""原画と旧版・新版の色だけを比較する。"""
from pathlib import Path
import numpy as np
import cv2
import arch

out = Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/brow82'
out.mkdir(exist_ok=True)
original = cv2.imread(str(out.parent/'eyebrow78/compare.png'))[:,:,::-1]
rgb = np.fromfile(out.parent/'portrait66/check.rgb',dtype='uint8').reshape(-1,900,3)
r = np.s_[390:500,100:780]
assert np.mean(abs(original[:110]*1.-rgb[r]))<3
mask = arch.strands()
assert np.array_equal(mask,arch.strands())
assert np.all(mask[0,:,1]==0) and np.all(mask[-1,:,1]==0)
assert np.all(mask[:,0,1]==0) and np.all(mask[:,-1,1]==0)
hair,area,bed = np.moveaxis(mask[30:140,20:700,:3],2,0)[:,:,:,None]
def lin(v):
    return ((v/255+.055)/1.055)**2.4
def mix(t,a,b):
    return a*(1-t)+b*t
base = mix(.27,lin(rgb[285:395,100:780]),lin(rgb[r]))
base = mix(.86*bed,base,[.055,.024,.012])
u = np.clip((hair-.008)/.672,0,1)
fibers = mix(u**3*(10-15*u+6*u*u),base,[.027,.012,.007])
result = mix(area,lin(original[-110:]),fibers)
new = np.uint8(np.clip(255*(1.055*result**(1/2.4)-.055),0,255))
compare = np.vstack((original[:110],original[-110:],new))
cv2.imwrite(str(out/'compare.png'),compare[:,:,::-1])
for col in (slice(20,285),slice(400,650)):
    core = rgb[r][:,col,0]<170
    print([a[:,col,0][core].mean() for a in (original[-110:],new)])
