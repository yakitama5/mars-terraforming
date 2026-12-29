"""着地点の破片、旗竿の加工跡と二段の圧入で残った粉。"""
import numpy as np
from base06 import S, seal
from materials import Shader, material


def flakes(stage):
    import breccia
    import regolith
    from surface06 import profile
    rng = np.random.default_rng(101561)
    x,y = rng.uniform(-.103,.100,(2,211))
    r = .00034 + .00142*rng.random(len(x))**2.41
    valid = np.hypot(x,y) > .014
    x,y,r = x[valid],y[valid],r[valid]
    pts,faces = breccia.split(rng,r,1)
    pts = regolith.rotate(pts,rng.uniform(-np.pi,np.pi,len(x)))
    pts[:,:,2] *= rng.uniform(.85,1.89,(len(x),1))
    pts = breccia.settle(rng,pts,stage.field,x,y)
    m,s,out = material('Olivine, glass and anorthosite | excavated chips')
    island = s.node('NewGeometry').outputs['Random Per Island']
    u = s.node('TexCoord',object=stage.root).outputs['Object']
    signal = s.noise(u,2140.,2,.7)
    tint = s.mix(s.range(island,.32,.926),(.052,.046,.043),(.462,.449,.42))
    bump = s.node('Bump')
    s.set(bump,Height=signal,Strength=.51,Distance=.000092*S)
    p = s.node('BsdfPrincipled')
    s.set(p,Base_Color=s.scale(tint,s.range(signal,.212,.741,.714,1.243)),
          Normal=bump.outputs['Normal'],Roughness=s.range(island,.09,.87,.37,.68))
    s.out(out,'Surface',p.outputs[0])
    mesh = regolith.geometry('Impact breccia',pts.reshape(-1,3),faces,m)
    obj = regolith.attach(stage.sc,stage.root,mesh,'Sharp microfacets')
    obj.shape_key_add(name='On surface')
    layer = obj.shape_key_add(name='On displaced surface')
    a,b = pts[:,:,0],pts[:,:,1]
    pts[:,:,2] += stage.field.sample(a,b,True)-stage.field.sample(a,b)
    layer.data.foreach_set('co',pts.astype('f').ravel())
    profile(obj)
    return dict(count=len(r), radii_mm=(1e3*np.array([r.min(),r.max()])).tolist())


def source(bsdf, key):
    pin = bsdf.inputs[key]
    if pin.is_linked:
        return pin.links[0].from_socket
    return pin.default_value


def shader(obj):
    s = Shader(obj.data.materials[0].node_tree)
    p = next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    return s,p


def ferrule(stage):
    s,p = shader(stage.flag)
    u = s.node('TexCoord',object=stage.flag).outputs['Object']
    z = s.node('SeparateXYZ',u).outputs[2]
    mask = s.range(z,.41,.51,1.,0.)
    chipped = s.noise(u,62.,5,.61,.18)
    scratches = s.noise(s.vec('MULTIPLY',u,(1.,1.,.29)),3930.,2,.521,.031)
    scuffs = s.noise(s.vec('MULTIPLY',u,(1.,1.,.023)),860.,3,.542,.084)
    turning = s.range(scratches,.24,.778)
    worn = s.mul(s.range(chipped,.36,.669),s.range(scuffs,.475,.675))
    silver = s.mix(turning,(.59,.605,.62),(.768,.784,.798))
    oxidized = s.mix(worn,silver,(.247,.232,.213))
    # 円錐部の焼き色と、摩耗で表層の剥がれた縦筋。刃の陰影を明るい砂から分離。
    treatment = s.range(z,.111,.169,1.,0.)
    patina = s.mix(s.mul(treatment,s.range(scuffs,.494,.741,.91,.287)),
                   oxidized,(.174,.206,.224))
    finish = s.mix(.147,patina,source(p,'Base Color'))
    # 研磨した円錐の法線に元の面の向きと縦の削り傷を混ぜる。
    pair = s.vec('MULTIPLY',u,(1.,1.,0.))
    radial = s.node('VectorMath',pair,operation='NORMALIZE').outputs['Vector']
    point = s.plus(radial,s.scale((0.,0.,-.106),s.range(z,.133,.169,1.,0.)))
    world = s.node('VectorTransform',point,vector_type='NORMAL',convert_from='OBJECT',
                   convert_to='WORLD').outputs['Vector']
    turned = s.mix(.35,world,s.node('NewGeometry').outputs['Normal'])
    bump = s.node('Bump')
    s.set(bump,Height=s.add(s.mul(.22,turning),s.mul(.72,worn)),Strength=.18,
          Distance=.000017*S,Normal=turned)
    # 浅い計測線。目盛は先端から75mmと100mmに刻む。
    rings = 0.
    for mm in (.075,.100,.1015):
        ring = s.range(s.calc('ABSOLUTE',s.add(z,-mm)),.00017,.00046,1.,0.)
        rings = s.add(rings,ring)
    finish = s.mix(s.mul(.62,rings),finish,(.043,.043,.044))
    coating = s.add(.156,s.add(s.mul(.17,worn),s.mul(.073,turning)))
    s.set(p,Base_Color=s.mix(mask,source(p,'Base Color'),finish),
          Metallic=s.mix(mask,source(p,'Metallic'),s.range(worn,.199,.92,.901,.477)),
          Normal=s.mix(mask,source(p,'Normal'),bump.outputs['Normal']),
          Roughness=s.mix(mask,source(p,'Roughness'),coating))


def fade(s):
    """7章との共通区間より前に、変更成分だけを元の応答へ戻す。"""
    from stunt06 import step
    k = s.value('S6 | matched LEVA',1.)
    for t in range(303,346):
        k.default_value = 1.-step(t,305,343)
        k.keyframe_insert('default_value',frame=t)
    return k


def emblem(stage):
    """振動モード2本のうち、刺繍の芯は並進に限定。平織りと自由端の間で曲がる。"""
    from transfer03 import array_hash
    mesh = stage.flag.data
    rest,a,b = mesh.shape_keys.key_blocks
    xyz = np.empty((len(rest.data),3),'f')
    rest.data.foreach_get('co',xyz.ravel())
    x,y,z = xyz.T
    def ramp(x,a,b):
        t = np.clip((x-a)/(b-a),0.,1.)
        return t*t*(3.-2.*t)
    # V6 の撮影9点から得た金色刺繍の布上の範囲を、縫い代まで含めて覆う。
    mask = ramp(x,.136,.373)*ramp(x,1.149,.966)*ramp(z,1.61,1.731)*ramp(z,2.293,2.211)
    region = mask >= .999999
    assert region.sum() > 1500
    stats = []
    for mode in (a,b):
        pts = np.empty_like(xyz)
        mode.data.foreach_get('co',pts.ravel())
        free = pts[mask==0.].copy()
        delta = pts-xyz
        shift = .63*np.mean(delta[region],axis=0)
        pts += mask[:,None]*(shift-delta)
        assert np.array_equal(free,pts[mask==0.])
        mode.data.foreach_set('co',pts.ravel())
        mode.data.foreach_get('co',pts.ravel())
        def oscillation(loc):
            return float(1e3*np.max(np.linalg.norm(loc[region]-loc[region].mean(0),axis=1)))
        after = oscillation(pts-xyz)
        assert after < .0005
        stats.append(dict(before_mm=oscillation(delta),after_mm=after,
                          integral_mm=(1000.*shift).tolist()))
    uv = np.empty((len(mesh.loops),2),'f')
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    mesh.update()
    s,p = shader(stage.flag)
    mix = fade(s)
    base = source(p,'Base Color')
    r,g,b = s.node('SeparateXYZ',base).outputs[:]
    dyed = s.range(s.add(r,s.mul(-1.15,b)),.031,.262)
    region_z = s.node('SeparateXYZ',s.node('TexCoord',object=stage.flag).outputs['Object']).outputs[2]
    stitch = s.mul(dyed,s.mul(mix,s.range(region_z,1.6,1.7)))
    thread = s.mix(s.mul(.209,stitch),base,(.871,.589,.076))
    normal = s.mix(s.mul(.28,stitch),source(p,'Normal'),s.node('NewGeometry').outputs['Normal'])
    s.set(p,Base_Color=thread,Normal=normal,Sheen_Weight=s.add(.059,s.mul(.115,stitch)))
    return dict(modes=stats,locked=int(region.sum()),free=int(np.sum(mask==0.)),uv=array_hash(uv),
                rest=array_hash(xyz))


def overgarment(stage):
    s,p = shader(stage.body)
    mix = fade(s)
    bend = s.node('Attribute',attribute_name='Pressure folds').outputs['Fac']
    sleeve = s.node('Attribute',attribute_name='Upper sleeve ease').outputs['Fac']
    panel = s.mul(mix,s.calc('MAXIMUM',bend,sleeve))
    u = s.node('TexCoord').outputs['Generated']
    turn = s.node('VectorRotate',rotation_type='AXIS_ANGLE')
    s.set(turn,Vector=u,Axis=(1.,0.,0.),Angle=.409)
    w = s.vec('MULTIPLY',turn.outputs[0],(.89,.58,3.08))
    roll = s.noise(w,18.3,2,.51,.247)
    cotton = s.noise(s.vec('MULTIPLY',u,(1.,2.3,.29)),236.,3,.519,.271)
    fold = s.range(roll,.375,.604)
    crease = s.range(s.calc('ABSOLUTE',s.add(roll,-.48)),.003,.133,1.,0.)
    n = source(p,'Normal')
    bump = s.node('Bump')
    s.set(bump,Height=s.add(fold,s.mul(.079,cotton)),Distance=.00274*S,
          Strength=s.mul(.538,panel),Normal=n)
    # 月光下での暗部と圧入を支える袖口を分け、皺の溝だけやや暗く残す。
    base = source(p,'Base Color')
    fabric = s.mix(s.mul(.27,crease),base,(.576,.589,.61),'MULTIPLY')
    sheen = s.add(source(p,'Sheen Weight'),s.mul(.139,panel))
    s.set(p,Base_Color=s.mix(panel,base,fabric),Normal=s.mix(panel,n,bump.outputs['Normal']),
          Sheen_Weight=sheen,Roughness=s.mix(s.mul(.347,panel),source(p,'Roughness'),
                                              s.range(cotton,.18,.812,.571,.921)))


def hardcoat(stage):
    s,p = shader(stage.glass)
    mix = fade(s)
    grazing = s.node('LayerWeight',.284).outputs['Facing']
    base = source(p,'Base Color')
    amber = s.mix(grazing,(.991,.661,.128),(.997,.85,.497))
    s.set(p,Base_Color=s.mix(s.mul(.512,mix),base,amber),
          Roughness=s.mul(source(p,'Roughness'),s.add(1.,s.mul(mix,-.272))),
          Coat_Roughness=s.mul(source(p,'Coat Roughness'),s.add(1.,s.mul(mix,-.181))),
          Coat_Weight=s.add(source(p,'Coat Weight'),s.mul(mix,.118)))


def refine(stage,folder):
    result = dict(angular=flakes(stage))
    ferrule(stage)
    result['emblem'] = emblem(stage)
    overgarment(stage)
    hardcoat(stage)
    seal(folder/'details.json',result)
    print('VERIFIED details',result,flush=True)
