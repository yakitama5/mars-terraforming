"""F-1 注記の折れ点を実際の鉛筆の始終点で決める。紙面左上原点、単位は原版画素。"""
import math
DPI_M=1664.
H=936.
TIP=(540.5,626.5)
SLOPE=.12
LENGTH=12.6
HALF=4.5

def elbow(a,b):
    # 引き終えた線の逆延長と、ベルから外枠を横切る線の交点。
    k=(a[1]-b[1])/(a[0]-b[0])
    x=(TIP[1]-a[1]+k*a[0]-SLOPE*TIP[0])/(k-SLOPE)
    return x,TIP[1]+SLOPE*(x-TIP[0])

def triangle():
    x,y=TIP
    c=1/math.hypot(1,SLOPE)
    return [TIP]+[(x+c*(LENGTH-SLOPE*w),y+c*(SLOPE*LENGTH+w)) for w in (-HALF,HALF)]

DONOR=(316.,495.,349.,515.)
SIZE=1.42

def layout(paper):
    from drafting import guide
    origin,axis=guide()
    inv=paper.matrix_basis.inverted()
    def pixel(p):
        q=inv@p
        return (832.+DPI_M*q.x,468.-DPI_M*q.y)
    a,b=pixel(origin),pixel(origin-axis*.1582)
    assert abs(math.dist(a,b)-263.2448)<.001
    assert 579 < elbow(a,b)[0] < 582
    return a,b,TIP

def install(shot):
    from materials import Shader
    from workshop import drive
    mat=shot.sc.objects['WS_Blueprint_Sheet'].active_material
    s=Shader(mat.node_tree)
    p,=[n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED']
    src=next(n for n in s.tree.nodes if n.type=='TEX_IMAGE' and n.image and 'blueprint_clean' in n.image.name)
    a,b,tip=layout(shot.sc.objects['WS_Blueprint_Sheet'])
    uv=s.node('TexCoord').outputs['UV']
    u,v=s.node('SeparateXYZ',uv).outputs[:2]
    mul,add,ran=s.mul,s.add,s.range
    sub=lambda x,y:s.calc('SUBTRACT',x,y)
    x,y=mul(u,DPI_M),mul(sub(1.,v),H)
    def ax(origin,unit):
        return add(mul(sub(x,origin[0]),unit[0]),mul(sub(y,origin[1]),unit[1]))
    def ab(t):return s.calc('ABSOLUTE',t)
    def square(t):return mul(t,t)
    def stroke(start,end):
        length=math.dist(start,end)
        unit=[(q-p)/length for p,q in zip(start,end)]
        along=ax(start,unit)
        across=ab(ax(start,(-unit[1],unit[0])))
        outside=s.calc('MAXIMUM',0.,s.calc('MAXIMUM',mul(-1.,along),sub(along,length)))
        r=s.calc('SQRT',add(square(outside),square(across)))
        return ran(r,.68,1.18,1.,0.),along,across
    ledge,_,_=stroke(b,(b[0]+64.,b[1]))
    corner=elbow(a,b)
    pointer,t,d=stroke(tip,corner)
    join,_,_=stroke(corner,a)
    head=mul(mul(ran(t,-.4,.45),ran(t,LENGTH-.45,LENGTH+.45,1.,0.)),ran(sub(d,mul(t,HALF/LENGTH)),-.48,.48,1.,0.))
    lines=s.calc('MAXIMUM',ledge,s.calc('MAXIMUM',join,s.calc('MAXIMUM',pointer,head)))
    # 図面タイトルの F-1 だけ転用。紙の色・汚れ・印刷周囲の括弧は移さない。
    l,top,r,bot=DONOR
    dx=add((l+r)*.5,mul(sub(x,b[0]+32.),1./SIZE))
    dy=add((top+bot)*.5,mul(sub(y,b[1]-21.),1./SIZE))
    block=mul(ran(ab(sub(dx,332.5)),16.,16.5,1.,0.),ran(ab(sub(dy,505.)),9.5,10.,1.,0.))
    lookup=s.node('CombineXYZ',mul(dx,1./DPI_M),sub(1.,mul(dy,1./H)),0.)
    glyph=s.node('TexImage',lookup.outputs[0],image=src.image,interpolation='Linear',extension='EXTEND')
    alpha=mul(block,ran(s.node('RGBToBW',glyph.outputs[0]).outputs[0],.015,.79,1.,0.))
    alpha.node.label='F-1 / existing type'
    mark=s.calc('MAXIMUM',alpha,lines)
    # 黒鉛の芯径、紙目、筆圧、手が離れる瞬間を保持。薄く抜いた終点と既設の
    # 水平線の間だけ、短い下書きの重なりを作る。長さと線の進行には触れない。
    shadow,_,_=stroke(b,tuple(q+.008*(p-q) for p,q in zip(a,b)))
    mark=s.calc('MAXIMUM',mark,mul(.77,shadow))
    on=sub(1.,shot.study.ink)
    opacity=mul(on,mul(mark,.974))
    opacity.node.label='F-1 / reference leader'
    # 入射光・朝の発光を同じ紙面座標で減衰させ、図面の消失に同期。
    # 既存の筆圧・筆先までの範囲にだけ濃い黒鉛を重ね、朝の紙の発光でも
    # 下線と矢先だけが分離して残らないようにする。
    ink,=[n.outputs[0] for n in s.tree.nodes if n.label=='Graphite deposit']
    for key in ('Base Color','Emission Color'):
        base=drive(p,key)
        darken=s.calc('MAXIMUM',opacity,mul(.8 if key=='Base Color' else .97,ink))
        s.out(p,key,s.scale(base,sub(1.,darken)))
    mat.node_tree.update_tag()
    assert not any(not link.is_valid for link in s.tree.links)
    print('VERIFIED leader',a,b,tip,flush=True)
