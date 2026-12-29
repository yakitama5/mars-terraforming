"""I03c 手根を連続した楕円断面に整え、節・爪床と押さえた末節の輪郭を指ごとに分ける。"""
import numpy as np
from mathutils import Matrix
from materials import Shader
from daylight import feed
from footing import get_xyz
from underfur import step,scalar
import grip,opposition


def fingertips(p,q,nails,margin):
    """末節の傾きに沿った半楕円。爪床と左右の側壁を一枚の曲面にする。"""
    x,y,z=p.T
    for j,(axis,roll,size,width,length) in enumerate([
        (48.52,.015,1.,6.25,6.3),(16.86,.145,1.02,6.44,6.8),
        (-16.61,.208,.97,5.76,6.2),(-45.34,.29,.945,4.84,5.32)]):
        # opposition.skin の末節中心。母指と四指の境界を元の開閉キーに合わせる。
        mask=(abs(x-axis)<14)&(y>6)&(y<41)&(z<1.1+5*step((36-x)/8))&(z>-32)
        a,b,c=p[mask].T
        u=a-axis
        dy=b-(20*np.cos(roll)+12*np.sin(roll))
        dz=c-(20*np.sin(roll)-12*np.cos(roll))
        angle=.39-roll
        depth=dy*np.cos(angle)-dz*np.sin(angle)
        along=dy*np.sin(angle)+dz*np.cos(angle)
        # 爪の側をやや扁平にした断面。指腹が革巻きから離れた所でだけ幅を戻す。
        outer=step((np.hypot(b,c)-15.6)/5.8)*step((b-7)/6)*step((41-b)/7)
        weight=outer*step((along+11)/9)*step((14-abs(u))/3)
        power=2.32
        radius=((abs(u)/11.1)**power+(abs(depth)/9.34)**power+
                (np.maximum(0,along)/10.1)**power)**(1/power)
        scale=size/np.maximum(.65,radius)
        target=np.stack([u,dy,dz],axis=1)*(scale-1)[:,None]
        q[mask]=p[mask]+target*weight[:,None]
        # 爪の根元は丸く、先端へ向けてわずかに広がる。自由縁の下に溝を刻まない。
        lateral=(u+.055*along)/(width+.065*along)
        vertical=(along-1.48+.06*u)/length
        oval=(abs(lateral)**2.6+abs(vertical)**2.6)**(1/2.6)
        top=step((depth-3)/3.5)
        nails[mask]=step((1.12-oval)/.32)*top*(.84-.052*j)
        margin[mask]=step((.245-abs(oval-1.04))/.245)*top*(1.-.2*step(vertical))
    # 手根の斜断面は前腕の方向に対し厚みを失う。橈骨側と尺骨側を前腕へ連続させる。
    a,b,c=q.T
    t=c-82
    center=17+.733*t+.0051*t*t
    wrist=step((c-50)/26)*step((134-c)/39)*step((72-abs(a))/19)*step((60-abs(b-center))/16)
    q[:,0]+=wrist*(a+1.75-.046*t)*.078
    q[:,1]+=wrist*(b-center)*.192


def remap(p,rounded=False):
    x,y,z=p.T
    # 握りの座標系で z=81〜88 mm が手根の継ぎ目。偏った断面中心と径を前腕まで連続化。
    active=step((80-abs(x))/12)*step((96-abs(y))/18)
    wrist=step((z-51)/23)*step((120-z)/24)*active
    along=z-82
    center=np.interp(z,[49,60,70,76,81,88,99,115,124],[6,7,9,11,15,21,31,43,52])
    a=np.arctan2((y-center)/33,(x+2)/44)
    root=-1.75+.046*along
    height=17+.733*along+.0051*along**2
    rx=43.3-.355*along+.0066*along**2
    ry=33.6-.135*along+.0069*along**2
    sine=np.sin(a)
    cos=np.cos(a)
    # 尺骨側の膨らみ、母指球と手背の腱の流れを残す。
    rx+=2.1*np.exp(-((along-5)/8)**2)*step(-cos)
    dy=1.95*np.exp(-((along+9)/10)**2)*step(cos)
    weight=wrist*.945
    q=p.copy()
    q[:,0]+=weight*(root+rx*cos-x)
    q[:,1]+=weight*(height+ry*sine+dy-y)
    # 末節。柄に触れる半径14 mm以内の頂点は既存の圧接面を保持する。
    clear=active*step((np.hypot(y,z)-14)/5)
    nails=np.zeros(len(x))
    margin=nails.copy()
    folds=nails.copy()
    for i,(axis,h,w,l,angle,strength) in enumerate([
        (-43,-9.1,4.2,4.8,.21,.33),(-15.5,-7.2,5.15,5.9,.10,.45),
        (15.4,-6.3,5.65,6.2,-.08,.47),(47.3,-10.3,5.4,5.2,-.21,.39),
        (49,15.8,7.1,6.7,.42,.42)]):
        thumb=i==4
        u=(x-axis-angle*(z-h))/w
        v=(z-h+.13*(x-axis))/l
        oval=(abs(u)**2.45+abs(v)**2.45)**(1/2.45)
        if thumb and rounded:
            # 爪の中心を母指の実表面に置き、長軸を末節の傾きに合わせる。
            dx,dy,dz=x-61.4,y-43.4,z-15.1
            u=(.83*dx-.55*dy-.13*dz)/7.8
            v=(.36*dx+.34*dy+.87*dz)/8.25
            oval=(abs(u)**2.65+abs(v)**2.65)**(1/2.65)
            top=step((y-27)/9)*step((55-y)/7)*step((x-46)/7)*step((z-3)/3)
            strength=.82
        elif thumb:
            top=step((y-28)/5)*step((z-5)/6)*active
        else:
            top=step((y-23)/5)*step((36-y)/5)*step((1-z)/3)
            # 末節は爪床の側でわずかに扁平に、DIPとPIPには太さの差をつける。
            if not rounded:q[:,1]-=clear*top*step((2.2-oval)/1.55)*(1.3+.18*i)
            zone=step((15-abs(x-axis))/6)*clear
            outer=zone*step((-y-11)/13)
            joint=1.25*np.exp(-((z+15-i)/5.1)**2)+2.2*np.exp(-((z-23-i)/8.)**2)
            tendon=np.exp(-((x-axis-.055*z)/3.55)**2)*step((z-21)/16)*step((83-z)/28)
            q[:,1]-=outer*(joint+tendon*1.34-.91)
            if not rounded:q[:,0]+=zone*step((-z+25)/10)*np.clip((axis-x)/13,-1,1)*(1.95-.25*i)
            crease=z+21.6+.95*np.sin(x*.55)-.012*(x-axis)**2
            folds=np.maximum(folds,step(1-np.abs(crease)/2.2)*step((y-16)/6)*zone)
        nails=np.maximum(nails,step((1.23-oval)/.48)*top*strength)
        margin=np.maximum(margin,step((.32-abs(oval-1.09))/.32)*top)
    if rounded:fingertips(p,q,nails,margin)
    return q,nails,margin,folds


def polish(sc,rounded=False):
    opposition.resculpt(sc)
    arm,staff,body,_=list(grip.actors(sc))[1]
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    mesh=body.data
    p=get_xyz(mesh.vertices)
    m=np.array(inv.inverted())
    local=(p@m[:3,:3].T+m[:3,3]+[.18,0.,0.])*1000.
    q,nail,rim,fold=remap(local,rounded)
    assert np.max(np.linalg.norm(q-local,axis=1))<20.
    delta=((q-local)@np.array(inv)[:3,:3].T*.001).astype('f')
    for key in mesh.shape_keys.key_blocks:
        key.data.foreach_set('co',(get_xyz(key.data)+delta).astype('f').ravel())
    mesh.vertices.foreach_set('co',(p+delta).astype('f').ravel())
    mesh.update()
    for name,mask in [('nails',nail),('Nail margin',rim),('Joint folds',fold)]:
        scalar(mesh,name,mask)
    mat=body.active_material
    s=Shader(mat.node_tree)
    bs=list(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')[1]
    def attr(name):return s.node('Attribute',attribute_name=name).outputs['Fac']
    plate,rim,fold=[attr(n) for n in ('nails','Nail margin','Joint folds')]
    tone=s.mix(s.add(s.mul(rim,.31),s.mul(fold,.38)),feed(bs,'Base Color'),(.099,.049,.029))
    if rounded:
        # 爪甲は乾いた肌より滑らかで、外縁に細い陰が落ちる。
        tone=s.mix(s.mul(rim,.42),tone,(.048,.018,.009))
        s.set(bs,Roughness=s.mix(plate,feed(bs,'Roughness'),.29))
    relief=s.node('Bump')
    s.set(relief,Height=s.add(plate,s.add(s.mul(rim,-.36),s.mul(fold,-.51))),
        Distance=.00063,Strength=.48,Normal=feed(bs,'Normal'))
    s.set(bs,Base_Color=s.mix(plate,tone,(.336,.157,.086)),Normal=relief.outputs['Normal'],
          Specular_IOR_Level=s.add(.179,s.mul(plate,.22 if rounded else .078)))
    return dict(nails=int((nail>.22).sum()),changed=int((np.linalg.norm(delta,axis=1)>.0001).sum()),
                max_shift_mm=float(np.max(np.linalg.norm(q-local,axis=1))))
