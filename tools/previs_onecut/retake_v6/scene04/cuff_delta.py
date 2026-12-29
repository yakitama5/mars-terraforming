"""同じカメラで袖口の境界と、各露光時の見える前腕の輪郭を比較。"""
from sections import ROOT,np,json,OLD,regions
from shellcheck import raster,Image,ImageDraw
import sys

def pose(v,view):
    origin=np.array(view['local'])
    aim=view['target']-origin
    aim/=np.linalg.norm(aim)
    u=np.cross(aim,[0,0,1])
    u/=np.linalg.norm(u)
    w=np.cross(aim,u)
    xyz=(v-origin)@np.stack([u,w,aim],axis=1)
    return np.c_[xyz[:,:2]/xyz[:,2,None]*view['lens']*1280./36.+[690,455],-xyz[:,2]]

def movement(name):
    source=ROOT/name
    board=Image.new('RGB',(1380,3*464),'#101623')
    draw=ImageDraw.Draw(board)
    labels=np.load(OLD/'topology.npz')['labels']
    table={}
    for j,take in enumerate(['motion03',name]):
        for i,f in enumerate((307,325,350)):
            m=np.load(ROOT/take/f'{f*32:07}.npz')
            xyz=m['xyz']
            tri=m['tri']
            mask,cloth=regions(labels,tri)
            view=json.loads((ROOT/f'gesture02/cuff/{f:04}.json').read_text())['macro']
            v=xyz[tri[:,0]]
            use=(cloth|mask)[tri[:,0]]&(np.linalg.norm(v-view['target'],axis=1)<.193)
            pts=pose(np.vstack([xyz,m['band']]),view)
            faces=np.vstack([tri[use],m['band_tri']+len(xyz)])
            colors=np.r_[np.where(mask[tri[use,0]],0,3),np.ones(len(m['band_tri']),int)]
            panel=raster(pts,faces,colors)
            board.paste(panel.resize((690,431)),(690*j,464*i+30))
            draw.text((690*j+15,464*i+2),f'{take}    F{f}    -     cuff',font_size=19)
            tag=np.array(panel)[:,:,1]==163
            y,x=np.where(tag)
            border=np.full(tag.shape[0],-1,int)
            np.maximum.at(border,y,x)
            table.setdefault(take,{})[f]=dict(rows=int((border>=0).sum()),pixels=len(x),right_px=border.tolist())
    board.save(source/'cuff-delta.png')
    board.resize((690,696)).save(source/'cuff-delta-small.png')
    (source/'cuff-delta.json').write_text(json.dumps(table,indent=2))
if __name__=='__main__':movement(sys.argv[1])
