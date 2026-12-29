"""部品接合位置の投影と支持余裕。別色は連結成分の区別。"""
from sections import ROOT,np,json
from islands04 import components
from PIL import Image,ImageDraw
import sys

def panel(folder,key,mat,center,scale,limit):
    data=np.load(folder/'layout.npz')
    p=(data[key].astype(float)-[0.,0.,.78])*1000
    t=data[key+'_tri']
    q=p@np.array(mat).T
    xy=(q[:,:2]-center)*[scale,-scale]+[440,210]
    face=np.zeros(len(t),int)
    parts=components(p,t)
    for j,(v,mask)in enumerate(parts):face[mask]=j
    if key=='mug'and len(parts)==2:face[face==1]=2
    z=q[t,2].mean(1)
    mask=(z>=limit[0])&(z<=limit[1])
    tile=Image.new('RGB',(880,420),'#172332')
    d=ImageDraw.Draw(tile)
    for i in range(-46,47):
        step=5. if scale>8 else 10.
        u,v=440+i*step*scale,210+i*step*scale
        d.line((u,0,u,420),fill='#263b4a')
        d.line((0,v,880,v),fill='#263b4a')
    points=xy[t]
    ok=mask&(points[:,:,0].max(1)>0)&(points[:,:,0].min(1)<880)&(points[:,:,1].max(1)>0)&(points[:,:,1].min(1)<420)
    for ix in np.flatnonzero(ok)[np.argsort(z[ok])]:
        d.polygon(points[ix].ravel().tolist(),fill=['#a6cfde','#f0b96a','#70d2a3','#c48263'][face[ix]%4])
    return tile
def show(after):
    folder=ROOT/after
    board=Image.new('RGB',(1810,1986),'#101721')
    d=ImageDraw.Draw(board)
    elevation=[[1,0,0],[0,0,1],[0,-1,0]]
    s,c=np.sin(np.deg2rad(18)),np.cos(np.deg2rad(18))
    cup=[[c,-s,0],[0,0,1],[-s,-c,0]]
    props=[('mug','Cup   /   fired handle',cup,[-826*c-401*s+25.,53],4.,[-900,0]),
        ('square','Triangles   /   stack',elevation,[-279,2.5],8.,[-200,0]),
        ('lamp','Chain   /   ceiling and return',elevation,[-672.4,338.],4.,[-710,-617]),
        ('dividers','Dividers   /   axle',elevation,[-804.68,13.],14.,[-249,-245.])]
    for i,(key,label,mat,center,scale,limit)in enumerate(props):
        for j,take in enumerate(('walnut07',after)):
            x,y=17+898*j,12+491*i
            d.text((x,y+5),f'{take}     /     {label}',font_size=21)
            board.paste(panel(ROOT/take,key,mat,center,scale,limit),(x,y+40))
    board.save(folder/'casting.png')
    board.resize((905,993)).save(folder/'casting-small.png')
if __name__=='__main__':show(sys.argv[1])
