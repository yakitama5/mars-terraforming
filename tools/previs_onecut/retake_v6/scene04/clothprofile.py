"""腕の同じ位置で、原板の袖と新しい折り返しの境界を前後から検査。"""
from sections import OLD,ROOT,json,np,section,regions
from shellcheck import raster
from PIL import Image,ImageDraw
import sys

def check(name):
    board=Image.new('RGB',(1332,1136),'#0f1623')
    d=ImageDraw.Draw(board)
    labels=np.load(OLD/'topology.npz')['labels']
    for j,take in enumerate(['motion02',name]):
        folder=ROOT/take
        records={r['f']:r for r in json.loads((folder/'report.json').read_text())}
        for i,f in enumerate((270,307,325,350)):
            row=records[f]
            b=np.load(folder/f'{f*32:07}.npz')
            e,w,s=np.array([row['arms'][k][0]for k in ['R_Forearm','R_Hand','R_Upperarm']])
            xyz=b['xyz']
            t=b['tri']
            skin,cloth=regions(labels,t)
            mask=(cloth|skin)[t[:,0]]&(np.linalg.norm(xyz[t[:,0]]-e,axis=1)<.151)
            q=np.vstack([xyz,b['band']])
            tri=np.vstack([t[mask],b['band_tri']+len(xyz)])
            color=np.r_[np.where(skin[t[mask,0]],0,3),np.ones(len(b['band_tri']),int)]
            basis=np.array(section(q,e,w,s)).T
            x,y=j*666,i*284
            for k,ang in enumerate([.48,3.62]):
                c,h=np.cos(ang),np.sin(ang)
                points=basis@np.array([[1,0,0],[0,c,h],[0,-h,c]])*[6.,6.,1.]+[491.,455.,0.]
                p=raster(points,tri,color)
                board.paste(p.resize((325,228)),(x+330*k,y+45))
            d.text((x+9,y+10),f'{take}    F{f}    /    shirt ·  ivory       fold  ·  green       arm  ·  tan',font_size=17)
    board.save(ROOT/name/'profile.png')
    board.resize((733,625)).save(ROOT/name/'profile-small.png')
if __name__=='__main__':check(sys.argv[1])
