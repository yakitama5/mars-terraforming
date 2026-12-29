"""顎を受ける部位を実メッシュで測り、同じカメラ位置で輪郭を比較する。"""
from fitting import ROOT,OLD,np,json,Patches,rotation
from PIL import Image,ImageDraw
import sys

def axis():
    c,s=np.cos(np.deg2rad(63)),np.sin(np.deg2rad(63))
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])

def eye(f,take='gesture04'):
    c=json.loads((ROOT/take/'frames'/f'{f:04}.json').read_text())['camera']
    loc=(np.array(c['position_m'])-[94.09386533184,22.93312232561,-15.22000038147])@axis()
    return loc,axis().T@np.array(c['camera_world'])[:3,:3],c['lens_mm']*1280/36

def bearing(take):
    labels=np.load(OLD/'topology.npz')['labels']
    img=Image.new('RGB',(1480,1100),'#122032')
    draw=ImageDraw.Draw(img)
    complete={}
    loc,rot,px=eye(120)
    def image(p):
        xyz=(p-loc)@rot
        return xyz[...,:2]/xyz[...,2,None]*[-px,px]
    for i,name in enumerate(('motion07',take)):
        result=complete[name]={}
        for j,f in enumerate((110,120,130)):
            m=np.load(ROOT/name/f'{32*f:07}.npz')
            xyz=m['xyz'].astype('d')
            t=m['tri']
            masks={k:v for k,v in {'face':np.isin(labels,['Head','Neck']),
                'left':np.char.startswith(labels,'L_'),
                'index middle':labels=='L_Index2','index tip':labels=='L_Index3',
                'thumb':labels=='L_Thumb3','middle':labels=='L_Mid3'}.items()}
            surfaces={}
            for key,v in masks.items():
                if key=='left':continue
                surf=surfaces[key]=Patches(t,v[t].any(1))
                surf.update(xyz)
            gaps=result[f]={k:ob.gap(surfaces['face'])for k,ob in surfaces.items() if k!='face'}
            gaps['aperture']=surfaces['index tip'].gap(surfaces['thumb'])
            tile=Image.new('RGB',(714,300),'#233a51')
            ink=ImageDraw.Draw(tile)
            xy=(image(xyz)-image([.335,.556,1.116]))*6.+[380,145]
            visible=((xy>[-55,-55])&(xy<[780,350])).all(1)
            for k,color in [('left','#c58e57'),('middle','#a66140'),('thumb','#d79b77'),('index tip','#ffc074'),('index middle','#f4e8bd'),('face','#84c7dd')]:
                for tri in t[(masks[k]&visible)[t].any(1)]:
                    ink.polygon(xy[tri].ravel().tolist(),fill=color)
            x=10+i*737;y=7+j*365
            draw.text((x+3,y),f'{name}   /   F{f}    index middle {gaps["index middle"]:.3f} mm    tip {gaps["index tip"]:.3f} mm',font_size=19)
            img.paste(tile,(x,y+27))
            draw.text((x+3,y+330),f'Thumb-to-tip {gaps["aperture"]:.2f} mm    /    F120 fixed projection, 6x, surface masks',font_size=15)
    img.save(ROOT/take/'bearing.png')
    img.resize((740,550)).save(ROOT/take/'bearing-small.png')
    (ROOT/take/'bearing.json').write_text(json.dumps(complete,indent=2))
    print(complete)
if __name__=='__main__':bearing(sys.argv[1])
