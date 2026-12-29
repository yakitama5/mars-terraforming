"""t=0へ移した煙中カメラ。背景のみ黒・白・中性灰にし、非デノイズ浮動小数値の透過を取得。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plate05 import empty,capture
from smoke05 import *
import look
from materials import Shader
from types import SimpleNamespace
from bridge03 import camera_copy
from transfer03 import array_hash

M=HERE/'motion02'

def vault(sc):
    # 反射・影・間接には常に黒。カメラレイだけに等放射輝度を返し、光源の数を変えない。
    world=bpy.data.worlds.new('Direct-ray transmission measurement')
    sc.world=world
    world.use_nodes=True
    world.cycles.sampling_method='NONE'
    graph=world.node_tree
    s=Shader(graph)
    rgb=next(n for n in graph.nodes if n.type=='BACKGROUND')
    eye=s.node('LightPath').outputs['Is Camera Ray']
    reflect=s.value('Camera only',0.)
    s.set(rgb,Color=(1,1,1),Strength=s.mul(eye,reflect))
    return reflect

def restore(sc,folder):
    track=read(M/'track.json')
    patch=read(M/'outgoing.json')
    source={r['frame']-END:r for r in read(M/'trace.json') if r['frame']>=END-16}
    sc.camera.data.clip_end=400000.
    sc.view_settings.exposure=-.84
    sc.keyframe_insert('view_settings.exposure',frame=-16)
    cam,check=camera_copy(sc,sc.camera,track,patch)
    ev,=[fc for fc in curves(sc.animation_data.action)if fc.data_path=='view_settings.exposure']
    ev.keyframe_points.clear()
    for t,v in track['exposure_ev']:ev.keyframe_points.insert(t,v,options={'FAST'})
    for p in ev.keyframe_points:p.interpolation='LINEAR'
    ev.update()
    sc.animation_data.action.update_tag()
    rows=[]
    for i in range(-128,129):
        t=i/8
        x=camera_trace.sample(sc,t,0,G5+END)
        for k in ['camera_world','lens_mm','focus_m','fstop','clip_m','exposure_ev','projection','global_time_s','fov_x_rad','fov_y_rad']:
            assert x[k]==source[t][k],(k,t,x[k],source[t][k])
        rows.append(x)
    path=folder/'guard.json'
    seal(path,dict(rows=rows,rates=check['rates'],source=sha(M/'track.json'),handles=sha(M/'outgoing.json')))
    print('VERIFIED shifted camera',len(rows),flush=True)
    return cam,patch['terminal']
def session(folder,quality,spec):
    sc=empty('Smoke transmission',1280,720)
    cam,term=restore(sc,folder)
    if quality=='survey':
        sc.render.resolution_x,sc.render.resolution_y=512,288
        sc.cycles.samples=16
    else:assert quality=='primary'
    look.optics(sc)
    sensor=next(node.image for node in sc.compositing_node_group.nodes if node.type=='IMAGE' and node.image.name.startswith('Lens response'))
    rgba=np.ones((sc.render.resolution_y,sc.render.resolution_x,4),'f')
    direct=vault(sc)
    holder=SimpleNamespace(ash=backlight.Veil(sc,offset=360))
    ash=holder.ash
    ash.root.location=term['position_m']
    ash.root.rotation_quaternion=term['rotation_quaternion_wxyz']
    sc.view_layers[0].update()
    inputs={str(p.relative_to(BASE)):sha(p)for p in [Path(__file__),SRC/'smoke05.py',SRC/'orbit05.py',M/'outgoing.json',HERE/'input.json',
              *[V3/f'{k}.py'for k in ('backlight','optical_flare','pressure','blackout','materials','spray','camera_path','look')]]}
    assert not ash.root.parent
    for pair in spec.split(';'):
        numbers,colors=pair.split(':')
        for span in numbers.split(','):
            key=list(map(int,span.split('..')))
            for t in range(key[0],key[-1]+1):
                assert -16<=t<=16 or t==29
                cam_state=camera_trace.sample(sc,t,0,G5+END)
                front=shifted(holder,t)
                sc.view_layers[0].update()
                if t==29:
                    # ガード外はカメラを延長しない。全成分が消えたかを独立に確認する空の検体。
                    assert not front['active'] and not front['flare'] and not front['sparks'] and not front['ash']
                    assert not any(front[k] for k in ('fire','actual_mass','actual_depth','actual_density'))
                field,film=grain(G5+END+t,rgba.shape[1],rgba.shape[0])
                rgba[:,:,:3]=field[:,:,None]
                sensor.pixels.foreach_set(rgba.ravel())
                sensor.update()
                film.update(hash=array_hash(rgba))
                parts=[]
                for o in sorted(ash.root.children_recursive,key=lambda o:o.name):
                    item=dict(name=o.name,visible=not o.hide_render,matrix=[list(r)for r in o.matrix_world])
                    if o.type=='LIGHT':item.update(power=o.data.energy,rgb=list(o.data.color))
                    if o.type=='VOLUME':item.update(file=Path(o.data.filepath).name)
                    if o.type=='MESH'and o.data.shape_keys:
                        coords=np.empty(len(o.data.vertices)*3,'f')
                        item['sha']=[]
                        for shape in o.data.shape_keys.key_blocks:
                            shape.data.foreach_get('co',coords)
                            item['sha'].append(array_hash(coords))
                    parts.append(item)
                for k in colors:
                    direct.default_value={'b':0.,'w':1.,'g':.5,'a':0.}[k]
                    sc.render.film_transparent=k=='a'
                    sc.view_layers[0].update()
                    info=dict(t=t,f=t+END,n=t+360,G=t+2315,front=front,camera=cam_state,exposure=cam_state['exposure_ev'],
                           components=parts,film=film,source=inputs,back=direct.default_value,transparent=k=='a',quality=quality,
                           empty_control=t==29,world_sampling=sc.world.cycles.sampling_method,anchor=ash.state())
                    capture(sc,folder,quality+'_'+k,t+END,info)
def shifted(holder,t):
    # 煙の相対時計を変え、実際の t のままVeil.updateを実行。減衰はS5の共有関数。
    return Eclipse.front(holder,t+END)
if __name__=='__main__':
    i=sys.argv.index('--')
    session(Path(sys.argv[i+1]),sys.argv[i+2],sys.argv[i+3])
