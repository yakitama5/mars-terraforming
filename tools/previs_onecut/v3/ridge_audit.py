"""同時刻の山のハイライトを、照明・反射・大気・法線に分解して調べる。"""
import sys
from pathlib import Path
import bpy
import json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stage,shoot03,handoff
from run import OUT


def examine():
    name=sys.argv[sys.argv.index('--')+1]
    dest=OUT/name
    dest.mkdir()
    state,base=handoff.read(2)
    sc=shoot03.open_scene(None,'keys','0')
    stage.defaults(sc,'keys','720')
    shot=shoot03.Shot(sc,'keys',dest,state,base)
    stage.report(shot,dest,base)
    shot.update(0)
    rd=sc.render
    rd.use_compositing=False
    rd.image_settings.media_type='MULTI_LAYER_IMAGE'
    rd.image_settings.file_format='OPEN_EXR_MULTILAYER'
    rd.image_settings.color_depth='32'
    rd.image_settings.exr_codec='ZIP'
    rd.use_border=True
    rd.border_min_y=1.-248/720
    rd.border_max_y=1.-73/720
    rd.border_min_x=0.
    rd.border_max_x=1.
    rd.use_crop_to_border=False
    vl=bpy.context.view_layer
    for key in ['diffuse_direct','diffuse_indirect','diffuse_color','glossy_direct','glossy_indirect',
                'glossy_color','emit','normal','position','material_index','object_index','z']:
        setattr(vl,'use_pass_'+key,True)
    for part in ('direct','indirect'):
        if hasattr(vl.cycles,'use_pass_volume_'+part):
            setattr(vl.cycles,'use_pass_volume_'+part,True)
    names={}
    for label,items in (('objects',sc.objects),('materials',bpy.data.materials)):
        names[label]={}
        for i,obj in enumerate(items,1):
            names[label][i]=obj.name
            obj.pass_index=i
    (dest/'mapping.json').write_text(json.dumps(names,ensure_ascii=False))
    rd.filepath=str(dest/'light.exr')
    if 'FINISHED' not in bpy.ops.render.render(write_still=True):
        raise ValueError(name)


if __name__=='__main__':
    examine()
