"""背嚢の切欠きに縫い込む前当て、給気ホースの保護層と口金。型紙の座標は mm。"""
import numpy as np
import bpy
import eva
from materials import material
from base06 import S

# 旧メッシュの断面を 5 mm おきに切り、最小二乗円の中心を拾った。
# 口金の内側だけ円にならないので、取り付け面の中心まで補間する。
ROUTE = np.array([
    [-145,-251,1286], [-158,-270,1308], [-160,-276,1320],
    [-156,-278,1340], [-152,-279,1360], [-145,-280,1380],
    [-136.4,-282.6,1400], [-126.4,-285.7,1420], [-116.7,-286.4,1440],
    [-108,-284.8,1460], [-100.5,-280.4,1480], [-94,-272.5,1500],
    [-89,-261,1518], [-87,-245,1532], [-88,-229,1540],
],dtype=float)
# 白い外装布、折り返し、接続部のゴム、金属、保護管、ほつれ止め。
FABRIC, PIPING, SEAL, ALLOY, SLEEVE, WEB = range(6)


def finish(name, albedo, metallic, rough, fibre):
    m,s,out=material('PLSS | '+name)
    # 着用中に模様を泳がせない。座標は変形前の型紙上の実寸 m。
    coord=s.node('Attribute',attribute_name='Pattern').outputs['Vector']
    low=s.noise(coord,36.,4,.61,.12)
    grain=s.noise(coord,560.,2,.63)
    bias=s.vec('MULTIPLY',coord,(.38,1.,.52))
    weave=s.noise(bias,1030.,2,.55)
    value=s.add(s.range(low,.26,.74,.77,1.07),s.mul(.124,grain))
    b=s.node('Bump')
    s.set(b,Height=s.mix(.45,grain,weave),Distance=fibre*.001*S,Strength=.41)
    p=s.node('BsdfPrincipled')
    s.set(p,Base_Color=s.scale(albedo,value),Metallic=metallic,
          Roughness=s.range(low,.29,.7,rough-.064,rough+.08),Normal=b.outputs[0],
          Sheen_Weight=.116 if metallic==0 and rough>.56 else .0)
    s.out(out,'Surface',p.outputs[0])
    return m


def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3.-2.*t)


def boundary(mesh):
    # 上半身には首回りの開口もある。背嚢前面の 125 辺だけを辿る。
    ids=np.empty((len(mesh.polygons),3),'i')
    mesh.polygons.foreach_get('vertices',ids.ravel())
    edges=np.concatenate([ids[:,[0,1]],ids[:,[1,2]],ids[:,[2,0]]])
    _,i,n=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True,return_index=True)
    links=dict(edges[i[n==1]])
    ring=[29460]
    while links[ring[-1]]!=ring[0]:
        ring.append(links.pop(ring[-1]))
    assert len(ring)==125 and len(links)==103
    return np.array(ring)


def support(locations,points,weights,radius):
    # 距離を最短点から引き、開口の中央でも規格化したウェイトを得る。
    d=((np.array(locations)[:,None]-points)**2).sum(2)
    w=np.exp((d.min(1)[:,None]-d)/(2*radius**2))
    w=w@weights
    return w/w.sum(1)[:,None]


def centre(z):
    # 3次 Hermite。口金と本体の間で接線を連続にする。
    u=ROUTE[:,2]
    i=np.clip(np.searchsorted(u,z)-1,0,len(u)-2)
    h=u[i+1]-u[i]
    t=(z-u[i])/h
    slope=np.gradient(ROUTE,u,axis=0)
    return ((1-smooth(t))*ROUTE[i]+smooth(t)*ROUTE[i+1]+
            h*t*(1-t)*((1-t)*slope[i]-t*slope[i+1]))


def bind(obj,indices,weights):
    for idx,w in zip(indices,weights):
        for g in np.flatnonzero(w>1.e-7):
            obj.vertex_groups[int(g)].add([int(idx)],float(w[g]),'REPLACE')


class Pattern:
    def __init__(self,body):
        self.body=body
        self.vertices=[]
        self.faces=[]
        self.slots=[]
        self.skin=[]
        m=body.data
        self.scale=np.linalg.norm(np.array(body.matrix_world)[:3,0])/S
        assert abs(self.scale-1.875718)<.00001
        self.p=eva.raw(m).astype(float)*self.scale*1000
        self.w=np.zeros((len(self.p),len(body.vertex_groups)))
        for v in m.vertices:
            for g in v.groups:self.w[v.index,g.group]=g.weight
        self.w/=self.w.sum(1)[:,None].clip(1.e-9)

    def grid(self,points,weights,slots,loop=False):
        n,k,_=points.shape
        off=len(self.vertices)
        self.vertices.extend(points.reshape(-1,3))
        self.skin.extend(weights.reshape(-1,self.w.shape[1]))
        for j in range(n-1):
            for i in range(k if loop else k-1):
                a=off+j*k+i
                b=off+j*k+(i+1)%k
                self.faces.append((a,b,b+k,a+k))
                self.slots.append(int(slots[j,i]))

    def panel(self):
        # 旧ヘルメットの切り抜きが広く残る。外縁を両側に巻き込む前当て。
        # 見付けの折り伏せ縫いは幅 11 mm、側端は裏側へ 34 mm 回り込ませる。
        ring=boundary(self.body.data)
        edge=self.p[ring]
        assert edge[:,0].max()<-75 and edge[:,2].max()>1715
        cross=[*[ (u,0,FABRIC) for u in range(0,191,10) ],
               (201,0,FABRIC),(205,-.9,FABRIC),(207,-1.4,WEB),(209,1.1,WEB),
               (212,1.8,WEB),(219,1.8,PIPING),(221,3.6,PIPING),(223,3.8,PIPING),
               (225,2.9,PIPING),(226,1.7,WEB),(228,0,WEB),(231,-2,WEB),
               (234,-6,WEB),(236,-12,WEB),(237,-23,WEB),(236,-34,WEB),(230,-44,WEB)]
        y,x,_=np.array(cross).T
        y=np.r_[-y[:0:-1],y]
        x=np.r_[x[:0:-1],x]
        material=[r[2] for r in cross[:-1]]
        slots=material[::-1]+material
        # 上端は元の背嚢の傾斜に、下端は肩当ての下へ収める。
        rows=[(1433,-113),(1437,-90),(1440,-80),(1443,-75),
              (1447,-71),(1451,-70),(1454,-69),(1458,-70),(1460,-71)]
        rows.extend((z,-71+.0012*(z-1548))for z in range(1470,1641,10))
        rows.extend([(1650,-72),(1660,-74),(1670,-77),(1680,-81),(1690,-86),
                     (1698,-92),(1704,-99),(1709,-108),(1713,-119),
                     (1716,-133),(1718,-149),(1719,-161)])
        pts=[]
        for z,offset in rows:
            taper=smooth((z-1660)/57)
            side=np.abs(y)/237.
            # 受け面は薄い中綿。ホースの根元は別の金具が押さえる。
            p=offset+x+1.3*np.cos(y*.049+z*.035)*np.cos(y*.027-z*.048)*(1-side**2)
            # 中央にはヘルメット回転時に必要な逃げを設ける。外周にだけ縫い代を残す。
            inset=1.-smooth((abs(y)-70.)/131.)
            # 上折り返しの深さは中央でも維持する。小さな剛性のある角にする。
            backturn=max(0.,-offset-108.)*.51 if z>1660 else 0.
            p+=inset*(-199.+.00087*y*y+.00052*(z-1580.)**2-backturn-p)
            pts.append(np.stack([p,y*(1-.069*taper),z-5*taper*side**4],1))
        p=np.array(pts)
        weights=support(p[:,:,1:].reshape(-1,2),edge[:,1:],self.w[ring],48).reshape(*p.shape[:2],-1)
        mats=np.tile(slots,(len(rows)-1,1))
        mats[3:6]=WEB
        mats[5]=PIPING
        mats[-6:-3]=WEB
        self.grid(p,weights,mats)

    def hose(self):
        p=self.p
        z=p[:,2]
        # 弧の両側の原型を採寸。胴体の縫目、肩、手のボーンには触れない。
        c=np.array([np.interp(z,ROUTE[:,2],a)for a in ROUTE[:,:2].T]).T
        r=np.linalg.norm(p[:,:2]-c,axis=1)
        use=(r<23)&(z>1314)&(z<1520)
        indices=np.flatnonzero(use)
        assert 285<len(indices)<600
        def line_weight(heights):
            return support(np.atleast_1d(heights)[:,None],z[use,None],self.w[use],16.)
        # 第7章の振り向きで 1380 mm 付近の首と上腕の影響が飛ぶ。
        # ホース芯は 2.8 mm 絞り、なだらかな重みで新旧の外皮を一緒に曲げる。
        tone=smooth((z[use]-1314)/24)*smooth((1520-z[use])/20)
        v=self.w[use]
        weights=v+(line_weight(z[use])-v)*tone[:,None]
        for g in np.flatnonzero(v.max(0)>0):
            self.body.vertex_groups[int(g)].remove(indices.tolist())
        bind(self.body,indices,weights)
        delta=np.zeros_like(p,dtype='f')
        delta[use,:2]=(c[use]-p[use,:2])*(.15*tone[:,None]/(1000*self.scale))
        mesh=self.body.data
        for data in [mesh.vertices,*[key.data for key in mesh.shape_keys.key_blocks]]:
            pts=np.empty_like(delta)
            data.foreach_get('co',pts.ravel())
            pts+=delta
            data.foreach_set('co',pts.ravel())
        mesh.update()
        # 織布の保護ジャケット。曲げの内側でも一周の断面を保つ。
        rings=[(1294,16,SEAL),(1303,23,SEAL),(1307,24.8,ALLOY),(1309,25.1,ALLOY),
               (1314,25.1,ALLOY),(1316,24,SEAL),(1317,22.7,SEAL),(1321,22.7,SEAL),
               (1322,22,WEB),(1324,21,SLEEVE)]
        for i in range(15):
            a=1325+i*11.5
            rings.extend([(a,20.6,SLEEVE),(a+2.2,20.2,SLEEVE),(a+4,20.6,SLEEVE),
                          (a+6,21.15,SLEEVE),(a+9.5,21.1,SLEEVE)])
        rings.extend([(1498,20.5,WEB),(1500,22.8,WEB),(1502,23.3,WEB),(1506,23.3,SEAL),
                      (1507,23,SEAL),(1510,23,ALLOY),(1511.6,25,ALLOY),(1514,25,ALLOY),
                      (1515,24.2,SEAL),(1517,24.2,ALLOY),(1518,25.7,ALLOY),
                      (1523,25.7,ALLOY),(1524,25,SEAL),(1526,25,SEAL),
                      (1527,27,WEB),(1529,28.5,WEB),(1534,29,WEB),(1538,27,WEB)])
        # 以降、末端の軸は徐々に寝るため急な曲げで金具が裏返らないようにする。
        directions=[]
        for h,_,_ in rings:
            t=centre(h+.25)-centre(h-.25)
            directions.append(t/np.linalg.norm(t))
        angles=np.arange(40)*(2*np.pi/40)
        pts=[]
        for (h,radius,slot),t in zip(rings,directions):
            u=np.cross([1.,0.,0.],t)
            u/=np.linalg.norm(u)
            v=np.cross(t,u)
            pts.append(centre(h)+radius*(np.cos(angles[:,None])*u+np.sin(angles[:,None])*v))
        w=line_weight([h for h,radius,slot in rings])
        mats=np.repeat([slot for h,radius,slot in rings[:-1]],len(angles)).reshape(-1,len(angles))
        self.grid(np.array(pts),np.repeat(w[:,None,:],len(angles),axis=1),mats,True)
        return indices

    def link(self):
        mesh=bpy.data.meshes.new('PLSS | access cover and air return')
        basis=np.array(self.vertices)/1000
        mesh.from_pydata((basis/self.scale).tolist(),[],self.faces)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.faces),'?'))
        pattern=mesh.attributes.new('Pattern','FLOAT_VECTOR','POINT')
        pattern.data.foreach_set('vector',basis.astype('f').ravel())
        for args in [('Insulation',(.177,.169,.151),0,.73,.31),
                     ('Piping',(.594,.582,.552),0,.64,.13),
                     ('Viton',(.052,.046,.041),0,.49,.045),
                     ('Brushed union',(.436,.418,.381),.86,.34,.022),
                     ('Braided jacket',(.712,.703,.669),0,.69,.27),
                     ('Binding',(.33,.311,.281),0,.64,.19)]:
            mesh.materials.append(finish(*args))
        mesh.polygons.foreach_set('material_index',np.array(self.slots,'i'))
        mesh.update()
        gear=bpy.data.objects.new(mesh.name,mesh)
        self.body.users_collection[0].objects.link(gear)
        gear.parent=self.body.parent
        gear.matrix_parent_inverse=self.body.matrix_parent_inverse
        gear.matrix_basis=self.body.matrix_basis
        for g in self.body.vertex_groups:gear.vertex_groups.new(name=g.name)
        bind(gear,range(len(self.vertices)),self.skin)
        rig=gear.modifiers.new('EVA', 'ARMATURE')
        rig.object=self.body.modifiers[0].object
        rig.use_deform_preserve_volume=self.body.modifiers[0].use_deform_preserve_volume
        return gear


def fit(body):
    cut=Pattern(body)
    cut.panel()
    changed=cut.hose()
    return cut.link(),changed
