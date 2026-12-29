"""灯具座標で軸受け断面を取り、night11の接写に投影した玉と線材の幅を測る。"""
from pullTest import *
from tailoring_review import slice_mesh
from PIL import Image,ImageDraw
from pathlib import Path

def widths(p,t):
    ref=json.loads((ROOT/'night11/lamp/0120.json').read_text())['macro']
    s,c=np.sin(np.deg2rad(38)),np.cos(np.deg2rad(38))
    world=p@np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]])+[-718,620,1057]
    z=np.subtract(ref['target'],ref['local'])
    z/=np.linalg.norm(z)
    u=np.cross(z,[0.,0.,1.])
    u/=np.linalg.norm(u)
    proj=(world-1000*np.array(ref['local']))@np.stack([u,np.cross(u,z),z],axis=1)
    # 縦の正方向はカメラの上、画像の原点は左上。
    proj[:,:2]=proj[:,:2]/proj[:,2:]*ref['lens']*1280./36.*[1.,-1.]+[640,360]
    tri=proj[t]
    a,b=tri[:,:,1].min(1),tri[:,:,1].max(1)
    info=[]
    for level in np.arange(292.,410.,.125):
        crossing=slice_mesh(proj,t[(a<level)&(b>=level)],1,level)
        x=crossing[:,:,0]
        info.append([float(level),float(x.min()),float(x.max()),float(np.ptp(x))])
    return info

def report(name):
    assert name.startswith('fitChain')
    folder=ROOT/name
    board=Image.new('RGB',(1840,1030),'#101b26')
    label=ImageDraw.Draw(board)
    label.text((27,15),'I06k    /    lamp pull     /     measured axial sections, mm',font_size=24)
    summary={}
    for j,take in enumerate(['fit56',name]):
        mesh=np.load(ROOT/take/'assembly.npz')
        p,t,m=[mesh['5'+x]for x in 'ptm']
        table=widths(p,t)
        summary[take]=table
        print(take,'width in px',span(x[3] for x in table),'at y310 / 328',table[144],table[288])
        x=249+498*j
        label.text((x-190,78),take+'     /     1 mm grid',font_size=19)
        y=566
        h=LOW+PITCH*26.5
        for a in range(-2,3):label.line((x+84*a,119,x+84*a,985),fill='#273946')
        for a in range(-5,6):label.line((x-215,y+84*a,x+215,y+84*a),fill='#273946')
        for component in np.unique(m):
            section=slice_mesh(p,t[m==component],1,CENTER[1]+.0045)
            seg=section-[CENTER[0]-.0047,h]
            for a,b in seg[np.abs(seg[:,:,1]).max(1)<5.2]:
                color=['#dab27a','#e1b869','#82dcd2'][component]
                label.line([tuple(i)for i in [a*[84,-84]+[x,y],b*[84,-84]+[x,y]]],fill=color,width=2)
            if j:
                seg-=np.array([0.,HALF])
                for a,b in seg[np.abs(seg[:,:,1]).max(1)<1.68]:
                    label.line([tuple(i*[170,-170]+[1410,423])for i in (a,b)],fill=color,width=3)
    label.text((1150,78),'Swivel detail    /    2x',font_size=19)
    for i,title in enumerate(['Hollow bead     4.40 mm','Shell                0.27 mm','Bore                 1.35 mm','Head                1.66 mm','Pin                    0.61 mm']):
        label.text((1230,730+41*i),title,font_size=21,fill='#e1b869'if i<3 else'#82dcd2')
    board.save(folder/'section.png')
    (folder/'projection.json').write_text(json.dumps(summary))
    for key in ('pullTest.py','pullSection.py'):
        (folder/key).write_bytes(Path(__file__).with_name(key).read_bytes())

if __name__=='__main__':report(sys.argv[1])
