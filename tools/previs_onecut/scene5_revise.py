"""承認済み第四版から、塔の支持腕格納部、灯具、噴射後の白煙を本番と試写で共通化。"""
import bpy,bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
import json
s=bpy.context.scene
D=Path(bpy.data.filepath).parent
t=s.objects['S04_Red_LUT_Tower']
s.frame_set(1)
M=t.matrix_world.copy()
arms=sorted([o for o in s.objects if o.name.startswith('Swing arm ')],key=lambda o:o.location.z)
limits=[(55.75,58.65),(82.75,85.65),(105.55,112.1)]


def assess():
    # FromBMesh.overlap の面番号を支持腕ローカルに戻し、取付部1m・伸縮部・先端2mを分離。
    tower=bmesh.new()
    tower.from_mesh(t.data)
    tower.transform(M)
    tr=BVHTree.FromBMesh(tower)
    tower.free()
    rows={}
    for a in arms:
        cache={}
        inv=a.matrix_world.inverted()
        rows[a.name]=[]
        for f in range(1,289):
            s.frame_set(f)
            inv=a.matrix_world.inverted()
            totals=[0,0,0]
            for o in a.children_recursive:
                if o.type!='MESH':continue
                code=(o.name,tuple(v for row in o.matrix_world for v in row))
                if code not in cache:
                    bm=bmesh.new()
                    bm.from_mesh(o.data)
                    bm.transform(o.matrix_world)
                    bm.faces.ensure_lookup_table()
                    hits=BVHTree.FromBMesh(bm).overlap(tr)
                    lo=min((inv@v.co).x for v in bm.verts)
                    counts=[0,0,0]
                    for face,_ in hits:
                        x=(inv@bm.faces[face].calc_center_median()).x
                        region=0 if x> -1 else 2 if x<lo+2 and not o.name.startswith('Telescoping') else 1
                        counts[region]+=1
                    bm.free()
                    cache[code]=counts
                totals=[a+b for a,b in zip(totals,cache[code])]
            rows[a.name].append(totals)
        print('ARM',a.name,'peak',list(map(max,zip(*rows[a.name]))),flush=True)
    return rows


def split(bm,axis,level,positive):
    normal=Vector((0.,0.,0.))
    normal[axis]=1.
    values=[v.co[axis] for v in bm.verts]
    if not values:return None,None
    if max(values)<level+1.e-5:return (bm,None) if positive else (None,bm)
    if min(values)>level-1.e-5:return (None,bm) if positive else (bm,None)
    results=[]
    for src,keep in [(bm.copy(),not positive),(bm,positive)]:
        bmesh.ops.bisect_plane(src,geom=list(src.verts)+list(src.edges)+list(src.faces),
                              plane_co=level*normal,plane_no=normal,clear_inner=keep,clear_outer=not keep,dist=1.e-5)
        edges=[e for e in src.edges if e.is_boundary]
        if edges:bmesh.ops.holes_fill(src,edges=edges)
        bmesh.ops.recalc_face_normals(src,faces=list(src.faces))
        if M.to_3x3().determinant()<0:bmesh.ops.reverse_faces(src,faces=list(src.faces))
        results.append(src)
    return results


def bays():
    # 元の角材一つずつを切り欠いてから端面を埋める。互いに交差する角材は合体しない。
    old=t.data
    vi=[]
    fi=[]
    def emit(bm):
        if bm is None:return
        n=len(vi)
        bm.verts.index_update()
        vi.extend([M.inverted()@v.co for v in bm.verts])
        fi.extend([[n+v.index for v in f.verts] for f in bm.faces])
        bm.free()
    for i in range(0,len(old.vertices),8):
        verts=[M@v.co for v in old.vertices[i:i+8]]
        bm=bmesh.new()
        sub=[bm.verts.new(v) for v in verts]
        for p in old.polygons[6*(i//8):6*(i//8+1)]:
            bm.faces.new([sub[k-i] for k in p.vertices])
        pieces=[bm]
        for bottom,top in limits:
            remains=[]
            for bm in pieces:
                if min(v.co.z for v in bm.verts)>top or max(v.co.z for v in bm.verts)<bottom:
                    remains.append(bm)
                    continue
                # 塔手前の見付けは保ち、腕が進入する領域の内側だけ開ける。
                for axis,x,inward in [(2,bottom,True),(2,top,False),(0,821.15,False),(1,-2.23,True)]:
                    out,bm=split(bm,axis,x,inward)
                    if out is not None:remains.append(out)
                    if bm is None:break
                if bm is not None:bm.free()
            pieces=remains
        for piece in pieces:emit(piece)
    for bottom,top in limits:
        for x,y,z,dx,dy,dz in [(819.82,-2.45,(bottom+top)*.5,1.,.83,top-bottom+1.),
                                (819.82,-4.1,bottom-.1,1.,3.45,.68),
                                (816.7,-2.58,top+.16,8.5,.68,.46)]:
            support=bmesh.new()
            mat=Matrix.Translation((x,y,z))@Matrix.Diagonal((dx,dy,dz,1.))
            bmesh.ops.create_cube(support,size=1.,matrix=mat)
            bmesh.ops.reverse_faces(support,faces=list(support.faces))
            emit(support)
    new=bpy.data.meshes.new('LUT swing bays')
    new.from_pydata(vi,[],fi)
    new.materials.append(old.materials[0])
    new.update()
    t.data=new


def lamps():
    # 灯具を避けた後も内側の変圧器が顎を隠すため、同じ外周の点検路へ寄せる。
    s.objects["p1_14_transformer_a"].location=(-34.,7.,0.)
    s.objects["p1_15_control_box_b"].location=(-34.,12.,0.)
    for o in s.objects['Pad hardware'].children:
        if o.name.startswith(('Searchlight stand','Reflector','Deck search')) and o.location.x<0 and o.location.y>0:
            o.location.x-=4.
            o.location.y+=4.
            if o.type=='LIGHT':
                o.animation_data_clear()
                for f,z in [(51,31),(110,20),(132,9),(164,15)]:
                    o.rotation_quaternion=(Vector((0,0,z))-o.location).to_track_quat('-Z','Y')
                    o.keyframe_insert('rotation_quaternion',frame=f)


def white():
    o=s.objects['Whiteout']
    o.animation_data_clear()
    o.location=(0,0,8)
    o.scale=(23,23,19)
    for f,v in [(1,True),(266,False)]:
        o.hide_render=v
        o.keyframe_insert('hide_render',frame=f)
    mat=o.data.materials[0].copy()
    o.data.materials[0]=mat
    nt=mat.node_tree
    nt.animation_data.action=nt.animation_data.action.copy()
    density=nt.nodes.get('Principled Volume').inputs['Density'].links[0].from_node.inputs[1]
    for f,val in [(266,0),(269,.003),(271,.009),(273,.018),(275,.037),(279,.106),(282,.21),(288,.4)]:
        density.default_value=val
        density.keyframe_insert('default_value',frame=f)
    for f,val in [(267,-.9),(271,-.61),(275,.16),(279,1.75),(283,5.1),(287,9.)]:
        s.view_settings.exposure=val
        s.view_settings.keyframe_insert('exposure',frame=f)


prior=assess()
s.frame_set(1)
bays()
lamps()
white()
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'motion_iter_2.blend'))
after=assess()
(D/'bays_2.json').write_text(json.dumps(dict(prior=prior,after=after,
    note='1〜288原画。面中心の腕ローカルx>-1が根元、Tripo腕の最小xから2m未満が先端、他は伸縮部。各行は根元・伸縮部・先端の順にBVH重なり面対を数えた。'),ensure_ascii=False))
