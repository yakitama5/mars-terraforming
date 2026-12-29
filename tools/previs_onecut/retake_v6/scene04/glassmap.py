"""支給バンカーズランプの接続島と内外壁の断面の採寸。"""
from sections import ROOT,np
from collections import Counter

def islands():
    m=np.load(ROOT/'walnut05/layout.npz')
    p=m['lamp'].astype(float)
    t=m['lamp_tri']
    points,idx=np.unique(p,axis=0,return_inverse=True)
    ix=np.arange(len(points))
    a,b=idx[t.ravel()],idx[np.roll(t,1,axis=1).ravel()]
    while True:
        q=ix.copy()
        np.minimum.at(ix,a,q[b])
        np.minimum.at(ix,b,q[a])
        ix=ix[ix]
        if np.array_equal(q,ix):break
    tags=ix[idx]
    return p,t,tags

if __name__=='__main__':
    p,t,tags=islands()
    for i,n in Counter(tags).most_common(28):
        a=p[tags==i]
        print(i,n,(a.min(0)*1000).round(1),(a.max(0)*1000).round(1))

def local(p):
    c,s=np.cos(np.deg2rad(38)),np.sin(np.deg2rad(38))
    return ((p-[-.718,.62,1.057])@np.array([[s,c,0.],[c,-s,0.],[0.,0.,1.]]))*1000

def survey():
    from tailoring_review import slice_mesh
    from PIL import Image,ImageDraw
    p,t,tags=islands()
    q=local(p)
    img=Image.new('RGB',(1510,1040),'#0d151e')
    draw=ImageDraw.Draw(img)
    for k,(i,z)in enumerate([(1,35),(1,0),(0,17),(0,-100),(2,15),(2,55)]):
        x,y=375+(k%2)*750,245+(k//2)*300
        if i==2:y-=42
        for v in range(-160,200,20):
            draw.line((x+v*2,y-206,x+v*2,y+80),fill='#213244')
        for v in range(-40,120,20):
            draw.line((x-360,y-2*v,x+360,y-2*v),fill='#213244')
        for a,b in slice_mesh(q,t,i,z):
            if i!=2 and a[1]<-40:continue
            draw.line([tuple(a*[2,-2]+[x,y]),tuple(b*[2,-2]+[x,y])],fill='#addfee',width=2)
        draw.text((x-305,y-220),f'{i} = {z} mm',font_size=15)
    img.save(ROOT/'lamp_section.png')
    for i in range(-60,101,10):
        r=q[np.abs(q[:,2]-i)<2.]
        print(i,len(r), r[:,:2].min(0).round(1),r[:,:2].max(0).round(1))

def classify(p,t):
    # ランプ長軸u、短軸v、高さh。内壁・外壁は光源に対する面法線で分ける。
    q=local(p)
    center=q[t].mean(1)
    u,v,h=center.T
    r=np.hypot(u-17.,v-10.)
    lip=h-.05650641*u-.08078282*v+4.16974
    # 左の支柱とつまみ、ソケット、引き紐の穴をガラスから外す。
    hardware=(u< -112.)|((v< -91.)&(u< -28.)&(h<52.))|((u< -41.)&(np.hypot(v-26.,h-27.)<18.2))
    hardware|=(u> -103.)&(u< -40.)&(np.hypot(v-21.,h-27.)<21.)
    diffuser=(u> -79.)&(u<42.)&(v<54.)&(v> -37.)&(h<67.)&(h> -9.)
    shade=(lip> -1.68)&((r>69.)|(h>=63.))&~hardware
    # local は鏡映を含むので、内面の符号はランプ空間の外積の正側。
    a,b,c=q[t].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    n/=(np.linalg.norm(n,axis=1)[:,None]+1.e-10)
    incidence=np.sum((center-[15.,10.,0.])*n,1)
    interior=shade&(incidence>11.)&(lip>.72)
    return shade,interior,diffuser,lip,incidence

def check():
    from PIL import Image,ImageDraw
    p,t,tags=islands()
    shade,interior,diffuser,lip,incidence=classify(p,t)
    face=shade.astype(int)+interior+3*diffuser
    print('faces',Counter(face))
    q=local(p)
    board=Image.new('RGB',(1380,940),'#0f1623')
    d=ImageDraw.Draw(board)
    for i,(a,b,c) in enumerate([(0,2,1),(1,2,0),(0,1,2),(0,2,1)]):
        origin=np.array([350+690*(i%2),255+455*(i//2)])
        pts=q[:,[a,b]]*[1.93,-1.93]+origin
        order=np.argsort(q[t,c].mean(1))
        if i==3:order=order[q[t[order],c].mean(1)<15.]
        for j in order:
            if q[t[j],2].mean()< -97:continue
            d.polygon(pts[t[j]].ravel().tolist(),fill=['#ae7b42','#29a374','#dfa962','#fff6d2'][face[j]])
    board.save(ROOT/'lamp_faces.png')

def projection(name):
    from PIL import Image,ImageDraw
    folder=ROOT/name
    assembly=np.load(folder/'assembly.npz')
    parts=len(assembly.files)//3
    points=[assembly[f'{i}p']for i in range(parts)]
    q=np.concatenate(points)
    t=np.concatenate([assembly[f'{i}t']+offset for i,offset in enumerate(np.cumsum([0]+list(map(len,points[:-1]))))])
    face=np.concatenate([assembly[f'{i}m']for i in range(parts)])
    print('assembly',parts,Counter(face))
    board=Image.new('RGB',(1380,940),'#0f1623')
    d=ImageDraw.Draw(board)
    centers=q[t].mean(1)
    for i,(a,b,c) in enumerate([(0,2,1),(1,2,0),(0,1,2),(0,2,1)]):
        origin=np.array([350+690*(i%2),255+455*(i//2)])
        pts=q[:,[a,b]]*[1.93,-1.93]+origin
        depth=centers[:,c]
        order=np.argsort(depth if i!=2 else -depth)
        if i==3:order=order[depth[order]<15.]
        for j in order[centers[order,2]>= -97]:
            d.polygon(pts[t[j]].ravel().tolist(),fill=['#ae7b42','#29a374','#dfa962','#fff6d2'][face[j]])
        d.text((28+690*(i%2),14+455*(i//2)),['Front','End','Under','Section   V = 15 mm'][i],font_size=18)
    board.save(folder/'lamp_faces.png')
    board.resize((828,564)).save(folder/'lamp_faces_small.png')
