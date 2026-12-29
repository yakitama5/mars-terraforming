"""斜面や口金の小さな段差が面中心ソートで欠けないよう画素単位で深度を解く。"""
from sections import ROOT,np
from PIL import Image,ImageDraw
import sys

def raster(vertices,tri,face,clip=False):
    points=vertices[tri]
    lo=np.clip(np.floor(points[:,:,:2].min(1)),[0,0],[1379,909]).astype(int)
    hi=np.clip(np.ceil(points[:,:,:2].max(1)),[0,0],[1379,909]).astype(int)
    depth=np.full(1380*910,-np.inf)
    material=np.zeros(depth.shape,int)
    for start in range(0,len(points),4500):
        i=slice(start,start+4500)
        size=hi[i]-lo[i]+1
        count=size.prod(1)
        assign=np.repeat(np.arange(len(count)),count)
        k=np.arange(len(assign))-(np.cumsum(count)-count)[assign]
        x=lo[i][assign,0]+k%size[assign,0]
        y=lo[i][assign,1]+k//size[assign,0]
        a,b,c=points[i].transpose(1,0,2)
        u=b-a
        v=c-a
        denom=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        px=x-a[assign,0]
        py=y-a[assign,1]
        with np.errstate(divide='ignore',invalid='ignore'):
            w=(px*v[assign,1]-py*v[assign,0])/denom[assign]
            t=(py*u[assign,0]-px*u[assign,1])/denom[assign]
            ok=(w>=0)&(t>=0)&(w+t<=1)
        j=assign[ok]
        ids=(y*1380+x)[ok]
        z=a[j,2]+w[ok]*u[j,2]+t[ok]*v[j,2]
        if clip:
            below=z<=15.
            z,j,ids=z[below],j[below],ids[below]
        np.maximum.at(depth,ids,z)
        keep=depth[ids]==z
        material[ids[keep]]=face[i][j[keep]]+1
    palette=np.array([[15,22,35],[174,123,66],[41,163,116],[223,169,98],[255,246,210]],'uint8')
    return Image.fromarray(palette[material.reshape(910,1380)])

def project(folder):
    assembly=np.load(folder/'assembly.npz')
    parts=len(assembly.files)//3
    points=[assembly[f'{i}p']for i in range(parts)]
    q=np.concatenate(points)
    t=np.concatenate([assembly[f'{i}t']+offset for i,offset in enumerate(np.cumsum([0]+list(map(len,points[:-1]))))])
    face=np.concatenate([assembly[f'{i}m']for i in range(parts)])
    board=Image.new('RGB',(2760,1820),'#0f1623')
    draw=ImageDraw.Draw(board)
    for i,(a,b,c) in enumerate([(0,2,1),(1,2,0),(0,1,2),(0,2,1)]):
        origin=(1380*(i%2),910*(i//2))
        pts=q[:,[a,b,c]]*[3.86,-3.86,1 if i!=2 else -1]+[700,510,0]
        mask=(q[t,2].max(1)>-103)
        if i==3:mask&=q[t,c].min(1)<15.
        board.paste(raster(pts,t[mask],face[mask],i==3),origin)
        draw.text((origin[0]+52,origin[1]+28),['Front','End','Under','Section   V = 15 mm'][i],font_size=36)
    board.save(folder/'lamp_depth.png')
    board.resize((828,546)).save(folder/'lamp_depth_small.png')

if __name__=='__main__':project(ROOT/sys.argv[1])
