"""開き直した工房と窓のセットで、顎の毛根が皮膚から離れていないか実測する。"""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from bench.contacts import vertices
from clock9 import check


def fibre_shape(mesh):
    # people.elder.fibres の三角断面。両端を閉じずに隣の断面と四角形でつなぐ。
    v=len(mesh.vertices)
    f=len(mesh.polygons)
    count=(v-f)//3
    check(v>f and count>0 and v%(3*count)==0,'毛束の頂点数')
    steps=v//(3*count)
    check(steps in (7,8,9) and 3*count*(steps-1)==f,'毛束の長さ')
    return count,steps


def tips(surface,tuft,inverse):
    count,steps=fibre_shape(tuft.data)
    x=vertices(tuft).reshape(count,steps,3,3).mean(axis=2)
    m=inverse@tuft.matrix_world
    guide=x@np.asarray(m.to_3x3(),dtype='f').T+np.asarray(m.translation,dtype='f')
    # 先端については、もみあげ・口髭に重なる毛や口腔へ畳んだ毛もある。
    # 画面手前に増した短毛だけは、先が皮膚から出ているかも記録する。
    short=tuft.name.startswith('Whiskers')
    rows=guide[:,(0,1,3,steps-1) if short else (0,),:]
    def distance(pt):
        p=Vector(pt)
        hit,n,_,_=surface.find_nearest(p)
        return 1000.*(p-hit).dot(n)
    gap=np.fromiter((distance(p) for p in rows.reshape(-1,3)),dtype='f').reshape(len(rows),-1)
    root=gap[:,0]
    check(np.isfinite(gap).all(),tuft.name)
    out=dict(count=count,median_mm=round(float(np.median(root)),5),
             max_mm=round(float(root.max()),5),above_quarter_mm=int((root>.25).sum()),
             above_mm=int((root>1.).sum()))
    if short:
        out['buried']=int((gap.max(axis=1)<0.).sum())
        out['tip_median_mm']=round(float(np.median(gap[:,-1])),5)
    return out


def inspect(sc,group):
    body=sc.objects['Scholar']
    rig=sc.objects['Body • astronomer']
    names=('Hair • silver','Beard • individual','Temples • fine','Whiskers • broken')
    tufts=[o for o in sc.objects if o.type=='MESH' and o.name.startswith(names)]
    check(len(tufts)>=3 and (group!='Window' or any(o.name.startswith('Whiskers') for o in tufts)),
          '天文学者の毛束の欠落')
    for o in tufts:
        check(o.parent==body.parent and any(m.type=='ARMATURE' and m.object==rig and m.show_render and
              m.show_viewport and m.use_deform_preserve_volume for m in o.modifiers),o.name)
    moments=(1741,1768,1792,1823,1850,1895,1940,1996) if group=='Bench' else (2049,2178,2196,2217,2228,2239)
    graph=bpy.context.evaluated_depsgraph_get()
    rows={}
    for g in moments:
        sc.frame_set(g)
        bpy.context.view_layer.update()
        faces=[tuple(p.vertices) for p in body.evaluated_get(graph).data.polygons]
        surface=BVHTree.FromPolygons(vertices(body),faces)
        inverse=body.matrix_world.inverted()
        frame=rows[str(g)]={o.name:tips(surface,o,inverse) for o in tufts}
        # 三角形の折り返しでは最近傍の法線が反転しうる。大きく浮いた一本と、
        # 小さな浮きが束全体に続く場合を区別して調べる。
        check(not any(r['above_mm'] for r in frame.values()),f'毛根が1 mmを超えて離れている G{g}')
        check(1000*sum(r['above_quarter_mm'] for r in frame.values())<=
              sum(r['count'] for r in frame.values()),f'毛根の0.1%超が肌から離れている G{g}')
        check(not any(r.get('buried',0) for r in frame.values()),f'頬の短毛が皮膚の下 G{g}')
    return rows
