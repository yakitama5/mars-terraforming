"""原画の書斎だけを組み、CPUで改修前後の評価済み位置と照明を照合。"""
from pathlib import Path
import sys,json,tempfile,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'scene04'),str(HERE.parent/'drawing25')]
import assemblycheck as check,motion12Film,nail_bed,dimension,leader,vellum,instruments25,finish29
import numpy as np
from basis04 import dump,sha
from timing04 import source
from designer_source import BODY
OUT=check.OUT/'bench29'
old=check.night
def night(sh,folder):
    vellum.mount(sh)
    old(sh,folder)
check.night=night
class Done(Exception):pass
def start(sh):
    motion12Film.performance(sh)
    sc=sh.sc
    nail_bed.dress(sc)
    dimension.install(sc)
    leader.install(sh)
    instruments25.install(sh)
    ob=next(o for o in sc.objects['WS_Bankers_Lamp'].children_recursive if o.type=='MESH' and any(m and m.name.startswith('Rolled emerald') for m in o.data.materials))
    objects=[ob,sc.objects[BODY],sc.objects['Sleeve turnback'],*instruments25.tools(sc)]
    objects.extend(o for o in sc.objects if o.type=='MESH' and any(m and m.name.startswith('Mat_S04_CorneaFilm')for m in o.data.materials))
    def snapshot(f):
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(f)
        sh.office.update()
        lights={o.name:[o.data.energy,list(o.data.color),list(o.matrix_world.translation)]for o in sc.objects if o.type=='LIGHT'}
        facts=dict(lights=lights,exposure=sc.view_settings.exposure,eyelid=sh.tear.default_value,length=sh.drawn.default_value)
        for o in objects:
            v=o.evaluated_get(sh.office.depsgraph)
            x=np.empty((len(v.data.vertices),3),'f')
            v.data.vertices.foreach_get('co',x.ravel())
            facts[o.name]=[len(x),hashlib.sha256(x.tobytes()+np.array(v.matrix_world).tobytes()).hexdigest()]
        return facts
    keys=(80,110,120,130,138,150,156,175,190,230,270,290,307,312,325,330,350,370,400,423)
    before={f:snapshot(f) for f in keys}
    p=next(n for n in sc.objects[BODY].active_material.node_tree.nodes if n.type=='BSDF_PRINCIPLED' and n.label!='NB middle dermis')
    reference=p.inputs['Base Color'].links[0].from_socket
    stats=finish29.install(sh)
    assert p.inputs['Base Color'].links[0].from_socket==reference
    assert stats['skin'] and stats['linen'] and stats['overlap']==0
    for f in keys:
        y=snapshot(f)
        assert before[f]==y,(f,[k for k in y if before[f][k]!=y[k]])
        print('VERIFIED sample',f,len(y['lights']),y['eyelid'],flush=True)
    mesh=sc.objects[BODY].data
    x=np.empty(len(mesh.vertices),'f')
    mesh.attributes['Bench skin'].data.foreach_get('value',x)
    groups=[g.name for g in sc.objects[BODY].vertex_groups]
    tags=np.array([groups[max(v.groups,key=lambda w:w.weight).group]if v.groups else '' for v in mesh.vertices])
    stats['assigned']={str(k):int(((tags==k)&(x>.01)).sum()) for k in set(tags[x>.01])}
    assert all(n.endswith(('_Hand','_Forearm')) for n in stats['assigned'])
    print('VERIFIED mask',stats,flush=True)
    dump(OUT/'verified.json',dict(frames=before,mask=stats,sources={p.name:sha(p) for p in HERE.glob('*.py')}))
    raise Done()
check.performance=start
with tempfile.TemporaryDirectory(dir=OUT)as temp:
    folder=Path(temp)
    dump(folder/'motion08.json',dict())
    try:check.inspect(folder)
    except Done:print('VERIFIED installed',flush=True)
