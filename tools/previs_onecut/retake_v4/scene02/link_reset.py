"""診断専用。静止と同じ露光・サンプル・カリングのまま、描画順とCyclesのキャッシュだけを変える。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
if 'bpy' not in sys.modules and '--' not in sys.argv:
    from run import run
    import re
    assert re.fullmatch('reset_[a-z0-9]+',sys.argv[1])
    assert all(int(n)in (1,214,341,421,541,590,694,720)for n in sys.argv[2].split(','))
    run('scene02','light_order/'+sys.argv[1],Path(__file__).resolve())
else:
    from shoot import *
    import shoot
    folder=Path(sys.argv[sys.argv.index('--')+1])
    old=hunt.cull
    def inspect(sc,f):
        old(sc,f)
        sc.render.use_persistent_data=False
        # 表示切替とインスタンスの更新後に受光集合を確実に再評価。シーンファイルには保存しない。
        lamps=[(o,o.light_linking.receiver_collection) for o in sc.objects if o.type=='LIGHT' and o.light_linking.receiver_collection]
        for o,c in lamps:o.light_linking.receiver_collection=None
        bpy.context.view_layer.update()
        for o,c in lamps:
            o.light_linking.receiver_collection=c
            o.update_tag(refresh={'OBJECT','DATA'})
            for receiver in c.all_objects:receiver.update_tag(refresh={'OBJECT'})
        sc.update_tag()
        bpy.context.view_layer.update()
        groups={}
        lamps={}
        def mark(collection):
            if collection is None:return None
            if collection.name not in groups:
                groups[collection.name]=sorted(o.name for o in collection.all_objects)
            return collection.name
        for o in sc.objects:
            if o.type!='LIGHT':continue
            lamps[o.name]=dict(type=o.data.type,energy=float(o.data.energy),
              world=[list(r)for r in o.matrix_world],hidden=o.hide_render,
              receivers=mark(o.light_linking.receiver_collection),blockers=mark(o.light_linking.blocker_collection))
        data=dict(f=f,cache=sc.render.use_persistent_data,tree=sc.cycles.use_light_tree,
                  visible=sorted(o.name for o in sc.objects if not o.hide_render),
                  lights=lamps,links=groups,world=sc.world.name)
        save(folder/f'links_{f}.json',data)
        print('LIGHT_AUDIT',f,data['cache'],data['tree'],len(lamps),len(groups),flush=True)
    hunt.cull=inspect
    shoot.main(folder)
