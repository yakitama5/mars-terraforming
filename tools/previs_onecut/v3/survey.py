"""パック済み原本の時間表現、空間とモデルを確認。元ファイルは保存しない。"""
import bpy
import sys
from pathlib import Path
import json
from collections import Counter

s = bpy.context.scene
data = bpy.data
inventory = dict(
    source=Path(data.filepath).stem, fps=s.render.fps, frames=s.frame_end,
    actions=len(data.actions), animated=[o.name for o in s.objects if o.animation_data],
    nla=[o.name for o in s.objects if o.animation_data and o.animation_data.nla_tracks],
    drivers=[(o.name,[d.driver.expression for d in o.animation_data.drivers]) for o in s.objects if o.animation_data and o.animation_data.drivers],
    world=s.world.name if s.world else None, camera=s.camera.name, view=s.view_settings.view_transform,
    look=s.view_settings.look, compositor=s.compositing_node_group.name if s.compositing_node_group else None,
    counts=dict(Counter(o.type for o in s.objects)),
    materials=[m.name for m in data.materials], collections=[c.name for c in data.collections],
    objects=[dict(name=o.name,kind=o.type,parent=o.parent.name if o.parent else None,
                  materials=[m.name for m in getattr(o.data,'materials',[]) if m],
                  vertices=len(getattr(o.data,'vertices',[])),modifiers=[x.type for x in o.modifiers],
                  dimensions=list(o.dimensions),hidden=o.hide_render) for o in s.objects],
    bones={o.name:[b.name for b in o.data.bones] for o in s.objects if o.type=='ARMATURE'},
    volumes=[o.name for o in data.volumes],
    particle_settings=[p.name for p in data.particles],
    render={k:getattr(s.cycles,k) for k in ('samples','max_bounces','volume_bounces','transparent_max_bounces','volume_step_rate','volume_max_steps') if hasattr(s.cycles,k)})
Path(sys.argv[-1]).write_text(json.dumps(inventory,ensure_ascii=False))
