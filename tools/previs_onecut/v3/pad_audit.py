"""柱状脚の本検査を補完する。原画間の補間も含め、荷重パッドを間引かずに測る。"""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import hunt
import column
from column_check import examine
from metrics import sample


def framing(sc,folder):
    # シーン原本のカメラに対して、時間を対応させた合格候補の投影を比較する。
    data=json.loads((folder/'camera.json').read_text())
    rows=[]
    for row in data['rows']:
        f=row['frame']
        if not 433<=row['source_frame']<=515:
            continue
        matrix,ref=sample(sc,row['source_frame'],24)
        projection=np.linalg.inv(np.array(row['camera_world']))@np.array(matrix)
        fx=1280*ref['lens_mm']/ref['sensor_mm']
        fy=1280*row['lens_mm']/row['sensor_mm']
        # 4隅と中央を、接写・中景・遠景の3つの距離で比較。
        errors=[]
        for z in (.25,1.,20.):
            uv=np.array([[0.,0.],[640.,360.],[-640.,360.],[-640.,-360.],[640.,-360.]])
            p=np.column_stack([uv*z/fx,np.full(5,-z),np.ones(5)])@projection.T
            displacement=-p[:,:2]*fy/p[:,2:3]-uv
            errors.append(float(np.linalg.norm(displacement,axis=1).max()))
        rows.append(dict(frame=f,old=row['source_frame'],err_px=errors,lens_mm=row['lens_mm'],
                         lens_delta_mm=abs(row['lens_mm']-ref['lens_mm']),
                         position_delta_mm=float(np.linalg.norm(projection[:3,3]))*1000))
    result=dict(frames=[rows[0]['frame'],rows[-1]['frame']],count=len(rows),
                depths_m=[.25,1.,20.],
                worst_px_frame=[max((r['err_px'][i],r['frame']) for r in rows) for i in range(3)],
                max_lens_delta_mm=max(r['lens_delta_mm'] for r in rows),
                max_position_delta_mm=max(r['position_delta_mm'] for r in rows))
    (folder/'underpass.json').write_text(json.dumps(dict(summary=result,rows=rows),indent=2))
    print('UNDERPASS',result,flush=True)


def regions(body):
    data=body.data
    p=np.empty((len(data.vertices),3),'f')
    data.shape_keys.key_blocks['Shared ankle surface'].data.foreach_get('co',p.ravel())
    keys=np.flatnonzero(np.abs(p[:,2]-column.BOTTOM)<1e-6)
    centers=np.array([shape[:2] for shape in column.SHAPES])
    nearest=np.linalg.norm(p[keys,None,:2]-centers[None,...],axis=2)
    sets=[]
    for i,name in enumerate(column.NAMES):
        indices=keys[(nearest.argmin(axis=1)==i)&(nearest[:,i]<.15)]
        group=body.vertex_groups[name+'2'].index
        if len(indices)<80 or any(not any(g.group==group and g.weight==1.
                for g in data.vertices[int(j)].groups) for j in indices):
            raise RuntimeError((name,'荷重面の頂点数またはウェイトが異常'))
        sets.append(indices)
    return sets


def diagnose(sc,folder,*,continuation=None):
    if continuation is None:
        if (folder/'camera.json').is_file():
            framing(sc,folder)
        hunt.optimize(sc)
        hunt.retime(sc)
        column.bake(sc)
    body=sc.objects['Mammoth • weighted guard hairs'].parent
    arm=sc.objects['Armature']
    axes=json.loads(arm['column_axes'])
    forward=Vector(axes['forward'])
    lateral=Vector(axes['lateral'])
    for o in sc.objects:
        if o.type in ('MESH','VOLUME'):
            o.hide_viewport=o!=body
    graph=bpy.context.evaluated_depsgraph_get()
    ids=regions(body)
    print('PADS',[len(x) for x in ids],flush=True)
    stats=[]
    errors=[]
    anchors=[None]*4
    peak=[]
    spans=[]
    tracks=[]
    start,end=continuation if continuation else (column.START,sc.frame_end)
    first=start*8-2
    last=end*8+2
    for tick in range(first,last+1):
        f=tick/8
        sc.frame_set(int(f),subframe=f%1)
        rig=arm.evaluated_get(graph)
        base=body.evaluated_get(graph)
        matrix=base.matrix_world
        verts=base.data.vertices
        for i,name in enumerate(column.NAMES):
            xyz=np.array([matrix@verts[int(k)].co for k in ids[i]],float)
            r=examine(rig,name,forward,lateral,xyz,f,i)
            for error in r['errors']:
                errors.append((f,i,error))
            if not np.isfinite(xyz).all():
                raise ValueError((f,i,'無効な座標'))
            low=r['ground_m']
            if low<=0:
                if anchors[i] is None:
                    anchors[i]=xyz.copy()
                delta=np.linalg.norm(xyz[:,:2]-anchors[i][:,:2],axis=1)
                peak.append((float(delta.max()*1e3),f,i))
                spans.append((r['tilt_deg'],f,i))
            else:
                anchors[i]=None
            centered=xyz-np.mean(xyz,axis=0)
            # 回転しても変わらない、パッド面の各点から重心への距離で潰れを調べる。
            radius=np.linalg.norm(centered,axis=1)
            if tick==first:
                tracks.append(radius)
            compression=float(np.max(np.abs(tracks[i]-radius))*1e3)
            stats.append((f,i,r['bend_deg'],r['ankle_deg'],r['twist_deg'],r['side_deg'],
                          r['lift_ratio'],low,compression))
    if len(stats)!=4*(last-first+1):
        raise RuntimeError('測定の欠落')
    keys=['bend_deg','carpal_deg','twist_deg','side_deg','lift_ratio','soil_m','radius_delta_mm']
    if max(peak)[0]>=.044:
        errors.append((*max(peak)[1:],'接地中の足裏ずれ'))
    if max(spans)[0]>.28:
        errors.append((*max(spans)[1:],'接地中の足裏傾斜'))
    summary=dict(start=first/8,end=last/8,step=.125,positions=len(stats),pads=list(map(len,ids)),
                 vertices_tested=int((last-first+1)*sum(map(len,ids))),
                 ranges={k:[min(v[j] for v in stats),max(v[j] for v in stats)]
                         for j,k in enumerate(keys,2)},slide_mm_frame_leg=max(peak),
                 tilt_deg_frame_leg=max(spans),errors=errors)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'pads.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
    print('PADS',str(summary)[:1200],flush=True)
    if errors:
        raise ValueError('補間中の脚の制限異常')


if __name__=='__main__':
    diagnose(bpy.context.scene,Path(sys.argv[-1]))
