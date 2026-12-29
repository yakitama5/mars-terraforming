"""同一座標系で、方位磁針の軸切断と電球の長軸切断を比較。"""
from seams04 import ROOT,np,components,json,Patches,combinations
from tailoring_review import slice_mesh,Image,ImageDraw
import sys

def panels(take):
    dest=ROOT/take
    image=Image.new('RGB',(1600,1536),'#0f1720')
    dr=ImageDraw.Draw(image)
    def draw(lines,origin,scale,color):
        for a,b in lines*[scale,-scale]+origin:
            dr.line((tuple(a),tuple(b)),fill=color,width=3)
    for j,case in enumerate(['walnut08',take]):
        data=np.load(ROOT/case/'layout.npz')
        p=(data['compass']+[.373,-.328,-.78])*1000
        t=data['compass_tri']
        y=250+335*j
        for i,deg in enumerate([32,140]):
            angle=np.deg2rad(deg)
            c,s=np.cos(angle),np.sin(angle)
            x=400+800*i
            q=p@np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
            dr.text((x-370,y-230),case+'   /   '+str(deg)+' degrees',font_size=18)
            for k in range(4):dr.line((x-370,y-60*k,x+370,y-60*k),fill='#263343')
            for v,f in components(q,t):
                color='#ecad61' if q[v,2].min()<.5 else '#65d1f8' if np.ptp(q[v,0])>62 and q[v,2].min()<10 or q[v,2].min()>21 else '#ff6559' if q[v,2].min()>12 else '#eee5ba'
                draw(slice_mesh(q,t[f],1,.02),(x,y),6.,color)
    for j,name in enumerate(['fit23',take]):
        data=np.load(ROOT/name/'assembly.npz')
        meshes={}
        y=883+j*416
        axis=np.array([89.,4.,-22.])
        axis/=np.linalg.norm(axis)
        x=np.cross([0,0,1],axis)
        x/=np.linalg.norm(x)
        z=np.cross(axis,x)
        dr.text((20,y-223),name+'    /    socket through lamp axis    /    green = feed wires projected',font_size=18)
        for h in range(-2,3):dr.line((15,y-80*h,1585,y-80*h),fill='#263343')
        for i,color in zip([1,2,3,4,6,7,8,9],['#eca456','#af8134','#66cdff','#ffecc5','#71e7ba','#cc967c','#7edaef','#beaeea']):
            if str(i)+'p' not in data:continue
            p=(data[str(i)+'p'].astype(float)-[4.,25.,5.])@np.stack([axis,x,z],1)
            t=data[str(i)+'t']
            b=Patches(t,np.arange(len(t)))
            b.update(p*.001)
            meshes[i]=b
            lines=p[t][:,:2,:][:,:,[0,2]] if i==6 else slice_mesh(p,t,1,.02)
            draw(lines,(1040,y),8.,color)
        cross={f'{a}/{b}':meshes[a].gap(meshes[b]) for a,b in combinations(meshes,2)}
        print(name,cross)
        if j:(dest/'socket.json').write_text(json.dumps(cross,indent=2))
    image.save(dest/'instrument.png')

if __name__=='__main__':panels(sys.argv[1])

