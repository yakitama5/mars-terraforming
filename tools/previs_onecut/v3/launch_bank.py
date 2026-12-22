"""Scene 4/5 共通、締結済みの発射場を原本と新しいTripo金具から作る。"""
from pathlib import Path
from math import atan2,pi,cos,sin
import sys,json
import bpy
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from designer_source import ROOT,sha
from desk_check import coords
from projection import DECK

DATA=ROOT/'v3_retake_models'
CACHE=DATA/'cape'
SOURCE=ROOT/'v2_gallery_models/_pipeline_runs/scene05/colab_bundle/scene05.blend'
BANK=CACHE/'ready.blend'
MANIFEST=CACHE/'bank.json'
HERO='S04_SaturnV_Hero'
PAD='Launchpad_Root'
HARDWARE='Pad hardware'
ASSETS={'pad_shoe':'4a33d97aeefec3b4f82fd401729dc06e287a30ac240303ed07e71e8bdbbac012',
        'floodlight':'4188ec7cb6b2274ceeba25c2088f184f6b9cfe067d02fab4da870119e61dffc9'}


def source(k):
    return DATA/k/(k+'.fbx')


def identity():
    for k,digest in ASSETS.items():
        if sha(source(k))!=digest:
            raise ValueError('生成データの差し替え '+k)
    return {**ASSETS,'source':sha(SOURCE),'prepare':sha(Path(__file__))}


def generate(k):
    bpy.ops.import_scene.fbx(filepath=str(source(k)),use_anim=False)
    acquired=list(bpy.context.selected_objects)
    mesh,=[o for o in acquired if o.type=='MESH']
    data=mesh.data
    data.transform(mesh.matrix_world)
    p=coords(data,Matrix.Identity(4))
    origin=(p.min(axis=0)+p.max(axis=0))/2
    origin[2]=p[:,2].min()
    m=Matrix.Scale(1./float(np.ptp(p[:,2])),4)@Matrix.Translation(-Vector(origin))
    data.transform(m)
    data.update()
    maps=[]
    for n in mesh.active_material.node_tree.nodes:
        if n.type=='TEX_IMAGE':
            if not n.image.packed_file:
                n.image.pack()
            maps.append([n.image.colorspace_settings.name,list(n.image.size)])
    if ['sRGB',[8192,8192]] not in maps or not 200000<=len(data.polygons)<=251000:
        raise ValueError((k,maps,len(data.polygons)))
    if k=='floodlight' and maps.count(['Non-Color',[4096,4096]])<3:
        raise ValueError('反射鏡の素材構成')
    mesh.parent=None
    mesh.matrix_parent_inverse=Matrix.Identity(4)
    mesh.matrix_basis=Matrix.Identity(4)
    bpy.data.batch_remove(ids=[o for o in acquired if o!=mesh])
    mesh.name=k
    mesh.active_material.name='Frame metal '+k
    return mesh,dict(maps=maps,vertices=len(data.vertices),polygons=len(data.polygons))


def populate(sc):
    frame=sc.objects[HARDWARE]
    result={}
    for k in ASSETS:
        base,result[k]=generate(k)
        if k=='pad_shoe':
            slots=[(6.93*s,6.93*t,0.,3.615) for s in (-1,1) for t in (-1,1)]
        else:
            slots=[(x,y,0.,2.738) for x,y in ((-16.,-12.),(-18.5,13.5),(16.,-12.),(16.,14.),
                            (-29.,-21.),(-34.,20.),(28.,-20.),(31.,21.))]
        for i,(x,y,z,h) in enumerate(slots):
            obj=base if i==0 else base.copy()
            if i:
                sc.collection.objects.link(obj)
            obj.name=k+' '+str(i)
            obj.parent=frame
            obj.location=(x,y,z)
            obj.rotation_mode='XYZ'
            obj.rotation_euler=(0.,0.,atan2(-y,-x))
            obj.scale=(h,h,h)
    return result


def assembly(sc):
    sc.frame_set(70)
    pad=sc.objects[PAD]
    hidden={child for o in pad.children_recursive if o.name.startswith(
        ('Searchlight','Reflector','Pad_Mast','Clamp bolt','Hydraulic ram','Piston collar'))
        for child in [o,*o.children_recursive]}
    keep={pad}
    for o in pad.children_recursive:
        if (o in hidden or o.type=='LIGHT' or o.name in ('Pad_Clamp_00','Pad_Clamp_10','Pad_Clamp_20','Pad_Clamp_30')
            or o.name.startswith(('Whiteout','Trench fire','Trench rising vapor','Trench lip steam','Boiling water',
                   'Splash','Wind bank','Backwash','Cloud bank','Exhaust ','Nozzle heat','Oxygen boil-off',
                   'Deluge','Slag'))):
            continue
        keep.add(o)
    keep.update(o for o in sc.objects if o.name.startswith('Pad_Sun_'))
    for obj in keep:
        if obj.parent and obj.parent not in keep:
            raise ValueError(('設備の親',obj.name,obj.parent.name))
    bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o not in keep])
    sc.animation_data_clear()
    for o in keep:
        o.animation_data_clear()
        if o.data:
            o.data.animation_data_clear()
        if o.parent==pad:
            o.location-=DECK
    for thing in (sc.world,*bpy.data.materials,*bpy.data.lights):
        thing.animation_data_clear()
        if thing.node_tree:
            thing.node_tree.animation_data_clear()
    for m in bpy.data.materials:
        # v2のワールドZによるマテリアル消去を取り除く。開閉は実際の外板で行う。
        if m.get('front') and m.node_tree:
            surf=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface']
            old=surf.links[0].from_node
            if old.type=='MIX_SHADER':
                incoming=old.inputs[2].links[0].from_socket
                if incoming.node.type!='BSDF_TRANSPARENT':
                    m.node_tree.links.new(incoming,surf)
    sc.world.name='Cape sunrise'
    for i in range(1,4):
        section=sc.objects[f'Saturn stage {i}']
        section.location=(0,0,0)
        for side in (-1,1):
            sc.objects[f'Section {i} {side}'].location=(0,0,0)
    for i in range(4):
        pad_arm=sc.objects[f'Pad_Clamp_{i}1']
        if not pad_arm.parent.name.startswith('Clamp hinge'):
            raise ValueError('クランプ番号')
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()


def main():
    signature=identity()
    if Path(bpy.data.filepath)!=SOURCE:
        raise ValueError(SOURCE)
    CACHE.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene
    assembly(sc)
    acquired=populate(sc)
    bpy.context.view_layer.update()
    locations={o.name:[round(v,5) for v in o.matrix_world.translation] for o in sc.objects
               if o.name.startswith(('S04_SaturnV_Hero','F1 port','Saturn stage','Pad_Clamp_','Section ','floodlight','pad_shoe'))}
    assert all(x==0. for x in locations[HERO]),locations[HERO]
    for o in sorted(sc.objects,key=lambda obj:obj.name):
        if o.hide_render:
            print('HIDDEN',o.name)
    print('POSITIONS',locations)
    print('ASSETS',acquired)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BANK),compress=True)
    MANIFEST.write_text(json.dumps(dict(inputs=signature,data=sha(BANK),positions=locations,acquired=acquired),
                                    indent=2,ensure_ascii=False))


def append(sc):
    proof=json.loads(MANIFEST.read_text())
    if proof['data']!=sha(BANK) or proof['inputs']!=identity():
        raise ValueError('発射場の原本・FBX・組立工程が変更された')
    with bpy.data.libraries.load(str(BANK),link=False) as (src,dst):
        dst.objects=src.objects
        dst.worlds=['Cape sunrise']
    for obj in dst.objects:
        sc.collection.objects.link(obj)
    return dst.objects,dst.worlds[0],proof


if __name__=='__main__':
    main()
