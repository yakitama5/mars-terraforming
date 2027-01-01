"""仮組み用の受けの内側に、光を遮る金具が出ていないか調べる。"""
import numpy as np

from clock9 import check


def radius(triangles):
    """三角形の重心方向へ全頂点を射影。同じ半空間に三角形の内部も収まる。"""
    xy=triangles[:,:,:2]
    centre=xy.mean(axis=1)
    scale=np.maximum(1.e-10,np.linalg.norm(centre,axis=1))
    projected=np.einsum('tab,tb->ta',xy,centre/scale[:,None])
    return float(np.min(projected))


def inspect(root):
    """角を丸めた後の金具を開口の座標に移し、各面から光軸までの距離の下限を求める。"""
    import bpy
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    parent=root.evaluated_get(graph).matrix_world.inverted()
    rows=[]
    for piece in root.children_recursive:
        if piece.type!='MESH':
            continue
        item=piece.evaluated_get(graph)
        mesh=item.data
        mesh.calc_loop_triangles()
        points=np.empty((len(mesh.vertices),3),'f')
        faces=np.empty((len(mesh.loop_triangles),3),'i')
        mesh.vertices.foreach_get('co',points.ravel())
        mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        matrix=np.array(parent@item.matrix_world)
        local=points@matrix[:3,:3].T+matrix[:3,3]
        limit=radius(local[faces])
        check(limit>.032,f'仮組みの開口を横切る部品 {piece.name} {1000.*limit:.3f} mm')
        rows.append(dict(name=piece.name,triangles=len(faces),radius_mm=round(1000.*limit,4)))
    check(len(rows)>=16 and all(any(item['name'].startswith('Objective • '+part)
             for item in rows) for part in ('shoe','lining','bright line','rear shoulder',
                                           'split collar','inside bevel')),'受け・内張りの部品')
    return dict(radius_mm=min(row['radius_mm'] for row in rows),
                triangles=sum(row['triangles'] for row in rows),parts=rows)
