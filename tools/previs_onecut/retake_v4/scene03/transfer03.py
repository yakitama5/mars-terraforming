"""絶対時刻S1056→0の実転写。海と空の光路だけで同時刻の画像を再撮影。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge03 import *

def array_hash(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def matrix(o):
    return np.asarray(o.matrix_world).tolist()

def weather(shot,f,sky,water):
    sc=shot.sc
    air=shot.sky
    sea=shot.water
    graph=bpy.context.evaluated_depsgraph_get()
    lamp=air.lamp
    image=next(obj.image for obj in sc.compositing_node_group.nodes if obj.bl_idname=='CompositorNodeImage')
    rgba=np.empty(len(image.pixels),'f')
    image.pixels.foreach_get(rgba)
    grain=array_hash(rgba)
    p,v,foam,jac=sea.wave.solve(swell.seconds(420+f))
    obj=sea.obj.evaluated_get(graph)
    q=np.empty((len(obj.data.vertices),3),'f')
    obj.data.vertices.foreach_get('co',q.ravel())
    assert np.array_equal(q[:sea.limit].reshape(p.shape),p)
    m=np.asarray(sea.obj.matrix_world)
    w=air.orb.matrix_world.translation
    assert (w-center(N+f)).length<.005
    assert abs(radius(N+f)-air.orb.scale.x)<.0001
    assert (lamp.matrix_world.to_quaternion()@U-moon_dir(N+f)).length<.00001
    hashes={key:array_hash(x)for key,x in zip(('position','velocity','foam','jacobian'),(p,v,foam,jac))}
    rec=frame_local(sc,f)
    markers=[]
    for j,i in [(20,389),(80,430),(220,390),(290,460),(325,250),(500,370),(620,389)]:
        normal=np.cross(p[j,i+1]-p[j,i-1],p[j+1,i]-p[j-1,i])
        normal=normal/np.linalg.norm(normal)
        world=p[j,i]@m[:3,:3].T+m[:3,3]
        markers.append(dict(index_yx=[j,i],world=world.tolist(),velocity=(m[:3,:3]@v[j,i]).tolist(),
            normal=(m[:3,:3]@normal).tolist(),foam=float(foam[j,i]),px=projected(rec,world).tolist()))
    banks=[]
    for k,(o,(gain,cover,tint,bottom,_)) in enumerate(air.banks):
        wind=30.*(np.array(drift(N+f,BANKS[k])[0])-np.array(drift(N+f-1,BANKS[k])[0]))
        banks.append(dict(matrix=matrix(o),position=list(o.matrix_world.translation),wind=wind.tolist(),
                    gain=gain.default_value,cover=cover.default_value,tint=list(tint.default_value),base=bottom.default_value,
                    settings=BANKS[k],file=str(air.files[BANKS[k][0]].relative_to(BASE))))
    return dict(f=f,F=N+f,S=END+f,G=GLOBAL+f,n=420+f,wave=water,grid=hashes,world=m.tolist(),probes=markers,
           drift=[s.default_value for s in sea.drift.inputs[:3]],sky=sky,banks=banks,orb=matrix(air.orb),
           radius=air.orb.scale.x,center=list(w),moon_px=projected(rec,np.array(w)).tolist(),
           light=dict(name=lamp.name,matrix=matrix(lamp),type=lamp.data.type,energy=lamp.data.energy,
              color=list(lamp.data.color),angle=lamp.data.angle,direction=list(lamp.matrix_world.to_quaternion()@U)),
           optics=dict(grain_seed=GLOBAL+f,rgba_sha256=grain,glare=shot.glare.inputs['Strength'].default_value,
              color=sc.view_settings.view_transform,look=sc.view_settings.look))
def frame_local(sc,t):
    return camera_trace.sample(sc,t,0,GLOBAL)

def run(sc,folder):
    tests=read(SURVEY/'controls.json')
    source={q['frame']:q for q in read(SURVEY/'trace.json')['rows']}
    cloud_log=read(BANK/'clouds.json')
    ocean=read(BANK/'water.json')
    shot=Take(sc,folder)
    # 本番の海が始まる時刻と後半に、月だけを除く同一設定の対照を2枚追加。
    directory=folder/'no_orb'
    directory.mkdir(exist_ok=True)
    for f in (196,240):
        out=directory/f'{f:04}.png'
        rec=out.with_suffix('.json')
        if out.exists() and rec.exists():
            assert sha(out)==read(rec)['sha256']
            continue
        start=time.monotonic()
        print('BEGIN_FRAME no_orb',f,flush=True)
        sample=shot.put(f,'no_orb')
        sc.render.filepath=str(out)
        assert 'FINISHED'in bpy.ops.render.render(write_still=True)
        sample.update(sha256=sha(out),seconds=time.monotonic()-start,code=sha(Path(__file__)))
        dump(rec,sample)
        print('SHOT no_orb',f,round(sample['seconds'],3),flush=True)
    shot.put(N,'frames')
    assert shot.config==sha(CACHE/'final01/settings.json')
    trajectory=export_track(sc.camera,tests)
    dump(folder/'track.json',trajectory)
    state=read(folder/'track.json')
    clone,actual=camera_copy(sc,sc.camera,state,tests)
    rebase_air(shot.sky)
    # 検査用に旧終点より長く延長。月・光は一定で、新しい部屋は作らない。
    extend_air(shot.sky,150)
    set_time(shot,0)
    print('VERIFIED TRANSFER',actual['rates'],flush=True)
    checks=[]
    air_rows=[]
    diff={}
    for k in range(-128,129):
        f=k/8
        rec=frame_local(sc,f)
        ref=source[N+f]
        for name in ('camera_world','rotation_quaternion_wxyz','position_m','projection','focus_m','lens_mm','fstop','fov_x_rad','fov_y_rad',
                     'exposure_ev','clip_m','sensor_mm','sensor_height_mm','shutter_frames','shift','global_time_s'):
            diff[name]=max(diff.get(name,0.),float(np.max(abs(np.subtract(rec[name],ref[name])))))
        checks.append(rec)
    assert max(diff.values())==0.,diff
    edge=camera_trace.measure(checks,0)
    print('VERIFIED POSES',len(checks),diff,flush=True)

    err={'cloud_max':0.,'moon_max':0.}
    for f in range(-16,17):
        sky,sea=set_time(shot,f)
        r=weather(shot,f,sky,sea)
        orig=cloud_log['rows'][N+f-1]
        err['moon_max']=max(err['moon_max'],float(np.max(abs(np.subtract(r['center'],orig['moon'])))))
        for bank,o in zip(r['banks'],orig['clouds'],strict=True):
            err['cloud_max']=max(err['cloud_max'],float(np.max(abs(np.subtract(bank['matrix'],o['matrix'])))))
        for w in ocean['rows']:
            if w['frame']==f+N:
                assert r['world']==w['world'] and all(r['grid'][k]==w[k]for k in r['grid'])
        if abs(f)<=1:assert r['grid']==ocean['source']['sea']['profile'][1+f]['grid_sha256']
        if f<=0:
            original=read(CACHE/f'final01/frames/{N+f:04}.json')
            assert r['wave']==original['sea']
            assert r['optics']['grain_seed']==original['grain'] and original['glare']==0.
            assert r['center']==original['sky']['center']
            for key,value in sky.items():assert value==original['sky'][key]
        air_rows.append(r)
        print('PROGRESS WATER',f,sea['time_s'],err,flush=True)
    assert err['moon_max']<.00001 and err['cloud_max']<.001
    # 同じ露光区間を世界・ローカルの両時計でチェック。
    sky,sea=set_time(shot,0)
    a=weather(shot,0,sky,sea)
    assert air_rows[GUARD]==a
    assert np.max(abs(np.subtract(a['orb'],matrix(shot.sky.orb))))==0.
    meta=dict(motion=checks,shared=actual,projection_difference=diff,weather_difference=err,environment=air_rows,
        edge=edge,track=sha(folder/'track.json'),bridge_sha=sha(LOCAL/'bridge03.py'),test_sha=sha(Path(__file__)),handles=tests['sha256'])
    dump(folder/'shift.json',meta)
    directory=folder/'probe'
    directory.mkdir(exist_ok=True)
    print('BEGIN_FRAME probe 0',flush=True)
    started=time.monotonic()
    path=directory/'0000.png'
    sc.render.filepath=str(path)
    assert 'FINISHED'in bpy.ops.render.render(write_still=True)
    elapsed=time.monotonic()-started
    probe=dict(sha256=sha(path),settings=shot.config,camera=frame_local(sc,0),G=GLOBAL,seconds=elapsed,shift=sha(folder/'shift.json'),
        samples=sc.cycles.samples,device=sc.cycles.device,oidn_gpu=sc.cycles.denoising_use_gpu,light_tree=sc.cycles.use_light_tree,
        persistent=sc.render.use_persistent_data,shutter=sc.render.motion_blur_shutter)
    dump(path.with_suffix('.json'),probe)
    print('SHOT probe 0',round(elapsed,3),flush=True)
if __name__=='__main__':run(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
