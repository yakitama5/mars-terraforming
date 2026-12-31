"""真鍮の旋盤加工、測定具、板目。単位 m。"""
import math
import bpy
import numpy as np
from mathutils import Vector, Quaternion

import stage as s
from clock9 import INPUT, sha, check, load, blend


def mesh(name, v, faces, mat, parent=None, bevel=0., smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(v, [], faces)
    data.update()
    if mat is not None:
        data.materials.append(mat)
    obj = s.obj(name, data, parent)
    if smooth:
        data.shade_smooth()
    if bevel:
        b = obj.modifiers.new("Rounded arris", 'BEVEL')
        b.width, b.segments, b.harden_normals = bevel, 3, True
        obj.modifiers.new("Face area normals", "WEIGHTED_NORMAL")
    return obj


def box(name, loc, size, mat, parent=None, bevel=.001, roll=0.):
    x,y,z = (d*.5 for d in size)
    v = [(a*x,b*y,c*z) for c in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o = mesh(name,v,f,mat,parent,bevel)
    o.location, o.rotation_euler.z = loc, roll
    return o


def lathe(name, profile, mat, parent=None, sides=96, closed=True):
    # profile は (軸上の距離, 半径)。筒の内壁は逆順に回す。
    v = [(r*math.cos(i*math.tau/sides), r*math.sin(i*math.tau/sides), z)
         for z,r in profile for i in range(sides)]
    faces = []
    for j in range(0, len(profile)-1+int(closed)):
        for k in range(sides):
            a, b = j*sides+k, j*sides+(k+1)%sides
            faces.append((a,b,(b+sides)%len(v),(a+sides)%len(v)))
    o = mesh(name,v,faces,mat,parent,smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(48.))
    return o


def align(o, start, end):
    o.location = start
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(end)-Vector(start)).to_track_quat('Z','Y')
    return o


def rod(name, a, b, radius, mat, parent=None, end=None, sides=24):
    d = (Vector(b)-Vector(a)).length
    rr = radius if end is None else end
    shape = [(0., .00001*radius), (0., radius*.92), (radius*.08, radius),
             (d-rr*.08, rr), (d, rr*.92), (d, rr*.00001)]
    return align(lathe(name, shape, mat, parent, sides, False), a, b)


def thread(name, points, r, mat, parent=None, resolution=2, closed=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = r
    data.bevel_resolution = resolution
    data.resolution_u = 1
    spl = data.splines.new('POLY')
    spl.points.add(len(points)-1)
    for p, xyz in zip(spl.points, points, strict=True):
        p.co = (*xyz, 1.)
    spl.use_cyclic_u = closed
    data.materials.append(mat)
    return s.obj(name, data, parent)


def aging(name="Bronze • lost wax", dark=1., rough=.275):
    mat, sh, coord = s.pigment(name, metal=.95)
    marks = s.noise(mat, coord, 370., 5., .61, .13)
    patina = s.noise(mat, coord, 34., 7., .65, .1)
    grooves = s.vec(mat, 'MULTIPLY', coord, (1.,1.,21.))
    scratches = s.noise(mat, grooves, 175., 3., .54)
    v = s.mathnode(mat, 'MULTIPLY_ADD', patina, .65, s.mathnode(mat, "MULTIPLY", marks, .35))
    base = s.ramp(mat, v, [(.24,(.065,.046,.024)),(.38,(.32,.152,.055)),
        (.49,(.72,.392,.106)),(.65,(.91,.595,.23)),(.84,(.94,.76,.41))])
    s.feed(mat, sh, 'Base Color', s.vec(mat, "MULTIPLY", base, (dark,)*3))
    polish = s.mathnode(mat, 'MULTIPLY_ADD', marks, -.21, rough+.04)
    s.feed(mat, sh, 'Roughness', s.mathnode(mat,'MULTIPLY_ADD',scratches,.14,polish))
    s.feed(mat, sh, 'Anisotropic', .24) if 'Anisotropic' in sh.inputs else None
    s.bump(mat, sh, s.mathnode(mat,'MULTIPLY_ADD',scratches,.09,marks), .000095, .42)
    return mat


def spar():
    # 濡れていない面に潮と毛羽が残る。乾燥割れは繊維に沿い、節で一度途切れる。
    m, sh, p = s.pigment("Salted oak")
    shaft = s.vec(m, 'MULTIPLY', p, (17.,21.,1.6))
    swirl = s.noise(m, shaft, .926, 5., .54, .28)
    axes = s.vec(m, 'MULTIPLY', p, (46.,63.,1.7))
    warp = s.vec(m,'ADD',axes,s.vec(m,'MULTIPLY',swirl,(.76,1.25,.31)))
    fibre = s.noise(m, warp, 1.38, 4., .518, .244)
    fine = s.noise(m, warp, 8.9, 4., .674, .17)
    crack = s.ramp(m, fibre, [(.154,(.012,)*3),(.341,(.092,)*3),(.375,(.84,)*3),
                 (.459,(.967,)*3),(.485,(.74,)*3),(.637,(1.,)*3),(.753,(.351,)*3)])
    weather = s.noise(m,p,11.,5.,.62, .46)
    porous = s.mathnode(m,"MULTIPLY_ADD",fibre,.38,
                  s.mathnode(m,"MULTIPLY_ADD",swirl,.362,s.mathnode(m,"MULTIPLY",weather,.258)))
    oak = s.ramp(m, porous, [(.184,(.029,.009,.002)),(.39,(.036,.016,.007)),
              (.488,(.082,.037,.015)),(.563,(.116,.066,.029)),
              (.629,(.213,.134,.071)),(.713,(.268,.231,.182))])
    s.feed(m,sh,"Base Color",s.vec(m,"MULTIPLY",oak,crack))
    s.feed(m,sh,"Roughness",s.mathnode(m,"MULTIPLY_ADD",weather,.379,.492))
    s.feed(m,sh,"Specular IOR Level", .178)
    s.feed(m,sh,"Coat Weight", .013)
    relief=s.mathnode(m,"MULTIPLY_ADD",crack,.42,
                s.mathnode(m,"MULTIPLY_ADD",fibre,.34,s.mathnode(m,"MULTIPLY",fine,.24)))
    s.bump(m,sh,relief,.00573,.85)
    return m


def wood(name="Oak • heartwood", axis=0, wet=0., dark=1., scale=1.):
    m, sh, p = s.pigment(name)
    xyz = [2.8,35.,46.]
    xyz[0], xyz[axis] = xyz[axis], xyz[0]
    g = s.vec(m, 'MULTIPLY', p, tuple(n*scale for n in xyz))
    grain = s.noise(m, g, 1.48, 6., .61, .48)
    fine = s.noise(m, g, 16., 4., .53, .16)
    tone = s.mathnode(m, "MULTIPLY_ADD", grain, .66, s.mathnode(m,"MULTIPLY",fine,.34))
    rgb = s.ramp(m, tone, [(.2,(.024,.009,.003)),(.36,(.065,.028,.013)),
        (.45,(.112,.047,.018)),(.49,(.092,.035,.012)),(.58,(.22,.102,.037)),(.76,(.35,.196,.085))])
    s.feed(m, sh, 'Base Color',s.vec(m, 'MULTIPLY',rgb,(dark,)*3))
    grime = s.noise(m, p, 24.*scale, 4., .55, .73)
    s.feed(m,sh,'Roughness',s.mathnode(m,'MULTIPLY_ADD',grime,.25,.44-.32*wet))
    s.feed(m,sh,'Coat Weight', .06+.58*wet)
    s.feed(m,sh,'Coat Roughness', .22-.12*wet)
    s.bump(m, sh, tone, .00115/scale, .7)
    return m


def sheet_material(study):
    stem = 'lunar_sketch' if study else 'sailing'
    src = INPUT/(stem+'.png')
    meta = load(src.with_suffix('.json'))
    check(sha(src)==meta['sha256'], stem)
    m, bs, obj = s.pigment("Cotton rag • indigo" if study else "Vellum • umber")
    coord = s.vec(m, 'ADD', s.vec(m, "MULTIPLY", obj, (1/meta['width'], 1/meta['height'], 0.)), (.5,.5,0.))
    texture = s.image(m, src, coord)
    fibers = s.noise(m,obj,2300.,3.,.6)
    if study:
        # 紙の撚りと墨が滲んだ部分。繊維の束と逆向きの繊維は別の大きさで重ねる。
        strands = s.vec(m,"MULTIPLY",obj,(.689,1.14,1.))
        grain = s.noise(m,strands,2537.,4.,.63,.38)
        curls = s.noise(m,s.vec(m,"MULTIPLY",obj,(.91,.547,1.)),4241.,2.,.61,.167)
        lump = s.mathnode(m,"MULTIPLY_ADD",grain,.673,s.mathnode(m,"MULTIPLY",curls,.327))
        hue = s.ramp(m,lump,[(.214,(.471,.41,.364)),(.435,(.887,.852,.818)),
                             (.57,(1.093,1.11,1.14)),(.683,(1.421,1.509,1.58))])
        texture = s.vec(m,"MULTIPLY",texture,hue)
        relief = s.mathnode(m,"MULTIPLY_ADD",fibers,.31,lump)
        s.bump(m,bs,relief,.000323,.758)
    else:
        # 航海図は薄い獣皮紙。伸ばした繊維の色と、毛穴がつくる短い影を分ける。
        fiber=s.noise(m,s.vec(m,"MULTIPLY",obj,(.513,.917,1.)),2453.,2.7,.55,.276)
        fibers=s.mathnode(m,"MULTIPLY_ADD",fiber,.681,s.mathnode(m,"MULTIPLY",fibers,.319))
        straw=s.ramp(m,fibers,[(.24,(.711,.643,.612)),(.431,(.955,.927,.91)),
                               (.563,(1.057,1.075,1.09)),(.716,(1.215,1.242,1.282))])
        texture=s.vec(m,"MULTIPLY",texture,straw)
        s.bump(m,bs,fibers,.000204,.582)
    s.feed(m, bs, 'Base Color',texture)
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY_ADD',fibers,.23,.51 if study else .557))
    s.feed(m,bs,'Specular IOR Level',.16 if study else .137)
    return m, meta


def paper(material, meta, origin=(0.,0.,0.), rotation=0., seed=66, *, chart=False):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[-1:1:579j, -1:1:416j]
    tx, ty = x*meta["width"]*.5, y*meta["height"]*.5
    # 紙の耳。短い毛羽は局所的に残り、長い線はほとんど直線になる。
    def edge(count):
        u = np.linspace(0., 1., count)
        def sub(n):
            return np.interp(u,np.linspace(0.,1.,n),rng.standard_normal(n))
        wet = np.clip(.52+.26*sub(13)+.21*sub(37), .081, 1.07)
        return (.000421*sub(9)+.000218*sub(27)
                +wet*(.000186*sub(116)+.00014*sub(count)+.000056*sub(44)))
    for sign in (-1.,1.):
        tx += np.maximum(0.,x*sign)**34*edge(len(x))[:,None]
        ty += np.maximum(0.,y*sign)**24*edge(x.shape[1])[None,:]
    # 中央の針の範囲は平らに。外側に湿り跡と巻き癖がつく。
    fx = np.maximum(np.abs(x)*3.-2., 0.)**3
    fy = np.maximum(np.abs(y)*2.-1., 0.)**3
    z = (.0028*fx+.0012*fy)*(.79+.24*np.sin(18.*x+3*y)+.26*np.sin(19.*y+x*3.))
    z += (fx+fy)*rng.uniform(0.,.00017,x.shape)
    if chart:
        # 海図は巻いて保管される。巻き癖と乾いた耳は、二つの測角点の外側だけ。
        near = np.clip((y-.621)/.379,.0,1.)
        along = .53+.24*np.sin(x*15.2+y*1.67)+.313*np.cos(4.36*x+2.61*y)
        z += (.00124+.0056*along)*near**2
        ty += near**3*(edge(x.shape[1])[None,:]*1.274+.00097*np.sin(x*12.4-1.17))
    if not chart:
        # 針の影が紙端を渡る。敷板に押さえた側の耳は低くする。
        z *= 1.-.974*np.clip((x-.438)/.337,0.,1.)**2
    sheet = s.grid("Deckle edge", np.stack((tx,ty,z),-1), material)
    sheet.location, sheet.rotation_euler.z = origin, rotation
    sheet.modifiers.new("Deckle • thickness", 'SOLIDIFY').thickness = .00052 if chart else .00024
    return sheet


def needle(mat, height=.122):
    # 上部は画外の蝶番へ。先端の最小径と面取りを残す。
    profile = [(0., .000008), (.000014, .000043), (.000085,.000068),
        (.012,.001163),(.033,.002165),(.052,.002916),(.071,.003476),
        (.0781,.003657),(.0785,.003647),(.07872,.00348),(.07916,.003516),(.0794,.003687),
        (.0806,.003733),(.08087,.00354),(.08117,.003583),(.0814,.003769),(.088,.00393),
        (.0892,.004141),(.09,.004187),(.09043,.00376),(.09176,.003743),
        (.092,.004031),(.097,.00412),(.09742,.00376),(.0978,.003732),
        (.0981,.00409),(.099,.004032),(height,.003668),(height,.000002)]
    # 先端は研いだ円錐。脚の上方は治具の縦溝を浅く残し、針へ向かって滑らかに消す。
    loop=160
    vertices=[]
    for z,r in profile:
        cut=max(0.,min(1.,(z-.038)/.027,(.082-z)/.009))
        for k in range(loop):
            a=math.tau*k/loop
            flute=.5+.5*math.cos(a*12.)
            radius=r-.000067*cut*flute**4
            vertices.append((radius*math.cos(a),radius*math.sin(a),z))
    faces=[]
    for j in range(len(profile)-1):
        for i in range(loop):
            a=j*loop+i
            b=j*loop+(i+1)%loop
            faces.append((a,b,b+loop,a+loop))
    o=mesh("Brass leg • contact",vertices,faces,mat,smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(47.))
    return o


def off_axis(camera, eye, point, u=.4, v=.5, lens=55., fstop=6., focus=0.):
    s.place(camera,eye,point)
    data = camera.data
    data.lens = lens
    data.shift_x = .5-u
    data.shift_y = (v-.5)*9/16
    data.dof.use_dof = True
    data.dof.focus_distance = (Vector(eye)-Vector(point)).length+focus
    data.dof.aperture_fstop = fstop
    data.dof.aperture_blades = 8
