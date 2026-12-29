"""紙の法線・目盛りの長手軸に沿った断面と、検査画角に対する上縁の遮蔽。"""
from sections import ROOT,OLD,json,np
from PIL import Image,ImageDraw
from tailoring_review import slice_mesh
from fitting import Patches

def draw(after):
    dest=ROOT/after
    panel=Image.new('RGB',(1670,1080),'#111d2a')
    g=ImageDraw.Draw(panel)
    topology=np.load(OLD/'topology.npz')
    v=np.array([.286,1.,0.])
    v/=np.linalg.norm(v)
    cross=np.cross(v,[0.,0.,1.])
    basis=np.stack([cross,v,[0.,0.,1.]],1)
    colors=['#db974e','#80b5ec','#63d0ad']
    for k,name in enumerate(['motion05','motion06',after]):
        x=430+550*k
        data=np.load(ROOT/name/'0009280.npz')
        records=json.loads((ROOT/name/'report.json').read_text())
        r=next(row for row in records if row['f']==290)
        offset=np.array(r['tip'])*1000
        offset[2]=782.5
        def warp(p):return (p*1000.-offset)@basis
        for j in range(-5,2):
            g.line((x+68*j,130,x+68*j,647),fill='#314153')
        for j in range(8):
            g.line((x-383,615-j*68,x+99,615-j*68),fill='#314153')
        g.text((x-380,55),name,font_size=23,fill=colors[k])
        g.text((x-380,87),'F290  /  grid 1 mm',font_size=16)
        def trace(lines,color):
            for a,b in lines:
                if max(a[0],b[0])< -5.65 or min(a[1],b[1])>6.98:continue
                pts=[tuple(np.clip(q*[68,-68]+[x,615],[x-383,130],[x+99,649]))for q in [a,b]]
                g.line(pts,fill=color,width=3)
        mesh=warp(data['rule'].astype(float))
        trace(slice_mesh(mesh,topology['ruler'],0,.001),colors[k])
        trace(slice_mesh(warp(data['pen'].astype(float)),topology['pencil'],0,.001),'#f1deae')
        g.line((x-382,615,x+104,615),fill='#bfc5c7',width=2)
        g.line((x-35,615,x+35,615),fill='#f25c4d',width=5)
        view=json.loads((ROOT/'gesture03/frames/0325.json').read_text())['camera']
        c,s=np.cos(np.deg2rad(63)),np.sin(np.deg2rad(63))
        eye=warp((np.array(view['position_m'])-[94.09386533,22.93312233,-15.22000038])@np.array([[c,-s,0],[s,c,0],[0,0,1.]]))
        border=eye+(mesh-eye)*(-eye[2]/(mesh[:,2]-eye[2]))[:,None]
        edge=border[:,1].max()
        trace(np.array([[[edge,0.],[edge+(eye[1]-edge)*6.9/eye[2],6.9]]]),'#bbafec')
        g.text((x-382,670),f'F325 projected edge   {edge:+.3f} mm',font_size=20)
        def patch(name,tag):
            t=topology[tag]
            q=Patches(t,np.arange(len(t)))
            q.xyz=data[name].astype(float)
            q.update(q.xyz)
            return q
        measured=patch('pen','pencil').gap(patch('rule','ruler'))
        g.text((x-382,711),f'F290 gap   {measured:.3f} mm',font_size=20)
    g.text((49,774),'Violet: sightline from F325 through ruler edge.   Red: width of graphite.   Negative: line centre clear.',font_size=20)
    g.text((49,826),'Release   /   0 to 3.5 mm    /    F307 to F312',font_size=19)
    path=[]
    for r in records:
        if 307<=r['f']<=312:
            path.append((65+300*(r['f']-307),1000-38*r['guide_mm']))
    for i in range(6):
        x=65+300*i
        g.line((x,860,x,1004),fill='#3d5369')
        g.text((x-18,1015),str(307+i),font_size=18)
    g.line(path,fill='#63d0ad',width=3)
    panel.save(dest/'edge.png')
    panel.resize((835,540)).save(dest/'edge-small.png')
if __name__=='__main__':
    import sys
    draw(sys.argv[1])
