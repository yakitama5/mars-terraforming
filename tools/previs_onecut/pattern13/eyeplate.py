"""瞳から測角器を見る軸と別に、撮影機から角膜が本当に見える面積を測る。"""
import argparse
from collections import Counter
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from schedule import check,sha,load,folder,once,frames,name


def scan(sc,body,g):
    sc.frame_set(g)
    deps=bpy.context.evaluated_depsgraph_get()
    origin=sc.camera.matrix_world.translation
    # 皮膚とまぶたによる局所遮蔽だけを調べる。前景の小道具等は動画で併せて確認する。
    pupils=[o for o in sc.objects if o.name.startswith("Iris • ")]
    check(len(pupils)==2,'角膜')
    parts=[sc.objects[body]]+[o for o in sc.objects if o.name.startswith(('Upper lid','Lower lid'))]
    trees=[]
    for ob in parts:
        obj=ob.evaluated_get(deps)
        inv=obj.matrix_world.inverted()
        trees.append((ob.name,BVHTree.FromObject(ob,deps),inv,inv@origin))
    data={}
    for white in [o for o in sc.objects if o.name.startswith('Sclera')]:
        part=white.evaluated_get(deps)
        dye=part.data.materials[0]
        pupil,=[sc.objects[n.object.name] for n in dye.node_tree.nodes
                if n.bl_idname=='ShaderNodeTexCoord' and n.object and n.object.name.startswith('Iris • ')][:1]
        sign=pupil.name[-1]
        inv=pupil.matrix_world.inverted()
        verts=part.data.vertices
        coords=[part.matrix_world@v.co for v in verts]
        vp=sc.camera.calc_matrix_camera(deps,x=1280,y=720)@sc.camera.matrix_world.inverted()
        def px(world):
            x,y,_,w=vp@Vector((*world,1.))
            return 640.*(1.+x/w),360.*(1.-y/w)
        xy=np.array([px(q) for q in coords]).reshape(19,73,2)
        a,b=xy[1:,:-1]-xy[:-1,:-1],xy[:-1,1:]-xy[:-1,:-1]
        areas=np.abs(a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0])
        amount=np.zeros(4)
        # 厚みのある横顔では、角膜の手前側が同じ曲面の虹彩を隠す。
        # 微小面の中心を使い、視線が先に別の面を通る区画は数えない。
        local=part.matrix_world.inverted()
        near=local@origin
        self_tree=BVHTree.FromObject(white,deps)
        blocks=Counter()
        closest=140.
        for i,q in enumerate(coords):
            y,x=divmod(i,73)
            if y>=18 or x>=72:continue
            area=areas[y,x]
            q=(q+coords[i+1]+coords[i+73]+coords[i+74])*.25
            loc=inv@q
            r=np.hypot(loc.x,loc.z)
            amount[0]+=area
            obstructed=False
            for key,tree,xf,eye in trees:
                ray=xf@q-eye
                hit,_,_,dist=tree.ray_cast(eye,ray.normalized(),ray.length-.000035)
                if hit is not None:
                    blocks[key]+=area
                    obstructed=True
                    break
            if obstructed:continue
            sight=local@q-near
            hit,_,_,_=self_tree.ray_cast(near,sight.normalized(),sight.length-.000015)
            if hit is not None:
                blocks['Sclera']+=area
                continue
            amount[1]+=area
            amount[2]+=area*(r<.00551)
            amount[3]+=area*(r<.00304)
            closest=min(closest,1000.*r)
        data[sign]=dict(zip(('surface','visible','iris','pupil'),map(lambda x:round(float(x),2),amount)))
        data[sign].update(radial_mm=round(closest,3),hidden={k:round(v,2) for k,v in blocks.items()})
    return data


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('label',type=name)
    cli.add_argument('take')
    cli.add_argument('picks')
    a=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    group,key=a.take.split('/')
    s=folder(group,key)
    blend=s/'set.blend'
    check(sha(blend)==load(s/'set.json')['sha256'],key)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rows={}
    for g in frames(a.picks,sc.frame_start,sc.frame_end):
        rows[str(g)]=scan(sc,'Sailor' if group=='Sea' else 'Scholar',g)
        print(g,rows[str(g)]['R'],flush=True)
    once(folder('Check',a.label)/'eyes.json',dict(source=a.take,rows=rows))


if __name__=='__main__':
    main()
