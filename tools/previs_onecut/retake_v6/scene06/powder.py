"""除いた硬い漆喰状の高周波変位を、粗拡散、微粒の法線、接地した粒の影に分ける。"""
import numpy as np
import breccia
import regolith
from materials import Shader,material
from base06 import S
import surface06 as stage
import deposit

substrate=stage.powder

def powder(root):
    m=substrate(root)
    m.name='Tranquillity | loose fines over compact regolith'
    s=Shader(m.node_tree)
    out=next(n for n in s.tree.nodes if n.type=='OUTPUT_MATERIAL')
    old=out.inputs['Surface'].links[0].from_socket
    u=s.node('TexCoord',object=root).outputs['Object']
    radius=s.node('VectorMath',u,operation='LENGTH').outputs['Value']
    # 同じ高さ三角面を全露光で使用し、格子で解像できない粒は法線に持たせる。
    mantle=s.noise(u,6.46,3,.563,.146)
    skim=s.noise(u,35.7,2,.61,.137)
    # 周囲の堆積層と反射率を合わせ、露出境界を地形に沿わせる。
    radius=s.add(radius,s.range(mantle,.19,.82,-.22,.22))
    cover=s.range(radius,.364,1.74,1.,0.)
    crumb=s.noise(u,712.,2,.54,.071)
    grain=s.noise(u,2853.,2,.594,.071)
    fine=s.noise(u,12381.,2,.513,.038)
    beads=s.node('TexVoronoi',feature='F1')
    s.set(beads,Vector=u,Scale=1457.,Randomness=1.)
    fleck=s.range(beads.outputs['Distance'],.17,.686,1.,0.)
    seed=s.node('SeparateXYZ',beads.outputs['Color']).outputs[0]
    minerals=s.mul(fleck,s.range(seed,.06,.93,-.61,.47))
    attr=s.node('Attribute',attribute_name='Disrupted soil').outputs['Fac']
    albedo=s.mix(s.range(mantle,.19,.82),(.233,.228,.219),(.316,.31,.296))
    grade=s.range(skim,.12,.89,.839,1.123)
    grains=s.add(s.mul(.57,grain),s.add(s.mul(.11,fine),s.mul(.32,crumb)))
    intrinsic=s.range(grains,.322,.69,.564,1.372)
    lunar=s.scale(albedo,s.mul(s.mul(grade,s.add(1.,attr)),s.mul(intrinsic,s.add(1.,minerals))))
    if deposit.ground.DIR.name in ('bed05','bed06','bed07','bed08','bed09','bed10'):
        pressed=s.node('Attribute',attribute_name='Boot pressure').outputs['Fac']
        clean=s.scale(albedo,s.mul(grade,s.add(1.,attr)))
        lunar=s.mix(s.mul(.94,pressed),lunar,clean)
    normal=None
    for signal,depth,amp in [(crumb,.000131,.6),(grain,.000112,.66),(fleck,.000101,.742),(fine,.000032,.55)]:
        bump=s.node('Bump')
        if deposit.ground.DIR.name in ('bed05','bed06','bed07','bed08','bed09','bed10'):
            amp=s.mul(amp,s.add(1.,s.mul(-.946,pressed)))
        s.set(bump,Distance=depth*S,Height=signal,Strength=amp)
        if normal is not None:s.out(bump,'Normal',normal)
        normal=bump.outputs['Normal']
    if deposit.ground.DIR.name in ('bed07','bed08','bed09','bed10'):
        # 荷重面では隣の面の陰影を引きずらず、実三角形の法線で光を受ける。
        face=s.node('NewGeometry').outputs['True Normal']
        normal=s.vec('ADD',normal,s.scale(s.vec('SUBTRACT',face,normal),pressed))
    p=s.node('BsdfDiffuse')
    s.set(p,Color=lunar,Roughness=s.range(skim,.14,.87,.34,.614),Normal=normal)
    finish=p.outputs[0]
    if deposit.ground.DIR.name>='bed04':
        # 乾燥層のうち、擦られた断面だけは新しい粒の斜面を強める。
        remnant=s.range(attr,-.203,-.047,.91,.0)
        core=s.range(s.node('VectorMath',u,operation='LENGTH').outputs['Value'],.044,.077,.81,.0)
        compact=s.node('BsdfDiffuse')
        s.set(compact,Color=s.scale(lunar,.903),Roughness=.072,Normal=normal)
        finish=s.node('MixShader',s.node('Math',remnant,core,operation='MAXIMUM').outputs[0],finish,compact.outputs[0]).outputs[0]
    s.out(out,'Surface',s.node('MixShader',cover,old,finish).outputs[0])
    return m


def grains():
    m,s,out=material('Indented grains | mineral distribution')
    seed=s.node('NewGeometry').outputs['Random Per Island']
    p=s.node('BsdfDiffuse')
    lithology=s.mix(s.range(seed,.087,.913),(.084,.081,.076),(.473,.455,.431))
    s.set(p,Color=lithology,Roughness=s.range(seed,.105,.849,.76,.44))
    s.out(out,'Surface',p.outputs[0])
    return m


def scatter(sc,root,ground):
    if deposit.ground.DIR.name in ('bed05','bed06','bed07','bed08','bed09','bed10'):
        import compaction
        for tile in root.children:
            if not tile.name.startswith('Lunar surface '):continue
            mesh=tile.data
            xyz=np.empty((len(mesh.vertices),3),'f')
            mesh.vertices.foreach_get('co',xyz.ravel())
            x,y=xyz[:,:2].T
            if deposit.ground.DIR.name=='bed10':
                import slope10
                if x.max()<-2.91 or x.min()>1.36 or y.max()<-.29 or y.min()>3.48:continue
                weight=slope10.pressure(x,y)
            elif deposit.ground.DIR.name=='bed09':
                import trail09
                if x.max()<-2.91 or x.min()>1.36 or y.max()<-.29 or y.min()>3.48:continue
                weight=trail09.pressure(x,y)
            elif deposit.ground.DIR.name=='bed08':
                import tracks08
                if x.max()<.15 or x.min()>1.36 or y.max()<-.29 or y.min()>.22:continue
                weight=tracks08.pressure(x,y)
            else:
                if x.max()<.15 or x.min()>.55 or y.max()<-.06 or y.min()>.22:continue
                weight=compaction.contact(x,y)
            layer=mesh.attributes.new('Boot pressure','FLOAT','POINT')
            layer.data.foreach_set('value',weight.astype('f'))
    x,y,r=np.load(deposit.ground.DIR/'clumps.npy').T
    rng=np.random.default_rng(19720722)
    p,faces=breccia.split(rng,r,0)
    p=regolith.rotate(p,rng.uniform(0,2*np.pi,len(p)))
    p[:,:,2]*=rng.uniform(.83,1.27,(len(p),1))
    p=breccia.settle(rng,p,ground,x,y)
    mesh=regolith.geometry('Fines under grazing light',p.reshape(-1,3),faces,grains())
    obj=regolith.attach(sc,root,mesh,'Loosely packed regolith')
    obj.shape_key_add(name='Dry deposition')
    layer=obj.shape_key_add(name='Displaced by press')
    # 対応する頂点を沈め、盛り上がった土手から飛び石を浮かせない。
    x,y=p[:,:,0],p[:,:,1]
    p[:,:,2]+=ground.sample(x,y,True)-ground.sample(x,y)
    layer.data.foreach_set('co',p.astype('f').ravel())
    stage.profile(obj)
    return obj
