"""診断専用。静止と同じ露光・サンプル・カリングのまま、描画順とCyclesのキャッシュだけを変える。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
if 'bpy' not in sys.modules and '--' not in sys.argv:
    from run import run
    import re
    assert re.fullmatch('(cache|clean)_[a-z0-9]+',sys.argv[1])
    assert all(int(n)in (1,214,341,421,541,590,694,720)for n in sys.argv[2].split(','))
    run('scene02','light_order/'+sys.argv[1],Path(__file__).resolve())
else:
    from shoot import *
    import shoot
    folder=Path(sys.argv[sys.argv.index('--')+1])
    old=hunt.cull
    def inspect(sc,f):
        old(sc,f)
        sc.render.use_persistent_data=folder.name.startswith('cache_')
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
