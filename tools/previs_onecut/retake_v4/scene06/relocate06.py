"""元の時間軸と別プロセスの0中心を全257時刻で比較する。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bridge06 import *
from shoot06 import *
import camera_c1 as c1
def capture_geometry(obj,graph):
    current=obj.evaluated_get(graph)
    return dict(world=mat(current.matrix_world),geometry=array_hash(eva.raw(current.data)))
def describe(o,graph):
    current=o.evaluated_get(graph)
    return dict(world=mat(current.matrix_world),type=o.type,visible=[not current.hide_render,current.visible_camera,current.visible_glossy,
        current.visible_diffuse,current.visible_shadow,current.visible_transmission],materials=[s.name for s in o.material_slots])
def inventory(stage,graph):
    sc=stage.sc
    return dict(objects={o.name:describe(o,graph)for o in [stage.root,*stage.root.children_recursive]},
       env=lunar_stage.ENV,sky=sc.world.name,proof=stage.rays,
       geometry={o.name:capture_geometry(o,graph)for o in [stage.small,*stage.terrain,stage.earth,stage.shell,*(x[0]for x in stage.debris.items)]},
       lighting=dict(energy=stage.light.data.energy,angle=stage.light.data.angle,color=list(stage.light.data.color)),
       paths=signature(*stage.paths),debris=read(DST/'evidence.json')['paths'],ground=sha(DIR/'floor.npz'),surface=sha(DIR/'clumps.npy'))
def gaze(camera,obj):
    z=np.array(camera['camera_world'])
    proj=np.array(camera['projection'])@np.linalg.inv(z)
    g=np.array(obj.matrix_world)
    p=eva.raw(obj.data)@g[:3,:3].T+g[:3,3]
    c=p.mean(0)
    point=proj@np.r_[c,1.]
    v=point[:2]/point[3]*np.array([640.,-360.])+[640.,360.]
    loc=z[:3,3]
    offset=loc-c
    return dict(center=c.tolist(),direction=(-offset/np.linalg.norm(offset)).tolist(),range_m=np.linalg.norm(offset)/S,px=v.tolist())
def trace(stage,lens,take,folder,shifted):
    root=N if not shifted else 0
    sc=stage.sc
    body=stage.update(N,'main')
    optics=lens.update(N,'main')
    terminal=read(take/'frames/0360.json')
    assert body==terminal['body']and optics==terminal['optics']
    assert stage.debris.c.stop.max()<344-.25 and body['dust']['idle']
    if shifted:shift(stage,folder,take)
    labels=[stage.arm,stage.body,stage.head,stage.shell,stage.glass,stage.flag,stage.post,stage.earth,stage.lm,stage.light,stage.core,stage.small]
    keys=[o for o in labels if getattr(o.data,'shape_keys',None)]
    results=[];filters={};poses=[]
    for j in range(-128,129):
        f=root+j/8;t=N+j/8
        mid=math.floor(t+.5)
        if mid not in filters:
            filters[mid]=lens.update(mid,'main')
            if mid<=N:assert filters[mid]==read(take/f'frames/{mid:04}.json')['optics']
        cam=camera_trace.sample(sc,f,root,G0+N-root)
        graph=sc.view_layers[0].depsgraph
        if not j:
            seal(folder/'world.json',inventory(stage,graph))
        arm=stage.arm.evaluated_get(graph)
        bones={b.name:mat(arm.matrix_world@b.matrix)for b in arm.pose.bones}
        assert len(bones)==65
        evaluated={o.name:capture_geometry(o,graph)for o in (stage.glass,stage.body,stage.flag,stage.core)}
        for k in [stage.core.name]:assert evaluated[k]==body['geometry'][k]
        if j%8==0 and j<=0:
            record=read(take/f'frames/{int(t):04}.json')
            assert evaluated==record['body']['geometry']
            assert all(cam[k]==v for k,v in record['camera'].items()if k not in ['frame','relative_frame','time_s'])
        actual={o.name:describe(o,graph)for o in labels}
        for k in ['frame','time_s']:cam.pop(k)
        fixed=stage.light.data
        shapes={o.name:{x.name:x.value for x in o.data.shape_keys.key_blocks}for o in keys}
        this=dict(relative=j/8,t=t,G=G0+t,discrete=mid,camera=cam,objects=actual,bones=bones,geometry=evaluated,
             target=gaze(cam,stage.glass.evaluated_get(graph)),shapes=shapes,sun=[fixed.energy,fixed.angle,*fixed.color],
             gone=stage.debris.c.count(t),clock=filters[mid]['film']['clock'])
        results.append(this)
        if j%32==0:print('STEP phase',t,f,this['target']['range_m'],flush=True)
    seal(folder/'phase.json',dict(discrete=filters,poses=results))
    return results
def compare(a,b,path=''):
    if a==b:return None
    if isinstance(a,dict)and isinstance(b,dict):
        for k in sorted(set(a)|set(b)):
            v=compare(a.get(k),b.get(k),path+'/'+k)
            if v:return v
    if isinstance(a,list)and isinstance(b,list):
        for j,(x,y)in enumerate(zip(a,b)):
            v=compare(x,y,path+'/'+str(j))
            if v:return v
    return path,str(a)[:140],str(b)[:140]
def test(folder,take,mode):
    sc=bpy.context.scene
    stage,lens=build(sc,folder,take)
    identifier=proof(sc,folder,stage,HOME/'atmosphere01')
    cfg=read(folder/'camera.json');gold=read(take/'camera.json')
    for k in cfg:
        if k!='sources':assert cfg[k]==gold[k],k
    for p,h in gold['sources'].items():assert sha(BASE/p)==h,p
    if mode=='source':
        samples=[]
        for t in sorted(map(int,read(take/'reuse.json')),reverse=True):
            r=read(take/f'frames/{t:04}.json')
            state=stage.update(t,'main');optics=lens.update(t,'main')
            camera=camera_trace.sample(sc,t,0,G0)
            assert state==r['body']and optics==r['optics']and camera==r['camera'],t
            samples.append(dict(frame=t,state=c1.fingerprint(state),camera=c1.fingerprint(camera),metadata=sha(take/f'frames/{t:04}.json'),filter=optics['film']['hash']))
            if len(samples)%20==0:print('STEP cached states',len(samples),flush=True)
        seal(folder/'cached.json',samples)
        trace(stage,lens,take,folder,False)
        return
    assert mode=='shift'
    trace(stage,lens,take,folder,True)
    for name in ['world.json','phase.json']:
        left=take/'original'/name;right=folder/name
        assert read(left)==read(right),compare(read(left),read(right))
        print('VERIFIED',name,sha(left),sha(right),flush=True)
    optical=lens.update(N,'main')
    cam=camera_trace.sample(sc,0,0,G0+N)
    group='shifted'
    path=folder/group/'0360.png'
    path.parent.mkdir(exist_ok=True)
    assert not path.with_suffix('.json').exists()
    print('BEGIN_FRAME',group,N,flush=True)
    begin=time.monotonic()
    sc.render.filepath=str(path)
    assert 'FINISHED'in bpy.ops.render.render(write_still=True,scene=sc.name)
    linear=plate05.archive(sc,path)
    seconds=time.monotonic()-begin
    dump(path.with_suffix('.json'),dict(group=group,frame=N,shifted_frame=0,G=N+G0,identity=identifier,variant='shifted',sha256=sha(path),
        linear=linear,samples=sc.cycles.samples,seconds=seconds,camera=cam,optics=optical,phase=sha(folder/'phase.json')))
    print('SHOT',group,N,round(seconds,3),flush=True)
if __name__=='__main__':
    directory,args=start()
    test(directory,HOME/args[0],args[1])

