"""実変位、角張った礫と微小な硝子質、押し固められた足跡。"""
import bpy
import numpy as np
from materials import material,Shader
from flight import curve
from camera_path import linear
from mare import Field,LM,smooth
from moon_path import SCALE


def powder(root):
    m,s,out=material('Highlands • compacted breccia')
    p=s.node('BsdfPrincipled')
    at=s.node('TexCoord',object=root).outputs['Object']
    broad=s.noise(at,.379,7,.647,.368)
    flakes=s.noise(at,15.8,7,.641,.251)
    sand=s.noise(at,166.,4,.632,.119)
    dust=s.noise(at,1062.,3,.571,.22)
    sparkle=s.noise(at,3207.,2,.487)
    pit=s.node('TexVoronoi',feature='F1')
    s.set(pit,Vector=at,Scale=712.,Randomness=1.)
    cavity=s.range(pit.outputs['Distance'],.06,.622,.1,.77)
    glint=s.mul(s.range(dust,.595,.731),s.range(sparkle,.42,.711))
    mix=s.add(s.mul(.475,broad),s.add(s.mul(.308,flakes),s.mul(.217,sand)))
    # 宇宙風化で黒化した粒の中に、新しい破断面と反射率の低い微小孔を散らす。
    stone=s.mix(s.range(mix,.374,.626),(.046,.047,.051),(.251,.244,.228))
    stain=s.range(s.add(s.mul(sand,.32),s.mul(dust,.68)),.293,.694,.63,1.19)
    incident=s.vec('DOT_PRODUCT',s.node('NewGeometry').outputs['Incoming'],s.node('NewGeometry').outputs['Normal'])
    limb=s.range(incident,.11,.88,1.51,1.032)
    splinter=s.node('TexVoronoi',feature='F1')
    s.set(splinter,Vector=at,Scale=603.,Randomness=1.)
    inclusion=s.node('SeparateXYZ',splinter.outputs['Color'])
    grit=s.range(inclusion.outputs[1],.074,.915,.257,1.653)
    grain=s.mix(s.range(splinter.outputs['Distance'],.064,.597,.831,.25),1.,grit)
    salt=s.mul(grain,s.add(s.add(.708,s.mul(.514,cavity)),s.mul(glint,.749)))
    pressure=s.node('Attribute',attribute_name='Disrupted soil').outputs['Fac']
    base=s.scale(stone,s.mul(stain,s.mul(salt,s.mul(limb,s.add(1.,pressure)))))
    normal=None
    for v,h,w in [(flakes,.0034,.693),(sand,.00094,.713),(cavity,.000296,.709),
                  (dust,.000359,.842),(sparkle,.000067,.541)]:
        bump=s.node('Bump')
        s.set(bump,Height=v,Distance=h*SCALE,Strength=w)
        if normal:
            s.out(bump,'Normal',normal)
        normal=bump.outputs[0]
    rough=s.range(glint,.094,.77,.914,.332)
    s.set(p,Base_Color=base,Roughness=rough,IOR=1.266,Specular_IOR_Level=.245,Normal=normal,
          Metallic=s.mul(.235,glint))
    s.out(out,'Surface',p.outputs[0])
    return m


def ejecta_shader():
    m,s,out=material('Clinker, anorthosite, basalt')
    p=s.node('BsdfPrincipled')
    k=s.node('NewGeometry').outputs['Random Per Island']
    rock=s.mix(s.range(k,.197,.722),(.021,.019,.019),(.577,.534,.464))
    s.set(p,Base_Color=rock,Roughness=s.range(k,.24,.86,.878,.52),IOR=1.39)
    s.out(out,'Surface',p.outputs[0])
    return m


def geometry(name,pts,faces,mat):
    count,edges=faces.shape
    data=bpy.data.meshes.new(name)
    data.vertices.add(pts.size//3)
    data.vertices.foreach_set('co',np.ascontiguousarray(pts,dtype='f').ravel())
    data.loops.add(faces.size)
    data.loops.foreach_set('vertex_index',np.ascontiguousarray(faces,dtype='i').ravel())
    data.polygons.add(count)
    data.polygons.foreach_set('loop_start',np.arange(0,faces.size,edges,dtype='i'))
    data.materials.append(mat)
    data.update(calc_edges=True)
    return data


def attach(sc,root,data,name):
    ob=bpy.data.objects.new(name,data)
    sc.collection.objects.link(ob)
    ob.parent=root
    return ob


def grains(rng,w):
    n=len(w)
    octa=np.array([(1.,0.,0.),(-1.,0.,0.),(0.,1.,0.),(0.,-1.,0.),(0.,0.,1.),(0.,0.,-1.)])
    xyz=rng.normal(octa,.194,(n,6,3))
    xyz[:,:,1]*=rng.uniform(.47,.977,(n,1))
    xyz[:,:,2]*=rng.uniform(.291,.81,(n,1))
    xyz*=w[:,None,None]
    faces=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
    ids=(faces[None,:,:]+np.arange(n)[:,None,None]*6).reshape(-1,3)
    return xyz,ids


def rotate(coords,theta):
    c,s=np.cos(theta)[:,None],np.sin(theta)[:,None]
    x,y,z=np.moveaxis(coords,2,0)
    return np.stack((x*c-y*s,x*s+y*c,z),axis=-1)


def progress(n):
    # 竿の外周で圧力が上がって環状の土手が割れ、短い落ち着きが続く。
    return 1.14*curve(n,105,6.5)-.14*curve(n,111.5,8.)


def terrain(sc,root,field):
    a,z=field.a,field.z
    material=powder(root)
    gy,gx=np.gradient(z,a,a)
    normals=np.stack((-gx,-gy,np.ones_like(gx)),axis=-1)
    normals/=np.linalg.norm(normals,axis=-1)[:,:,None]
    # 視錐台外のタイルは丸ごと外す。切れ目の法線は区画を分ける前の高さ場から複製。
    sl=field.cut
    radius=np.array([.299,.79,2.05,6.15,19.3,69.7])
    limits=np.r_[0,np.searchsorted(a,-radius[::-1]),sl.start,sl.stop-1,
                 np.searchsorted(a,radius),len(a)-1]
    tiles=[]
    for j,j1 in zip(limits[:-1],limits[1:]):
        sy=slice(j,j1+1)
        for i,i1 in zip(limits[:-1],limits[1:]):
            sx=slice(i,i1+1)
            x,y=np.meshgrid(a[sx],a[sy])
            h=z[sy,sx]
            xyz=np.stack((x,y,h),axis=2).reshape(-1,3)
            width=x.shape[1]
            base=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
            faces=np.stack((base,base+1,base+1+width,base,base+1+width,base+width),axis=1).reshape(-1,3)
            me=geometry('Regolith',xyz,faces,material)
            attr=me.attributes.new('Disrupted soil','FLOAT','POINT')
            attr.data.foreach_set('value',field.albedo[sy,sx].ravel())
            me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
            if j!=sl.start or i!=sl.start:
                me.normals_split_custom_set_from_vertices(np.ascontiguousarray(normals[sy,sx]).reshape(-1,3))
            o=attach(sc,root,me,'Lunar surface %d-%d'%(j,i))
            tiles.append(o)
            if j==sl.start and i==sl.start:
                o.shape_key_add(name='Consolidated surface')
                key=o.shape_key_add(name='First penetration')
                key.slider_max=1.3
                xyz[:,2]+=field.delta.ravel()
                key.data.foreach_set('co',xyz.ravel())
                for n in range(413,485):
                    key.value=progress(n/4)
                    key.keyframe_insert('value',frame=n/4)
                linear(me.shape_keys)
    return tiles


def clasts(root):
    m,s,out=material('Breccia • broken planes and glass inclusions')
    p=s.node('BsdfPrincipled')
    at=s.node('TexCoord',object=root).outputs['Object']
    k=s.node('NewGeometry').outputs['Random Per Island']
    chips=s.noise(at,325.,5,.713,.416)
    silt=s.noise(at,1853.,3,.638)
    speck=s.range(s.noise(at,7033.,2,.522),.693,.787)
    source=s.mix(s.range(k,.031,.961),(.041,.04,.039),(.314,.305,.289))
    dust=s.mix(s.range(chips,.36,.73,.017,.481),source,(.154,.145,.134))
    power=s.mul(s.range(silt,.313,.692,.416,1.385),s.add(1.,s.mul(speck,.739)))
    bump=s.node('Bump')
    s.set(bump,Height=s.add(s.mul(.589,chips),silt),Strength=.668,Distance=.000265*SCALE)
    s.set(p,Base_Color=s.scale(dust,power),Roughness=s.range(s.add(k,silt),.1,1.8,.929,.517),
          Normal=bump.outputs[0],IOR=1.396,Specular_IOR_Level=.237)
    s.out(out,'Surface',p.outputs[0])
    return m


def static(sc,root,field):
    import breccia
    rng=np.random.default_rng(6281958)
    fracture=np.random.default_rng(30346)
    stone=clasts(root)
    obs=[]
    for count,radius,limit in ((53777,.628,.00113),(37879,3.35,.00546),(24008,13.2,.0226),
                               (7754,.842,.0037),(1737,1.17,.0141),(12817,.337,.00174)):
        x,y=rng.uniform(-radius,radius,(2,count))
        # 局所的な礫の帯と空白を作り、均一散布を避ける。
        weight=.616+.238*np.sin(x/radius*12.+1.)+.226*np.sin(y/radius*23.-x/radius*4.)
        w=limit*(.112+.889*rng.random(count)**4)
        ok=(np.hypot(x,y)>.059)&(rng.random(count)<weight)
        if count<10000:
            ok&=(x>.072)&(y<.062)&(x-y>.111)
        if count==12817:
            ok&=(x>-.291)&(y>-.163)&(x-y<.481)
        x,y,w=x[ok],y[ok],w[ok]
        distance=np.maximum(.307,np.hypot(x+.15,y+.341))
        score=w/distance
        # 近景の長径が数画素を超える粒から面数を増やす。
        grade=(score>.00111).astype(int)+(score>.00453)
        for level in range(3):
            use=grade==level
            if not use.any():
                continue
            shape,faces=breccia.split(fracture,w[use],level)
            pos=breccia.settle(fracture,shape,field,x[use],y[use])
            me=geometry('Crushed rock',pos,faces,stone)
            obs.append(attach(sc,root,me,'Impact chips L'+str(level)))
    return obs


def rocks(sc,root,field,original):
    import highlands
    sites=highlands.flakes()
    rng=np.random.default_rng(111269)
    prototypes={o.data for o in original}
    for me in prototypes:
        m=me.materials[0]
        s=Shader(m.node_tree)
        p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
        pos=s.node('TexCoord').outputs['Generated']
        dust=s.noise(pos,44.,4,.647,.127)
        fine=s.noise(pos,175.,4,.565,.253)
        bump=s.node('Bump')
        s.set(bump,Height=fine,Strength=.618,Distance=.000293*SCALE)
        if p.inputs['Normal'].links:
            s.out(bump,'Normal',p.inputs['Normal'].links[0].from_socket)
        color=p.inputs['Base Color'].links[0].from_socket
        s.set(p,Base_Color=s.scale(s.mix(.296,color,(.176,.171,.162)),s.range(dust,.24,.76,.55,1.14)),
              Normal=bump.outputs[0])
    stones=[]
    for n,o in enumerate(sorted(original,key=lambda x:x.name)):
        x,y,z=o.location
        size=float(o.scale[0])
        if n in sites:
            x,y,size=sites[n]
        elif n<188:
            x,y=rng.uniform(-.315,.315,2)
            size=.0024+.019*rng.random()**2.5
        elif n<258:
            x,y=rng.uniform(.45,4.65),rng.uniform(-3.71,-.43)
            size=.019+.254*rng.random()**2.61
        elif n<300:
            x,y=rng.uniform(-38,36),rng.uniform(12,78)
            size=.06+2.74*rng.random()**3
        if (np.hypot(x,y)<.072+size*.73 or np.hypot(x+.547,y-.089)<.409+size*.56 or
                np.hypot(x-LM[0],y-LM[1])<4.9 or (abs(x+.586+.296*y)<.4+size*.55 and 0.<y<13.)):
            o.hide_render=o.hide_viewport=True
            continue
        o.parent=root
        o.scale=(size,size*rng.uniform(.724,1.117),size*rng.uniform(.716,1.063))
        low=min(c[2] for c in o.bound_box)
        extent=max(c[2] for c in o.bound_box)-low
        o.location=(x,y,field.sample(x,y)-o.scale.z*(low+extent*rng.uniform(.194,.523)))
        stones.append(o)
    return stones
