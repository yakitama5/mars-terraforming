import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
import burnish,recoil
frame(639)
a=np.isin(np.load(out/'rest.npz')['g'],[56,60])
faces=grip.faces(b); faces=faces[a[faces].all(1)]
graph=c.bpy.context.evaluated_depsgraph_get()
_,_,t=recoil.grip.orient(p)
def capture(key):
    for n in (591,676,690,697,706,721):
        frame(n)
        obj=b.evaluated_get(graph)
        pts=millimeters(grip.xyz(obj,s),s['holds']['R'])
        tree=contact_check.tree(pts,faces)
        for i,j in tree.overlap(tree):
            if i>=j or (faces[i,None,:]==faces[j,:,None]).any():continue
            ids=np.r_[faces[i],faces[j]]
            print(key,n,ids,t[ids].round(1),p[ids].round(1),flush=True)
capture('orig')
print(recoil.fit(arm,s,b,w))
capture('g')
print(burnish.install(s,b,w))
