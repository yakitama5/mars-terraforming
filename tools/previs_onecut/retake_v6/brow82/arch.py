"""設計者の眉を、顔のUV上で眉頭から眉尻へ梳く。"""
import numpy as np


def fade(v):
    v = np.clip(v, 0, 1)
    return v*v*(3-2*v)


def strands():
    # portrait41 と同じ8K原画の座標。中央線をなぞる毛、修正範囲、毛の下の陰。
    y, x = np.mgrid[360:530,80:800].astype('f')+.5
    img = np.zeros((*x.shape,4), 'f')
    hair, region, bed, alpha = img.transpose(2,0,1)
    alpha[:] = 1
    rng = np.random.default_rng(8241)
    for root, end, heights in [
        (373, 119, [472,469,464,456,448,441,436,435,438,446,458]),
        (504, 752, [480,474,467,460,453,446,441,442,450,463,481]),
    ]:
        # Hermite 補間で眉山の前後の接線をつなぐ。
        slope = np.gradient(heights)
        h = np.asarray(heights)
        def line(t):
            u = np.clip(t*10,0,10)
            i = np.minimum(u.astype(int),9)
            f = u-i
            return h[i]+fade(f)*(h[i+1]-h[i])+f*(1-f)*((1-f)*slope[i]-f*slope[i+1])

        u = (x-root)/(end-root)
        dy = y-line(u)
        width = np.interp(u,[0,.13,.38,.62,.74,.9,1],[13,16,15,14,12,7,2])
        # 保持する眼窩の陰へ滑らかに接続。旧毛束と原画の山を一緒に薄くする。
        gate = fade((u+.115)/.09)*fade((1.13-u)/.13)
        region += gate*fade((dy+55)/21)*fade((43-dy)/17)*fade((514-y)/13)
        bed += fade((u+.025)/.11)*fade((1-u)/.24)*np.exp(-.88*(dy/width)**2)
        for j in range(145):
            a = rng.uniform(-.018,.925)
            w = np.interp(a,[0,.2,.6,.91],[11,15,13,5])
            v = rng.uniform(-w,w)
            length = np.interp(a,[0,.25,.65,.95],[10,33,45,21])*rng.uniform(.69,1.27)
            # 下辺から上向きに生え、上辺からの毛と中央で重なる。少数は束から外す。
            loose = j % 9 == 0
            rise = np.interp(a,[0,.26,.62,.95],[21,10,1,0])+v*.59+rng.normal(0,3)
            if loose:
                v = -w*1.13
                rise = rng.uniform(1,9)
            for _ in range(1 if loose else rng.integers(2,5)):
                start = a+rng.normal(0,.009)
                stop = min(1+rng.normal(0,.014),start+length*rng.uniform(.8,1.17)/abs(end-root))
                t = np.linspace(0,1,75)
                s = start+t*(stop-start)
                px = root+(end-root)*s
                py = line(s)+(v+rng.normal(0,1.9)+(rise+rng.normal(0,2.6))*(.52-t)
                             -rng.uniform(5,24)*t*(1-t))*fade((1.08-s)/.22)
                radius = rng.uniform(.69,1.13)*(1-.54*t)
                opacity = rng.uniform(.48,.95)*fade((1-t)/.31)*fade((t+.07)/.2)
                if loose:
                    opacity *= .66
                # 二次元の断面で縦毛も横毛も連続にする。
                ix = np.floor(px).astype(int)[:,None]+np.arange(-2,3)
                iy = np.floor(py).astype(int)[:,None]+np.arange(-2,3)
                dist = (ix+.5-px[:,None])[:,None,:]**2+(iy+.5-py[:,None])[:,:,None]**2
                weight = opacity[:,None,None]*np.exp(-dist/radius[:,None,None]**2)
                np.maximum.at(hair,(iy[:,:,None]-360,ix[:,None,:]-80),weight)
    return img


def bridge(mesh):
    # 眉山を縦断すると法線が急に立つ。近傍の角の平均方向との差を
    # 接空間に記録し、骨で頭が回転しても法線補正が同じ方向へ付いていくようにする。
    name = 'B82 arch'
    assert name not in mesh.attributes
    uv = np.empty((len(mesh.loops),2),'f')
    mesh.uv_layers.active.data.foreach_get('uv',uv.ravel())
    uv = uv*[-8192,8192]+[5250,-6312]
    x,y = uv.T
    ids = np.flatnonzero((x>40)&(x<840)&(y>310)&(y<565))
    mesh.calc_tangents(uvmap=mesh.uv_layers.active.name)
    try:
        def read(key,n=3):
            a = np.empty((len(mesh.loops),n),'f')
            mesh.loops.foreach_get(key,a.ravel())
            return a[ids]
        normal = read('normal')
        tangent = read('tangent')
        bitangent = np.cross(normal,tangent)*read('bitangent_sign',1)
    finally:
        mesh.free_tangents()
    points, unique = np.unique(uv[ids],axis=0,return_index=True)
    d = (uv[ids,None,:]-points[None,:,:])/[32,24]
    mean = np.exp(-.5*(d*d).sum(2))@normal[unique]
    mean /= np.linalg.norm(mean,axis=1,keepdims=True)
    corrected = .61*mean+.39*normal
    corrected /= np.linalg.norm(corrected,axis=1,keepdims=True)
    encoded = np.full((len(mesh.loops),3),(.5,.5,1),'f')
    for k,axis in enumerate((tangent,bitangent,normal)):
        encoded[ids,k] = .5+.5*(corrected*axis).sum(1)
    assert np.isfinite(encoded).all()
    mesh.attributes.new(name,'FLOAT_VECTOR','CORNER').data.foreach_set('vector',encoded.ravel())
    mesh.update()
    return name


def install(shot):
    import bpy
    from designer_source import BODY
    from materials import Shader
    from workshop import drive
    from finish29 import bump

    body = shot.sc.objects[BODY]
    s = Shader(body.active_material.node_tree)
    p = s.tree.nodes['Principled BSDF']
    uv = s.node('TexCoord').outputs['UV']
    source, = {n.image for n in s.tree.nodes if n.type=='TEX_IMAGE' and n.image
               and n.image.name.startswith('tripo_image_fda613f5_0')}
    assert any(n.label=='P66 pigment' for n in s.tree.nodes)
    field = strands()
    im = bpy.data.images.new('B82 arch',720,170,float_buffer=True,is_data=True)
    im.pixels.foreach_set(field.ravel())
    im.update()
    px = s.plus(s.vec('MULTIPLY',uv,(-8192,8192,0)),(5170,-6672,0))
    mask = s.node('TexImage',s.vec('MULTIPLY',px,(1/720,1/170,0)),
                  image=im,extension='CLIP',label='B82 strokes')
    hair, region, bed = s.node('SeparateXYZ',mask.outputs[0]).outputs
    face = s.range(s.node('Attribute',attribute_name='Portrait head').outputs['Fac'],.55,.98)
    area = s.mul(face,region)
    # 額の肌を眉の背景へ引き、原画の色は薄く残す。
    skin = s.node('TexImage',s.plus(uv,(0,-105/8192,0)),image=source).outputs[0]
    raw = s.node('TexImage',uv,image=source).outputs[0]
    base = s.mix(.27,skin,raw)
    base = s.mix(s.mul(.86,bed),base,(.055,.024,.012))
    fibers = s.mix(s.range(hair,.008,.68),base,(.027,.012,.007))
    color = s.mix(area,drive(p,'Base Color'),fibers)
    attr = s.node('Attribute',attribute_name=bridge(body.data)).outputs['Vector']
    normal = s.node('NormalMap',1.,attr,space='TANGENT',uv_map=body.data.uv_layers.active.name)
    detail = bump(s,normal.outputs[0],hair,.000065)
    result = s.plus(s.scale(drive(p,'Normal'),s.add(1,s.mul(-1,area))),s.scale(detail,area))
    s.set(p,Base_Color=color,Normal=result)
    s.tree.update_tag()
    assert all(link.is_valid for link in s.tree.links)
    return dict(fibers=int((field[:,:,0]>.25).sum()))
