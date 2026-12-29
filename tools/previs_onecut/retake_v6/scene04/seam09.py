from cuff_delta import pose
from bandcheck import reconstruction
from sections import *
import sys
def mapping(take='motion08',f=325):
 m=np.load(ROOT/take/f'{f*32:07}.npz')
 src=np.load(ROOT/'turnbackF.npz')
 v=json.loads((ROOT/f'gesture05/cuff/{(f if f!=290 else 307):04}.json').read_text())['macro']
 def pix(p):return pose(p,v)-[50,95,0]
 p,n=reconstruction(m,src)
 return m,pix,p,n
if __name__=='__main__':
 m,pix,p,n=mapping()
 q=pix(p).reshape(26,80,3)
 for x,y in [(550,480),(575,462),(616,430),(572,501),(482,575),(640,417)]:
    d=np.linalg.norm(q[:,:,:2]-[x,y],axis=-1)
    print(x,y,[(int(i),int(j),round(float(d[i,j]),2),round(float(q[i,j,2]),3)) for i,j in zip(*np.unravel_index(d.argsort(axis=None)[:4],d.shape))])
 for j in range(0,80,4):
    print(j,q[0,j].round(3),q[22,j].round(3))
