"""接近時の画面外を検査する。距離は km、座標は月中心。"""
from math import acos, cos, sqrt
from itertools import product

import numpy as np

from clock9 import check


def gaps(positions,starts,boxes,limit):
    """各面を頂点の外接箱に入れて、カメラの補間区間ごとの離隔を下から押さえる。"""
    bottom=np.minimum.reduceat(positions,starts,axis=0)
    top=np.maximum.reduceat(positions,starts,axis=0)
    # 区間のどれからも limit 以上離れる場合は再計算しない。
    lo=boxes[:,0].min(axis=0)-limit
    hi=boxes[:,1].max(axis=0)+limit
    near=np.all((bottom<=hi)&(top>=lo),axis=1)
    result=np.full(len(boxes),limit,dtype='d')
    if near.any():
        lower=bottom[near]
        upper=top[near]
        for i,(first,last) in enumerate(boxes):
            sep=np.maximum(0.,np.maximum(lower-last,first-upper))
            result[i]=min(limit,sqrt(float(np.einsum('ij,ij->i',sep,sep).min())))
    return result


def shell(mesh,boxes):
    """面の全域を挟む同心球と、外縁の最も高い点を求める。"""
    co=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',co.ravel())
    start=np.empty(len(mesh.polygons)+1,'i')
    mesh.polygons.foreach_get('loop_start',start[:-1])
    start[-1]=len(mesh.loops)
    loops=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',loops)
    lo,hi=1.e10,0.
    clearance=np.full(len(boxes),8.,dtype='d')
    # 各面の最初の頂点の径方向へ面の全頂点を射影。
    # 三角形内部の全点でもこの射影は最小値以上、長さは最大値以下になる。
    for i in range(0,len(start)-1,65536):
        group=start[i:i+65537]
        pos=co[loops[group[0]:group[-1]]].astype('d')
        offsets=group[:-1]-group[0]
        clearance=np.minimum(clearance,gaps(pos,offsets,boxes,8.))
        pole=pos[offsets]
        pole/=np.linalg.norm(pole,axis=1)[:,None]
        dots=np.einsum('ij,ij->i',pos,np.repeat(pole,np.diff(group),axis=0))
        lo=min(lo,float(dots.min()))
        hi=max(hi,sqrt(float(np.einsum('ij,ij->i',pos,pos).max())))
    del start
    # 地形が覆う半球に途中の縫い目や孔がないことを、辺の共有数で確認。
    mesh.loops.foreach_get('edge_index',loops)
    count=np.bincount(loops,minlength=len(mesh.edges))
    del loops
    boundary=np.flatnonzero(count!=2)
    check(len(boundary)>0 and (count[boundary]==1).all(),"月の周縁以外の多重辺")
    del count
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    rim=co[edges[boundary]]
    return dict(inside=lo,outside=hi,clearanceKm=clearance.tolist(),vertices=len(co),faces=len(mesh.polygons),
                edges=len(edges),boundary=len(boundary),rimZ=float(rim[:,:,2].max()))


def shadow(corners,center,lo,hi):
    """撮影位置の包絡箱で、接線の向こうに山頂が見える場合も含めた上限を取る。"""
    rc=np.linalg.norm(corners,axis=1)
    ra=float(np.linalg.norm(center))
    # 月中心から見たカメラの方向は、箱の頂点を含む鋭角の円錐に入る。
    near=float(min((corners@center)/(rc*ra)))
    check(near>0. and lo<min(rc) and lo<=hi and ra>0.,'月面の視界')
    theta=acos(lo/float(max(rc)))+acos(lo/hi)+acos(min(1.,near))
    check(theta<1.5,'月面の包絡角')
    return max(sqrt(ra*ra+r*r-2.*ra*r*cos(theta)) for r in (lo,hi))


def curves(obj,path):
    action=obj.animation_data.action
    return [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags
            for c in bag.fcurves if c.data_path==path]


def bounds(c,begin,end):
    # 補間を含む全域を、両端のキーと Bézier 制御点の凸包で挟む。
    points=list(c.keyframe_points)
    check(bool(points) and not c.modifiers and not c.mute and c.extrapolation=='CONSTANT','補間の指定')
    values=[float(k.co.y) for k in points if begin<=k.co.x<=end]
    for a,b in zip(points,points[1:]):
        if b.co.x<=begin or a.co.x>=end:
            continue
        check(a.interpolation in ('LINEAR','BEZIER','CONSTANT'),'月面の補間')
        values.extend([float(a.co.y),float(b.co.y)])
        if a.interpolation=='BEZIER':
            values.extend([float(a.handle_right.y),float(b.handle_left.y)])
    if not values:
        values=[c.evaluate(begin),c.evaluate(end)]
    return min(values),max(values)


def glimpse(sc,report,center,radius,span):
    obj=sc.camera
    cam=sorted(curves(obj,'location'),key=lambda c:c.array_index)
    check(not obj.constraints and not obj.parent and not obj.delta_location.length and
          [c.array_index for c in cam]==[0,1,2],'撮影位置の独立性')
    lo,hi=report['inside'],report['outside']
    check(report['rimZ']<1. and 1720.<lo<hi<1750.,'月の外縁と起伏')
    # 露光と補間用の前後各1コマを含めて検査。
    sweep=[]
    for g in range(span[0]-1,span[1]+1):
        box=np.array(list(product(*(bounds(c,g,g+1) for c in cam))))
        sweep.append(shadow(box,center,lo,hi))
    check(max(sweep)+1.<radius,f'見える高地で投影が動く {max(sweep):.3f} km')
    report.update(position=list(center),fixedKm=radius,first=span[0]-1,
                  upperKm=sweep,marginKm=radius-max(sweep))
    return report


def sight(sc):
    import bpy
    from optics.path import NEAR, FIXED, OCCULT
    obj=sc.objects['Terminator • eastern ridge']
    check(not obj.constraints and not obj.parent and not obj.animation_data and not obj.data.shape_keys and
          np.array_equal(obj.matrix_world,np.eye(4)),'静止した月の座標')
    sc.frame_set(OCCULT[0])
    tree=obj.data.materials[0].node_tree
    node,=[n for n in tree.nodes if n.label=='Beyond skyline']
    factor,=curves(tree,node.outputs[0].path_from_id('default_value'))
    first,last=OCCULT
    check(np.allclose(bounds(factor,sc.frame_start,first),[1.,1.],atol=1.e-6,rtol=0) and
          np.allclose(bounds(factor,last,sc.frame_end),[0.,0.],atol=1.e-6,rtol=0),'月面の固定期間')
    gate=node.outputs[0].links[0].to_node
    ramp=gate.inputs[0].links[0].from_node
    stop=ramp.color_ramp.elements[0]
    scale=ramp.inputs[0].links[0].from_node
    length=scale.inputs[0].links[0].from_node
    offset=length.inputs[0].links[0].from_node
    check(gate.operation==scale.operation=='MULTIPLY' and ramp.color_ramp.interpolation=='LINEAR'
          and not any(stop.color[:3]) and length.operation=='LENGTH' and offset.operation=='SUBTRACT'
          and offset.inputs[0].links[0].from_socket.name=='Object','遠方の切替')
    radius=stop.position/scale.inputs[1].default_value
    center=tuple(offset.inputs[1].default_value)
    check(center==NEAR and abs(radius-FIXED)<.001,'地平線の位置と距離')
    modifier,=obj.modifiers
    detail=modifier.node_group
    height,=[n for n in detail.nodes if n.type=='MATH' and n.operation=='MULTIPLY']
    level,=curves(detail,height.inputs[1].path_from_id('default_value'))
    check(modifier.show_viewport and modifier.show_render and
          bounds(level,first-1,last+1)==(1.,1.),'見通し計測中の起伏')
    graph=bpy.context.evaluated_depsgraph_get()
    # 最接近前後は高地の起伏が固定されている。露光の間を含めて全ての面との
    # 離隔を測る。近クリップ距離に対して5割の余裕を取る。
    begin,end=2327,2345
    check(bounds(level,begin,end)==(1.,1.),'接近中に起伏が変わった')
    curves_xyz=sorted(curves(sc.camera,'location'),key=lambda c:c.array_index)
    boxes=np.array([[bounds(c,g,g+1) for c in curves_xyz] for g in range(begin,end)]).transpose(0,2,1)
    report=shell(obj.evaluated_get(graph).data,boxes)
    margin=min(report['clearanceKm'])
    report.update(clearanceFirst=begin,clearanceMinKm=margin)
    check(margin>max(1.5,1.5*sc.camera.data.clip_start),f'低空飛行と岩肌の離隔 {margin:.3f} km')
    return glimpse(sc,report,center,radius,OCCULT)
