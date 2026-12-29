"""各指と顔の最近点を通る断面。支持位置の幾何学だけを検査。"""
from fitting import ct,lib,np,Patches,OLD,ROOT,json
from tailoring_review import slice_mesh
from PIL import Image,ImageDraw
import sys

def inspect(take):
    folder=ROOT/take
    labels=np.load(OLD/'topology.npz')['labels']
    fingers=['Index','Thumb','Mid','Ring','Pinky']
    color=['#ffb577','#8cd9fd']
    board=Image.new('RGB',(1520,878),'#101923')
    ink=ImageDraw.Draw(board)
    ink.text((14,18),'Left fingers and chin    /    closest section    /    5 mm grid',font_size=24)
    ink.text((1020,20),'Finger',fill=color[0],font_size=20)
    ink.text((1170,20),'Face',fill=color[1],font_size=20)
    rows={}
    for j,f in enumerate((110,120,130)):
        a=np.load(folder/f'{f*32:07}.npz')
        p=np.ascontiguousarray(a['xyz'],float)
        t=a['tri']
        face=Patches(t,np.isin(labels,('Head','Neck'))[t].any(1))
        face.update(p)
        row=rows[f]={}
        for i,key in enumerate(fingers):
            pad=Patches(t,np.char.startswith(labels,'L_'+key)[t].any(1))
            pad.update(p)
            d=np.zeros(15)
            hits=lib.pair_distance(pad.buf,face.buf,0,.15,d.ctypes.data)
            x,y=d[3:6],d[6:9]
            assert not hits and abs(np.linalg.norm(x-y)-d[0])<1.e-8
            row[key]=dict(gap_mm=d[0]*1000.,digit_mm=(x*1000).tolist(),chin_mm=(y*1000).tolist())
            axis=(y-x)/d[0]
            third=np.cross(axis,[0.,1.,0.])
            third/=np.linalg.norm(third)
            second=np.cross(third,axis)
            q=(p-(x+y)/2.)@np.asarray([axis,second,third]).T*1000.
            tile=Image.new('RGB',(296,224),'#1a2834')
            draw=ImageDraw.Draw(tile)
            scale=8 if i<3 else 4
            for n in range(-8,9):
                u,v=148+n*scale*5,112+n*scale*5
                draw.line((u,0,u,224),fill='#30485b')
                draw.line((0,v,296,v),fill='#30485b')
            for patch,c in zip([pad,face],color):
                for u,v in slice_mesh(q,patch.tri,2,0.):
                    draw.line([tuple(w*[scale,-scale]+[148,112])for w in (u,v)],fill=c,width=2)
            draw.line((148-d[0]*scale*500,112,148+d[0]*scale*500,112),fill='#fef8de')
            ink.text((12+i*302,64+j*269),f'F{f}   {key}   {d[0]*1000.:.3f} mm',font_size=17)
            board.paste(tile,(9+i*302,94+j*269))
    (folder/'jawcontact.json').write_text(json.dumps(rows,indent=2))
    board.save(folder/'jawcontact.png')
    board.resize((760,439)).save(folder/'jawcontact-small.png')
if __name__=='__main__':inspect(sys.argv[1])
