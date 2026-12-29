"""v4全編の同位相原画と対比。投げ手や穂先の遮蔽は画像で別に確認する。"""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw
import numpy as np

from boards import read, V4,V5
from timing import GATE, source, output, reuse, END


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def original():
    target=V5/'reference'
    target.mkdir(exist_ok=True)
    path=V4/'master/02/Dear_Mars_720p30_mb_v4.mp4'
    ids=sorted(set(round(source(output(k))) for k in GATE))
    if not all((target/f'{k:04}.png').exists() for k in ids):
        assert digest(path)=='c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f'
        select='select='+'+'.join(f'eq(n\\,{359+k})' for k in ids)
        subprocess.run(['ffmpeg','-v','error','-y','-nostdin','-threads','4','-i',str(path),'-an',
                        '-vf',select,'-fps_mode','passthrough','-frames:v',str(len(ids)),
                        '-compression_level','1',str(target/'ref%03d.png')],check=True)
        for j,k in enumerate(ids,1):
            (target/f'ref{j:03}.png').replace(target/f'{k:04}.png')
    return target


def movie_pixels(folder):
    # 結合版から取り出した原画番号、復号番号、時刻を分ける。
    ref=original()
    rows=[]
    for f in sorted(map(output,GATE)):
        old=round(source(f))
        path=ref/f'{old:04}.png'
        new=folder/f'frames/{f:04}.png'
        record=read(new.with_suffix('.json'))
        assert digest(new)==record['sha256']
        assert Image.open(new).size==(1280,720)
        rows.append(dict(frame=f,source=source(f),v4_frame=old,v4_global=old+360,
                         v4_decoded=old+359,v4_time_s=(old+359)/30,v4_decoded_png=digest(path),
                         v5_png=record['sha256'],seconds=record['seconds']))
    return rows


def camera_basis(q):
    w,x,y,z=np.array(q)/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                     [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                     [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])


def chase(folder):
    reference=read(V4/'scene02/final02/camera.json')
    old={r['frame']:r for r in reference['rows']}
    path=read(folder/'trajectory.json')
    # 流用開始の露光端から終端まで、v4の1/8コマ標本と照合する。
    errors=[]
    for c in path['rows']:
        if not (737.75<=c['source']<=756.25 or 370<=c['source']<=370.25):
            continue
        ref=old[c['source']]
        err=[np.linalg.norm(np.subtract(c['position'],ref['position_m'])),
             np.linalg.norm(camera_basis(c['quaternion'])-np.array(ref['camera_world'])[:3,:3]),
             abs(c['lens']-ref['lens_mm']),abs(c['focus']-ref['focus_m']),abs(c['stop']-ref['fstop'])]
        errors.append(err)
    maxima=np.max(errors,axis=0).tolist()
    assert max(maxima)<1.e-5,maxima
    rows=[]
    for c in path['rows']:
        t=c['source']
        if not 585<=t<=744:continue
        a,b=math.floor(t*8)/8,math.ceil(t*8)/8
        def points(f):
            sample=old[f]
            pts={k:sample[k]['points']['Head'] for k in 'ABC'}
            pts.update({k:sample['B']['points'][k] for k in ['R_Upperarm','R_Hand','tip','butt','grip']})
            pts['prey']=sample['animal']['tripo::Spine_0']['p']
            return pts
        before,after=points(a),points(b)
        pts={k:np.array(v)+(t-a)*8*np.subtract(after[k],v) for k,v in before.items()}
        m=camera_basis(c['quaternion'])
        center=np.array(c['position'])
        def project(v):
            x,y,z=(v-center)@m
            return [640-x*c['lens']*1280/(36*z),360+y*c['lens']*1280/(36*z),-z]
        screen={k:project(v) for k,v in pts.items()}
        shaft=pts['tip']-pts['butt']
        nearest=np.clip((center-pts['butt'])@shaft/(shaft@shaft),0,1)
        offset=center-pts['R_Upperarm']
        rows.append(dict(frame=c['frame'],source=t,projection=screen,
                         shoulder_m=np.linalg.norm(offset),offset=offset.tolist(),
                         shaft_m=np.linalg.norm(center-pts['butt']-nearest*shaft)))
    tps=[r for r in rows if 606<=r['source']<=673]
    near=min(rows,key=lambda r:r['shaft_m'])
    positions={k:np.array([r['projection'][k] for r in tps]) for k in tps[0]['projection']}
    report=dict(reused_boundary_samples=len(errors),max_abs_pose_errors=maxima,min_shaft_m=near['shaft_m'],min_shaft_frame=near['frame'],
                shoulder_m=[min(r['shoulder_m']for r in tps),max(r['shoulder_m']for r in tps)],
                tps_bounds={k:[v.min(0).tolist(),v.max(0).tolist()] for k,v in positions.items()},
                terminal_delta=path['terminal']['delta'],tripod_samples=path['tripod_samples'])
    assert max(report['terminal_delta'].values())==0
    assert report['tripod_samples']==77
    (folder/'qa/tps.json').write_text(json.dumps(dict(summary=report,rows=rows)))
    return report


def impact(folder):
    data=read(folder/'foot.json')
    pre=[r for r in data['rows'] if 526<=r['frame']<541]
    assert set(range(526,541)).issubset({r['frame'] for r in pre})
    assert all(not layer['fallen'] and not layer['weight'] for r in pre for layer in r['layers'])
    assert all(not node['pressure'] for r in pre for node in r['nodes'])
    sheet=Image.new('RGB',(5*400,4*250))
    for j,n in enumerate([*range(526,543),545]):
        src=Image.open(folder/f'frames/{n:04}.png')
        crop=src.crop((240,176,1240,720)).resize((400,218),Image.Resampling.LANCZOS)
        x,y=(j%5)*400,(j//5)*250
        sheet.paste(crop,(x,y))
        row=next((r for r in data['rows'] if r['frame']==n),None)
        note=f'F{n}'
        if row:
            fallen=sum(x['fallen'] for x in row['layers'])
            note+=f"  z={row['gap_mm']:.2f}mm  bent={fallen}"
        ImageDraw.Draw(sheet).text((x+5,y+221),note,fill='white',font_size=16)
    sheet.save(folder/'qa/sole.png')
    return dict(foot=data['sole'],pre_count=15,stems=sum(x['stems'] for x in pre[0]['layers']),
                max_fallen_percent=max(x['fallen_percent'] for r in pre for x in r['layers']),
                max_delta_mm=max(x['peak_mm'] for r in pre for x in r['layers']),
                max_pressure=max(x['pressure'] for r in pre for x in r['nodes']),
                outside=max(x['outside'] for r in data['rows'] for x in r['layers']))


if __name__=='__main__':
    if sys.argv[1]=='reference':
        print(original())
    else:
        dest=V5/sys.argv[1]
        (dest/'qa').mkdir(exist_ok=True)
        summary=dict(chase=chase(dest),contact=impact(dest),frames=movie_pixels(dest))
        (dest/'qa/summary.json').write_text(json.dumps(summary,indent=2))
        print(summary['chase'],summary['contact'])
