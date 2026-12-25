"""Blenderで試写時の264原画の投影、速度、干渉を検査する。"""
from pathlib import Path
import sys, json
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import math
import bpy
import scene7_geometry as geo
from scene7_geometry import (s,o,cam,visor,shell,window,ship,body,scale,
    D,it,V,tree,pair,meshes,wings,bells,nearest,verts,coverage,stats,project)
hull=tree(meshes(o['cockpit_hull']))
fixed={x.name:tree(meshes(x)) for x in wings}
fixed.update({n:tree(meshes(o[n])) for n in ['pivot_dish','pivot_mast','cabin_seat','cabin_console','hab_B']})
fixed['hull']=hull
fixed['glass']=tree([window])
for side in (0,1):fixed[f'Arm support {side}']=tree([o[f'Arm support {side}']])
mli=tree([o['AUR_silver_MLI']])
mount={x.name:pair(mli if 'aft' in x.name else fixed['hab_B'],meshes(x)) for x in wings}
b=tree([body])
links={k:pair(b,meshes(o[k]) if o[k].type!='MESH' else [o[k]]) for k in ('cabin_seat','cabin_console','Seat pedestal','Cabin floor','Arm support 0','Arm support 1','cockpit_hull')}
print('MOUNT',mount,'LINKS',links,flush=True)
gloves={}
for j,side in enumerate(['Left','Right']):
 indices=[v.index for v in body.data.vertices if any(side+'Hand' in body.vertex_groups[g.group].name and g.weight>.15 for g in v.groups)]
 pts=verts(body)[indices]
 chair=verts(o['Arm support '+str(j)])
 gloves[side]=dict(distance_mm=round(nearest(fixed[f'Arm support {j}'],pts)*1000,3),bounds=[pts.min(0).tolist(),pts.max(0).tolist()],support=[chair.min(0).tolist(),chair.max(0).tolist()])
print('GLOVES',gloves,flush=True)
helmet_parts=meshes(shell)
pilot_parts=[body,*helmet_parts]
groups={'visor':[visor],'helmet':helmet_parts,'earth':[o['Distant Earth']],'LM':meshes(o['LM']),'flag':meshes(o['S06 flag shaft'].parent),'lunar_crew':meshes(next(x for x in o if x.name.startswith('p2_06') and x.parent==None))}
space={'AURORA':[x for x in meshes(ship) if not x.name.startswith('Ion jet')],'pilot':pilot_parts,'glass':[window],'visor':[visor],'hull':meshes(o['cockpit_hull']),'helmet':helmet_parts,'Mars':[o['Mars']]}
for part in wings+bells:space[part.name]=meshes(part)
for j in range(3):space[f'jet_{j}']=[o[f'Ion jet {j}-{k}'] for k in range(4)]
# 頂点の再読込を避ける。船体と翼の剛体部分のみ一度船体ローカルへ。
rigid={}
for k,v in space.items():
 if k in ('visor','pilot','helmet','Mars'):continue
 rigid[k]=np.concatenate([verts(x)[::max(1,len(x.data.vertices)//8000)] for x in v])
def box(points,inv):
 m=np.array(inv)
 p=points@m[:3,:3].T+m[:3,3]
 p[:,2]*=-1
 info=project(p,cam.data.lens,cam.data.clip_start)
 info['closest_sample_m']=float(np.linalg.norm(p,axis=1).min())
 return info
rest=verts(body)
tracked=np.where(rest[:,2]<.24)[0]
prev=None
rows=[]
for f in range(1,265):
 s.frame_set(f)
 dg=bpy.context.evaluated_depsgraph_get()
 mat=cam.matrix_world.copy()
 inv=mat.inverted()
 q=mat.to_quaternion()
 if prev:q.make_compatible(prev)
 prev=q.copy()
 T=geo.T=scale@ship.matrix_world.inverted()
 geo.dg=dg
 point=T@mat.translation
 invship=inv@T.inverted()
 subj={k:(box(rigid[k],invship) if k in rigid else coverage(v,dg,inv,cam.data)) for k,v in (groups if f<49 else space).items()}
 r=dict(frame=f,preview=(f+1)//2 if f%2 else None,pos=list(mat.translation),quat=list(q),roll=math.degrees(math.atan2(mat[2][0],mat[2][1])),lens=cam.data.lens,ev=s.view_settings.exposure,subjects=subj,visor_matrix=[list(x) for x in visor.matrix_world],visor_range=(mat.translation-visor.matrix_world@V((1,0,0))).length)
 if f<=114:
    a=inv@visor.matrix_world@V((1,0,0))
    r['pole_uv']=[.5-a.x*cam.data.lens/(36*a.z),.5+a.y*cam.data.lens/(20.25*a.z)]
    r['trim_recess']=o['Visor trim'].data.shape_keys.key_blocks['Recessed'].value
    if f>=49:
        r['local_lamps']={n:o[n].data.energy for n in ['Cyan rim','Cold fill','Mars bounce','AUR_cabin_fill']}
 if 49<=f<=126:
    r['lower_crew_shift_mm']=float(np.linalg.norm(verts(body)[tracked]-rest[tracked],axis=1).max()*1000)
 if 39<=f<=70:
    count={}
    for x in np.linspace(-1.,1.,13):
      for y in np.linspace(-1.,1.,9):
        ray=mat.to_3x3()@V((18*x,10.125*y,-cam.data.lens))
        hit=s.ray_cast(dg,mat.translation,ray.normalized(),distance=20.)
        name=hit[4].name if hit[0] else 'space'
        count[name]=count.get(name,0)+1
    r['visible']=count
 if f>=49:
    r['local']=list(point)
    r['clearance']={k:round(t.find_nearest(point)[3],5) for k,t in fixed.items()}
    r['helmet_local']=[list(x) for x in T@shell.matrix_world]
    if f<=126:
        center=T@visor.matrix_world.translation
        line=center-point
        r['blocked']=hull.ray_cast(point,line.normalized(),line.length)[0] is not None
        r['helmet_hits']={}
        helmet=tree(helmet_parts)
        for k in ('cabin_seat','hull','cabin_console','glass'):
            r['helmet_hits'][k]=len(helmet.overlap(fixed[k]))
    if f>=100:
        def project_axis(y):
            x,h,z=invship@V((0,y,0))
            return [float(.5-x*cam.data.lens/(36*z)),float(.5+h*cam.data.lens/(20.25*z))]
        r['nose']=project_axis(17.5)
        r['tail']=project_axis(-17.8)
    if f>=193:
        title=o['title']
        title_points=np.array([inv@title.matrix_world@V(p) for p in title.bound_box])
        title_points[:,2]*=-1
        subj['title']=project(title_points,cam.data.lens,cam.data.clip_start)
        r['title_alpha']=next(n for n in title.active_material.node_tree.nodes if n.type=='VALUE').outputs[0].default_value
 rows.append(r)
 if f%24==0: print('METRICS',f,flush=True)
flags=stats(rows,24)
out=dict(frames=rows,flags=flags,grip=gloves,mount=mount,links=links,fps=24,preview_fps=12,note='船体固定部品は船体座標で比較、翼と船体の剛体は約8千頂点ごとに間引いた投影矩形。遮蔽の影響は含めない。カメラロールは世界鉛直に対する数値。')
(D/f'motion_metrics_iter_{it}.json').write_text(json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False))
print('FLAGS',len(flags),flags[:10])
for k in ['speed','angular_speed','angular_acceleration','roll_rate','acceleration']:
 print(k,max((abs(r[k]),r['frame']) for r in rows))
print('CLEARANCE',{k:min((r['clearance'][k],r['frame']) for r in rows[48:]) for k in fixed})
print('HEAD',{k:max(r['helmet_hits'][k] for r in rows[48:126]) for k in rows[48]['helmet_hits']})
print('OCCLUSION',[r['frame'] for r in rows if r.get('blocked')])
