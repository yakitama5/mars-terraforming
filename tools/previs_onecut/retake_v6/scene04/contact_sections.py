"""実測点を補間して磁針を仮想的に並進し、接触時の隙間を求める。"""
import sys
from seams04 import ROOT,np,json,Patches,components
from tailoring_review import slice_mesh,Image,ImageDraw

def profile(take):
    folder=ROOT/take
    a=np.load(folder/'assembly.npz')
    y=np.array([89.,4.,-22.])
    y/=np.linalg.norm(y)
    x=np.cross([0,0,1],y)
    x/=np.linalg.norm(x)
    z=np.cross(y,x)
    coords={i:(a[f'{i}p'].astype(float)-[4.,25.,5.])@np.stack([x,y,z],1)for i in range(1,10)}
    def patch(i,mask=None):
        t=a[f'{i}t']
        mesh=Patches(t,np.arange(len(t))if mask is None else mask)
        p=coords[i].astype('d',order='C')*.001
        mesh.update(p)
        mesh.coords=p
        return mesh
    wires=components(coords[6],a['6t'])
    table={i:patch(i)for i in (1,3,4,7,8,9)}
    image=Image.new('RGB',(1540,1370),'#101b23')
    dr=ImageDraw.Draw(image)
    def segment(lines,origin,scale,color,rect):
        for x0,x1 in lines*[scale,-scale]+origin:
            if not np.any(np.minimum(x0,x1)>rect[2:]) and not np.any(np.maximum(x0,x1)<rect[:2]):
                dr.line([tuple(np.clip(v,rect[:2],rect[2:]))for v in (x0,x1)],width=3,fill=color)
    answer={}
    for sign in (-1,1):
        mask,fa=next((v,f)for v,f in wires if np.sign(coords[6][v,0].mean())==sign)
        wire=patch(6,fa)
        gap={key:wire.gap(b)for key,b in table.items()}
        contact=8 if sign<0 else 9
        assert gap[contact]<0 and gap[17-contact]>0 and gap[1]>0 and gap[4]<0
        ends=coords[6][mask & (coords[6][:,1]<-51.)]
        assert len(ends)==8
        center=ends.mean(0)
        txt_x=23 if sign<0 else 790
        dr.text((txt_x,26),f'Feed {sign:+d}    /    X = {center[0]:.3f} mm    /    1 mm grid',font_size=19)
        anchor=[txt_x+356,366]
        for h in range(-7,8):
            dr.line((anchor[0]+h*47,68,anchor[0]+h*47,668),fill='#2c414e')
        for h in range(-6,7):
            dr.line((txt_x+6,anchor[1]+47*h,txt_x+710,anchor[1]+47*h),fill='#2c414e')
        for item,color in [(1,'#edb354'),(3,'#81c6fa'),(7,'#d39179'),(contact,'#e5dcc8'),(6,'#6ee0a8')]:
            lines=slice_mesh(coords[item],a[f'{item}t'],0,center[0])
            segment(lines+[50.,-1.],anchor,47.,color,[txt_x+6,68,txt_x+710,668])
        terminal=coords[contact]
        depth=terminal[:,1].max()-center[1]
        remain=center[1]-terminal[:,1].min()
        assert depth>1 and remain>.86
        answer[str(sign)]=dict(end_mm=center.tolist(),to_parts_mm=gap,penetration_mm=depth,material_left_mm=remain)
        dr.text((txt_x,685),f'End inserted {depth:.3f} mm    /    {remain:.3f} mm inside terminal    /    brass {gap[1]:.3f} mm away',font_size=16)
    dr.text((24,734),'Gold = brass    /    rose = ceramic    /    pearl = nickel contact    /    green = lead    /    blue = glass',font_size=20)
    desk=np.load(folder/'layout.npz')
    t=desk['compass_tri']
    p=(desk['compass'].astype('d')+[.373,-.328,-.78])*1000.
    q=np.deg2rad(122)
    r=p@np.array([[np.cos(q),-np.sin(q),0.],[np.sin(q),np.cos(q),0.],[0.,0.,1.]])
    pieces=components(r,t)
    def shape(ix,dx=0.,dz=0.):
        f=Patches(t,pieces[ix][1])
        f.coords=np.ascontiguousarray((r+[dx,0.,dz])*.001)
        f.update(f.coords)
        return f
    spindle=shape(1)
    cover=shape(0)
    assert r[pieces[1][0],2].max()<18
    gaps=[]
    for dx in (0.,.05,.1,.25,.5,.75,1.):
        needle=shape(3,dx)
        gap=spindle.gap(needle)
        low=0.
        high=1.8 if gap<0 else 0.
        for _ in range(21):
            mid=(low+high)/2
            if spindle.gap(shape(3,dx,mid))<0:low=mid
            else:high=mid
        gaps.append(dict(shift_mm=dx,gap_mm=gap,required_lift_mm=high,headroom_mm=cover.gap(shape(3,dx,high))))
    answer['pivot']=gaps
    assert 0<gaps[0]['gap_mm']<.01 and gaps[-1]['required_lift_mm']>.5
    for j,dx in enumerate((0.,1.)):
        left=24+769*j
        dr.text((left,805),f'Pivot    /    transverse 122 deg    /    delta {dx:.1f} mm    /    rise {gaps[-1 if j else 0]["required_lift_mm"]:.3f} mm',font_size=19)
        for item,c in [(1,'#edb354'),(3,'#e26553')]:
            lines=slice_mesh(r,t[pieces[item][1]],1,.018)
            for k in range(1+int(j and item==3)):
                origin=[left+343,1090]
                shift=[dx*int(item==3),-17.+k*gaps[-1]['required_lift_mm']]
                segment(lines+shift,origin,92.,'#78dfbb' if k else c,[left+6,864,left+704,1300])
    dr.text((25,1323),'Gold = spindle    /    red = lower surface of needle    /    green = height required to shift 1 mm',font_size=18)
    image.save(folder/'seating.png')
    image.resize((770,685)).save(folder/'seating-small.png')
    (folder/'seating.json').write_text(json.dumps(answer,indent=2))
    print(answer)
if __name__=='__main__':profile(sys.argv[1])
