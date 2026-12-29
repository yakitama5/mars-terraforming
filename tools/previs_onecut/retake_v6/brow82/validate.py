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

    from workshop import drive
    bsdf=tree.nodes['Principled BSDF']
    keys=('Base Color','Normal','Specular IOR Level','Roughness')
    inputs={k:drive(bsdf,k) for k in keys}
    def upstream(socket):
        work=[socket]
        found=set()
        while work:
            sock=work.pop()
            if sock in found:continue
            found.add(sock)
            work.extend(l.from_socket for i in sock.node.inputs for l in i.links)
        return found
    films=[o for o in sc.objects if o.type=='MESH' and any(
        m and m.name.startswith('Mat_S04_CorneaFilm') for m in o.data.materials)]
    assert len(films)==1
    def snapshot(f):
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(f)
        sh.office.update()
        facts={n.label:n.outputs[0].default_value for n in tree.nodes
               if n.label in ('S04_Lid','S04_GazeX','S04_GazeY','S04_Near')}
        assert len(facts)==4
        facts['film']=sh.tear.default_value
        facts['lights']={o.name:[o.data.energy,list(o.data.color),list(o.matrix_world.translation)]
                         for o in sc.objects if o.type=='LIGHT'}
        facts['exposure']=sc.view_settings.exposure
        for obj in [ob,*films]:
            v=obj.evaluated_get(sh.office.depsgraph)
            x=np.empty((len(v.data.vertices),3),'f')
            v.data.vertices.foreach_get('co',x.ravel())
            facts[obj.name]=hashlib.sha256(x.tobytes()+np.array(v.matrix_world).tobytes()).hexdigest()
        return facts
    frames=(80,110,120,130,132,134,136,138,140,144,150,156,161,169,175,190,230,270,307,325,350,423)
    before={f:snapshot(f) for f in frames}
    wet=films[0].active_material.node_tree
    glossy,=[n for n in wet.nodes if n.type=='BSDF_GLOSSY']
    mix,=[n for n in wet.nodes if n.type=='MIX_SHADER']
    gate=drive(mix,0)
    from eyebrow78 import brow
    from brow82 import arch
    brow.install(sh)
    result=arch.install(sh)
    sh.office.update()
    measured=ob.evaluated_get(sh.office.depsgraph).data
    archdata=measured.attributes["B82 arch"]
    assert archdata.domain=="CORNER" and len(archdata.data)==len(measured.loops)
    tangent=np.empty((len(measured.loops),3),"f")
    archdata.data.foreach_get("vector",tangent.ravel())
    assert np.isfinite(tangent).all() and np.std(tangent[:,1])>.00001
    result["corners"]=len(measured.loops)
    for key in keys[2:]:assert inputs[key]==drive(bsdf,key)
    assert all(count>500 for count in result.values())
    result["images"]=maps
    assert gate==drive(mix,0)
    assert any(sock.node.label=='C57 window' for sock in upstream(drive(glossy,'Color')))
    lamps=[sock for sock in upstream(drive(bsdf,'Base Color')) if sock.node.label=='C57 lamp']
    assert len(lamps)==2
    assert all(any(sock.node.type=='TEX_IMAGE' for sock in upstream(lamp)) for lamp in lamps)
    for k in keys:
        chain=upstream(drive(bsdf,k))
        assert inputs[k] in chain and any(getattr(o.node,'attribute_name','')=='Portrait head' for o in chain)
    mesh=ob.data
    def attr(key):
        arr=np.empty(len(mesh.vertices),'f')
        mesh.attributes[key].data.foreach_get('value',arr)
        return arr
    mask,arm=attr('Portrait head'),attr('Bench skin')
    assert not any(any(mask[i] for i in poly.vertices) and any(arm[i] for i in poly.vertices)
                   for poly in mesh.polygons)
    for f in reversed(frames):
        assert before[f]==snapshot(f),f
    dump(out/'verified.json',dict(frames=before,mask=result,sources={p.name:sha(p)for p in here.glob('*.py')}))
    print(result,len(before))
    raise Done()

check.performance=start
check.night=night
with tempfile.TemporaryDirectory(dir=out) as tmp:
    folder=Path(tmp)
    dump(folder/'motion08.json',{})
    try:check.inspect(folder)
    except Done:print('VERIFIED brow82')
