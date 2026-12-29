"""書斎の支給リグ用。材質のみ。変形前の指骨と皮膚に局所座標を固定する。"""
import numpy as np
from designer_source import BODY,RIG
from materials import Shader
from workshop import drive

def coordinates(sc):
    ob=sc.objects[BODY]
    rig=sc.objects[RIG]
    mesh=ob.data
    n=len(mesh.vertices)
    names=[g.name for g in ob.vertex_groups]
    tags=np.array([names[max(v.groups,key=lambda g:g.weight).group]if v.groups else '' for v in mesh.vertices])
    raw=np.empty((n,3),'f')
    mesh.vertices.foreach_get('co',raw.ravel())
    transform=np.array(rig.matrix_world.inverted()@ob.matrix_world)
    points=np.c_[raw,np.ones(n)]@transform.T
    scale=rig.matrix_world.to_scale().x*1000.
    nail=np.tile(np.array([0.,-6.,0.],'f'),(n,1))
    local=np.zeros((n,3),'f')
    folds=np.zeros((n,3),'f')
    active=np.zeros(n,'f')
    thumb=np.zeros(n,'f')
    for side,sign in [('L',1.),('R',-1.)]:
        if side=='L':active[tags=='L_Hand']=1.
        for j,finger in enumerate(('Index','Mid','Ring','Pinky','Thumb')):
            group=side+'_'+finger
            mask=np.char.startswith(tags,group)
            active[mask]=1.
            if group=='L_Thumb':thumb[mask]=1.
            def space(k):
                inverse=np.array(rig.data.bones[group+str(k)].matrix_local.inverted())
                return ((points[mask]@inverse.T)[:,:3]*scale).T
            # 隣の節をまたいでも座標原点は動かさない。Zを左右とも爪側が正に揃える。
            x,y,z=space(3)
            tip=y.max()
            end=y>.21*tip
            center=.5*(x[end].mean()+x[y.argmax()])
            dx=x-center
            dz=(z-z[end].mean())*sign
            u=dx/(np.ptp(x[end])*(.341 if finger=='Thumb' else .319))
            v=(y/tip-(.601,.596,.603,.597,.613)[j])/(.313 if j!=4 else .30)
            w=dz/(np.ptp(z[end])*.50)
            nail[mask]=np.column_stack([u,v,w])
            local[mask]=np.column_stack([dx,y-.604*tip,dz])
            a,b,c=space(2)
            folds[mask]=np.column_stack([a,b,y])
    def field(key,v):
        mode,prop=('FLOAT_VECTOR','vector') if v.ndim==2 else ('FLOAT','value')
        assert mesh.attributes.get(key) is None
        attr=mesh.attributes.new(key,mode,'POINT')
        attr.data.foreach_set(prop,np.asarray(v,dtype='f').ravel())
    # 最初の肖像用と筆記用の爪を二重に残さない。顔と体の既存値は保持。
    use=np.abs(nail[:,1]+6.)>1.e-6
    for key,blank in [('Cuticle',(0.,-4.,-2.)),('Plate coords',(0.,-3.,-3.))]:
        layer=mesh.attributes[key]
        old=np.empty((n,3),'f')
        layer.data.foreach_get('vector',old.ravel())
        old[use]=blank
        layer.data.foreach_set('vector',old.ravel())
    field('NB middle',np.char.startswith(tags,'R_Mid').astype('f'))
    field('NB plate',nail)
    field('NB thumb',thumb)
    field('NB phalanx',local)
    field('NB joint',folds)
    field('NB surface',active)
    field('NB rest',raw*ob.matrix_world.to_scale().x*1000.)
    mesh.update()

def dress(sc):
    coordinates(sc)
    s=Shader(sc.objects[BODY].active_material.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    mul,add,ran=s.mul,s.add,s.range
    def uv(name):return s.node('Attribute',attribute_name='NB '+name).outputs['Vector']
    def split(name):return s.node('SeparateXYZ',uv(name)).outputs[:3]
    def inv(a):return add(1.,mul(-1.,a))
    def sq(a):return mul(a,a)
    def absolute(a):return s.calc('ABSOLUTE',a)
    def mix(t,a,b):return add(mul(inv(t),a),mul(t,b))
    def spot(t,width):return ran(absolute(t),0.,width,1.,0.)
    def vector(x,y,z):return s.node('CombineXYZ',x,y,z).outputs[0]
    u,v,w=split('plate')
    x,y,z=split('phalanx')
    cross,pip,dip=split('joint')
    area=ran(s.node('Attribute',attribute_name='NB surface').outputs['Fac'],.04,.82)
    grain=s.noise(uv('rest'),.57,3,.52)
    pores=s.noise(uv('rest'),3.45,2,.46)
    micro=s.noise(uv('rest'),1.48,2,.48)
    # 左母指は末節の先端が扁平で、骨軸への投影だけでは縁が二面に割れる。
    # 甲側から先端の丸みへ、法線方向の深さと横断面の曲率を使って回り込ませる。
    thumb=s.node('Attribute',attribute_name='NB thumb').outputs['Fac']
    arc=add(add(mul(.36,v),mul(-.81,w)),add(1.061,add(mul(.16,u),mul(.18,sq(u)))))
    v=mix(mul(thumb,ran(v,.39,.73)),v,arc)
    # 微かな末広がりと弧を描く爪母。甲側でのみ有効。
    root=ran(v,-.24,-.97)
    width=mul(u,add(1.,mul(.103,root)))
    a,b=sq(width),sq(v)
    shape=add(mul(a,add(.50,mul(.50,a))),mul(b,add(.49,mul(.51,b))))
    dorsal=ran(w,.19,.51)
    plate=mul(dorsal,ran(shape,.86,1.068,1.,0.))
    rim=mul(dorsal,mul(ran(shape,.814,.996),ran(shape,1.015,1.28,1.,0.)))
    surface=mul(dorsal,ran(shape,.88,2.35,1.,0.))
    arch=add(v,mul(add(.155,mul(-.20,thumb)),a))
    free=mix(thumb,ran(arch,.836,.926),mul(ran(arch,.836,.948),ran(absolute(u),.37,.85,1.,0.)))
    moon=mul(spot(add(v,add(.92,mul(-.23,a))),.204),spot(u,.86))
    glints=s.noise(vector(mul(x,3.5),mul(y,.091),mul(z,.36)),1.,2,.45)
    # 関節の短い不整な屈曲線。末節の指腹だけに弓状の指紋を置く。
    lateral=ran(absolute(cross),4.,10.,1.,0.)
    def fold(offset,tilt):
        d=add(offset,add(mul(tilt,cross),add(mul(.013,sq(cross)),mul(.39,grain))))
        return mul(lateral,add(spot(d,.82),mul(.48,spot(add(d,1.86),.64))))
    lines=mul(ran(v,-5.8,-4.25),add(fold(pip,.109),mul(.73,fold(dip,-.074))))
    pad=mul(ran(w,-.18,-.67),ran(v,-1.98,-.89))
    # 指先の中央を囲む約0.48mm周期の曲線。接地する中央は低くする。
    curl=add(x,mul(.11,y))
    radius=s.calc('SQRT',add(1.6,add(sq(curl),mul(.52,sq(add(y,.35))))))
    wave=s.calc('SINE',add(mul(radius,13.1),mul(grain,1.13)))
    print_depth=mul(mul(wave,pad),ran(radius,1.5,6.,.12,1.))
    old=drive(p,'Base Color')
    # 原画に焼き込まれた明るい爪の外周も皮膚へ戻す。
    skin=s.mix(mul(.70,surface),old,(.465,.128,.078))
    # 節間はUV島ごとに異なる色・遮蔽の寄与を下げ、連続した変形前の座標で肌をつなぐ。
    shaft=mul(ran(v,-6.,-4.7),ran(v,-1.98,-1.,1.,0.))
    dermis=s.mix(ran(grain,.18,.81),(.389,.127,.081),(.456,.153,.097))
    skin=s.mix(mul(.86,shaft),skin,dermis)
    skin=s.mix(mul(.21,lines),skin,(.151,.039,.023))
    skin=s.mix(mul(.65,rim),skin,(.294,.079,.048))
    bed=s.mix(ran(v,-.72,.71),(.309,.101,.079),(.451,.158,.114))
    bed=s.mix(.23,bed,skin)
    bed=s.mix(mul(.21,moon),bed,(.59,.281,.213))
    bed=s.mix(free,bed,(.603,.364,.239))
    bed=s.scale(bed,ran(glints,.14,.85,.928,1.056))
    skin=s.scale(skin,ran(micro,.215,.785,.924,1.076))
    color=s.mix(area,old,s.mix(plate,skin,bed))
    # 独立の法線。既存のVoronoi、爪、法線画像を皮膚の内側へ受け渡さない。
    h=add(add(mul(.365,pores),mul(.245,micro)),add(mul(.23,print_depth),mul(-.72,lines)))
    depth=add(mix(plate,h,add(.69,mul(.115,glints))),mul(-.445,rim))
    bump=s.node('Bump')
    s.set(bump,Normal=s.node('NewGeometry').outputs['Normal'],Height=depth,Distance=.000114,Strength=.61)
    def overlay(key,value):return mix(area,drive(p,key),value)
    def normal(key):return s.plus(s.scale(drive(p,key),inv(area)),s.scale(bump.outputs[0],area))
    rough=mix(plate,ran(grain,.21,.79,.49,.63),ran(glints,.16,.79,.321,.418))
    s.set(p,Base_Color=color,Normal=normal('Normal'),Coat_Normal=normal('Coat Normal'),
          Roughness=overlay('Roughness',rough),Coat_Weight=overlay('Coat Weight',mul(.098,plate)),
          Coat_Roughness=overlay('Coat Roughness',.326),
          Specular_IOR_Level=overlay('Specular IOR Level',mix(plate,mix(shaft,.36,.269),.287)),
          Sheen_Weight=overlay('Sheen Weight',mul(mix(shaft,.095,.031),inv(plate))),
          Subsurface_Weight=overlay('Subsurface Weight',mix(plate,add(.182,mul(.40,shaft)),.073)))
    for label,node in [('coverage',area),('nail',plate),('free',free),('rim',rim),('height',depth),('fold',lines),('pad',pad)]:
        node.node.label='NB '+label
    # 原板の袖は体の頂点番号を参照する。メッシュと順序を保ち、右中指の
    # 中節だけを独立した拡散プロファイルにする。自由縁と指腹は既存のまま。
    mid=s.node('Attribute',attribute_name='NB middle').outputs['Fac']
    band=mul(mul(ran(v,-5.91,-4.64),ran(v,-2.11,-1.31,1.,0.)),ran(mid,.57,.93))
    tissue=s.mix(ran(grain,.18,.81),(.391,.127,.077),(.451,.153,.091))
    tissue=s.mix(mul(.198,lines),tissue,(.148,.039,.023))
    tissue=s.scale(tissue,ran(micro,.21,.79,.913,1.087))
    skin_bsdf=s.node('BsdfPrincipled',subsurface_method='BURLEY')
    skin_bsdf.label='NB middle dermis'
    s.set(skin_bsdf,Base_Color=tissue,Normal=bump.outputs[0],Roughness=rough,
          Specular_IOR_Level=.184,Subsurface_Weight=.931,Subsurface_Scale=.0044,
          Subsurface_Radius=(1.,.55,.384))
    dst=[link.to_socket for link in p.outputs[0].links]
    assert dst
    scatter=s.node('MixShader',band,p.outputs[0],skin_bsdf.outputs[0])
    scatter.label='NB midshaft light'
    for target in dst:s.tree.links.new(scatter.outputs[0],target)
    mat=sc.objects[BODY].active_material
    mat.node_tree.update_tag()
    return mat
