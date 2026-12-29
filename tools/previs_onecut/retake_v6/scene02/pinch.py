"""示指と母指を柄からほどく。既存の肩・手首・柄の軌道は変更しない。"""
import numpy as np
from mathutils import Matrix
from materials import Shader
from daylight import feed
from footing import get_xyz
from underfur import scalar,step
from pinch_shape import trajectory,weights,bed,tension
import grip


def nail_detail(body,coords):
    x,y,z=coords.T
    plate=scalar(body.data,'nails')
    rim=scalar(body.data,'Nail margin')
    dx,dy,dz=x-61.4,y-43.4,z-15.1
    u=(.83*dx-.55*dy-.13*dz)/7.8
    v=(.36*dx+.34*dy+.87*dz)/8.25
    oval=(abs(u)**2.65+abs(v)**2.65)**(1/2.65)
    side=step((y-28)/8)*step((54-y)/7)*step((x-46)/8)*step((z-3)/3)
    # 母指の斜めの自由縁と尺側溝を分離。爪根は肌色に連続させる。
    tip=side*step((1.12-oval)/.25)*step((-v-.46+.11*u)/.29)
    wall=side*step((.25-abs(oval-1.03))/.21)*step((u-.28)/.48)*step((.95-abs(v))/.4)
    rim*=1.-.68*side
    rim+=.61*wall
    # 四指の側壁と関節の陰を、既存の溝・皺の属性にだけ重ねる。
    folds=scalar(body.data,'Joint folds')
    phi=np.arctan2(y,-z)
    radius=np.hypot(y,z)
    for cx,cz,width,length,angle in [(48.36,-13.14,6.18,6.12,.62),(16.73,-9.18,6.50,6.57,.72),
                                      (-16.7,-7.1,5.8,5.92,.84),(-45.66,-4.5,4.8,5.17,.92)]:
        du=(x-cx)/width
        dv=(z-cz+.06*(x-cx))/length
        outer=step((y-22)/5)*step((40-y)/7)*step((6-z)/3)
        flank=step((abs(du)-.56)/.36)*step((1.32-abs(du))/.29)*step((.92-abs(dv))/.38)
        rim=np.maximum(rim,.43*outer*flank*(.91+.12*du))
        # 自由縁は明るく、根元まで均一な暗線で一周させない。
        tip=np.maximum(tip,.46*outer*step((dv-.57)/.2)*step((1.06-dv)/.21)*step((.88-abs(du))/.4))
        back=step((radius-25.)/7.)*step((40.-radius)/3.)*step((1.9-abs(du))/.8)
        arc=radius*(phi-angle)+.55*du**2+.34*np.sin(du*3.)
        fold=np.exp(-(arc/1.05)**2)+.53*np.exp(-((arc+2.7+.28*du)/.95)**2)
        folds=np.maximum(folds,back*.65*fold)
    scalar(body.data,'Joint folds',folds)
    plate=np.minimum(1.,plate+.19*tip*side)
    scalar(body.data,'Nail margin',rim)
    scalar(body.data,'nails',plate)
    scalar(body.data,'Free edge',tip)
    s=Shader(body.active_material.node_tree)
    bs=[n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED'][1]
    end=s.node('Attribute',attribute_name='Free edge').outputs['Fac']
    s.set(bs,Base_Color=s.mix(s.mul(end,.56),feed(bs,'Base Color'),(.53,.335,.183)),
          Roughness=s.mix(end,feed(bs,'Roughness'),.235))
    return dict(edge=int((tip>.25).sum()),side=int((wall>.25).sum()))


def keyframes(body,points,ids,last,basis,transform,nail):
    # 1/16コマ間隔の一様3次Bスプライン。キーは4つずつ重なり、最後だけ保持。
    ad=body.data.shape_keys.animation_data
    curves=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    peaks=np.arange(719.25,721.,.0625)
    poses=bed(points,nail,np.array([trajectory(points,last,t-32)for t in peaks]),[3])
    accompany(points,nail,poses)
    for i,peak in enumerate(peaks):
        pos=basis.copy()
        pos[ids]+=poses[i]@transform
        key=body.shape_key_add(name=f'Final pressure {i:02}',from_mix=False)
        key.data.foreach_set('co',pos.ravel())
        key.value=0.
        key.keyframe_insert('value',frame=peak)
        fc=curves.find(key.path_from_id('value'))
        fc.keyframe_points.clear()
        fc.keyframe_points.add(5)
        for j,pt in enumerate(fc.keyframe_points):
            k=j-2
            x=peak+k/16.
            value,slope={-1:(1/6,.5),0:(2/3,0.),1:(1/6,-.5)}.get(k,(0.,0.))
            if i==len(peaks)-1 and k>=0:
                value,slope=(5/6,.5) if k==0 else (1.,0.)
            pt.co=(x,value)
            pt.interpolation='BEZIER'
            pt.handle_left_type=pt.handle_right_type='FREE'
            pt.handle_left=(x-1/48,value-slope/3)
            pt.handle_right=(x+1/48,value+slope/3)
        fc.update()
    return len(peaks)



def radial_edge(p):
    """握りの橈側。中手骨頭と基節骨、伸筋腱の分岐に沿った皮下の厚み。"""
    x,y,z=p.T
    gate=step((x-36.)/11)*step((70.-x)/6.)*step((-y-10)/9)*step((y+51)/8)
    gate*=step((z+38)/9)*step((39-z)/13)*step((np.hypot(y,z)-18.)/6)
    use=gate>0
    x,y,z=p[use].T
    def lobe(cx,cy,cz,w,b,l,lean=0.):
        return np.exp(-((x-cx)/w)**2-((y-cy-lean*(z-cz))/b)**2-((z-cz)/l)**2)
    # 指背の骨頭は広がり、橈側の側副靭帯との境にくぼみがある。
    pip=lobe(55,-23,-24,8.8,8.3,6.1,-.28)
    notch=lobe(59.,-27,-13,8.,7.,6.4,.13)
    hollow=lobe(57.,-33.,-6.,12.8,9.8,9.9,-.34)
    pulp=lobe(60.,-19,-9,6.,4.8,10.6,-.28)
    fold=lobe(57.,-37.,17.,9.,6.,5.,.46)
    # 腱は骨頭で二手に広がり中手側で細い一本になる。
    tendon=lobe(52.,-37.,-2.,3.2,6.4,18.,-.39)
    wing=lobe(57.,-31.,-16.,3.6,5.,10.,-.36)
    trace=lobe(48.4,-40.,17.,3.4,6.,10.,-.18)
    # 骨頭の稜を長く丸め、基節の橈側に弓なりの薄い隆起を残す。
    cap=lobe(60.,-22.,-21.,5.5,5.9,4.85,-.35)
    pad=lobe(61.,-26.,-5.8,7.,5.8,9.8,-.38)
    scooped=lobe(59.7,-25.8,-15.8,5.7,6.2,3.2,.68)
    mcp=lobe(53.7,-35.5,6.1,11.6,10.,11.4,-.18)
    facet=lobe(60.,-28.5,5.,6.4,7.8,9.3,.08)
    bump=1.92*pip+1.55*mcp+1.16*facet+.72*pulp+.98*cap+1.09*pad+.38*lobe(61,-24,-14,6.4,7.3,8.3,-.1)
    valley=.35*notch+1.12*hollow+.57*fold+.12*scooped
    cord=.90*tendon+.61*wing+.74*trace
    # 基節の厚みは手掌寄りに残す。尖った背側に向けて薄くする。
    taper=lobe(59,-32,-2,7.4,9.,18.,-.22)
    sx=step((x-45.)/15.)
    sy=step((-y-16+.31*z)/19.)
    dx=sx*(bump-valley+.50*cord-.68*taper)
    dy=-sy*(bump-valley+cord)
    dz=-.31*pip+.42*mcp-.32*notch
    change=np.zeros_like(p)
    mass=np.zeros_like(p)
    change[use]=np.c_[dx,dy,dz]*gate[use,None]
    mass[use]=np.c_[bump*.37,valley*.48,cord*.63]*gate[use,None]
    return change,mass

def furrows(p,with_lip=False):
    """中指と薬指の近位指節・中手骨頭と、屈曲に沿う掌の主線。"""
    x,y,z=p.T
    diff=np.zeros_like(p)
    relief=np.zeros_like(p)
    for mid,center,bearing,lean in [(16.6,-20.8,3.2,.45),(-15.,-23.1,1.5,-.24)]:
        u=x-mid
        gate=step((15.3-abs(u))/5)*step((-y-15)/10)*step((y+48)/7)
        gate*=step((z+36)/6)*step((30-z)/12)*step((np.hypot(y,z)-21)/7)
        v=z-center-lean*u
        peak=np.exp(-((u-bearing)/8.3)**2-((v+3.7)/6.)**2)
        crease=np.exp(-((u-bearing-3)/7.2)**2-((v-3.1-.033*u*u)/3.4)**2)
        edge=np.exp(-((u-10.1)/4.5)**2-((z+6)/17.1)**2)
        heel=np.exp(-((u-1.7)/9.)**2-((z-6.1+.20*u)/8.)**2)
        dip=np.exp(-((u+.1)/9.1)**2-((z+5.3-.26*u)/6.9)**2)
        valley=.81*crease+.95*edge+.60*dip
        mound=1.19*peak+(.78 if mid>0 else 1.22)*heel
        diff[:,1]+=gate*(valley-mound)
        relief[:,0]+=gate*valley
        relief[:,1]+=gate*mound
    # 曲げの遅れは指背で厚く、腹側では消す。三本の節の軸を独立に傾ける。
    for cx,cy,cz,turn,lift,swing,tilt in (
            (16.8,-17.,-27.,.065,1.38,1.65,.094),
            (-16.4,-12.8,-27.5,-.082,-.61,-1.46,-.102),
            (-45.8,-10.,-24.,.112,-1.62,1.31,.074)):
        u=x-cx
        v=y-cy
        w=z-cz
        h=np.hypot(y,z)
        blend=step((14.-abs(u))/6.)*step((h-23.)/7.)*step((-z-4)/11)*step((3-y)/9)
        blend*=np.exp(-((v+.38*w)/18.)**2-((w-.28*v)/16.)**2)
        # 局所軸の回転と偏った骨頭の厚み。隣接指との側壁は固定する。
        theta=turn+tilt*u/11.
        diff[:,1]+=blend*(v*(np.cos(theta)-1)-w*np.sin(theta)+swing*.62)
        diff[:,2]+=blend*(w*(np.cos(theta)-1)+v*np.sin(theta)-lift)
        diff[:,0]+=blend*.39*swing
    gate=step((y-9)/11)*step((z-10)/7)*step((46-z)/11)*step((41-abs(x))/10)
    gate*=step((np.hypot(y,z)-19)/6)
    use=gate>0
    lines=(((-34,19,.70,.20),(-21,20,1.25,.68),(-11,19.8,1.57,.81),(3,17.4,1.38,.71),(13,17.8,1.25,.53),(23,20.1,.71,.11)),
           ((-23,32,.69,.10),(-12,28,1.23,.41),(-4,24.8,1.45,.80),(8,22.9,1.62,.86),(19,22.3,1.48,.82),(26,20.1,1.33,.63),(32,17,.74,.09)),
           ((7,23,.91,.41),(17,25.3,1.08,.50),(23,29.4,.84,.32),(28,37.,.59,.05)),
           ((-21,20,1.,.48),(-24,23,.97,.45),(-31,25,.62,.11)))
    # しわの谷幅は圧縮の強い中央だけ残し、先は皮膚に沈ませる。
    paths=tuple(tuple((u,v,w*.839,c) for u,v,w,c in line) for line in lines)
    phase=x[use]*.51+z[use]*.39
    ink,wash=strokes(x[use],z[use],paths)
    lip,_=strokes(x[use],z[use]-1.62-.32*np.sin(phase),lines)
    rim=np.zeros(len(x))
    rim[use]=gate[use]*lip*(1.-ink)*(.79+.21*np.sin(phase))
    ink*=.89+.11*np.sin(phase*2.19)
    relief[use,2]=gate[use]*(.88*ink+.12*wash)
    diff[:,1]+=.084*rim-.313*relief[:,2]
    diff[:,2]+=.038*rim-.175*relief[:,2]
    if with_lip:return diff,relief,rim
    return diff,relief


def dorsal_striae(p):
    """屈曲した手背の皮膚。谷の横に寄った薄い縁と、その先で伸びる面を別々に取る。"""
    x,y,z=p.T
    ridges=np.zeros_like(p)
    for center,turn,tracks in (
        (49.,.64,(
           ((-7,16,.49,.03),(-3,15.4,.92,.42),(2,15.8,.97,.55),(6,16.6,.76,.32),(12,16.3,.44,.02)),
           ((4,15.9,.54,.32),(7,14.4,.63,.23),(10,14,.51,.04)))),
        (17.,.35,(
           ((-9,13,.55,.06),(-5,12.1,1.14,.53),(0,11.8,1.04,.71),(4,10.1,.94,.45),(7,10,.52,.07)),
           ((3,10.8,.71,.24),(7,12.8,.94,.55),(11,13.4,.70,.30),(14,15,.44,.03)),
           ((-5,3,.38,.04),(-1,2.6,.78,.35),(2,3.5,.51,.12),(5,3.2,.36,.02)))),
        (-15.,.36,(
           ((-6,5,.51,.03),(-3,6.3,.86,.53),(1,6.6,.92,.73),(6,7.8,.91,.75),(9,7.7,.68,.33),(13,9.1,.56,.05)),
           ((-4,10.3,.48,.06),(-2,10.9,.70,.35),(3,11.2,.88,.68),(7,10,.95,.46),(11,10.6,.42,.02)),
           ((3,11.2,.55,.42),(6,12.1,.66,.28),(8.5,14.3,.37,.04)))),
        (-44.,.31,(
           ((-6,14.7,.59,.04),(-1,16.3,.89,.58),(3,16.4,.92,.63),(8,15.4,.74,.29),(11,16,.44,.03)),
           ((0,6.1,.49,.01),(3,7.1,.77,.41),(7,7.1,.82,.43),(11,9,.43,.06))))):
        u=x-center
        gate=step((-y-22)/11)*step((y+53)/7)*step((16.-abs(u))/5)*step((z+13)/7)*step((32-z)/8)
        mask=gate>0
        # 橈側で回り込むように円筒の接平面に展開する。
        s=u[mask]+turn*(y[mask]+39.-z[mask]*.17)
        t=z[mask]+.28*np.sin(s*.93+center)+.14*np.sin(s*1.77)
        groove,haze=strokes(s,t,tracks)
        lip,_=strokes(s,t-1.51-.21*np.cos(s*.74),tracks)
        pull=np.exp(-((s-3.8)/7.1)**2-((t-4.)/13.)**2)
        ridges[mask]+=gate[mask,None]*np.c_[groove,lip*(1.-groove),pull]
    return ridges


def dorsal_heads(p):
    """拳の骨頭のずれ、伸筋腱の滑走と隣指の陰になる斜面。単位は mm。"""
    x,y,z=p.T
    # 掌と柄のある内側には補正を入れない。
    gate=step((-y-20.)/11.)*step((y+57.)/9.)*step((z+18.)/11.)*step((46.-z)/12.)
    gate*=step((x+63.)/9.)*step((68.-x)/6.)
    k=gate>0
    x,y,z=p[k].T
    warp=np.zeros_like(p)
    tissue=np.zeros_like(p)
    dx,dy,dz,shade,summit,cord=np.zeros((6,len(x)))
    # 指骨の軸、骨頭位置、幅、縦径、外側への厚み、倒れる向きを独立に取る。
    for cx,cz,skew,width,length,height,splay,depth in (
        (49.,8.5,-.17,10.3,14.6,1.25,-.82,.86),
        (17.8,16.2,.19,10.6,9.4,3.46,1.16,2.01),
        (-15.4,11.6,-.12,11.7,7.7,1.94,-.91,1.53),
        (-44.,20.8,.24,9.4,9.1,2.06,1.47,1.23)):
        u=x-cx
        v=z-cz-skew*u
        support=step((16.6-abs(u))/6.2)
        # 骨頭の平坦な頂と両側の硬い折り返し。少し遅れて細くなる腱。
        a=(u/width)**2+(v/length)**2
        bone=np.exp(-.73*a*a-.27*a) if cx<32 else np.exp(-.94*a)
        tendon=np.exp(-((u+.13*v-skew*8)/3.75)**2-((v-11.)/16.)**2)
        neck=np.exp(-((u-1.)/(width+1.))**2-((v+9.)/6.6)**2)
        flank=np.exp(-((u-11.-.09*v)/5.5)**2-((v+2.)/17.)**2)
        channel=np.exp(-((u-6.8+.22*v)/4.1)**2-((v-10.)/9.)**2)
        crease=depth*(.83*neck+.82*flank+.53*channel)
        summit+=support*bone
        cord+=support*tendon
        shade+=support*crease*.47
        dy+=support*(crease-height*bone-1.13*tendon)
        dx+=support*(splay*bone-.77*neck*np.tanh(u/6.)+.58*skew*tendon)
        dz+=support*(skew*3.*bone-.59*neck)
    # 橈側の指腹と腱の間に浅い窪みを返す。
    lateral=np.exp(-((x-60.)/6.4)**2-((y+30.)/8.)**2)
    dx+=lateral*(.72*np.exp(-((z-6.)/12.)**2)-.46*np.exp(-((z+4.)/8.8)**2))
    groove,lip,pull=dorsal_striae(p)[k].T
    dy+=.34*groove-.17*lip-.37*pull
    dx+=lateral*(.17*lip-.29*groove)
    dz-=.079*groove
    warp[k]=gate[k,None]*np.c_[dx,dy,dz]
    tissue[k]=gate[k,None]*np.c_[shade,summit,cord]
    return warp,tissue


def install(sc):
    arm,staff,body,_=list(grip.actors(sc))[1]
    socket=Matrix(staff['socket_R'])
    g=Matrix.Translation((staff['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
    inv=body.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
    m=np.array(inv.inverted())
    original=list(body.data.shape_keys.key_blocks)
    assert len(original)==20
    co=get_xyz(original[0].data)
    local=(co@m[:3,:3].T+m[:3,3]+[.18,0.,0.])*1000
    info=nail_detail(body,local)
    last=(get_xyz(original[-1].data)-co)@m[:3,:3].T*1000
    x,y,z=local.T
    a,b=weights(local,last)
    use=(a+b)*((abs(x)<90)&(abs(y)<85)&(z<82)&(z> -54))
    ids=np.flatnonzero((use>0)&(np.linalg.norm(last,axis=1)>.00001))
    nail=scalar(body.data,'nails')
    back=np.flatnonzero((x<29)&(x>-65)&(y>-28)&(y<38)&(z>-41)&((z<6)|((y<0)&(z<20)))&(last[:,1]<-5))
    raw=np.array([(get_xyz(k.data)[back]-co[back])@m[:3,:3].T*1000 for k in original[1:]])
    transform=np.array(inv)[:3,:3].T*.001
    corrected=bed(local[back],nail[back],raw.copy(),[0,1,2])
    for key,change in zip(original[1:],corrected-raw):
        q=get_xyz(key.data)
        q[back]+=change@transform
        q[ids]+=(co[ids]-q[ids])*use[ids,None]
        key.data.foreach_set('co',q.ravel())
    added=keyframes(body,local[ids],ids,last[ids],co,transform,nail[ids])
    ids_skin=np.union1d(ids,back)
    preload=tension(local[ids_skin],last[ids_skin])+outline(local[ids_skin],nail[ids_skin])
    pos=co.copy()
    pos[ids_skin]+=preload@transform
    relief,_=radial_edge(local)
    grooves,_=furrows(local)
    knuckles,_=dorsal_heads(local)
    pos+=(relief+grooves+knuckles)@transform
    key=body.shape_key_add(name="Wrap tension",from_mix=False)
    key.data.foreach_set("co",pos.ravel())
    key.value=1.
    lacquer(body,local)
    body.data.update()
    return dict(vertices=len(ids),keys=added,nail=info)


# 爪の幅と長さ、先端の傾き、側縁の広がり、欠けの位置と深さ、
# 角質端の内側の位置、乾きの強さ。示指・中指・薬指・小指・母指。
PLATES=(
    (5.91,5.77, .071, .114, .38,.104,.815,.57),
    (6.17,6.31,-.089, .038,-.57,.057,.879,.84),
    (5.34,5.66, .042,-.051,-.60,.096,.769,.36),
    (4.51,4.32,-.103, .127, .59,.032,.934,.72),
    (7.99,7.01,-.048, .032,-.31,.136,.833,.49))

# 節ごとの曲面上で折れと枝を描く。各点は弧長、指の長手方向、半幅、強さ。
# 接触する内側でスジが止まり、外側に引っ張ると裂けて分岐する。
TRACKS=(
  ((((-7,2,.7,.06),(-2,.3,1.35,.64),(1,-1,1.16,.83),(5,-.7,1.22,.59),(9,-2.2,.55,.12)),
    ((1,-1,.86,.5),(4,.55,.97,.31),(6,1,.54,.05))),
   (((-2,-1.4,.61,.08),(2,-2.4,1.16,.53),(6,-2.1,1.5,.78),(9,.2,1.36,.86),(12,.3,.86,.59),(17,3,.56,.06)),
    ((8,-.8,1.03,.54),(9,-4,.82,.30),(11,-5,.45,.05)))),
  ((((-8,-2,.53,.17),(-4,-.6,1.27,.55),(-1,-.2,1.48,.81),(2,1.,1.4,.87),(6,.14,1.32,.51),(8,.5,.6,.09)),
    ((-4,-.6,.83,.47),(-3,1,.74,.33),(0,2.4,.48,.10))),
   (((-4,3,.51,.13),(-2,1,1.,.64),(1,-.8,1.55,.88),(3,-1.,1.29,.74),(6,-4.2,.62,.14)),
    ((5,.2,.58,.17),(7,1,.92,.36),(10,.1,.46,.03)))),
  ((((-6,1.2,.65,.11),(-1,1.8,1.1,.61),(0,1.3,1.19,.89),(5,-1.3,1.2,.73),(10,-1.5,.6,.12)),
    ((2,.2,.83,.49),(3,-2.5,.72,.33),(6,-4,.6,.06))),
   (((-6,-3.5,.69,.06),(-3,-2,1.04,.47),(.3,1.1,1.39,.77),(1.6,1.4,1.26,.81),(5,.5,.96,.48),(7,1,.58,.06)),
    ((1.7,1.4,.81,.66),(1.,3,.78,.44),(4,5,.45,.08)))),
  ((((-8,.5,.61,.07),(-6,-1.,.93,.42),(-3,-1.3,1.19,.73),(0,-.5,1.04,.66),(5,.2,.51,.09)),),
   (((-2,-.7,.61,.07),(1,-.3,1.03,.41),(5,2.,1.1,.57),(8,4.5,.68,.06)),)),
  ((((-11,.5,.67,.13),(-8,-1.2,1.13,.5),(-5,-1.5,1.26,.65),(-3,-1.,1.2,.68),(3,-.8,1.28,.63),(9,2.1,.55,.08)),
    ((-4,-1,.74,.42),(-2,1.2,.8,.4),(1,2.5,.57,.05))),)
)


def strokes(u,v,paths):
    """筆圧、幅を補間する可変半径の線分列。輪郭に近い小枝は細くする。"""
    ink=np.zeros_like(u)
    wash=np.zeros_like(u)
    for points in paths:
        for a,b in zip(points,points[1:]):
            x,y,w,c=a
            dx,dy,dw,dc=np.subtract(b,a)
            k=np.clip(((u-x)*dx+(v-y)*dy)/(dx*dx+dy*dy),0.,1.)
            r=((u-x-dx*k)**2+(v-y-dy*k)**2)/(w+dw*k)**2
            ink=np.maximum(ink,np.exp(-r)*(c+dc*k))
            wash=np.maximum(wash,np.exp(-r*.16)*(c+dc*k))
    return ink,wash


def scuffs(p):
    """橈側を斜めに走る擦れ。下部は点状の乾いた粒で途切れる。"""
    x,y,z=p.T
    gate=step((x-49)/10)*step((-y-10)/9)*step((y+41)/6)*step((z+34)/7)*step((30-z)/9)
    mask=gate>0
    tracks=(
        ((-17,-17.9,.45,.05),(-21,-16.4,.84,.36),(-25,-15.9,.85,.71),
         (-28,-14.9,.81,.53),(-32,-11,.47,.07)),
        ((-27,-15.2,.59,.23),(-28,-17,.55,.13),(-30,-18,.37,.02)),
        ((-22,1.6,.41,.05),(-27,.5,.85,.30),(-31,-1.,.67,.16),(-34,-2.5,.40,.02)))
    ink,soil=strokes(y[mask],z[mask],tracks)
    dirt=np.zeros_like(p)
    dirt[mask]=np.c_[ink,soil,gate[mask]]*gate[mask,None]
    return dirt

def local_fields(p):
    """指に固定された座標と、爪先の磨耗、関節の屈曲と張りを分けて記録。"""
    x,y,z=p.T
    r=np.hypot(y,z)
    angle=np.arctan2(y,-z)
    nail,joint,weight,wear,pigment=(np.zeros_like(p) for _ in range(5))
    labels=np.zeros(len(x),'i')

    def mark_plate(i,dx,dz,area):
        width,height,lean,flare,chip,depth,edge,dry=PLATES[i]
        k=area>0
        u,v=dx[k]/width,dz[k]/height
        phase=(.42,3.1,1.65,5.7,4.3)[i]
        u=u*(1.-flare*v)+.021*np.sin(v*3.1+phase)
        v=v+lean*u+.019*np.sin(7*u+phase)+.014*np.cos(11*u+2*phase)
        v+=step((v-.3)/.47)*u*u*(.094,-.046,.125,.033,-.027)[i]
        v-=step((-.32-v)/.52)*(.023*np.sin(5*u+phase)+.046*u)
        # 汚れは外縁、欠けの隙間、甘皮の脇に偏らせる。
        spot=np.exp(-((u-chip)/.52)**2-((v-.85)/.40)**2)
        side=np.exp(-((u+np.sign(chip)*.84)/.31)**2-((v-.14)/.77)**2)
        soil=(.20+.74*spot+.51*side)*(.79+.2*np.sin(phase+3.1*v+5*u))
        nail[k]=np.c_[u,v,dx[k]]
        wear[k]=[chip,depth,edge]
        # 爪床の血色は爪先で減衰し、摩耗した母指では左右でわずかに異なる。
        flush=(.72,.91,.44,.67,.87)[i]*np.exp(-((v+.22)/.83)**2-((u+.12*np.cos(phase))/.94)**2)
        pigment[k]=np.c_[soil,dry+.075*np.sin(phase+4*u+v),flush]
        weight[k,0]=area[k]
        labels[k]=i+1

    def mark_joint(i,q,s,dx,zone):
        k=(zone>0)&(abs(s)<14.)
        u=12*np.arctan2(dx[k]+(1.16 if i==0 else 0.),r[k]-24.5 if i!=4 else y[k]-33.)
        v=s[k]
        ink,shadow=strokes(u,v,TRACKS[i][q])
        hx,hy,rx,ry=(((-1,-4,5.,3.),(6.,2.8,4.7,3.9)),
            ((4,-2.8,5.6,3.1),(4,2.7,4.8,3.2)),
            ((-1,-2.8,6,3.2),(-3,2.5,3.8,3.2)),
            ((-4,1.6,4,2.6),(3,-2.,3,3.1)),
            ((-4,3,7,3.7),))[i][q]
        bank=np.exp(-((u-hx)/rx)**2-((v-hy)/ry)**2)
        gain=zone[k]*step((13.-abs(v))/4.)
        weight[k,1]=gain*ink
        weight[k,2]=gain*bank
        joint[k]=np.c_[gain*shadow,bank,ink]
        labels[k]=i+1

    for i,(cx,cz,dip) in enumerate([(48.48,-13.26,.62),(16.77,-9.24,.72),
                                      (-16.72,-7.20,.84),(-45.63,-4.55,.92)]):
        dx=x-cx
        area=step((y-21)/5)*step((39-y)/5)*step((4-z)/3)
        area*=step((13.-abs(dx))/3)*step((12.5-abs(z-cz))/3)
        mark_plate(i,dx,z-cz+.065*dx,area)
        flank=step((14.7-abs(dx))/3.1)*step((r-20.)/7.5)*step((41.-r)/4.)
        for q,knot in enumerate((dip,dip-1.04)):
            mark_joint(i,q,32.*(angle-knot),dx,flank)
    delta=p-[60.2,42.96,14.96]
    axis=np.array([.277,.780,-.562])
    along=np.array([-.36,-.34,-.87])
    along-=axis*(axis@along)
    along/=np.linalg.norm(along)
    across=np.cross(along,axis)
    du=delta@across
    dv=delta@along
    depth=delta@axis
    area=step((15.6-abs(du))/4.)*step((14.4-abs(dv))/3.8)*step((depth+6.)/3.)*step((5-depth)/2.8)*step((z-3)/4.)
    mark_plate(4,du,dv,area)
    zone=step((y-32)/9)*step((65-y)/11)*step((15.-abs(x-51))/7.)
    mark_joint(4,0,z-29.7,x-51,zone)
    return nail,joint,weight,labels,wear,pigment


def regions(s,nail,joint,weight,wear,pigment):
    """CPUとシェーダーで同じ境界式を使う。"""
    u,v,mm=nail
    t,bulge,spread=joint
    active,bend,tension=weight
    chip,depth,edge=wear
    soil,dry,heat=pigment
    mul,add,ran=s.mul,s.add,s.range
    active=ran(active,.59,.955)
    def sq(v):return mul(v,v)
    def absolute(v):return s.calc('ABSOLUTE',v)
    def peak(v,w):return ran(absolute(v),0.,w,1.,0.)
    def product(*xs):
        value=xs[0]
        for z in xs[1:]:value=mul(value,z)
        return value
    u2=sq(u)
    # 小さな欠けの片側だけ、ごく浅く裂けた爪の先を残す。
    diff=add(add(u,mul(-1.,chip)),mul(add(.06,mul(-.83,chip)),add(v,-.86)))
    notch=product(peak(mul(diff,add(1.03,mul(.56,chip))),.184),depth,ran(v,.51,.82))
    v2=sq(add(v,notch))
    dist=add(mul(u2,add(.54,mul(.46,u2))),mul(v2,add(.46,mul(.54,v2))))
    cover=ran(v,-.57,-1.02)
    body=mul(active,ran(dist,.865,1.105,1.,0.))
    plate=mul(body,add(1.,mul(-.84,cover)))
    rim=product(active,ran(dist,.87,1.04),ran(dist,1.055,1.39,1.,0.))
    wall=product(rim,ran(absolute(u),.46,.87),ran(v,-.97,-.32))
    root=product(active,cover,ran(dist,1.,1.54,1.,0.))
    boundary=add(add(v,mul(.124,u2)),mul(-1.,edge))
    free=product(plate,ran(boundary,-.034,.054),ran(absolute(u),.46,.88,1.,0.))
    # 月白は縦の成長方向からずらす。根元に覆われている部分と露出幅が異なる。
    bend_u=add(u,mul(.35,chip))
    # 短く擦れた薬指・小指では根を覆う。母指だけ奥の白が透ける。
    show=ran(depth,.045,.144,.045,.86)
    arc=add(add(v,mul(.84,sq(bend_u))),add(.74,mul(-.34,show)))
    moon=product(body,show,ran(arc,.065,-.13),ran(v,-.94,-.68),peak(bend_u,.86))
    dirt=product(active,soil,ran(dist,.33,1.02),ran(dist,1.17,1.77,1.,0.))
    split=product(body,peak(diff,.047),ran(v,.56,.87),ran(depth,.088,.124))
    # 谷の裏側で高さの変化を急にし、引き伸ばす側は大きな曲率で返す。
    groove=bend
    shoulder=tension
    shade=t
    taut=mul(tension,add(1.,mul(-.75,bend)))
    sleeve=product(active,ran(dist,.63,.95),ran(dist,1.37,1.88,1.,0.))
    return plate,wall,root,free,moon,groove,shoulder,shade,taut,dirt,split,sleeve


def lacquer(body,p):
    nail,joint,weight,_,wear,pigment=local_fields(p)
    s=Shader(body.active_material.node_tree)
    bs=[n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED'][1]
    def attr(name,values):
        layer=body.data.attributes.new(name,'FLOAT_VECTOR','POINT')
        layer.data.foreach_set('vector',np.asarray(values,'f').ravel())
        sock=s.node('Attribute',attribute_name=name).outputs['Vector']
        return s.node('SeparateXYZ',sock).outputs[:3]
    n=attr('Plate arc',nail)
    j=attr('Flexion arc',joint)
    w=attr('Digit zones',weight)
    u,v,mm=n
    edge=attr("Worn keratin",wear)
    tint=attr("Nail pigment",pigment)
    plate,wall,root,free,moon,groove,shoulder,shade,taut,dirt,split,sleeve=regions(s,n,j,w,edge,tint)
    soil,dry,heat=tint
    mul,add,ran=s.mul,s.add,s.range
    def inv(v):return add(1.,mul(-1.,v))
    def blend(t,a,b):return add(mul(inv(t),a),mul(t,b))
    def original(key):return feed(bs,key)
    def vector(a,b,c):return s.node('CombineXYZ',a,b,c).outputs[0]
    grain=s.noise(vector(mul(mm,2.66),mul(v,1.21),mul(u,v)),1.,2,.51)
    dust=s.noise(vector(mm,mul(v,6.2),mul(dry,13.)),1.11,3,.56)
    flecks=ran(dust,.305,.645,.22,1.)
    grime=mul(dirt,flecks)
    sun=mul(soil,ran(dust,.18,.76,.43,1.))
    # 表皮の地色を残し、根の片側は甘皮の下で爪床と反射を消す。
    skin=original('Base Color')
    local=s.mix(heat,(.224,.089,.039),(.389,.184,.083))
    local=s.scale(local,ran(dust,.26,.71,.88,1.09))
    dermis=s.mix(.47,skin,local)
    cuticle=mul(root,ran(dust,.18,.71,.57,.94))
    # 静止時の手の実寸で層を分ける。毛穴と指でこすれた土を別に扱う。
    x,y,z=p.T
    region=step((77.-np.abs(x))/12)*step((65.-np.abs(y))/18)
    region*=step((z+46.)/9)*step((60.-z)/22)*step((np.hypot(y,z)-15.)/6)
    scalar(body.data,'Knuckle skin',region)
    area=s.node('Attribute',attribute_name='Knuckle skin').outputs['Fac']
    local_mm=vector(*attr('Knuckle millimeters',p))
    skin_only=mul(area,inv(plate))
    _,mass=radial_edge(p)
    bone,well,cord=attr('Index anatomy',mass)
    # 示指の橈側は表皮を押し戻してある。点状の擦れを深い谷に重ねない。
    cut,stain,flank=attr('Index wear',scuffs(p))
    _,knots,lip=furrows(p,True)
    scalar(body.data,'Palm return',lip)
    return_light=s.node('Attribute',attribute_name='Palm return').outputs['Fac']
    _,knuckles=dorsal_heads(p)
    # 示指の側壁。白色光の拡散が広く戻るが、谷の奥には入らない。
    sheen=step((x-33.)/12)*step((68.-x)/7)*step((-y-20.)/9)*step((53.+y)/11)
    sheen*=np.exp(-((z-13.+.31*(x-53.))/13.)**2)*step((z+13.)/8)*step((43.-z)/9)
    # 隣の指で空を見通せる角度が狭まる。腱の中心だけ光の抜けを残す。
    wrap=step((34.-x)/11.)*step((x+64.)/11.)*step((-y-20.)/13.)*step((55.+y)/8.)
    wrap*=step((z+17.)/14.)*step((42.-z)/19.)
    wrap*=.43+.57*step((20.-x)/30.)
    scalar(body.data,'Dorsal cover',wrap)
    cover=s.node('Attribute',attribute_name='Dorsal cover').outputs['Fac']
    scalar(body.data,'Side return',sheen)
    rim_light=s.node('Attribute',attribute_name='Side return').outputs['Fac']
    line,pleat,pull=attr('Dorsal microrelief',dorsal_striae(p))
    cleft,crest,tendon=attr('Metacarpal relief',knuckles)
    recess,head,fold=attr('Grip furrows',knots)
    pores=s.noise(local_mm,3.65,2,.52)
    rubbed=s.noise(s.vec('MULTIPLY',local_mm,(.51,.88,1.27)),.54,3,.61,.24)
    flakes=s.noise(local_mm,.133,3,.59)
    patch=mul(ran(rubbed,.48,.708),ran(flakes,.315,.68,.19,1.))
    earth=mul(skin_only,mul(patch,ran(pores,.27,.70,.59,1.)))
    grain_tone=mul(skin_only,ran(pores,.24,.77,-.108,.107))
    skin=s.scale(skin,add(1.,grain_tone))
    skin=s.mix(mul(.46,earth),skin,(.098,.048,.018))
    # 擦った側の谷は血色を残し、擦れの中心だけ乾き、周囲に土が溜まる。
    skin=s.scale(skin,add(1.,mul(-.27,well)))
    skin=s.scale(skin,add(1.,mul(-.38,recess)))
    skin=s.mix(mul(.22,head),skin,(.399,.158,.084))
    # 掌は肌の色を保つ。細い陰の手首側にだけ反射する皮膚が残る。
    skin=s.scale(skin,add(1.,add(mul(-.287,fold),mul(.122,return_light))))
    skin=s.mix(mul(.23,bone),skin,(.395,.118,.054))
    skin=s.mix(mul(.24,cord),skin,(.413,.185,.093))
    smear=mul(stain,ran(rubbed,.29,.66,.49,1.))
    tarnish=mul(flank,ran(flakes,.29,.66,.16,.56))
    skin=s.scale(skin,add(1.,mul(-.56,tarnish)))
    skin=s.scale(skin,add(1.,mul(-.07,smear)))
    scrape=mul(cut,ran(pores,.27,.67,.63,1.))
    skin=s.scale(skin,add(1.,mul(-.108,scrape)))
    # 谷底は色相を維持し、照りは手首に向いた片側の薄い縁でだけ拾う。
    valley=ran(cleft,.054,1.03)
    side_mask=ran(add(add(crest,cleft),add(.0,pull)),.005,.71)
    fine_fiber=s.noise(s.vec('MULTIPLY',local_mm,(.67,.87,1.68)),.65,3,.59,.29)
    tooth=ran(fine_fiber,.29,.70)
    # 皮膚が折れた部分だけ微細な繊維を拾う。節間には手全体と同じ毛穴を使う。
    strand=ran(add(line,mul(.76,pleat)),.045,.44)
    matte=mul(strand,ran(rubbed,.33,.71,.22,.87))
    skin=s.scale(skin,add(1.,mul(-.209,valley)))
    # 広い側面の照り返しは骨頭の曲面に従う。肌の色と毛穴の濃淡を残す。
    bounce=mul(rim_light,ran(crest,.04,.91,.88,1.))
    neutral=s.node('RGBToBW',skin).outputs[0]
    skin=s.mix(mul(.092,bounce),skin,mul(1.09,neutral))
    skin=s.scale(skin,add(1.,mul(side_mask,add(-.051,mul(-.045,rim_light)))))
    skin=s.scale(skin,add(1.,mul(matte,ran(tooth,.1,.89,-.11,.073))))
    enclosure=mul(cover,mul(ran(tendon,.13,.82,1.,.57),ran(rubbed,.24,.73,1.14,.74)))
    skin=s.scale(skin,add(1.,mul(-.192,enclosure)))
    skin=s.scale(skin,add(1.,mul(.048,tendon)))
    ink=mul(line,ran(fine_fiber,.31,.67,.67,1.))
    skin=s.scale(skin,add(1.,add(mul(-.53,ink),mul(.211,pleat))))
    under=s.mix(mul(.63,sleeve),skin,local)
    under=s.mix(mul(.21,shade),under,(.148,.043,.016))
    under=s.mix(mul(.127,taut),under,(.53,.221,.128))
    under=s.mix(mul(.649,groove),under,(.085,.031,.011))
    under=s.mix(mul(.178,shoulder),under,(.443,.201,.095))
    under=s.mix(cuticle,under,dermis)
    under=s.mix(mul(.49,wall),under,(.129,.049,.015))
    # 爪の地色は周囲の乾いた皮膚から取り、爪床にだけ血色を透かす。
    bed=s.mix(heat,(.342,.168,.086),(.448,.124,.114))
    bed=s.mix(mul(.38,ran(v,.39,.88)),bed,(.499,.267,.144))
    bed=s.mix(.224,bed,dermis)
    # 粗い縦の束と細線を分ける。成長方向へ蛇行し、中心から根にかけて濃くする。
    bundle=s.noise(vector(add(mul(1.22,mm),mul(.53,mul(v,u))),mul(v,2.16),mul(16.,dry)),1.,2,.53,.32)
    # 擦れた場所と両端で切れ、乾いた指ほど弱く見える条線。
    fade=mul(mul(ran(v,-.75,-.09),ran(v,.71,.23)),ran(dry,.32,.87,.88,.37))
    broken=mul(fade,ran(dust,.32,.65,.13,1.))
    stria=mul(broken,ran(bundle,.31,.74))
    bed=s.mix(mul(.143,stria),bed,(.529,.292,.175))
    bed=s.mix(mul(.092,mul(broken,ran(bundle,.48,.23))),bed,(.205,.085,.056))
    bed=s.mix(mul(.655,moon),bed,(.542,.339,.238))
    bed=s.mix(mul(.57,ran(v,-.55,-.92)),bed,(.219,.083,.053))
    bed=s.mix(mul(.24,ran(dust,.52,.74)),bed,(.36,.135,.060))
    bed=s.scale(bed,ran(grain,.19,.78,.934,1.056))
    bed=s.scale(bed,add(1.,mul(-.17,sun)))
    # 爪の横断面に二次曲線を置き、根から先へ曲率を減らす。
    # 外縁は肌側へ沈み、先端側に進むにつれて角質の透過が減る。
    arc_u=add(u,mul(.129,mul(v,edge[0])))
    section=ran(mul(arc_u,arc_u),.015,1.01,1.,0.)
    taper=ran(v,-.63,.91,1.,.735)
    crown=mul(section,taper)
    arch=mul(plate,mul(crown,ran(v,-.96,-.57)))
    bed=s.scale(bed,add(ran(v,-.8,.49,.72,1.033),mul(.114,crown)))
    bed=s.mix(mul(.39,inv(section)),bed,dermis)
    bed=s.mix(mul(.21,ran(v,.16,.75)),bed,(.465,.213,.156))
    # 角質の厚みを変え、先と側縁で爪床の色を透かす。
    bed=s.mix(mul(.106,ran(v,.19,.61)),bed,(.46,.12,.079))
    side=mul(arc_u,ran(edge[0],-.23,.28,-1.,1.))
    through=ran(side,-.76,.63,-.027,.025)
    bed=s.scale(bed,add(1.,mul(through,ran(edge[1],.038,.135,1.,.41))))
    bed=s.mix(mul(.34,ran(v,-.54,-.87)),bed,dermis)
    # F639・685の両角度で得た爪床の横断面。中指と薬指の甲だけに加える。
    # 片側に厚みのある円筒断面と、表皮を通る光の道のりの変化を組にする。
    middle=((np.abs(x-16.77)<13.)&(weight[:,0]>0)).astype(float)
    ring=((np.abs(x+16.72)<13.)&(weight[:,0]>0)).astype(float)
    channel,lean,absorption=attr('Nail shell section',np.c_[
        middle+ring,.151*middle-.094*ring,.119*middle+.094*ring])
    def sq(t):return mul(t,t)
    longitudinal=mul(ran(v,-.83,-.30),ran(v,.94,.36))
    membrane=mul(channel,longitudinal)
    across=add(u,mul(lean,v))
    shoulder_axis=add(.37,mul(-.23,lean))
    distance=add(across,mul(-1.,shoulder_axis))
    slope=ran(across,-.42,.31,-1.,1.)
    section_top=ran(sq(distance),.001,.69,1.,0.)
    ridge=mul(membrane,section_top)
    path=mul(mul(absorption,longitudinal),slope)
    transmittance=s.calc('POWER',2.71828183,path)
    bed=s.scale(bed,transmittance)
    horn=s.mix(dry,(.570,.361,.217),(.419,.253,.134))
    edge_wear=mul(free,ran(dust,.28,.68,.43,1.))
    horn=s.scale(horn,ran(bundle,.27,.70,.72,1.19))
    color=s.mix(edge_wear,s.mix(plate,under,bed),horn)
    color=s.mix(mul(.66,grime),color,(.093,.045,.015))
    color=s.mix(mul(.56,split),color,(.112,.057,.023))
    old=original('Normal')
    normal=s.plus(s.scale(old,inv(plate)),s.scale(s.node('NewGeometry').outputs['Normal'],plate))
    relief=add(mul(plate,add(.361,mul(.055,grain))),mul(-.39,wall))
    relief=add(relief,add(mul(.31,cuticle),mul(-.44,split)))
    relief=add(relief,add(mul(-2.22,groove),mul(1.15,shoulder)))
    relief=add(relief,add(mul(-.93,scrape),mul(.72,cord)))
    relief=add(relief,add(add(mul(-.918,fold),mul(.40,return_light)),mul(-.66,recess)))
    relief=add(relief,mul(1.36,arch))
    relief=add(relief,add(mul(-.39,cleft),mul(.62,tendon)))
    relief=add(relief,add(mul(-1.62,ink),mul(1.07,pleat)))
    relief=add(relief,mul(.118,mul(strand,fine_fiber)))
    relief=add(relief,mul(.86,mul(plate,ridge)))
    relief=add(relief,add(mul(mul(.16,plate),stria),mul(-.52,edge_wear)))
    relief=add(relief,mul(.65,taut))
    relief=add(relief,mul(skin_only,add(mul(.24,pores),mul(.27,rubbed))))
    bump=s.node('Bump')
    s.set(bump,Height=relief,Normal=normal,Strength=.76,Distance=.000243)
    influence=ran(add(add(plate,wall),add(root,add(area,add(shade,taut)))),0.,.064)
    out=s.plus(s.scale(old,inv(influence)),s.scale(bump.outputs[0],influence))
    base_rough=blend(mul(.76,sleeve),original("Roughness"),.619)
    base_rough=add(base_rough,add(mul(.066,earth),mul(-.084,taut)))
    gloss=add(add(ran(grain,.18,.79,.302,.408),mul(.165,dry)),add(mul(.136,grime),mul(.044,free)))
    # 反射の位置は視線と爪の凸面の法線に追従。根の近くで反射を散らす。
    view=s.node('NewGeometry').outputs['Incoming']
    facing=s.calc('ABSOLUTE',s.vec('DOT_PRODUCT',view,out))
    # 光源の丸い点を抑え、膜を横切る空と草地の色の差を使う。
    # 周囲の上下方向と反射方向を照合し、湾曲した側面でだけ細長く戻す。
    mirror=s.vec('REFLECT',s.scale(view,-1.),out)
    upwards=s.vec('DOT_PRODUCT',mirror,(0.,0.,1.))
    sky=ran(upwards,-.48,.72)
    drift=add(add(mul(.21,upwards),mul(.19,edge[0])),mul(.15,mul(v,v)))
    line=add(side,add(-.44,drift))
    belt=ran(mul(line,line),.003,.209,1.,0.)
    cutback=mul(ran(v,-.76,-.15),ran(v,.77,.14))
    glint=mul(mul(belt,cutback),ran(facing,.31,.94,.57,1.))
    veil=mul(plate,mul(glint,ran(edge[1],.032,.136,.063,.056)))
    tint=s.mix(sky,(.562,.32,.15),(.622,.57,.464))
    color=s.mix(veil,color,tint)
    # 個別の横断面に沿う散乱層。色と反射の幅は入射方向に従う。
    tilt=add(distance,mul(.16,upwards))
    spread=mul(membrane,ran(sq(tilt),.001,.424,1.,0.))
    film=mul(spread,ran(facing,.18,.89,.44,1.))
    color=s.mix(mul(.055,mul(plate,film)),color,tint)
    rough_root=ran(v,-.38,-.83)
    gloss=add(blend(.56,gloss,.483),add(mul(-.086,glint),mul(.121,rough_root)))
    gloss=blend(film,gloss,.337)
    tint_shadow=mul(flank,add(.34,mul(.57,stain)))
    base_rough=blend(tint_shadow,base_rough,.72)
    scatter=blend(tint_shadow,original('Subsurface Weight'),.024)
    scatter=blend(fold,scatter,.048)
    base_rough=blend(return_light,base_rough,.535)
    scatter=blend(valley,scatter,.027)
    base_rough=blend(valley,base_rough,.746)
    base_rough=blend(crest,base_rough,.619)
    base_rough=blend(bounce,base_rough,.676)
    base_rough=blend(pleat,base_rough,.436)
    base_rough=blend(matte,base_rough,ran(tooth,.12,.87,.737,.544))
    scatter=blend(ink,scatter,.026)
    gloss_skin=blend(tint_shadow,original('Specular IOR Level'),.17)
    gloss_skin=blend(valley,gloss_skin,.128)
    gloss_skin=blend(pleat,gloss_skin,.243)
    s.set(bs,Base_Color=color,Normal=out,Roughness=blend(plate,base_rough,gloss),
          Specular_IOR_Level=blend(plate,gloss_skin,add(add(.167,mul(.083,glint)),mul(.121,film))),
          Coat_Weight=blend(plate,original('Coat Weight'),add(add(.038,mul(.043,glint)),mul(.112,film))),
          Coat_Roughness=blend(plate,original('Coat Roughness'),add(.411,mul(.132,inv(glint)))),
          Subsurface_Weight=blend(plate,scatter,.062))
    s.tree.update_tag()


def outline(points,nail):
    """示指外面の二つの節と、節の間のわずかな絞り。柄側の腹には届かない。"""
    x,y,z=points.T
    a=np.arctan2(y,-z)
    r=np.hypot(y,z)
    dx=x-47.25
    side=step((x-32)/6)*step((65-x)/4)*step((r-17.)/8.)*step((41-r)/3.)
    side*=step((a+.98)/.42)*step((1.48-a)/.41)
    def lobe(k,w):
        return np.exp(-((a-k+.00071*dx**2)/w)**2)
    pip=lobe(-.409,.205)
    dip=lobe(.625,.181)
    shaft=lobe(.092,.30)
    end=lobe(1.06,.255)
    width=(1.26*pip+1.51*dip-.72*shaft-1.34*end)*np.clip(dx/10.,-1,1)
    arch=(1.12*pip+1.31*dip-1.02*shaft-.66*end)*step((r-22)/11)
    # 爪中央を動かさずに、爪の根と側壁の外側に浅い溝を作る。
    u=(x-48.48)/5.89
    v=(z+13.26+.065*(x-48.48))/5.96
    d=np.hypot(u,v)
    side*=1.-step((1.83-d)/.78)*step((y-18)/7)
    channel=.144*np.exp(-((d-1.28)/.27)**2)*step((.73-v)/.67)*step((y-24)/4)
    channel*=step((d-1.0)/.21)
    side_y=step((x-32)/6)*step((65-x)/4)*step((2-z)/4)
    arch-=channel
    return np.c_[side*width,side*arch*np.sin(a)-side_y*channel,-side*arch*np.cos(a)]


def accompany(points,nail,poses):
    """爪の姿勢から各区間の回転を得て、新しい輪郭も同じ方向に回す。"""
    x,y,z=points.T
    plate=(nail>.60)&(z<0)&(x>32)
    base=points[plate]-points[plate].mean(0)
    target=base+poses[:,plate]-poses[:,plate].mean(1)[:,None,:]
    l,_,v=np.linalg.svd(base.T@target)
    l[:,:,2]*=np.linalg.det(l@v)[:,None]
    rot=l@v
    turn=np.arctan2(rot[:,1,2],rot[:,1,1])
    a=np.arctan2(y,-z)
    t=turn[:,None]*(.30+.70*np.clip((a+1.14)/1.74,0.,1.))
    q=outline(points,nail)[:,1:]
    poses[:,:,1:]+=(np.cos(t)-1.)[:,:,None]*q+np.sin(t)[:,:,None]*q[:,::-1]*[-1.,1.]
