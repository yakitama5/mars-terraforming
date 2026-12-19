"""Scene05の288原画。剛体の評価済み面、手摺と顎、照準・火口・動作の整合。"""
from pathlib import Path
import sys, json, math, itertools
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from previs_metrics import stats
D=Path(bpy.data.filepath).parent
s=bpy.context.scene
cam=s.camera
objects=s.objects
prior=json.loads((D.parent/'scene04/end_state.json').read_text())
it=int(sys.argv[-1])
s.frame_set(1)
def meshes(o):
    return [m for m in o.children_recursive if m.type=='MESH' and not m.name.startswith(('Exhaust','Oxygen','Slag'))]
stages=[objects['Saturn stage '+str(i)] for i in [1,2,3]]
parts=[meshes(o) for o in stages]
arms=[objects['Swing arm '+str(i)+'.0'] for i in (88,63,36)]
clamps=[objects['Pad_Clamp_'+str(i)] for i in range(4)]
rocket=sum(parts,[])
tower=meshes(objects['Tower mirror'])
crane=meshes(objects['p1_07_hammerhead_crane'])
guard=[o for o in objects if o.name.startswith('Pad_Rail')]
fins=[o for o in rocket if o.name.startswith('Section 1 ')]
gear=[m for o in objects['Pad hardware'].children if o.name.startswith(('p1_1','p1_22')) for m in meshes(o)]
deck=[o for o in objects if o.name.startswith(('Pad_Deck','Searchlight stand','Reflector','Trench rim','Pad_Mast','Pad_Utility','Pad_Pipe')) and o.type=='MESH']
bells=[objects['F1 port '+str(i)] for i in range(5)]
flames=[objects['Exhaust '+str(i)] for i in range(5)]
groups={'rocket':rocket,'tower':tower+crane,'arms':sum(map(meshes,arms),[]),'clamps':sum(map(meshes,clamps),[]),
        'guard':guard,'bells':sum(map(meshes,bells),[]),'exhaust':flames}
for i,stage in enumerate(parts):
    groups['stage'+str(i+1)]=stage
for i,bell in enumerate(bells):
    groups['bell'+str(i)]=meshes(bell)
pairs={'tower_rocket':(tower+crane,rocket),'clamp_bells_fins':(groups['clamps'],[o for o in parts[0] if o not in groups['bells'] or o.name.startswith(('Inconel wall','Bell rib'))]),
       'gear_rocket':(gear,rocket),'clamp_gear':(groups['clamps'],gear)}
for arm in arms:
    parts_arm=meshes(arm)
    pairs[arm.name+' rocket']=(parts_arm,rocket)
    pairs[arm.name+' tower']=(parts_arm,tower+crane)
    pairs[arm.name+' pipes']=(parts_arm,gear)
for i in (0,1):
    pairs['joint'+str(i+1)]=(parts[i],parts[i+1])
allparts=set(rocket+groups['tower']+groups['arms']+groups['clamps']+guard+gear+deck+flames)
graph=bpy.context.evaluated_depsgraph_get()
local={}
for o in allparts:
    data=o.evaluated_get(graph).data
    v=np.empty((len(data.vertices),3),np.float32)
    data.vertices.foreach_get('co',v.ravel())
    local[o]=v
state={}
def update(o):
    mw=np.array(o.matrix_world)
    if o in state and np.array_equal(state[o][0],mw):
        return
    xyz=local[o]@mw[:3,:3].T+mw[:3,3]
    state[o]=[mw,xyz,xyz.min(axis=0),xyz.max(axis=0),None]

def tree(o):
    st=state[o]
    if st[4] is None:
        bm=bmesh.new()
        bm.from_mesh(o.evaluated_get(graph).data)
        bm.transform(o.matrix_world)
        st[4]=BVHTree.FromBMesh(bm)
        bm.free()
    return st[4]

def gap(a,b):
    lo,hi=state[a][2:4]
    lower,upper=state[b][2:4]
    return float(max(*(lo-upper),*(lower-hi),0.))

def collisions(members,others):
    hits=[]
    closest=1.e6
    for a in members:
        for b in others:
            g=gap(a,b)
            if g<closest: closest=g
            if g>0: continue
            overlap=tree(a).overlap(tree(b))
            if overlap: hits.append([a.name,b.name,len(overlap)])
    return {'aabb_gap_m':round(closest,5),'hits':hits}

def coverage(group,inv):
    arrays=[]
    for o in group:
        if o.hide_render:continue
        p=state[o][1]
        arrays.append(p[::1+len(p)//20000])
    if not arrays:
        return dict(hidden=True,out=True,clipped=False,area=0.)
    pts=np.concatenate(arrays)@inv[:3,:3].T+inv[:3,3]
    front=pts[:,2]<-cam.data.clip_start
    if not front.any(): return dict(out=True,clipped=True,area=0.)
    xyz=pts[front]
    xy=(xyz[:,:2]/-xyz[:,2:]*cam.data.lens/36.-[cam.data.shift_x,cam.data.shift_y])*[1,-16/9]+.5
    bounds=np.stack([xy.min(axis=0),xy.max(axis=0)])
    a,b=np.clip(bounds,0,1)
    return dict(out=bool(min(b-a)<=0),clipped=bool(not front.all() or bounds.min()<0 or bounds.max()>1),
                area=round(float(np.prod(b-a)),6),bounds=bounds.round(6).tolist())

def camera_gap(members):
    near,which=1.e6,None
    c=cam.matrix_world.translation
    center=np.asarray(c)
    # AABB距離の下限で分岐し、最短候補は三角形まで測る。
    cand=[]
    for o in members:
        lo,hi=state[o][2:4]
        lower=float(np.linalg.norm(np.maximum(0.,np.maximum(lo-center,center-hi))))
        cand.append((lower,o))
    for lower,o in sorted(cand,key=lambda x:x[0]):
        if lower>=near: break
        hit=tree(o).find_nearest(c)[3]
        if hit is not None and hit<near:
            near,which=hit,o.name
    return {'distance':round(near,6),'object':which}

def jets():
    visible=[]
    xy=[]
    delta=[]
    for port,fire in zip(bells,flames):
        origin=port.matrix_world.translation
        p=world_to_camera_view(s,cam,origin)
        xy.append([round(p.x*854,3),round((1-p.y)*480,3)])
        delta.append((fire.matrix_world.translation-origin-Vector((0,0,.15))).length)
        visible.append(not fire.hide_render)
    projected=[math.dist(a,b) for a,b in itertools.combinations(xy,2)]
    return dict(active=sum(visible),max_origin_error_m=max(delta),pixel_centres=xy,
                projected_min_distance_px=min(projected),min_rim_gap_m=5.135-2*(2.46+.076))

rows=[]
last=None
for f in range(1,289):
    s.frame_set(f)
    mw=cam.matrix_world.copy()
    q=mw.to_quaternion()
    if last:q.make_compatible(last)
    last=q
    inv=np.asarray(mw.inverted())
    roll=math.degrees(math.atan2(mw[2][0],mw[2][1])) if math.hypot(mw[2][0],mw[2][1])>.00001 else 0.
    for o in allparts:update(o)
    coverage_data={name:coverage(group,inv) for name,group in groups.items()}
    hits={name:collisions(a,b) for name,(a,b) in pairs.items()}
    distances={name:camera_gap(group) for name,group in [('rail',guard),('equipment',gear+deck),
                     ('clamps',groups['clamps']),('craft',rocket),('tower',tower+crane+groups['arms'])]}
    zs=[o.matrix_world.translation.z for o in stages]
    rows.append(dict(frame=f,preview=(f+1)//2 if f%2 else None,pos=list(mw.translation),aim=list(-mw.col[2].xyz),
        quat=list(q),roll=roll,lens=cam.data.lens,shift_y=cam.data.shift_y,exposure=s.view_settings.exposure,
        subjects=coverage_data,intersections=hits,camera=distances,axis_z=zs[0],gap_m=[zs[1]-zs[0],zs[2]-zs[1]],
        arm_yaw=[a.rotation_euler.z for a in arms],jaw_yaw=[o.rotation_euler.z for o in objects if o.name.startswith('Clamp hinge')],
        jets=jets()))
    if f%12==0:print('FRAME',f,flush=True)
flags=stats(rows,24)
join={}
for f,pr in [(0,prior['previous']),(1,prior)]:
    s.frame_set(f)
    join[f]=dict(matrix_max_error=float(np.max(np.abs(np.array(cam.matrix_world)-pr['camera_world']))),
                 lens_mm=cam.data.lens-pr['lens_mm'],shift_delta=cam.data.shift_y-pr['shift'][1],
                 stage_error_m=max(math.dist(o.matrix_world.translation,pr['stages'][o.name]['position']) for o in stages))
report=dict(fps=24,preview_fps=12,join=join,markers={m.name:m.frame for m in s.timeline_markers},frames=rows,flags=flags,
    note='原画1始まり。単位m、秒、度、腕と顎のみrad。被写体面積は左上原点の投影矩形と画面の交差率。面の遮蔽・半透明を含めない。炎は境界箱。剛体メッシュの評価済み頂点と行列から各コマのAABBを作り、重なる組のみワールドBVH面交差。非接触の距離は箱の下限。カメラは最近接三角形の距離。加速度20m/s²、角加速度300度/s²、ロール速度45度/sを超えるコマと、1秒間速度0.05超かつ変動1%未満を要確認として列挙。')
(D/f'motion_metrics_iter_{it}.json').write_text(json.dumps(report,indent=1,ensure_ascii=False,allow_nan=False))
print('JOIN',join,flush=True)
