"""書斎の一時シーンで位置・視線・各入力の接続を比較。描画なし。"""
import sys, hashlib, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/k) for k in ('opal43','arrow34','bench29','scene04','drawing25','.')]
import assemblycheck as check, motion12Film, nail_bed, dimension, leader34, vellum, instruments25, finish29
from basis04 import dump,sha
from timing04 import source
from designer_source import BODY
import numpy as np

out=check.OUT/'brow82'
out.mkdir(exist_ok=True)
old=check.night
def night(sh,folder):
    vellum.mount(sh)
    old(sh,folder)

class Done(Exception): pass

def start(sh):
    maps=check.frame04.resolve_textures()
    assert any(m["size"]==[8192,8192] and "tripo_rgb_" in path for path,m in maps.items())
    motion12Film.performance(sh)
    sc=sh.sc
    nail_bed.dress(sc)
    dimension.install(sc)
    leader34.install(sh)
    instruments25.install(sh)
    finish29.install(sh)
    from knuckle40 import fingers
    from portrait41 import head
    from cornea57 import optics
    import emerald
    fingers.install(sh)
    head.install(sh)
    emerald.install(sh)
    optics.install(sh)
    ob=sc.objects[BODY]
    tree=ob.active_material.node_tree

    m=ob.data
    print('mods',[(x.type,x.name) for x in ob.modifiers],m.has_custom_normals)
    uv=np.array([x.uv[:] for x in m.uv_layers.active.data])*[-8192,8192]+[5250,-6312]
    ids=np.array([l.vertex_index for l in m.loops])
    co=np.array([v.co[:] for v in m.vertices])
    no=np.array([v.normal[:] for v in m.vertices])
    sel=(uv[:,0]>70)&(uv[:,0]<810)&(uv[:,1]>340)&(uv[:,1]<550)
    np.savez(out/'coordinates.npz',uv=uv[sel],co=co[ids[sel]],no=no[ids[sel]])
    raise Done()
check.performance=start
check.night=night
with tempfile.TemporaryDirectory(dir=out) as tmp:
    folder=Path(tmp)
    dump(folder/'motion08.json',{})
    try:check.inspect(folder)
    except Done:print('VERIFIED brow82 probe')
