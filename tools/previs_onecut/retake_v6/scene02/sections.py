import numpy as np,sys
from board import DEST
a=np.load(DEST/sys.argv[1]/'points.npz')
x,y,z=a['points'].T
w=a['mix']
for n in range(44,150,4):
    test=abs(z-n)<2.
    if test.sum()<2:continue
    print(n,test.sum(),np.round(np.array([np.percentile(a[test],[1,50,99])for a in (x,y,w)]).ravel(),2))
