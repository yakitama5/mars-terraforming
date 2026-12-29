"""室内を実際に組んで演技後の材質適用前後を比較する。レンダー禁止。"""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path.cwd()/'retake_v6/scene04'
sys.path.insert(0,str(HERE))
import assemblycheck as check
import motion12Film as acting
import motion12Ready as ready
import importlib.util
source_file=Path(__file__).resolve().parent/'nail_bed.py'
if not source_file.exists():source_file=HERE/'nail_bed.py'
spec=importlib.util.spec_from_file_location('nail_bed',source_file)
nail_bed=importlib.util.module_from_spec(spec)
spec.loader.exec_module(nail_bed)
from frame04 import BODY
from basis04 import dump,sha
from vellum import mount
import numpy as np
folder=ready.BASE/sys.argv[-1]
assert folder.name.startswith('nail_bed')
folder.mkdir(exist_ok=False)
ready.await_input()
dump(folder/'motion08.json',dict(inputs=sha(folder.parent/'motion12/input.json')))
(folder/'nail_bed.py').write_bytes((source_file).read_bytes())
old=check.night
def night(sh,folder):
    mount(sh)
    old(sh,folder)
check.night=night

def start(shot):
    acting.performance(shot)
    sc=shot.sc
    def at(f):
        sc.frame_set(f)
        shot.office.update()
        ob=sc.objects[BODY].evaluated_get(shot.office.depsgraph)
        env=[sc.view_settings.exposure,[(o.name,o.data.energy,list(o.data.color),list(o.matrix_world.translation))for o in sc.objects if o.type=='LIGHT']]
        return ob.data,env
    def xyz(mesh):
        x=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',x.ravel())
        return x
    def data(mesh,key):
        a=mesh.attributes[key]
        vector=a.data_type=='FLOAT_VECTOR'
        x=np.empty((len(mesh.vertices),3) if vector else len(mesh.vertices),'f')
        a.data.foreach_get('vector'if vector else'value',x.ravel())
        return x
    frames=(120,150,270,290,307,325)
    ix=np.unique(np.load(ready.BASE/'turnbackF.npz')['ix'])
    before={}
    for f in frames:
        m,e=at(f)
        before[f]=(xyz(m),e)
        if f==307:
            m.calc_loop_triangles()
            ob=sc.objects[BODY].evaluated_get(shot.office.depsgraph)
            result=[(vi,list(m.vertices[vi].normal))for vi in [85895,34439,5892,34438]]
            print("PROBE",m.has_custom_normals,m.normals_domain,result,flush=True)
            for tri in m.loop_triangles:
                if {85895,34439}<=set(tri.vertices):
                    print("PROBE UV",[(m.loops[i].vertex_index,list(m.uv_layers.active.data[i].uv))for i in tri.loops],flush=True)
                    print("PROBE",tri.use_smooth,list(tri.vertices),[list(m.corner_normals[x].vector)for x in tri.loops],list(tri.normal),flush=True)
            print("PROBE",ob.cycles.shadow_terminator_geometry_offset,flush=True)

    at(120)
    mat=nail_bed.dress(sc)
    print('VERIFIED stage',mat.name,flush=True)
    result={}
    keys=('NB plate','NB thumb','NB surface','NB joint','NB phalanx','NB rest','Cuticle','Plate coords')
    for f in frames:
        m,e=at(f)
        x,y=before[f]
        attrs={k:data(m,k) for k in keys}
        if f==frames[0]:
            initial=attrs
            m.calc_loop_triangles()
            tri=np.empty((len(m.loop_triangles),3),'i')
            m.loop_triangles.foreach_get('vertices',tri.ravel())
            np.savez(folder/'fields.npz',tri=tri,**attrs)
        row=result[f]=dict(max_geo_error=float(np.max(abs(xyz(m)-x))),lights_equal=e==y,exposure=e[0],lights=len(e[1]),fields_delta=max(float(np.max(abs(initial[k]-attrs[k])))for k in keys))
        print('VERIFIED snapshot',f,row,flush=True)
        row['cuff_indices']=len(ix)
        row['cuff_error']=float(np.max(abs(xyz(m)[ix]-x[ix])))
        assert row['cuff_error']==0. and row['fields_delta']==0.
        assert e==y and row['max_geo_error']<.000001
    s=mat.node_tree
    result['outputs']={n.label:n.name for n in s.nodes if n.label.startswith('NB ')}
    result['invalid']=[l.from_node.name for l in s.links if not l.is_valid]
    assert not result['invalid']
    assert any(n.label=='NB midshaft light' for n in s.nodes)
    result['sha']=sha(source_file)
    dump(folder/'compare.json',result)
    at(120)
check.performance=start
check.inspect(folder)
