"""別プロセスの Blender で保存セットを再度開き、美術原本と実際の描画経路を照合する。"""
import argparse
import hashlib
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from schedule import ROOT, OUT, check, load, sha, once, folder, inside, name


def maps(slot):
    """出力Surfaceへつながる画像だけ。未使用スロットやリグ用の縮小画像を除外。"""
    found=set()
    seen=set()
    stack=[n for n in slot.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    while stack:
        node=stack.pop()
        if node in seen:
            continue
        seen.add(node)
        if node.type=='TEX_IMAGE' and node.image:
            found.add(node.image)
        for port in node.inputs:
            if node.type=='OUTPUT_MATERIAL' and port.name!='Surface':
                continue
            stack.extend(link.from_node for link in port.links)
    return sorted(found,key=lambda im:im.name)


def person(sc,key,tag):
    from people.source import DIGEST
    body=sc.objects[tag]
    rig=sc.objects["Body • "+key]
    mods=[m for m in body.modifiers if m.type=='ARMATURE' and m.show_render and m.object==rig]
    check(len(mods)==1 and len(rig.data.bones)==65 and len(body.data.vertices)>90000,tag)
    check(not body.hide_render and body.visible_camera and not body.is_holdout,'人物を撮影できない')
    check(not sc.render.use_simplify or sc.cycles.texture_limit_render=='OFF','テクスチャの縮小')
    src=ROOT/'assets/tripo_blender'/f'voyage_p13_{key}_8k.fbx'
    check(sha(src)==DIGEST[key],'8K FBX')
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
    return dict(person=key,fbx=DIGEST[key],vertices=len(body.data.vertices),bones=len(rig.data.bones),
                material=body.data.materials[0].name,textures=textures)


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
    if group=='Sea':
        rows.update(person(sc,'navigator','Sailor'))
    if group in ('Bench','Window'):
        rows.update(person(sc,'astronomer','Scholar'))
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
