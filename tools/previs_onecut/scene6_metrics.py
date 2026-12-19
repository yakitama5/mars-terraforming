import bpy,sys,numpy as np
s=bpy.context.scene
np.set_printoptions(precision=4,suppress=True)
for o in s.objects:
 if o.type=='MESH' and o.vertex_groups and len(o.vertex_groups)>10:
  body=o
  break
def vertices(o):
    p=np.empty(len(o.data.vertices)*3,dtype='f')
    o.data.vertices.foreach_get('co',p)
    matrix=np.asarray(o.matrix_world)
    return p.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3]
import json
from pathlib import Path
from mathutils.bvhtree import BVHTree
D=Path(bpy.data.filepath).parent
shaft=s.objects['S06 flag shaft']
parts=['Palm','Thumb','Index','Middle','Ring','Pinky']
types=[]
for v in body.data.vertices:
 gs=[(g.weight,body.vertex_groups[g.group].name.split('LeftHand')[-1]) for g in v.groups if 'LeftHand' in body.vertex_groups[g.group].name]
 if not gs:types.append(-1)
 else:
  b=max(gs)[1]
  types.append(parts.index(b.rstrip('0123456789') or 'Palm'))
types=np.array(types)
tris=np.array([tri.vertices[:] for tri in body.data.loop_triangles])
labels=np.max(types[tris],axis=1)
faces=tris[labels>=0]; labels=labels[labels>=0]
log={}
import os,math
sys.path.insert(0,os.getcwd())
from previs_metrics import coverage,stats
from mathutils import Vector as V
it=sys.argv[-1]
o=s.objects
cam=s.camera
arm=next(x for x in o if x.type=='ARMATURE')
visor=o['Gold visor']
groups={'astronaut':[body,visor,*[x for x in visor.parent.children_recursive if x.type=='MESH' and x!=visor]],'visor':[visor],'earth':[o['Distant Earth']],'flag':[x for x in shaft.parent.children_recursive if x.type=='MESH'],'pole':[shaft],'LM':[x for x in o['LM'].children_recursive if x.type=='MESH']}
feet={side:[i for i,v in enumerate(body.data.vertices) if any(side+'Foot' in body.vertex_groups[g.group].name or side+'Toe' in body.vertex_groups[g.group].name for g in v.groups)] for side in ['Left','Right']}
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
terrain=o['Mare Tranquillitatis']
surface=BVHTree.FromObject(terrain,dg)
def floor(x,y):
 return surface.ray_cast((x,y,4),(0,0,-1))[0].z
lander={}
for ob in groups['LM']:
 if not ob.parent.name.startswith(('p2_03','LM support')):continue
 local=np.array([v.co[:] for v in ob.data.vertices])
 patch=(np.linalg.norm(local[:,:2]-[.19,-.82],axis=1)<.52)&(local[:,2]<.08)
 a=vertices(ob)[patch]
 z=a[:,2]-[floor(x,y) for x,y,h in a]
 lander[ob.parent.name]=dict(min_z_mm=round(z.min()*1000,2),buried=int((z<=0).sum()),exposed=int((z>0).sum()))
sun=-o['Lunar noon'].matrix_world.col[2].xyz
def shadow(p):
 return surface.ray_cast(p,sun)[0]
def screen(a):
 x,y,z=inv@a
 return [round(427-854*x*cam.data.lens/(36*z),3),round(240+854*y*cam.data.lens/(36*z),3)]
prior={}
def rotation(key,q):
 delta=0
 if key in prior:
    q.make_compatible(prior[key])
    delta=math.degrees(prior[key].rotation_difference(q).angle)
 prior[key]=q.copy()
 return round(delta,5)
rows=[]
anchors={}
dust=o['Dust fan']
initial=None
ballistic=[]
for f in range(1,193):
 s.frame_set(f)
 dg=bpy.context.evaluated_depsgraph_get()
 p=vertices(body.evaluated_get(dg))
 bvh=BVHTree.FromPolygons(p.tolist(),faces.tolist(),all_triangles=True)
 vs=vertices(shaft)
 tube=BVHTree.FromPolygons(vs.tolist(),[x.vertices[:] for x in shaft.data.polygons])
 hits=bvh.overlap(tube)
 a,b,c=p[faces,:2].transpose(1,0,2)
 def d(x,y):
    v=y-x
    t=np.clip(-np.sum(x*v,axis=1)/(np.sum(v*v,axis=1)+1e-20),0,1)
    return np.linalg.norm(x+t[:,None]*v,axis=1)
 dist=np.minimum(np.minimum(d(a,b),d(b,c)),d(c,a))-.016
 log[f]={'cross_faces':len(set(i for i,j in hits)), 'edge_gap_mm':{k:round(float(dist[labels==i].min())*1000,3) for i,k in enumerate(parts)}}
 for item in shaft.parent.children_recursive:
    if item.type!='MESH' or item==shaft:continue
    target=item.evaluated_get(dg)
    q=vertices(target)
    cap=BVHTree.FromPolygons(q.tolist(),[x.vertices[:] for x in target.data.polygons])
    log[f][item.name]={'hits':len(bvh.overlap(cap)),'joint_z':float(q[:,2].min()),'thumb_clearance_mm':round(float(q[:,2].min()-p[types==1,2].max())*1000,2)}
 camera=cam.matrix_world.copy()
 inv=camera.inverted()
 q=camera.to_quaternion()
 r=dict(frame=f,preview=(f+1)//2 if f%2 else None,pos=list(camera.translation),quat=list(q),lens=cam.data.lens,roll=math.degrees(math.atan2(camera[2][0],camera[2][1])),subjects={k:coverage(g,dg,inv,cam.data) for k,g in groups.items()},grip=log[f],boots={},rotation={},ev=s.view_settings.exposure)
 for k,ids in feet.items():
    a=p[ids]
    if f==1:
        anchors[k]=a[:,2]<.004,a.copy()
    mask,initial=anchors[k]
    patch=a[mask]
    bed=np.array([floor(x,y) for x,y,z in patch])
    gap=patch[:,2]-bed
    r['boots'][k]=dict(z_mm=round(gap.min()*1000,3),slip_mm=round(float(np.linalg.norm(patch-initial[mask],axis=1).max())*1000,4),contact=int((gap<=0).sum()))
 for b in ('Spine','Neck','LeftArm','LeftForeArm','LeftHand','RightArm','RightForeArm'):
    mat=arm.matrix_world@arm.pose.bones['mixamorig:'+b].matrix
    r['rotation'][b]=rotation(b,mat.to_quaternion())
 for key,x in [('visor',visor),('pole',shaft),('camera',cam)]:
    r['rotation'][key]=rotation(key,x.matrix_world.to_quaternion())
 origin=shaft.parent.matrix_world
 tip=origin.translation
 edge=origin@V((.07,0,1.57))
 top=origin@V((0,0,2.4))
 r['shadow']=dict(bottom=screen(V((0,0,max(0,tip.z)))),height=tip.z,base_cast=screen(shadow(tip)) if tip.z>1e-6 else screen(V((0,0,0))),near=screen(shadow(edge)),top=screen(shadow(top)))
 if f>=83 and f<=116:
    verts=vertices(dust.evaluated_get(dg)).reshape(-1,4,3)
    mid=verts.mean(axis=1)
    active=np.linalg.norm(verts[:,0]-mid,axis=1)>.00001
    ballistic.append((mid,active))
    r['grains']={'active':int(active.sum()),'max_z':float(mid[:,2].max())}
 rows.append(r)
 if f%24==0:print('CHECK',f,flush=True)
flags=stats(rows,24)
gravity=[]
for (a,alive),(b,_),(c,_),(e,_) in zip(ballistic,ballistic[1:],ballistic[2:],ballistic[3:]):
 free=alive&(np.linalg.norm((e-c)[:,:2],axis=1)>.0001)&(np.linalg.norm((b-a)[:,:2],axis=1)>.0001)&(np.linalg.norm((c-b)[:,:2],axis=1)>.0001)&(np.abs((c-b)[:,2])>0)
 gravity.extend((c-2*b+a)[free,2]*24**2)
acc=np.array(gravity)
report=dict(frames=rows,flags=flags,fps=24,preview_fps=12,lander=lander,gravity=dict(count=len(acc),median=float(np.median(acc)),bounds=np.percentile(acc,[.1,99.9]).tolist(),settled=float(np.abs(ballistic[-1][0]-ballistic[-2][0]).max())),limits='外接矩形は遮蔽を含む。影は実地形への幾何投影。重力は次の原画でもまだ水平移動中の粒を比較し着地補正区間を除いた。')
(D/f'motion_metrics_iter_{it}.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
print('FLAGS',flags[:12],report['gravity'],lander)
for k in rows[0]['rotation']:
 print(k,max((r['rotation'][k],r['frame']) for r in rows))
print('GRIP',sum(r['grip']['cross_faces'] for r in rows),max(x['hits'] for r in rows for x in r['grip'].values() if isinstance(x,dict) and 'hits' in x))
print('BOOTS',rows[0]['boots'],max(x['slip_mm'] for r in rows for x in r['boots'].values()))
