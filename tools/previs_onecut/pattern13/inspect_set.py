"""別プロセスの Blender で保存セットを再度開き、美術原本と実際の描画経路を照合する。"""
import argparse
import hashlib
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from schedule import ROOT, OUT, check, load, sha, once, folder, inside, name


def surface_nodes(slot):
    """出力Surfaceにつながる節だけ。未使用スロットやリグ用の縮小画像を除外。"""
    seen=set()
    stack=[n for n in slot.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    while stack:
        node=stack.pop()
        if node in seen:
            continue
        seen.add(node)
        yield node
        for port in node.inputs:
            if node.type=='OUTPUT_MATERIAL' and port.name!='Surface':
                continue
            stack.extend(link.from_node for link in port.links)


def maps(slot):
    found={n.image for n in surface_nodes(slot) if n.type=='TEX_IMAGE' and n.image}
    return sorted(found,key=lambda im:im.name)


def clothing(body):
    """撮影用に手先を切り替えた後に、指が衣装を持ち上げていないか。"""
    names={g.index:g.name for g in body.vertex_groups}
    hands={k for k,n in names.items() if n.startswith(('RightHand','LeftHand'))}
    legs={k for k,n in names.items() if n=='Hips' or n.endswith(('Leg','Foot','ToeBase','ToeEnd'))}
    tips={k for k in hands if not names[k].endswith('Hand')}
    touched=0
    for v in body.data.vertices:
        joints={w.group for w in v.groups if w.weight>0.}
        check(not joints&tips,f'{body.name} 指先が袖を引く {v.index}')
        if joints&legs:
            touched+=1
            check(not joints&hands,f'{body.name} 手に裾が連動 {v.index}')
    check(touched>0 and body['skirt_points']>0,'裾のリグ')
    return dict(leg_points=touched,skirt_points=body['skirt_points'],sleeve_points=body['sleeve_points'])


def person(sc,key,tag):
    from people.source import DIGEST
    from people.origin import audit
    body=sc.objects[tag]
    rig=sc.objects["Body • "+key]
    mods=[m for m in body.modifiers if m.type=='ARMATURE' and m.show_render and m.object==rig]
    check(len(mods)==1 and len(rig.data.bones)==65 and len(body.data.vertices)>90000,tag)
    check(not body.hide_render and body.visible_camera and not body.is_holdout,'人物を撮影できない')
    check(not sc.render.use_simplify or sc.cycles.texture_limit_render=='OFF','テクスチャの縮小')
    src=ROOT/'assets/tripo_blender'/f'voyage_p13_{key}_8k.fbx'
    check(sha(src)==DIGEST[key],'8K FBX')
    generation=audit(OUT/'Tripo'/key,src,src.with_stem(src.stem+'_rigged'))
    original=src.read_bytes()
    textures=[]
    for im in maps(body.data.materials[0]):
        check(im.packed_file and 'rigged' not in im.name,im.name)
        data=im.packed_file.data
        w,h=im.size
        check(data in original,f'{tag} {im.name} は8K原本と異なる')
        textures.append(dict(file=im.name,size=[w,h],sha256=hashlib.sha256(data).hexdigest()))
    check(sorted(t['size'] for t in textures)==[[4096,4096]]*3+[[8192,8192]],textures)
    check(any('basecolor' in t['file'].lower() and t['size']==[8192,8192] for t in textures),'8Kの色')
    return dict(person=key,fbx=DIGEST[key],generation=generation,vertices=len(body.data.vertices),bones=len(rig.data.bones),
                material=body.data.materials[0].name,textures=textures,clothing=clothing(body))


def nail_beds(skin):
    """皮膚と実際の爪の表裏を比較する。単位はmm。厚みの向きも検査する。"""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from bench.contacts import vertices
    graph=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(skin,graph)
    inv=skin.matrix_world.inverted()
    result={}
    for nail in skin.parent.children:
        if '• nail' not in nail.name:
            continue
        xyz=vertices(nail)
        count=len(nail.data.vertices)
        check(count and len(xyz)==count*2,nail.name)
        local=inv@nail.matrix_world
        v=xyz@np.array(local.to_3x3()).T+np.array(local.translation)
        gaps=[]
        for q in v:
            pt,n,_,distance=tree.find_nearest(q)
            gaps.append(distance*1000. if np.dot(q-pt,n)>=0. else -distance*1000.)
        top,bed=np.asarray(gaps).reshape(2,count)
        result[nail.name.split()[0]]=dict(
            count=count,surface=round(float(np.median(top)),5),
            high=round(float(top.max()),5),bed=round(float(bed.max()),5),
            lifted=int(np.count_nonzero(bed>0.)))
    check(len(result)==5,skin.name)
    return result


def grip_faces(skin,g):
    """窓の両手。手根の折り曲げが親指へ届く場合もあるので手首から指先まで調べる。"""
    import numpy as np
    from bench.contacts import vertices
    from mathutils.bvhtree import BVHTree
    shape=vertices(skin)
    mesh=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    check(len(tri)>45000,'窓の手の検査範囲')
    tree=BVHTree.FromPolygons(shape,tri,all_triangles=True)
    for a,b in tree.overlap(tree):
        if a<b and not set(tri[a])&set(tri[b]):
            raise ValueError(f'窓 G{g} {skin.name} 手の自己交差 {a} {b}')


def nails(sc,group):
    frames={'Sea':(1489,1531,1535,1539,1542,1546,1571),'Bench':(1754,1792,1816,1836,1913,1936,1985,1991),
            'Window':range(2011,2261)}
    hands=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('Hand • fingertips to cuff')]
    check(len(hands)==2,'両手の検査')
    rows={}
    for g in frames[group]:
        sc.frame_set(g)
        rows[g]={}
        for skin in hands:
            readings=nail_beds(skin)
            for finger,data in readings.items():
                check(data['lifted']==0 and .0<data['surface']<.36 and data['high']<.5,
                      f'{group} G{g} {skin.name} {finger} 爪の浮き・向き {data}')
            if group=='Window':
                grip_faces(skin,g)
            rows[g][skin.name]=readings
    return rows


def knuckle_check(sc,group='Bench'):
    """対物をかざす、手を寝かせる、磨く、離す。実際の関節と指の股の変形を検査。"""
    import numpy as np
    from bench.contacts import vertices
    from mathutils.bvhtree import BVHTree
    maritime=group=='Sea'
    label='Read scale 1' if maritime else 'Check • middle finger'
    skin,=[o for o in sc.objects if o.name.startswith('Hand • fingertips to cuff')
           and o.data.shape_keys and label in o.data.shape_keys.key_blocks]
    sequence=(1754,1792,1816,1836,1864,1884,1889,1894,1902,1928,1948,1954,1960,1990)
    if maritime:
        # 目盛りを読みに行く時と戻る時。示指の三節が順に開く間も指の股を含める。
        sequence=(1523,*range(1526,1547),*range(1566,1584))
    sc.frame_set(sequence[0])
    rest=vertices(skin)
    mesh=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    edges=np.empty((len(mesh.edges),2),'i')
    mesh.edges.foreach_get('vertices',edges.ravel())
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    # 手根より先の四指。中指の第2関節と、その裏で示指へ近づく部分を含む。
    patch=rest[:,2]<.0 if maritime else rest[:,2]>.014
    i,j=edges[patch[edges].all(axis=1)].T
    ids=tri[patch[tri].any(axis=1)]
    check(len(ids)>45000 and len(i)>45000,'指節の検査範囲')
    def length(q):
        return np.linalg.norm(q[i]-q[j],axis=1)
    original=length(rest)
    check(np.min(original)>.000001,'指節の退化した辺')
    rows={}
    for g in sequence:
        sc.frame_set(g)
        shape=vertices(skin)
        ratio=length(shape)/original
        check(.48<ratio.min() and ratio.max()<1.58,
              f'G{g} 指の変形 {ratio.min():.3f}〜{ratio.max():.3f}')
        tree=BVHTree.FromPolygons(shape,ids,all_triangles=True)
        for a,b in tree.overlap(tree):
            if a<b and not set(ids[a])&set(ids[b]):
                raise ValueError(f'G{g} 指の自己交差 {a} {b}')
        rows[g]=[round(float(k),5) for k in (ratio.min(),ratio.max())]
    return dict(edges=len(i),triangles=len(ids),strain=rows)


def wrist_faces(hand,mesh,shape,g):
    """航海士の手甲から袖まで。隣接する三角形を除き、皮膚が折り返して貫かないこと。"""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from sea.hold import R_WRIST,L_WRIST,FOREARM
    side='R' if hand.parent.name.startswith('Navigator • right grip') else 'L'
    pivot=np.array(R_WRIST if side=='R' else L_WRIST)*.001
    axis=np.array(FOREARM[side])
    attr=hand.data.shape_keys.key_blocks[0].data
    rest=np.empty((len(attr),3),'f')
    attr.foreach_get('co',rest.ravel())
    near=(rest-pivot)@axis>-.028*np.linalg.norm(axis)
    tri=np.empty((len(mesh.loop_triangles),3),dtype='i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    ids=tri[near[tri].any(axis=1)]
    check(len(ids)>10000,f'手首の検査範囲 {side}')
    tree=BVHTree.FromPolygons(shape,ids,all_triangles=True)
    for a,b in tree.overlap(tree):
        if a<b and not set(ids[a])&set(ids[b]):
            raise ValueError(f'手首の自己交差 G{g} {side} {a} {b}')
    return len(ids)


def palms(sc,group):
    """節を曲げる間に肌の点と色素がずれないかを再読込した掌で測る。"""
    import numpy as np
    from bench.contacts import vertices
    frames={'Sea':(1422,1425,1489,1546,1570,1574),'Bench':(1792,1923,1985),
            'Window':(2178,2226,2239)}[group]
    graph=bpy.context.evaluated_depsgraph_get()
    hands=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('Hand • fingertips to cuff')]
    check(len(hands)==2,'手の数')
    rows={}
    for hand in hands:
        shader=hand.data.materials[0]
        nodes=list(surface_nodes(shader))
        check(any(n.type=='ATTRIBUTE' and n.attribute_name=='palm_local' for n in nodes) and
              not any(n.type=='TEX_COORD' and n.outputs['Object'].is_linked for n in nodes),'指の模様の参照元')
        base=rest=None
        wrists={}
        shift=0.
        for g in frames:
            sc.frame_set(g)
            mesh=hand.evaluated_get(graph).data
            attr=mesh.attributes.get('palm_local')
            check(attr and attr.domain=='POINT' and len(attr.data)==len(mesh.vertices),'手の座標')
            co=np.empty((len(mesh.vertices),3),'f')
            attr.data.foreach_get('vector',co.ravel())
            shape=vertices(hand)
            if group=='Sea':
                wrists[g]=wrist_faces(hand,mesh,shape,g)
            if base is None:
                base,rest=co,shape
                check(np.all(np.ptp(co,axis=0)>.01),'指の模様が一点に集中')
            check(np.array_equal(base,co),f'皮膚から模様のずれ G{g}')
            shift=max(shift,float(np.linalg.norm(shape-rest,axis=1).max()))
        rows[hand.name]=dict(points=len(base),wrist_faces=wrists,shift_mm=round(shift*1000,4),
                             pigment_sha256=hashlib.sha256(base.tobytes()).hexdigest())
    check(max(r['shift_mm'] for r in rows.values())>1.,'曲げた指がない')
    return dict(frames=frames,hands=rows)


def shrouds(sc,home):
    """実セットの支索五本を上映面に投影する。横桟の上下で索の芯が重なる瞬間を検出する。"""
    import math
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    strands=sorted((o for o in sc.objects if o.name.startswith('Chainwales • core')),
                   key=lambda obj:obj.name)
    check(len(strands)==5,'舷側の支索が五本ない')
    frames={}
    for g in range(1313,1327):
        sc.frame_set(g)
        camera=sc.camera
        v=load(inside(home,f'camera/{g}.json'))['camera']['view']
        check(math.dist(v['eye'],camera.matrix_world.translation)<.0001,f'船の進路 G{g}')
        rows=[[] for y in range(0,720,8)]
        for obj in strands:
            pts=obj.data.splines[0].points
            a,b=[world_to_camera_view(sc,camera,obj.matrix_world@Vector(p.co[:3])) for p in pts]
            check(min(a.z,b.z)>0 and a.y<b.y,f'索の手前・奥 G{g}')
            for i,line in enumerate(rows):
                h=1.-i*8/720.
                t=(h-a.y)/(b.y-a.y)
                x=1280.*(a.x+(b.x-a.x)*t)
                if 0.<=t<=1. and 0.<=x<1280.:
                    r=v['focal']*obj.data.bevel_depth*((1.-t)/a.z+t/b.z)
                    line.append((x,r))
        gaps=[abs(b-a)-r-s for line in rows for (a,r),(b,s) in zip(line,line[1:])]
        frames[g]=dict(visible=max(map(len,rows)),min_px=min(gaps) if gaps else None)
    check(all(frames[g]['visible']==5 for g in range(1316,1327)),'支索の画角')
    check(min(row['min_px'] for row in frames.values() if row['min_px'] is not None)>0,
          '五本の索の芯が重なる')
    return frames


def droplets(sc):
    """保存メッシュから復元性を確かめ、飛行途中で波の上下動を拾う軌跡を検出する。"""
    import numpy as np
    from sea.spindrift import Drops
    from sea.swell import level
    import tide
    obj=sc.objects['Spray • drops']
    mesh=obj.data
    check(len(mesh.vertices)==102000 and max(abs(x-1.) for x in obj.scale)<1.e-6,'飛沫の原型')
    drops=Drops(len(mesh.vertices)//5)
    vertices=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',vertices.ravel())
    test=drops.vertices(level,tide.time(sc.frame_current-1290)).reshape(-1,3)
    gap=float(np.max(abs(test-vertices)))
    check(gap<.00001,'保存した水滴と発射位置の差')
    worst=0.
    closest=1.e9
    count=0
    h=1./30.
    prev=None
    for g in range(1320,1408):
        t=tide.time(g-1290)
        p,v,r,_=drops.at(level,t)
        check(np.all(np.isfinite(p)) and np.all(np.isfinite(v)) and
              np.all((0<=r)&(r<.05)),f'水滴の形 G{g}')
        closest=min(closest,float(np.min(abs(p[:,1])-tide.half_beam(p[:,0])-r)))
        if prev:
            start,velocity=prev
            # 同じ粒の再使用を飛翔中の動きに数えない。発射周期の境目では粒径をゼロにする。
            same=(((t-h)/drops.period+drops.phase)//1==(t/drops.period+drops.phase)//1)
            expected=start+velocity*h-(0.,0.,.5*9.81*h*h)
            count+=int(same.sum())
            worst=max(worst,float(np.max(abs(p[same]-expected[same]))))
        prev=p,v
    check(closest>.01 and worst<.000001 and count>1000000,'船幅と弾道の検査')
    return dict(first=1320,last=1407,drops=len(p),pairs=count,
                set_error_m=gap,hull_margin_m=closest,flight_error_m=worst)


def inspect(take):
    group,key=take.split('/')
    home=folder(group,key)
    header=load(home/'set.json')
    file=inside(home,'set.blend')
    check(sha(file)==header['sha256'],take)
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    check(sc.camera and sc.frame_current==header['G'] and sc.render.fps==30 and
          len(sc.objects)==header['objects'],take)
    check(not bpy.data.libraries,'外部ライブラリへの参照')
    for im in bpy.data.images:
        if im.source in ('FILE','TILED','SEQUENCE','MOVIE') and im.users:
            check(im.packed_file,f'外部画像 {im.name}')
    rows=dict(take=take,set=header['sha256'],objects=len(sc.objects),frame=sc.frame_current,
              images=sorted(i.name for i in bpy.data.images if i.packed_file))
    if group=='Camera':
        from optics.occultation import sight
        check({'lunar.png','lroc_color_16bit_srgb_16k.tif'}<=set(rows['images']),'月面の原板')
        rows['skyline']=sight(sc)
    if group=='Sea':
        rows.update(person(sc,'navigator','Sailor'))
        rows['drops']=droplets(sc)
        rows['reading']=knuckle_check(sc,group)
        rows['shrouds']=shrouds(sc,home)
    if group in ('Bench','Window'):
        rows.update(person(sc,'astronomer','Scholar'))
        from people.roots import inspect as roots
        rows['roots']=roots(sc,group)
    if group in ('Sea','Bench','Window'):
        rows['palms']=palms(sc,group)
        rows['nails']=nails(sc,group)
    if group=='Bench':
        rows['knuckles']=knuckle_check(sc)
        from bench.aperture import inspect as inspect_opening
        rows['cell']=inspect_opening(sc.objects['Objective • trial cell'])
        from bench.continuity import verify_cell
        card=load(inside(home,f"camera/{header['G']}.json"))['camera']
        verify_cell(rows['cell'],card['barrel']['cell'])
    print('VERIFIED',take,rows.get('person',''),rows.get('vertices',0),len(rows['images']),flush=True)
    return rows


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('report',type=name)
    cli.add_argument('takes',nargs='+')
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    rows=[inspect(take) for take in args.takes]
    once(folder('Check',args.report)/'sets.json',rows)


if __name__=='__main__':
    main()
